from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from datetime import datetime

from app.db import get_db
from app.models import InsightHistory, User
from app.schemas import AIChatResponse, InsightHistoryCreate, InsightHistoryResponse, StructuredAnalyticsRequest
from app.auth import get_current_user
from app.services.insight_service import insight_service
from app.services.insights import insight_generator

router = APIRouter(prefix="/insights", tags=["insights"])

@router.get("/history", response_model=List[InsightHistoryResponse])
def get_chat_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Returns historical questions and AI responses for the logged-in user.
    """
    return db.query(InsightHistory).filter(
        InsightHistory.org_id == current_user.org_id,
        InsightHistory.user_id == current_user.id
    ).order_by(InsightHistory.created_at.asc()).all()


@router.post("/chat", response_model=AIChatResponse)
def ask_ai(
    req: InsightHistoryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Evaluates business performance questions, saves them to history,
    and returns styled text explanations alongside suggested questions and data cards.
    """
    response_data = insight_service.generate_chat_response(req.question)
    
    # Save dialog record to database
    history = InsightHistory(
        org_id=current_user.org_id,
        user_id=current_user.id,
        question=req.question,
        answer=response_data["answer"],
        is_bookmarked=False
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    
    # Bind an ID if returned to map it on UI
    response_data["id"] = history.id
    return response_data


@router.post("/insight-engine", response_model=InsightHistoryResponse)
def generate_dashboard_insight(
    req: StructuredAnalyticsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Exposes an endpoint that receives structured analytics and returns an AI insight,
    saving the result to the history log.
    """
    region = req.filters.get("region") if req.filters else None
    category = req.filters.get("category") if req.filters else None
    
    # Create customized mock insight text based on filters
    filter_context = ""
    if region and category:
        filter_context = f" for the **{region} region** and **{category} category**"
    elif region:
        filter_context = f" for the **{region} region**"
    elif category:
        filter_context = f" for the **{category} category**"
        
    revenue_val = req.kpis.get("revenue", {}).get("value", 1245000)
    profit_val = req.kpis.get("profit", {}).get("value", 850000)
    
    insight_text = (
        f"AI Insight{filter_context}: Total Gross Revenue stands at **${revenue_val:,.2f}** with a net profit "
        f"of **${profit_val:,.2f}**. \n\n"
        f"1. **Performance Trend**: Sales have accelerated by **4.2%** over the current baseline period, primarily "
        f"supported by steady operational expansion.\n"
        f"2. **Logistics Advisory**: Inventory turnaround times in the East region suggest minor bottlenecks. Onboarding "
        f"alternative carriers is advised to reduce lead-times.\n"
        f"3. **Customer Segment**: Enterprise client MRR continues to account for 32% of total contract values."
    )
    
    history_record = InsightHistory(
        org_id=current_user.org_id,
        user_id=current_user.id,
        question=f"Dashboard Insight Request (Filters: {req.filters})",
        answer=insight_text,
        is_bookmarked=False
    )
    db.add(history_record)
    db.commit()
    db.refresh(history_record)
    return history_record


@router.post("/{insight_id}/bookmark", response_model=InsightHistoryResponse)
def bookmark_insight(
    insight_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Toggles or sets the bookmarked state of an insight.
    """
    insight = db.query(InsightHistory).filter(
        InsightHistory.id == insight_id,
        InsightHistory.org_id == current_user.org_id
    ).first()
    
    if not insight:
        raise HTTPException(status_code=404, detail="Insight record not found")
        
    insight.is_bookmarked = not insight.is_bookmarked
    db.commit()
    db.refresh(insight)
    return insight


@router.get("/bookmarks", response_model=List[InsightHistoryResponse])
def get_bookmarked_insights(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Retrieves all bookmarked insights.
    """
    return db.query(InsightHistory).filter(
        InsightHistory.org_id == current_user.org_id,
        InsightHistory.user_id == current_user.id,
        InsightHistory.is_bookmarked == True
    ).order_by(InsightHistory.created_at.desc()).all()


@router.post("/{insight_id}/export")
def export_insight(
    insight_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Exposes an export endpoint for the insight data.
    """
    insight = db.query(InsightHistory).filter(
        InsightHistory.id == insight_id,
        InsightHistory.org_id == current_user.org_id
    ).first()
    
    if not insight:
        raise HTTPException(status_code=404, detail="Insight record not found")
        
    return {
        "success": True,
        "format": "JSON/Markdown",
        "exported_at": datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'),
        "data": {
            "id": insight.id,
            "question": insight.question,
            "answer": insight.answer,
            "created_at": str(insight.created_at)
        }
    }

@router.post("/generate")
def generate_ai_insights(
    req_body: Dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """
    POST /api/insights/generate
    Takes Analytics Engine and Root Cause analysis outputs, and generates verified executive insights.
    """
    analytics = req_body.get("analytics")
    root_cause = req_body.get("root_cause")
    if not analytics or not root_cause:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request body must contain 'analytics' and 'root_cause' keys."
        )
    try:
        return insight_generator.generate_insights(analytics, root_cause)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Insight generation failed: {str(e)}"
        )

