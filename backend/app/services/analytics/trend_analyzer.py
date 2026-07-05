import pandas as pd
import numpy as np
from typing import Dict, Any

class TrendAnalyzer:
    def analyze_trend(self, df: pd.DataFrame, time_col: str = "date", val_col: str = "revenue") -> Dict[str, Any]:
        """
        Analyzes trend directions (Increasing, Declining, Flat) and detects seasonality
        for a time-series column in the normalized DataFrame.
        """
        if df.empty or val_col not in df.columns:
            return {
                "direction": "Flat",
                "slope": 0.0,
                "relative_slope": 0.0,
                "seasonal_pattern": False,
                "detected_lag": None,
                "data_points": 0
            }

        # Check if time column exists. If not, create index-based dummy timeline.
        if time_col not in df.columns:
            series = df[val_col]
        else:
            # Group chronologically
            if pd.api.types.is_datetime64_any_dtype(df[time_col]):
                df_sorted = df.sort_values(time_col)
                # If only 1 month, group daily. Otherwise monthly.
                unique_months = df_sorted[time_col].dt.strftime('%Y-%m').nunique()
                if unique_months == 1:
                    series = df_sorted.groupby(df_sorted[time_col].dt.strftime('%Y-%m-%d'))[val_col].sum()
                else:
                    series = df_sorted.groupby(df_sorted[time_col].dt.strftime('%Y-%m'))[val_col].sum()
            else:
                series = df.groupby(time_col)[val_col].sum()

        n = len(series)
        if n < 2:
            return {
                "direction": "Flat",
                "slope": 0.0,
                "relative_slope": 0.0,
                "seasonal_pattern": False,
                "detected_lag": None,
                "data_points": n
            }

        y = series.values
        x = np.arange(n)

        # 1. Slope determination
        slope, intercept = np.polyfit(x, y, 1)
        mean_val = np.mean(y)
        relative_slope = (slope / mean_val) if mean_val > 0 else slope

        if relative_slope > 0.01:
            direction = "Increasing"
        elif relative_slope < -0.01:
            direction = "Declining"
        else:
            direction = "Flat"

        # 2. Seasonality checks via autocorrelation
        seasonal_pattern = False
        detected_lag = None

        # Check common periodic loops in ascending order (shortest first)
        for lag in [4, 7, 12]:
            if n >= lag + 3:
                try:
                    corr = pd.Series(y).autocorr(lag=lag)
                    if not np.isnan(corr) and abs(corr) >= 0.5:
                        seasonal_pattern = True
                        detected_lag = lag
                        break
                except Exception:
                    pass

        return {
            "direction": direction,
            "slope": round(float(slope), 4),
            "relative_slope": round(float(relative_slope), 4),
            "seasonal_pattern": seasonal_pattern,
            "detected_lag": detected_lag,
            "data_points": n
        }

trend_analyzer = TrendAnalyzer()
