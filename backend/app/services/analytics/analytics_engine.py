import logging
from typing import Any, Dict

from app.services.analytics.data_normalizer import data_normalizer
from app.services.analytics.metrics_engine import metrics_engine
from app.services.analytics.trend_analyzer import trend_analyzer
from app.services.analytics.anomaly_detector import anomaly_detector
from app.services.analytics.kpi_engine import kpi_engine

logger = logging.getLogger(__name__)


class AnalyticsEngine:
    def analyze_data(self, raw_data: Any) -> Dict[str, Any]:
        """
        Orchestrates full analytics execution: data normalization, metrics computations,
        trend analysis, anomaly detection, and KPI calculations.
        Returns:
            Dict containing:
                - metrics: Dict of aggregated business metrics
                - kpis: Dict of comparison KPIs
                - trends: Dict of time-series trend indicators
                - anomalies: Dict of statistical spikes and drops
                - records: Normalized row dictionaries for downstream PVM/SHAP root cause analysis
        """
        logger.info("Initializing analytics calculations...")

        df = data_normalizer.normalize(raw_data)

        if df.empty:
            logger.warning("Normalized dataset is empty. Returning empty analytics payload.")
            return {
                "metrics": {},
                "kpis": {},
                "trends": {},
                "anomalies": {},
                "records": [],
            }

        metrics_res = metrics_engine.calculate_metrics(df)
        kpis_res = kpi_engine.generate_kpis(df)
        trends_res = trend_analyzer.analyze_trend(df)
        anomalies_res = anomaly_detector.detect_anomalies(df)

        export_df = df.copy()
        if "date" in export_df.columns:
            export_df["date"] = export_df["date"].dt.strftime("%Y-%m-%d")
        records = export_df.to_dict(orient="records")

        logger.info("Analytics engine operations completed successfully.")
        return {
            "metrics": metrics_res,
            "kpis": kpis_res,
            "trends": trends_res,
            "anomalies": anomalies_res,
            "records": records,
        }


analytics_engine = AnalyticsEngine()
