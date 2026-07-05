import pandas as pd
from typing import Dict, Any

class KPIEngine:
    def generate_kpis(self, df: pd.DataFrame, time_col: str = "date") -> Dict[str, Dict[str, Any]]:
        """
        Compiles KPI summary cards comparing the latest period vs the preceding period.
        """
        kpis = {}
        if df.empty or time_col not in df.columns:
            return kpis

        scans = {
            "Revenue": ("revenue", "sum"),
            "Profit": ("profit", "sum"),
            "Orders": ("orders", "count"),
            "Customers": ("customer_id", "nunique")
        }

        # Chronological timeline dynamically grouped
        df_sorted = df.sort_values(time_col)
        unique_months = df_sorted[time_col].dt.strftime('%Y-%m').nunique()
        if unique_months == 1:
            timeline = df_sorted[time_col].dt.strftime('%Y-%m-%d')
        else:
            timeline = df_sorted[time_col].dt.strftime('%Y-%m')

        for name, (col, agg) in scans.items():
            if col not in df.columns:
                continue

            if agg == "sum":
                series = df_sorted.groupby(timeline)[col].sum()
            elif agg == "count":
                series = df_sorted.groupby(timeline)[col].count()
            elif agg == "nunique":
                series = df_sorted.groupby(timeline)[col].nunique()
            else:
                continue

            n = len(series)
            if n == 0:
                continue

            curr_val = float(series.iloc[-1])
            prev_val = float(series.iloc[-2]) if n >= 2 else 0.0

            # Percentage difference
            if prev_val == 0.0:
                pct_change = 100.0 if curr_val > 0.0 else 0.0
            else:
                pct_change = ((curr_val - prev_val) / prev_val) * 100.0

            # Trend direction
            if pct_change > 1.0:
                trend = "up"
            elif pct_change < -1.0:
                trend = "down"
            else:
                trend = "flat"

            # Status gates
            if pct_change >= 0.0:
                status = "Good"
            elif pct_change >= -5.0:
                status = "Warning"
            else:
                status = "Critical"

            kpis[name] = {
                "current_value": round(curr_val, 2),
                "previous_value": round(prev_val, 2),
                "percentage_change": round(pct_change, 2),
                "trend": trend,
                "status": status
            }

        return kpis

kpi_engine = KPIEngine()
