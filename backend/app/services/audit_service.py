from sqlalchemy.orm import Session
from fastapi import Request
from app.models import AuditLog
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class AuditService:
    @staticmethod
    def log_action(db: Session, organization_id: int, user_id: int, action: str, ip_address: str = None):
        """
        Creates an audit entry for user actions within a tenant organization.
        """
        try:
            audit = AuditLog(
                organization_id=organization_id,
                user_id=user_id,
                action=action,
                ip_address=ip_address or "127.0.0.1",
                created_at=datetime.utcnow()
            )
            db.add(audit)
            db.commit()
            logger.info(f"Audit Log Registered: [Org: {organization_id}, User: {user_id}, Action: {action}]")
        except Exception as e:
            # We rollback to avoid breaking the active HTTP transaction in case of logging issues
            db.rollback()
            logger.error(f"Failed to record audit log: {str(e)}")

    @staticmethod
    def get_client_ip(request: Request) -> str:
        """
        Resolves client IP address, handling proxy headers (like X-Forwarded-For) correctly.
        """
        if not request:
            return "127.0.0.1"
        
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            # First IP in the list represents the client
            return forwarded.split(",")[0].strip()
            
        real_ip = request.headers.get("x-real-ip")
        if real_ip:
            return real_ip
            
        return request.client.host if request.client else "127.0.0.1"

audit_service = AuditService()
