from typing import Dict, Any, Optional
from app.services.root_cause.rules.base_rule import BaseRule

class PricingChangeRule(BaseRule):
    def evaluate(self, kpis: Dict[str, Any], metrics: Dict[str, Any], anomalies: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        rev_kpi = kpis.get("Revenue")
        prof_kpi = kpis.get("Profit")
        
        if not rev_kpi or not prof_kpi:
            return None
            
        rev_pct = rev_kpi.get("percentage_change", 0.0)
        prof_pct = prof_kpi.get("percentage_change", 0.0)
        
        # Revenue declines while Profit remains stable or increases
        if rev_pct < -1.0 and prof_pct >= -1.0:
            confidence = min(1.0, max(0.4, abs(rev_pct) / 15.0))
            
            return {
                "rule_name": "Pricing Change",
                "matched": True,
                "confidence": round(confidence, 2),
                "description": "Revenue contraction while profit levels remain stable indicates a shift in pricing strategy, discounting campaigns, or localized pricing pressure.",
                "evidence": [
                    f"Revenue declined by {rev_pct:.2f}%",
                    f"Profit margin indicators remained resilient at {prof_pct:.2f}%"
                ]
            }
            
        return None
