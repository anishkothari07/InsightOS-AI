import logging
from typing import Dict, Any, List

from app.services.business_advisor.recommendation_rules import recommendation_registry
from app.services.business_advisor.impact_estimator import impact_estimator
from app.services.business_advisor.action_prioritizer import prioritizer

logger = logging.getLogger(__name__)

class AdvisorEngine:
    def generate_recommendations(self, analytics_output: Dict[str, Any], root_cause_output: Dict[str, Any]) -> Dict[str, Any]:
        """
        Orchestrates recommendations flow:
        1. Runs rules matching against KPIs and root causes.
        2. Estimates revenue impact and timeline constraints.
        3. Prioritizes/scores all matched actions.
        4. Compiles priority lists and reliability ratings.
        """
        logger.info("Initializing Business Advisor calculations...")
        
        kpis = analytics_output.get("kpis", {})

        # 1. Evaluate registered recommendation rules
        raw_recs = recommendation_registry.evaluate_rules(analytics_output, root_cause_output)
        
        # 2. Enrich recommendations with estimated impacts
        enriched_recs = []
        for rec in raw_recs:
            impact_details = impact_estimator.estimate_impact(rec)
            # Merge dictionary details
            rec.update(impact_details)
            enriched_recs.append(rec)
            
        # 3. Sort/Prioritize recommendations
        prioritized_recs = prioritizer.prioritize(enriched_recs, kpis)
        
        # 4. Extract top actions
        priority_actions = prioritizer.extract_priority_actions(prioritized_recs)
        
        # 5. Compile confidence summary
        rec_count = len(prioritized_recs)
        if rec_count > 0:
            avg_conf = sum(r.get("confidence", 0.8) for r in prioritized_recs) / rec_count
            rating = "High Reliability" if avg_conf >= 0.82 else "Medium Reliability"
        else:
            avg_conf = 0.90
            rating = "Optimal (No Decline Actions Triggered)"
            
        confidence_summary = {
            "average_confidence": round(avg_conf, 2),
            "recommendation_count": rec_count,
            "reliability_rating": rating
        }
        
        logger.info("Business Advisor engine calculations completed.")
        return {
            "recommendations": prioritized_recs,
            "priority_actions": priority_actions,
            "confidence_summary": confidence_summary
        }

advisor_engine = AdvisorEngine()
