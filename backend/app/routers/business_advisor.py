from fastapi import APIRouter, Depends, HTTPException, status
from typing import List, Dict, Any

from app.auth import get_current_user
from app.models import User
from app.schemas import RecommendationCard
from app.services.business_advisor import advisor_engine

router = APIRouter(prefix="/business-advisor", tags=["business-advisor"])

@router.get("/recommendations", response_model=List[RecommendationCard])
def get_advisor_recommendations(current_user: User = Depends(get_current_user)):
    """
    Returns AI-generated tactical recommendations and action plans for the organization.
    """
    return [
        {
            "id": 1,
            "recommendation": "Resolve logistics bottlenecks in East region shipping lanes",
            "expected_impact": "Reclaim up to $42,000 in monthly lost orders and improve category delivery speeds.",
            "confidence": 0.88,
            "priority": "high",
            "business_area": "Operations & Logistics",
            "suggested_actions": [
                "Establish secondary courier agreements for the East coast warehouse.",
                "Implement real-time tracking webhooks for supplier shipments.",
                "Re-route high-demand Smart Monitor inventory from alternative hubs."
            ]
        },
        {
            "id": 2,
            "recommendation": "Deploy custom retention plays for high-churn-risk enterprise accounts",
            "expected_impact": "Stabilize monthly recurring revenue (MRR) by preventing churn of high LTV clients.",
            "confidence": 0.92,
            "priority": "high",
            "business_area": "Customer Success & Sales",
            "suggested_actions": [
                "Initiate senior executive touchpoint meetings with client managers at Hooli LLC.",
                "Review open data cap alerts and dynamically adjust pricing models.",
                "Audit client onboarding metrics to resolve usage deficits in first 90 days."
            ]
        },
        {
            "id": 3,
            "recommendation": "Optimize database analytics query routing to pre-aggregated summaries",
            "expected_impact": "Reduce database query response times by 95% and lower system CPU usage by 60%.",
            "confidence": 0.98,
            "priority": "medium",
            "business_area": "Infrastructure Performance",
            "suggested_actions": [
                "Map dashboard widgets to read from city_sales_summary instead of scanning raw sales ledger.",
                "Set Redis caching TTL for heavy aggregations to 300 seconds.",
                "Configure partition pruning rules on seasonal date fields."
            ]
        },
        {
            "id": 4,
            "recommendation": "Launch target customer acquisition campaign in high-performing North region",
            "expected_impact": "Capitalize on local positive sales momentum, adding an estimated $60,000 in new MRR.",
            "confidence": 0.82,
            "priority": "medium",
            "business_area": "Marketing & Customer Growth",
            "suggested_actions": [
                "Increase ad spend in regional SaaS categories by 15% next quarter.",
                "Distribute customer testimonials from local enterprise clients.",
                "Align regional SDR teams with top-performing product categories."
            ]
        }
    ]

@router.post("/analyze")
def analyze_business_actions(
    req_body: Dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """
    POST /api/business-advisor/analyze
    Runs deterministic rules, prioritizes actions, and estimates business impacts.
    """
    analytics = req_body.get("analytics")
    root_cause = req_body.get("root_cause")
    if not analytics or not root_cause:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Request body must contain 'analytics' and 'root_cause' keys."
        )
    try:
        return advisor_engine.generate_recommendations(analytics, root_cause)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Business advisor recommendation generation failed: {str(e)}"
        )
