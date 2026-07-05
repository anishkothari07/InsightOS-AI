from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Organization, User
from app.schemas import OrganizationResponse, OrganizationUpdate
from app.auth import get_current_user, RoleChecker
from app.services.audit_service import audit_service

router = APIRouter(prefix="/organizations", tags=["organizations"])

admin_check = RoleChecker(["org_admin"])

@router.get("/current", response_model=OrganizationResponse)
def get_current_organization(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves the branding and configuration metadata of the active tenant.
    """
    org = db.query(Organization).filter(Organization.id == current_user.org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization context not found.")
    return org


@router.put("/current", response_model=OrganizationResponse)
def update_current_organization(
    org_in: OrganizationUpdate,
    current_user: User = Depends(admin_check),
    db: Session = Depends(get_db)
):
    """
    Updates organization branding parameters and profile metadata.
    """
    org = db.query(Organization).filter(Organization.id == current_user.org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization context not found.")
        
    if org_in.name is not None:
        org.name = org_in.name
    if org_in.domain is not None:
        org.domain = org_in.domain
    if org_in.branding_config is not None:
        # Merge branding configurations rather than simple replace
        current_config = org.branding_config or {}
        current_config.update(org_in.branding_config)
        org.branding_config = current_config
        
    db.commit()
    db.refresh(org)
    
    # Record audit log
    audit_service.log_action(
        db=db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="UPDATE_SETTINGS"
    )
    return org
