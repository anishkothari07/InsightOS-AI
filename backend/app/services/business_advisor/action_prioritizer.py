from typing import List, Dict, Any

class ActionPrioritizer:
    def prioritize(self, recommendations: List[Dict[str, Any]], kpis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Prioritizes/scores recommendations dynamically.
        Score = (Priority weight * confidence) + (Number of declining KPIs * 0.3)
        """
        # Count KPIs showing contraction
        declining_kpi_count = 0
        for val in kpis.values():
            if isinstance(val, dict) and val.get("percentage_change", 0.0) < -1.0:
                declining_kpi_count += 1

        scored = []
        for rec in recommendations:
            priority = rec.get("priority", "Medium")
            pri_val = 3 if priority == "High" else (2 if priority == "Medium" else 1)
            conf = rec.get("confidence", 0.8)

            score = (pri_val * conf) + (declining_kpi_count * 0.3)
            scored.append((score, rec))

        # Sort from highest to lowest score
        scored.sort(key=lambda x: x[0], reverse=True)
        return [item[1] for item in scored]

    def extract_priority_actions(self, sorted_recommendations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """
        Returns the top actions (e.g. High priority actions or top 2 elements).
        """
        # Take up to the top 2 high-impact items
        return sorted_recommendations[:2]

prioritizer = ActionPrioritizer()
