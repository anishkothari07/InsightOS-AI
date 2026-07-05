import logging
from typing import Dict, Any, List, Optional
from app.services.root_cause.rules import (
    DemandReductionRule,
    PricingChangeRule,
    CostIncreaseRule,
    RetentionIssueRule,
    InventoryIssueRule,
    MarketingIssueRule
)

logger = logging.getLogger(__name__)

class RulesEngine:
    def __init__(self):
        self.rules = [
            DemandReductionRule(),
            PricingChangeRule(),
            CostIncreaseRule(),
            RetentionIssueRule(),
            InventoryIssueRule(),
            MarketingIssueRule()
        ]

    def evaluate_rules(self, kpis: Dict[str, Any], metrics: Dict[str, Any], anomalies: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        """
        Executes all active rules and returns a list of matched rules sorted by confidence descending.
        """
        findings = []
        for rule in self.rules:
            try:
                res = rule.evaluate(kpis, metrics, anomalies)
                if res and res.get("matched"):
                    findings.append(res)
            except Exception as e:
                logger.error(f"Failed to execute rule {rule.__class__.__name__}: {str(e)}")

        # Rank matched rules by confidence
        findings.sort(key=lambda x: x.get("confidence", 0.0), reverse=True)
        return findings

rules_engine = RulesEngine()
