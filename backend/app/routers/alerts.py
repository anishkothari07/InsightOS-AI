from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime

from app.db import get_db
from app.models import Alert, User
from app.schemas import AlertResponse, AlertCreate
from app.auth import get_current_user, RoleChecker
from app.services.audit_service import audit_service

router = APIRouter(prefix="/alerts", tags=["alerts"])

write_roles = RoleChecker(["org_admin", "analyst"])

@router.get("/", response_model=List[AlertResponse])
def list_alerts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Lists threshold parameters registered under the organization.
    """
    alerts = db.query(Alert).filter(Alert.org_id == current_user.org_id).all()
    # Seed default alerts
    if not alerts:
        a1 = Alert(org_id=current_user.org_id, name="High Revenue Drop Warning", metric="revenue", condition="less_than", threshold=100000.0, is_active=True)
        a2 = Alert(org_id=current_user.org_id, name="Daily Sales Spike Monitor", metric="sales", condition="greater_than", threshold=500.0, is_active=True)
        a3 = Alert(org_id=current_user.org_id, name="East Region Outlier Alert", metric="anomaly", condition="anomaly", threshold=None, is_active=True)
        db.add_all([a1, a2, a3])
        db.commit()
        db.refresh(a1)
        db.refresh(a2)
        db.refresh(a3)
        alerts = [a1, a2, a3]
    return alerts


@router.post("/", response_model=AlertResponse, status_code=status.HTTP_201_CREATED)
def create_alert(
    alert_in: AlertCreate,
    current_user: User = Depends(write_roles),
    db: Session = Depends(get_db)
):
    new_alert = Alert(
        org_id=current_user.org_id,
        name=alert_in.name,
        metric=alert_in.metric,
        condition=alert_in.condition,
        threshold=alert_in.threshold,
        is_active=alert_in.is_active
    )
    db.add(new_alert)
    db.commit()
    db.refresh(new_alert)
    
    # Record audit log
    audit_service.log_action(
        db=db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="CREATE_ALERT"
    )
    return new_alert


@router.put("/{alert_id}", response_model=AlertResponse)
def update_alert(
    alert_id: int,
    alert_in: AlertCreate,
    current_user: User = Depends(write_roles),
    db: Session = Depends(get_db)
):
    alert = db.query(Alert).filter(Alert.id == alert_id, Alert.org_id == current_user.org_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
        
    alert.name = alert_in.name
    alert.metric = alert_in.metric
    alert.condition = alert_in.condition
    alert.threshold = alert_in.threshold
    alert.is_active = alert_in.is_active
    
    db.commit()
    db.refresh(alert)
    return alert


@router.delete("/{alert_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_alert(
    alert_id: int,
    current_user: User = Depends(write_roles),
    db: Session = Depends(get_db)
):
    alert = db.query(Alert).filter(Alert.id == alert_id, Alert.org_id == current_user.org_id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Alert not found.")
    db.delete(alert)
    db.commit()
    return None


@router.get("/triggered", response_model=List[Dict[str, Any]])
def get_triggered_incidents(
    current_user: User = Depends(get_current_user)
):
    """
    Returns simulated log events where configured threshold boundaries were breached.
    """
    return [
        {
            "id": 1,
            "name": "East Region Outlier Alert",
            "metric": "anomaly",
            "condition": "anomaly",
            "value": "24.5% Deviation",
            "message": "Anomaly detected in East region sales transaction frequencies.",
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "severity": "high"
        },
        {
            "id": 2,
            "name": "Acme Corp Churn Risk Warning",
            "metric": "churn_risk",
            "condition": "greater_than",
            "value": "82% Probability",
            "message": "Customer loyalty metrics for Hooli LLC fell below safe boundaries.",
            "timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S"),
            "severity": "medium"
        }
    ]
