from typing import Dict, Any, Optional
from app.services.root_cause.rules.base_rule import BaseRule

class CostIncreaseRule(BaseRule):
    def evaluate(self, kpis: Dict[str, Any], metrics: Dict[str, Any], anomalies: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        rev_kpi = kpis.get("Revenue")
        prof_kpi = kpis.get("Profit")
        
        if not rev_kpi or not prof_kpi:
            return None
            
        rev_pct = rev_kpi.get("percentage_change", 0.0)
        prof_pct = prof_kpi.get("percentage_change", 0.0)
        
        # Revenue is stable or increases while Profit declines
        if rev_pct >= -1.0 and prof_pct < -1.0:
            confidence = min(1.0, max(0.4, abs(prof_pct) / 15.0))
            
            return {
                "rule_name": "Cost Increase",
                "matched": True,
                "confidence": round(confidence, 2),
                "description": "Profit decline despite healthy or flat revenue growth indicates increasing operational costs, rising procurement prices, or higher overhead expenses.",
                "evidence": [
                    f"Revenue growth was flat/positive at {rev_pct:.2f}%",
                    f"Overall profit dropped by {prof_pct:.2f}%"
                ]
            }
            
        return None
