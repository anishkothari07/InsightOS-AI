from typing import Dict, Any, Optional, List

class BaseAdvisorRule:
    def evaluate(self, analytics: Dict[str, Any], root_cause: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Evaluates the business rule. Returns a recommendation dict if matched, or None.
        Each recommendation returned must contain:
            - title: str
            - reason: str
            - priority: str ("High" | "Medium" | "Low")
            - suggested_kpi: str
            - category: str ("Marketing" | "Sales" | "Pricing" | "Inventory" | "Finance" | "Operations" | "Customer Success")
        """
        pass

class AcquisitionRule(BaseAdvisorRule):
    def evaluate(self, analytics: Dict[str, Any], root_cause: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        kpis = analytics.get("kpis", {})
        rev_kpi = kpis.get("Revenue", {})
        ord_kpi = kpis.get("Orders", {})
        
        rev_pct = rev_kpi.get("percentage_change", 0.0)
        ord_pct = ord_kpi.get("percentage_change", 0.0)
        
        if rev_pct < -1.0 and ord_pct < -1.0:
            return {
                "title": "Launch targeted customer acquisition campaigns",
                "category": "Marketing",
                "reason": f"Both overall revenue and transaction orders declined concurrently (Revenue: {rev_pct}%, Orders: {ord_pct}%), pointing to contracting demand.",
                "priority": "High" if (rev_pct < -5.0 or ord_pct < -5.0) else "Medium",
                "suggested_kpi": "New Customers"
            }
        return None

class RetentionRule(BaseAdvisorRule):
    def evaluate(self, analytics: Dict[str, Any], root_cause: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        kpis = analytics.get("kpis", {})
        metrics = analytics.get("metrics", {})
        cust_kpi = kpis.get("Customers", {})
        
        cust_pct = cust_kpi.get("percentage_change", 0.0)
        repeat_rate = metrics.get("Repeat Customer Rate", 100.0)
        
        if cust_pct < -1.0 or repeat_rate < 40.0:
            return {
                "title": "Deploy custom retention plays and email re-engagement",
                "category": "Customer Success",
                "reason": f"Active customer trends dropped ({cust_pct}%) or repeat client return rates are low ({repeat_rate:.1f}%), risking customer base contraction.",
                "priority": "High" if cust_pct < -5.0 else "Medium",
                "suggested_kpi": "Repeat Customer Rate"
            }
        return None

class CostControlRule(BaseAdvisorRule):
    def evaluate(self, analytics: Dict[str, Any], root_cause: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        kpis = analytics.get("kpis", {})
        rev_kpi = kpis.get("Revenue", {})
        prof_kpi = kpis.get("Profit", {})
        
        rev_pct = rev_kpi.get("percentage_change", 0.0)
        prof_pct = prof_kpi.get("percentage_change", 0.0)
        
        if prof_pct < -1.0 and rev_pct >= -1.0:
            return {
                "title": "Conduct detailed audit of operational costs and procurement contracts",
                "category": "Finance",
                "reason": f"Net margins squeezed by {prof_pct}% despite stable top-line growth (Revenue: {rev_pct}%), indicating expense leakage.",
                "priority": "High" if prof_pct < -5.0 else "Medium",
                "suggested_kpi": "Profit Margin"
            }
        return None

class AOVOptimizationRule(BaseAdvisorRule):
    def evaluate(self, analytics: Dict[str, Any], root_cause: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        kpis = analytics.get("kpis", {})
        rev_kpi = kpis.get("Revenue", {})
        ord_kpi = kpis.get("Orders", {})
        
        rev_curr = rev_kpi.get("current_value", 0.0)
        rev_prev = rev_kpi.get("previous_value", 0.0)
        ord_curr = ord_kpi.get("current_value", 0.0)
        ord_prev = ord_kpi.get("previous_value", 0.0)
        
        curr_aov = (rev_curr / ord_curr) if ord_curr > 0 else 0.0
        prev_aov = (rev_prev / ord_prev) if ord_prev > 0 else 0.0
        
        aov_pct = (((curr_aov - prev_aov) / prev_aov) * 100.0) if prev_aov > 0 else 0.0
        
        if aov_pct < -1.0:
            return {
                "title": "Implement value-tier bundling and checkout cross-selling",
                "category": "Pricing",
                "reason": f"Average transaction ticket size (AOV) contracted by {aov_pct:.1f}%, indicating customers are checking out with cheaper baskets.",
                "priority": "Medium",
                "suggested_kpi": "Average Order Value"
            }
        return None

class SupplyReplenishmentRule(BaseAdvisorRule):
    def evaluate(self, analytics: Dict[str, Any], root_cause: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        primary = root_cause.get("primary_cause", "")
        
        if primary == "Inventory Issue":
            return {
                "title": "Optimize safety stock parameters and warehouse reorder frequencies",
                "category": "Inventory",
                "reason": "Root cause diagnostic traces performance declines to active catalog stockouts or delayed warehouse shipments.",
                "priority": "High",
                "suggested_kpi": "Average Items Per Order"
            }
        return None

class RecommendationRegistry:
    def __init__(self):
        self.rules: List[BaseAdvisorRule] = [
            AcquisitionRule(),
            RetentionRule(),
            CostControlRule(),
            AOVOptimizationRule(),
            SupplyReplenishmentRule()
        ]

    def evaluate_rules(self, analytics: Dict[str, Any], root_cause: Dict[str, Any]) -> List[Dict[str, Any]]:
        recommendations = []
        for rule in self.rules:
            res = rule.evaluate(analytics, root_cause)
            if res:
                recommendations.append(res)
        return recommendations

recommendation_registry = RecommendationRegistry()
