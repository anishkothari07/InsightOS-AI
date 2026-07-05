from fastapi import APIRouter, Depends, HTTPException, status
from typing import Union, List, Dict, Any

from app.services.analytics import analytics_engine
from app.models import User
from app.auth import get_current_user

router = APIRouter(prefix="/analytics", tags=["analytics"])

@router.post("/analyze")
def analyze_raw_results(
    raw_data: Union[List[Dict[str, Any]], Dict[str, Any]],
    current_user: User = Depends(get_current_user)
):
    """
    POST /api/analytics/analyze
    Analyzes standardized raw datasets or query result rows, generating aggregated metrics,
    trends, anomalies, and comparison KPI cards.
    """
    try:
        return analytics_engine.analyze_data(raw_data)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analytics computation failed: {str(e)}"
        )
