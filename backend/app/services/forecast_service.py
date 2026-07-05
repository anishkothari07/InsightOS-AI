import math
from datetime import datetime, timedelta
from typing import Dict, Any, List

class ForecastService:
    @staticmethod
    def generate_forecast(metric: str, periods_months: int = 6) -> Dict[str, Any]:
        """
        Generates simulated historical and forecast data with seasonal patterns,
        designed to mimic outputs from Prophet/ARIMA.
        """
        # Seed values based on metric type
        base_values = {
            "revenue": {"base": 120000, "trend": 3500, "noise": 5000, "season": 12000},
            "sales": {"base": 850, "trend": 25, "noise": 40, "season": 100},
            "customers": {"base": 2400, "trend": 80, "noise": 30, "season": 50}
        }
        
        config = base_values.get(metric.lower(), {"base": 50000, "trend": 1000, "noise": 2000, "season": 3000})
        
        # 1. Generate Historical Data (Past 12 months)
        historical_data = []
        today = datetime.now()
        start_date = today - timedelta(days=365)
        
        for i in range(12):
            current_month = start_date + timedelta(days=i * 30.5)
            # Add trend + seasonality (sine wave) + random noise
            month_idx = current_month.month
            seasonality = math.sin((month_idx / 12.0) * 2 * math.pi) * config["season"]
            
            # Simple noise simulation based on index to be deterministic for tests
            noise = ((i * 7) % 11 - 5) * (config["noise"] / 5)
            
            value = config["base"] + (i * config["trend"]) + seasonality + noise
            value = max(1, round(value, 2))
            
            historical_data.append({
                "date": current_month.strftime("%Y-%m-%d"),
                "value": value
            })
            
        # 2. Generate Prediction Data (Next N months)
        prediction_data = []
        last_val = historical_data[-1]["value"]
        
        for i in range(1, periods_months + 1):
            future_month = today + timedelta(days=(i - 1) * 30.5)
            month_idx = future_month.month
            seasonality = math.sin((month_idx / 12.0) * 2 * math.pi) * config["season"]
            noise = ((i * 13) % 7 - 3) * (config["noise"] / 5)
            
            # Continue the trend from the last historical index (which is index 11)
            trend_multiplier = 11 + i
            value = config["base"] + (trend_multiplier * config["trend"]) + seasonality + noise
            value = max(1, round(value, 2))
            
            # Dynamic uncertainty boundaries (increases further out in time)
            uncertainty = (0.05 + (i * 0.025)) * value
            
            prediction_data.append({
                "date": future_month.strftime("%Y-%m-%d"),
                "value": value,
                "lower_bound": round(value - uncertainty, 2),
                "upper_bound": round(value + uncertainty, 2)
            })
            
        return {
            "metric": metric,
            "confidence_score": 0.94 - (periods_months * 0.01),
            "historical_data": historical_data,
            "prediction_data": prediction_data
        }

forecast_service = ForecastService()
