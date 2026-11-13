import logging
from typing import Dict, Any, List, Optional

from app.services.root_cause.rules_engine import rules_engine
from app.services.root_cause.contributing_factors import contributing_factors_calculator
from app.services.root_cause.explanation_builder import explanation_builder

logger = logging.getLogger(__name__)


class RootCauseEngine:
    def analyze_root_cause(
        self,
        analytics_data: Dict[str, Any],
        records: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Orchestrates root cause analysis by compiling contributions & PVM variance
        decomposition, running heuristic rule checks, computing LightGBM/SHAP feature
        attributions when anomalies are detected, and building grounded explanations.
        """
        logger.info("Initializing Root Cause Analysis calculation...")

        kpis = analytics_data.get("kpis", {})
        metrics = analytics_data.get("metrics", {})
        anomalies = analytics_data.get("anomalies", {})
        active_records = records if records is not None else analytics_data.get("records")

        # 1. Calculate contributing factors percentages + PVM decomposition
        contributions = contributing_factors_calculator.calculate_contributions(
            kpis, metrics, records=active_records
        )
        pvm_decomposition = contributions.get("pvm_decomposition", {})

        # 2. Evaluate all active business rules
        matched_rules = rules_engine.evaluate_rules(kpis, metrics, anomalies)

        # 3. Compute SHAP feature attributions when an anomaly is detected
        shap_attributions = contributing_factors_calculator.compute_shap_attributions(
            anomalies=anomalies,
            kpis=kpis,
            metrics=metrics,
            records=active_records,
        )

        # 4. Compile outcomes & explanation report
        if not matched_rules:
            primary_cause = "Unclassified Variation"
            supporting_factors = []
            confidence = 0.50
            reasoning = ["No business rules matched the active KPI trends."]
            explanation_report = explanation_builder.build_explanation(
                {"rule_name": "Unknown"},
                contributions,
                shap_attributions=shap_attributions,
            )
        else:
            primary_match = matched_rules[0]
            primary_cause = primary_match["rule_name"]
            supporting_factors = [r["rule_name"] for r in matched_rules[1:]]
            confidence = primary_match["confidence"]
            reasoning = primary_match["evidence"]
            explanation_report = explanation_builder.build_explanation(
                primary_match,
                contributions,
                shap_attributions=shap_attributions,
            )

        # 5. Resolve affected metrics list (those showing decline)
        affected_metrics = []
        for name, kpi in kpis.items():
            pct = kpi.get("percentage_change", 0.0)
            if pct < -1.0:
                affected_metrics.append({
                    "metric": name,
                    "percentage_change": round(pct, 2),
                })

        return {
            "primary_cause": primary_cause,
            "supporting_factors": supporting_factors,
            "affected_metrics": affected_metrics,
            "confidence": confidence,
            "reasoning": reasoning,
            "explanation": explanation_report,
            "contributions": contributions,
            "pvm_decomposition": pvm_decomposition,
            "shap_attributions": shap_attributions,
        }


root_cause_engine = RootCauseEngine()
