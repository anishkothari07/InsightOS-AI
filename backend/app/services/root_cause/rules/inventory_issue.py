from typing import Dict, Any, Optional
from app.services.root_cause.rules.base_rule import BaseRule

class InventoryIssueRule(BaseRule):
    def evaluate(self, kpis: Dict[str, Any], metrics: Dict[str, Any], anomalies: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        ord_kpi = kpis.get("Orders")
        if not ord_kpi:
            return None
            
        ord_pct = ord_kpi.get("percentage_change", 0.0)
        avg_items = metrics.get("Average Items Per Order", 0.0)
        
        # If orders drop and average items per order is low (< 2.5 items per order, indicating small baskets/low stock variety)
        if ord_pct < -1.0 and avg_items > 0 and avg_items < 3.0:
            confidence = min(1.0, max(0.3, abs(ord_pct) / 20.0 + (3.0 - avg_items) / 6.0))
            
            return {
                "rule_name": "Inventory Issue",
                "matched": True,
                "confidence": round(confidence, 2),
                "description": "Declining order volume paired with low items-per-order ratios indicates inventory stockouts, catalog variety bottlenecks, or logistics disruptions.",
                "evidence": [
                    f"Order frequency decreased by {ord_pct:.2f}%",
                    f"Average items per purchase is low at {avg_items:.2f} items"
                ]
            }
            
        return None
