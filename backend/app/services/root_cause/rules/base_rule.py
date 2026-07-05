from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseRule(ABC):
    @abstractmethod
    def evaluate(self, kpis: Dict[str, Any], metrics: Dict[str, Any], anomalies: Optional[Dict[str, Any]] = None) -> Optional[Dict[str, Any]]:
        """
        Evaluates the business rule against calculated KPIs, metrics, and anomalies.
        Returns:
            Dict containing rule findings if matched, or None if not matched.
            Structure:
                - rule_name: str
                - matched: bool
                - confidence: float (0.0 to 1.0)
                - description: str
                - evidence: List[str]
        """
        pass
