from typing import Dict, Any

class ImpactEstimator:
    def estimate_impact(self, recommendation: Dict[str, Any]) -> Dict[str, Any]:
        """
        Estimates the expected revenue impact, time to impact, and execution confidence
        based on the recommendation's category and priority.
        """
        category = recommendation.get("category", "")
        priority = recommendation.get("priority", "Medium")

        # Heuristic estimates mapping to categories
        if category == "Marketing":
            rev_impact = "+8% to +15%"
            time_frame = "45-90 days"
            base_conf = 0.78
        elif category == "Customer Success":
            rev_impact = "+5% to +8%"
            time_frame = "30-60 days"
            base_conf = 0.82
        elif category == "Finance":
            rev_impact = "+4% to +7% margin recovery"
            time_frame = "15-45 days"
            base_conf = 0.90
        elif category == "Pricing":
            rev_impact = "+6% to +10%"
            time_frame = "30-60 days"
            base_conf = 0.84
        elif category == "Inventory":
            rev_impact = "+5% to +12%"
            time_frame = "30-60 days"
            base_conf = 0.88
        else:
            rev_impact = "+3% to +5%"
            time_frame = "30-60 days"
            base_conf = 0.80

        # Adjust confidence slightly if high priority
        if priority == "High":
            confidence = min(0.98, base_conf + 0.05)
        else:
            confidence = base_conf

        return {
            "expected_revenue_impact": rev_impact,
            "time_to_impact": time_frame,
            "confidence": round(confidence, 2)
        }

impact_estimator = ImpactEstimator()
