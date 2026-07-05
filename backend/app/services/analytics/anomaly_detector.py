import pandas as pd
import numpy as np
from typing import Dict, Any, List

class AnomalyDetector:
    def detect_anomalies(self, df: pd.DataFrame, time_col: str = "date", threshold: float = 2.0) -> Dict[str, List[Dict[str, Any]]]:
        """
        Detects statistical anomalies (spikes/drops) in revenue, profit, orders, and customer counts.
        Utilizes Z-score outlier detection.
        """
        anomalies = {
            "revenue": [],
            "profit": [],
            "orders": [],
            "customers": []
        }

        if df.empty:
            return anomalies

        # Setup standard metrics to scan
        scans = {
            "revenue": ("revenue", "sum"),
            "profit": ("profit", "sum"),
            "orders": ("orders", "count"),
            "customers": ("customer_id", "nunique")
        }

        # Determine timeline index dynamically
        if time_col in df.columns:
            df_sorted = df.sort_values(time_col)
            # If only 1 month, group daily. Otherwise monthly.
            unique_months = df_sorted[time_col].dt.strftime('%Y-%m').nunique()
            if unique_months == 1:
                timeline = df_sorted[time_col].dt.strftime('%Y-%m-%d')
            else:
                timeline = df_sorted[time_col].dt.strftime('%Y-%m')
        else:
            timeline = df.index

        for key, (col, agg) in scans.items():
            if col not in df.columns:
                continue

            # Group series values
            if agg == "sum":
                series = df.groupby(timeline)[col].sum()
            elif agg == "count":
                series = df.groupby(timeline)[col].count()
            elif agg == "nunique":
                series = df.groupby(timeline)[col].nunique()
            else:
                continue

            y = series.values
            if len(y) < 3:
                continue  # Need standard variance

            mean_val = np.mean(y)
            std_val = np.std(y)

            if std_val == 0:
                continue

            for period, val in series.items():
                z = (val - mean_val) / std_val
                if abs(z) > threshold:
                    anomaly_type = "spike" if z > 0 else "drop"
                    anomalies[key].append({
                        "period": str(period),
                        "value": float(val),
                        "z_score": round(float(z), 4),
                        "type": anomaly_type
                    })

        return anomalies

anomaly_detector = AnomalyDetector()
