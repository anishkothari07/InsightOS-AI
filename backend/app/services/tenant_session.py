from sqlalchemy.orm import Session
from fastapi import HTTPException, status
import logging

logger = logging.getLogger(__name__)

class TenantSession:
    """
    Scoping proxy wrapper around SQLAlchemy Session to automatically enforce
    strict multi-tenant database isolation.
    """
    def __init__(self, db: Session, organization_id: int):
        self.db = db
        self.organization_id = organization_id

    def query(self, *entities, **kwargs):
        """
        Queries a database model, automatically injecting the organization_id filter
        if the model has an organization_id column to prevent cross-tenant queries.
        Also scopes Organization queries to the active tenant.
        """
        from app.models import Organization
        q = self.db.query(*entities, **kwargs)
        if len(entities) == 1:
            entity = entities[0]
            if entity is Organization:
                q = q.filter(Organization.id == self.organization_id)
            elif isinstance(entity, type) and hasattr(entity, 'organization_id'):
                q = q.filter(entity.organization_id == self.organization_id)
        return q

    def add(self, instance):
        """
        Adds a record, automatically setting the organization_id to the user's tenant context.
        Raises 403 if writing a record belonging to another tenant.
        """
        if hasattr(instance, 'organization_id'):
            if instance.organization_id is not None and instance.organization_id != self.organization_id:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Cross-tenant write operations are strictly prohibited."
                )
            instance.organization_id = self.organization_id
        self.db.add(instance)

    def add_all(self, instances):
        """
        Adds a list of records, validating and injecting tenant context for each.
        """
        for instance in instances:
            self.add(instance)

    def delete(self, instance):
        """
        Deletes a record. Raises 403 Forbidden if the record does not belong to the active tenant.
        """
        if hasattr(instance, 'organization_id') and instance.organization_id != self.organization_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access Denied: Attempted deletion of cross-tenant resources."
            )
        self.db.delete(instance)

    def commit(self):
        self.db.commit()

    def rollback(self):
        self.db.rollback()

    def refresh(self, instance):
        self.db.refresh(instance)

    def flush(self):
        self.db.flush()

    def close(self):
        self.db.close()

    def __getattr__(self, name):
        """
        Forward all other session attributes/methods dynamically to the underlying SQLAlchemy session.
        """
        return getattr(self.db, name)
