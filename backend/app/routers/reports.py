from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List, Optional
import io

from app.db import get_db, get_tenant_db
from app.models import Report, User
from app.schemas import ReportResponse, ReportCreate, ReportScheduleRequest
from app.auth import get_current_user, RoleChecker
from app.services.report_service import report_service
from app.services.audit_service import audit_service

router = APIRouter(prefix="/reports", tags=["reports"])

write_roles = RoleChecker(["org_admin", "analyst"])

@router.get("/", response_model=List[ReportResponse])
def list_reports(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Lists generated report audits saved in the organization.
    """
    reports = db.query(Report).filter(Report.organization_id == current_user.organization_id).all()
    # Seed reports if none exist
    if not reports:
        rep1 = Report(organization_id=current_user.organization_id, name="Q1 Sales Review", type="executive", schedule="None", created_by="System")
        rep2 = Report(organization_id=current_user.organization_id, name="Weekly Inventory Audit", type="weekly", schedule="Every Friday 5 PM", created_by="System")
        db.add_all([rep1, rep2])
        db.commit()
        db.refresh(rep1)
        db.refresh(rep2)
        reports = [rep1, rep2]
    return reports


@router.post("/", response_model=ReportResponse, status_code=status.HTTP_201_CREATED)
def generate_report(
    rep_in: ReportCreate,
    current_user: User = Depends(write_roles),
    db: Session = Depends(get_db)
):
    """
    Logs metadata for a newly compiled analytical report.
    """
    new_rep = Report(
        organization_id=current_user.organization_id,
        name=rep_in.name,
        type=rep_in.type,
        schedule=rep_in.schedule or "On Demand",
        created_by=current_user.full_name or current_user.email
    )
    db.add(new_rep)
    db.commit()
    db.refresh(new_rep)
    return new_rep


@router.get("/download/{report_id}/excel")
def download_excel(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Streams the generated spreadsheet workbook binary representation.
    """
    report = db.query(Report).filter(Report.id == report_id, Report.organization_id == current_user.organization_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report entity not found.")
        
    excel_bytes = report_service.generate_excel_report(report.type)
    file_stream = io.BytesIO(excel_bytes)
    
    # Log audit event
    audit_service.log_action(
        db=db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="DOWNLOAD_REPORT"
    )
    
    filename = f"{report.name.lower().replace(' ', '_')}_{report.type}_report.xlsx"
    return StreamingResponse(
        file_stream,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.get("/download/{report_id}/pdf")
def download_pdf(
    report_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Streams the compiled report layout.
    """
    report = db.query(Report).filter(Report.id == report_id, Report.organization_id == current_user.organization_id).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report entity not found.")
        
    pdf_bytes = report_service.generate_pdf_report(report.type)
    file_stream = io.BytesIO(pdf_bytes)
    
    # Log audit event
    audit_service.log_action(
        db=db,
        organization_id=current_user.organization_id,
        user_id=current_user.id,
        action="DOWNLOAD_REPORT"
    )
    
    filename = f"{report.name.lower().replace(' ', '_')}_{report.type}_report.pdf"
    return StreamingResponse(
        file_stream,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@router.post("/schedule", response_model=ReportResponse)
def schedule_report(
    req: ReportScheduleRequest,
    current_user: User = Depends(write_roles),
    db: Session = Depends(get_db)
):
    """
    Configures automatic routine compilation loops.
    """
    new_rep = Report(
        organization_id=current_user.organization_id,
        name=req.name,
        type=req.type,
        schedule=req.schedule,
        created_by=f"Scheduler ({current_user.email})"
    )
    db.add(new_rep)
    db.commit()
    db.refresh(new_rep)
    return new_rep
