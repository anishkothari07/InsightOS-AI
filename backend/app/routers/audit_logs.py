from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session
from typing import Dict, Any, List, Optional
from app.db import get_tenant_db
from app.models import AuditLog, User
from app.services.tenant_session import TenantSession

router = APIRouter(prefix="/audit-logs", tags=["audit-logs"])

@router.get("/", response_model=Dict[str, Any])
def list_audit_logs(
    search: Optional[str] = Query(None, description="Search by action or client IP"),
    action: Optional[str] = Query(None, description="Filter by action: LOGIN, DOWNLOAD_REPORT, CREATE_DATASOURCE, DELETE_USER"),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    tenant_db: TenantSession = Depends(get_tenant_db)
):
    """
    Retrieves paginated audit logs for the authenticated organization.
    Integrates search parameter filters and returns strict tenant data.
    """
    # Build query on AuditLog model through TenantSession (scopings automatically applied)
    query = tenant_db.query(AuditLog)
    
    # Apply search filter on action or ip_address
    if search:
        query = query.filter(
            (AuditLog.action.ilike(f"%{search}%")) |
            (AuditLog.ip_address.ilike(f"%{search}%"))
        )
        
    # Apply action category filter
    if action:
        query = query.filter(AuditLog.action == action)
        
    # Order by timestamp descending
    query = query.order_by(AuditLog.created_at.desc())
    
    # Calculate totals
    total_count = query.count()
    
    # Apply pagination offsets
    offset = (page - 1) * page_size
    logs = query.offset(offset).limit(page_size).all()
    
    # Populate user details in response to avoid separate queries
    items = []
    for log in logs:
        # Resolve user
        user = tenant_db.db.query(User).filter(User.id == log.user_id).first()
        items.append({
            "id": log.id,
            "organization_id": log.organization_id,
            "user_id": log.user_id,
            "user_email": user.email if user else "Unknown User",
            "user_name": user.full_name if user else "System",
            "action": log.action,
            "ip_address": log.ip_address,
            "created_at": log.created_at
        })
        
    return {
        "items": items,
        "total": total_count,
        "page": page,
        "page_size": page_size
    }
