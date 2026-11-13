from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any, Optional

from app.db import get_db, get_tenant_db
from app.models import User
from app.schemas import UserResponse, UserCreate, UserUpdate
from app.auth import get_current_user, RoleChecker, get_password_hash
from app.services.audit_service import audit_service

router = APIRouter(prefix="/users", tags=["users"])

# Requiring org_admin or super_admin for modifying users
admin_check = RoleChecker(["org_admin"])

@router.get("/", response_model=Dict[str, Any])
def list_users(
    search: Optional[str] = Query(None, description="Search by name or email"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    current_user: User = Depends(get_current_user), 
    tenant_db: Session = Depends(get_db)  # Use standard DB for listing since super admin bypass is needed
):
    """
    Lists users belonging to the active user's organization.
    Super Admins can view all users.
    """
    query = tenant_db.query(User)
    
    # Strict multi-tenant filter: restrict query to current user's organization unless Super Admin
    if current_user.role != "super_admin":
        query = query.filter(User.organization_id == current_user.organization_id)
        
    # Apply search parameter filters on email or full_name
    if search:
        query = query.filter(
            (User.email.ilike(f"%{search}%")) |
            (User.full_name.ilike(f"%{search}%"))
        )
        
    total_count = query.count()
    offset = (page - 1) * page_size
    users = query.offset(offset).limit(page_size).all()
    
    items = [
        {
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role,
            "is_active": u.is_active,
            "organization_id": u.organization_id,
            "created_at": u.created_at
        }
        for u in users
    ]
    
    return {
        "items": items,
        "total": total_count,
        "page": page,
        "page_size": page_size
    }


@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_in: UserCreate,
    current_user: User = Depends(admin_check),
    db: Session = Depends(get_db)
):
    """
    Creates a new user account under the active organization.
    """
    # Check if email exists
    existing = db.query(User).filter(User.email == user_in.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="A user with this email address already exists.")
        
    hashed_pwd = get_password_hash(user_in.password)
    new_user = User(
        email=user_in.email,
        hashed_password=hashed_pwd,
        full_name=user_in.full_name,
        role=user_in.role,
        organization_id=current_user.organization_id,
        is_active=True
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Record audit log
    audit_service.log_action(
        db=db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="CREATE_USER"
    )
    return new_user


@router.put("/{user_id}", response_model=UserResponse)
def update_user(
    user_id: int,
    user_in: UserUpdate,
    current_user: User = Depends(admin_check),
    db: Session = Depends(get_db)
):
    """
    Modifies an existing user's record (e.g. details, role, status).
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
        
    # Prevent cross-tenant editing
    if current_user.role != "super_admin" and user.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Not authorized to edit users in another organization.")
        
    # Apply updates
    if user_in.email is not None:
        # Check uniqueness
        dup = db.query(User).filter(User.email == user_in.email, User.id != user_id).first()
        if dup:
            raise HTTPException(status_code=400, detail="Email is already taken.")
        user.email = user_in.email
        
    if user_in.full_name is not None:
        user.full_name = user_in.full_name
        
    if user_in.role is not None:
        user.role = user_in.role
        
    if user_in.is_active is not None:
        user.is_active = user_in.is_active
        
    if user_in.password is not None:
        user.hashed_password = get_password_hash(user_in.password)
        
    db.commit()
    db.refresh(user)
    return user


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_id: int,
    current_user: User = Depends(admin_check),
    db: Session = Depends(get_db)
):
    """
    Removes a user account and logs audit trail.
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
        
    # Prevent cross-tenant deletion
    if current_user.role != "super_admin" and user.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="Not authorized to delete users in another organization.")
        
    # Prevent self-deletion
    if user.id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot delete your own account.")
        
    db.delete(user)
    db.commit()
    
    # Record audit log
    audit_service.log_action(
        db=db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="DELETE_USER"
    )
    return None
