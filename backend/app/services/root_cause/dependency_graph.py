from typing import Dict, List, Optional

class DependencyGraph:
    def __init__(self):
        # Mathematical / logical business dependencies
        self.graph: Dict[str, List[str]] = {
            "Revenue": ["Orders", "Average Order Value"],
            "Orders": ["Customers", "Average Items Per Order"],
            "Customers": ["New Customers", "Repeat Customer Rate"]
        }

    def get_dependencies(self, metric: str) -> List[str]:
        """
        Returns direct child dependencies for a given metric.
        """
        return self.graph.get(metric, [])

    def get_all_descendants(self, metric: str) -> List[str]:
        """
        Traverses the dependency tree to find all descendants of a metric.
        """
        descendants = []
        queue = self.get_dependencies(metric)
        while queue:
            node = queue.pop(0)
            if node not in descendants:
                descendants.append(node)
                queue.extend(self.get_dependencies(node))
        return descendants

dependency_graph = DependencyGraph()
