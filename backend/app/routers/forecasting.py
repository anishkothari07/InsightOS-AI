from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Forecast, User
from app.schemas import ForecastResponse
from app.auth import get_current_user
from app.services.forecast_service import forecast_service

router = APIRouter(prefix="/forecasting", tags=["forecasting"])


@router.get("/", response_model=ForecastResponse)
def get_metric_forecast(
    metric: str = Query("revenue", description="Metric target: revenue, sales, customers"),
    months: int = Query(6, description="Forecast horizon, typically 3 to 12 months"),
    model_type: str = Query("Prophet", description="Model: Prophet, ARIMA, LSTM, XGBoost"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Executes rolling-origin backtested time-series forecasting with Seasonal Naive
    baseline benchmarking and 80% / 95% confidence intervals.
    """
    if metric.lower() not in ["revenue", "sales", "customers"]:
        raise HTTPException(
            status_code=400,
            detail="Valid forecast metrics are: 'revenue', 'sales', 'customers'.",
        )

    forecast_record = db.query(Forecast).filter(
        Forecast.org_id == current_user.org_id,
        Forecast.metric == metric.lower(),
    ).first()

    generated = forecast_service.generate_forecast(
        metric.lower(), months, model_type=model_type
    )

    if forecast_record:
        forecast_record.historical_data = generated["historical_data"]
        forecast_record.prediction_data = generated["prediction_data"]
        forecast_record.confidence_score = generated["confidence_score"]
        db.commit()
        db.refresh(forecast_record)
    else:
        forecast_record = Forecast(
            org_id=current_user.org_id,
            metric=metric.lower(),
            historical_data=generated["historical_data"],
            prediction_data=generated["prediction_data"],
            confidence_score=generated["confidence_score"],
        )
        db.add(forecast_record)
        db.commit()
        db.refresh(forecast_record)

    return ForecastResponse(
        id=forecast_record.id,
        organization_id=forecast_record.organization_id,
        metric=forecast_record.metric,
        historical_data=forecast_record.historical_data,
        prediction_data=forecast_record.prediction_data,
        confidence_score=forecast_record.confidence_score,
        model_type=generated["model_type"],
        mape=generated["mape"],
        wape=generated["wape"],
        rmse=generated["rmse"],
        r_squared=generated["r_squared"],
        baseline_mape=generated["baseline_mape"],
        baseline_wape=generated["baseline_wape"],
        backtest_summary=generated["backtest_summary"],
        confidence_intervals=generated["confidence_intervals"],
        created_at=forecast_record.created_at,
    )
