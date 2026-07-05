from typing import Dict, Any, Optional
from app.services.root_cause.rules.base_rule import BaseRule

class DemandReductionRule(BaseRule):
    def evaluate(self, kpis: Dict[str, Any], metrics: Dict[str, Any], anomalies: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        rev_kpi = kpis.get("Revenue")
        ord_kpi = kpis.get("Orders")
        
        if not rev_kpi or not ord_kpi:
            return None
            
        rev_pct = rev_kpi.get("percentage_change", 0.0)
        ord_pct = ord_kpi.get("percentage_change", 0.0)
        
        # Check if both revenue and orders decreased significantly
        if rev_pct < -1.0 and ord_pct < -1.0:
            avg_drop = (abs(rev_pct) + abs(ord_pct)) / 2.0
            # Higher baseline for simultaneous top-line drops
            confidence = min(1.0, max(0.5, avg_drop / 15.0))
            
            # Boost confidence if statistical anomalies are detected
            evidence = [
                f"Revenue declined by {rev_pct:.2f}%",
                f"Order volume declined by {ord_pct:.2f}%"
            ]
            if anomalies and anomalies.get("revenue"):
                for anom in anomalies["revenue"]:
                    if anom.get("type") == "drop":
                        confidence = min(1.0, confidence + 0.15)
                        evidence.append(f"Statistical revenue drop anomaly detected in period {anom.get('period')}")
            
            return {
                "rule_name": "Demand Reduction",
                "matched": True,
                "confidence": round(confidence, 2),
                "description": "Simultaneous drop in both revenue and order volume indicates a contraction in market demand.",
                "evidence": evidence
            }
            
        return None
