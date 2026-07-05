from typing import Dict, Any, Optional
from app.services.root_cause.rules.base_rule import BaseRule

class RetentionIssueRule(BaseRule):
    def evaluate(self, kpis: Dict[str, Any], metrics: Dict[str, Any], anomalies: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        cust_kpi = kpis.get("Customers")
        if not cust_kpi:
            return None
            
        cust_pct = cust_kpi.get("percentage_change", 0.0)
        repeat_rate = metrics.get("Repeat Customer Rate", 100.0)
        
        # Check if customer count is declining and repeat customer rate is relatively low
        if cust_pct < -1.0 and repeat_rate < 45.0:
            confidence = min(1.0, max(0.4, (abs(cust_pct) / 10.0) + (1.0 - repeat_rate / 100.0) / 2.0))
            
            return {
                "rule_name": "Retention Issue",
                "matched": True,
                "confidence": round(confidence, 2),
                "description": "Decline in active customer base paired with low repeat customer rates indicates a customer retention bottleneck.",
                "evidence": [
                    f"Active customer count decreased by {cust_pct:.2f}%",
                    f"Repeat customer rate is low at {repeat_rate:.2f}%"
                ]
            }
            
        return None
