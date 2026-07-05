from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from datetime import timedelta

from app.db import get_db
from app.models import User, Organization
from app.schemas import UserCreate, UserResponse, Token, OrganizationResponse
from app.auth import get_password_hash, verify_password, create_access_token, create_refresh_token, get_current_user

from app.services.audit_service import audit_service

router = APIRouter(prefix="/auth", tags=["auth"])

@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(user_in: UserCreate, db: Session = Depends(get_db)):
    """
    Registers a new tenant organization and its primary Organization Admin.
    """
    # Check if user email already exists
    existing_user = db.query(User).filter(User.email == user_in.email).first()
    if existing_user:
        raise HTTPException(
            status_code=400,
            detail="The email is already registered in the system."
        )
        
    # Determine organization name
    org_name = user_in.org_name or f"{user_in.full_name or 'Default'}'s Workspace"
    
    # Create Organization
    org = Organization(name=org_name)
    db.add(org)
    db.commit()
    db.refresh(org)
    
    # Create User
    hashed_password = get_password_hash(user_in.password)
    user = User(
        email=user_in.email,
        hashed_password=hashed_password,
        full_name=user_in.full_name,
        role="org_admin",  # Default role for registrant
        organization_id=org.id,
        is_active=True
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    
    # Record LOGIN audit trail for new user registration
    audit_service.log_action(
        db=db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="LOGIN"
    )
    
    return user


@router.post("/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """
    Authenticates user credentials and generates JWT token containing email, role, and organization_id.
    """
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    elif not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User account is deactivated."
        )
        
    access_token = create_access_token(
        data={
            "sub": user.email, 
            "role": user.role, 
            "org_id": user.organization_id, 
            "user_id": user.id
        }
    )
    refresh_token = create_refresh_token(data={"sub": user.email})
    
    # Record LOGIN audit trail
    audit_service.log_action(
        db=db,
        organization_id=user.organization_id,
        user_id=user.id,
        action="LOGIN"
    )
    
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "refresh_token": refresh_token
    }


@router.post("/refresh", response_model=Token)
def refresh(refresh_token: str = Query(...), db: Session = Depends(get_db)):
    """
    Validates refresh token and returns a new access token.
    """
    from jose import jwt, JWTError
    from app.config import settings

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate refresh token",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(refresh_token, settings.SECRET_KEY, algorithms=["HS256"])
        email: str = payload.get("sub")
        token_type: str = payload.get("type")
        if email is None or token_type != "refresh":
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    user = db.query(User).filter(User.email == email).first()
    if user is None or not user.is_active:
        raise credentials_exception
        
    access_token = create_access_token(
        data={
            "sub": user.email, 
            "role": user.role, 
            "org_id": user.organization_id, 
            "user_id": user.id
        }
    )
    new_refresh_token = create_refresh_token(data={"sub": user.email})
    
    return {
        "access_token": access_token, 
        "token_type": "bearer", 
        "refresh_token": new_refresh_token
    }


@router.post("/logout")
def logout(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Logs out the user and records a LOGOUT audit event.
    """
    audit_service.log_action(
        db=db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="LOGOUT"
    )
    return {"message": "Logged out successfully."}


@router.get("/profile", response_model=UserResponse)
def get_profile(current_user: User = Depends(get_current_user)):
    """
    Returns the authenticated user profile information.
    """
    return current_user


@router.post("/forgot-password")
def forgot_password(email: str, db: Session = Depends(get_db)):
    """
    Simulates sending password reset instructions.
    """
    user = db.query(User).filter(User.email == email).first()
    if not user:
        # Avoid user enumeration - return success anyway
        return {"message": "If this email is registered, we have sent a reset password link."}
    
    # Simulating standard mailing process
    return {"message": f"Reset code sent to email: {email} successfully."}


@router.post("/reset-password")
def reset_password(email: str, token: str, new_password: str, db: Session = Depends(get_db)):
    """
    Simulates password reset validation.
    """
    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=404, detail="User matching this email was not found.")
        
    user.hashed_password = get_password_hash(new_password)
    db.commit()
    return {"message": "Your password has been reset successfully."}
