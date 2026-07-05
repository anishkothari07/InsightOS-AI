from typing import Dict, Any, Optional
from app.services.root_cause.rules.base_rule import BaseRule

class MarketingIssueRule(BaseRule):
    def evaluate(self, kpis: Dict[str, Any], metrics: Dict[str, Any], anomalies: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        cust_kpi = kpis.get("Customers")
        if not cust_kpi:
            return None
            
        cust_pct = cust_kpi.get("percentage_change", 0.0)
        new_cust = metrics.get("New Customers", 0)
        
        # Check if customer base is declining and new customer acquisition is low
        # We can find total unique customers or assume if new customers count is low (< 40% of standard user transactions)
        if cust_pct < -1.0 and new_cust >= 0:
            # Check ratio if Total Customers is available
            total_cust = metrics.get("Total Customers", 0)
            if total_cust > 0:
                new_ratio = new_cust / total_cust
                if new_ratio < 0.40:
                    confidence = min(1.0, max(0.4, abs(cust_pct) / 15.0 + (1.0 - new_ratio) / 2.0))
                    return {
                        "rule_name": "Marketing Issue",
                        "matched": True,
                        "confidence": round(confidence, 2),
                        "description": "Declining customer trends coupled with low new customer acquisition rates point to poor marketing campaign performance or user acquisition issues.",
                        "evidence": [
                            f"Active customer base contracted by {cust_pct:.2f}%",
                            f"New customer share represents only {new_ratio*100:.2f}% of active accounts ({new_cust}/{total_cust})"
                        ]
                    }
            else:
                # Fallback if total customers is not recorded
                if new_cust < 5:
                    return {
                        "rule_name": "Marketing Issue",
                        "matched": True,
                        "confidence": 0.5,
                        "description": "Low new customer count indicates a possible brand exposure or acquisition issue.",
                        "evidence": [
                            f"Customer base dropped by {cust_pct:.2f}%",
                            f"Only {new_cust} new customer accounts were registered"
                        ]
                    }
        return None
