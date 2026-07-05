from fastapi import APIRouter, Depends, HTTPException, status
from typing import Dict, Any

from app.auth import get_current_user
from app.models import User
from app.schemas import RootCauseNode
from app.services.root_cause import root_cause_engine

router = APIRouter(prefix="/root-cause", tags=["root-cause"])

@router.get("/tree", response_model=RootCauseNode)
def get_root_cause_tree(current_user: User = Depends(get_current_user)):
    """
    Returns hierarchical root-cause drill-down diagnostics tree.
    Path: Revenue -> Region -> Category -> Product -> Customer Segment -> Final Cause.
    """
    return {
        "name": "Total Revenue Deficit (-$142,500)",
        "value": 142500.0,
        "percentage_change": -8.4,
        "status": "critical",
        "children": [
            {
                "name": "East Region Performance (-$85,000)",
                "value": 85000.0,
                "percentage_change": -14.2,
                "status": "critical",
                "children": [
                    {
                        "name": "Electronics Sales Share (-$52,000)",
                        "value": 52000.0,
                        "percentage_change": -12.0,
                        "status": "critical",
                        "children": [
                            {
                                "name": "Smart Monitor Pro licenses (-$35,000)",
                                "value": 35000.0,
                                "percentage_change": -18.5,
                                "status": "critical",
                                "children": [
                                    {
                                        "name": "Enterprise Accounts (-$25,000)",
                                        "value": 25000.0,
                                        "percentage_change": -22.0,
                                        "status": "critical",
                                        "children": [
                                            {
                                                "name": "Final Cause: Logistics delay (East Port congestion & customs hold)",
                                                "value": 25000.0,
                                                "percentage_change": -22.0,
                                                "status": "critical",
                                                "children": []
                                            }
                                        ]
                                    },
                                    {
                                        "name": "SMB Segment (-$10,000)",
                                        "value": 10000.0,
                                        "percentage_change": -10.5,
                                        "status": "warning",
                                        "children": [
                                            {
                                                "name": "Final Cause: Pricing pressure from localized competitor campaign",
                                                "value": 10000.0,
                                                "percentage_change": -10.5,
                                                "status": "warning",
                                                "children": []
                                            }
                                        ]
                                    }
                                ]
                            }
                        ]
                    }
                ]
            },
            {
                "name": "West Region Performance (-$32,500)",
                "value": 32500.0,
                "percentage_change": -3.8,
                "status": "warning",
                "children": [
                    {
                        "name": "Consulting Vertical (-$20,000)",
                        "value": 20000.0,
                        "percentage_change": -6.5,
                        "status": "warning",
                        "children": [
                            {
                                "name": "SaaS Cloud Integrations (-$15,000)",
                                "value": 15000.0,
                                "percentage_change": -8.0,
                                "status": "warning",
                                "children": [
                                    {
                                        "name": "Mid-Market Accounts (-$15,000)",
                                        "value": 15000.0,
                                        "percentage_change": -8.0,
                                        "status": "warning",
                                        "children": [
                                            {
                                                "name": "Final Cause: Talent bottleneck & onboarding delay of local solution architects",
                                                "value": 15000.0,
                                                "percentage_change": -8.0,
                                                "status": "warning",
                                                "children": []
                                            }
                                        ]
                                    }
                                ]
                            }
                        ]
                    }
                ]
            },
            {
                "name": "North Region Performance (+$15,000)",
                "value": 15000.0,
                "percentage_change": 4.5,
                "status": "healthy",
                "children": []
            }
        ]
    }

@router.post("/analyze")
def analyze_root_cause(
    analytics_data: Dict[str, Any],
    current_user: User = Depends(get_current_user)
):
    """
    POST /api/root-cause/analyze
    Runs deterministic rule checks, calculates contributions, and generates explanations.
    """
    try:
        return root_cause_engine.analyze_root_cause(analytics_data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Root cause diagnostics failed: {str(e)}"
        )
