import re
from typing import Dict, Any, Set

class ResponseValidator:
    def extract_numbers(self, data: Any) -> Set[float]:
        """
        Recursively searches and parses all floats/integers from a data structure.
        """
        numbers = set()
        if isinstance(data, dict):
            for v in data.values():
                numbers.update(self.extract_numbers(v))
        elif isinstance(data, list):
            for item in data:
                numbers.update(self.extract_numbers(item))
        elif isinstance(data, (int, float)):
            numbers.add(round(float(data), 2))
        elif isinstance(data, str):
            # Strip formatting like currency, commas, and percentage signs
            cleaned = data.replace(",", "")
            # Find decimal numbers or integers
            for match in re.findall(r'-?\d+(?:\.\d+)?', cleaned):
                try:
                    numbers.add(round(float(match), 2))
                except ValueError:
                    pass
        return numbers

    def validate_response(self, response_json: Dict[str, Any], analytics_output: Dict[str, Any], root_cause_output: Dict[str, Any]) -> bool:
        """
        Checks that the JSON contains all required fields and that no hallucinated
        metric numbers are introduced.
        """
        # 1. Structural check
        required_keys = {"summary", "findings", "risks", "opportunities", "recommendations", "follow_up_questions"}
        if not required_keys.issubset(response_json.keys()):
            return False

        list_fields = ["findings", "risks", "opportunities", "recommendations", "follow_up_questions"]
        for f in list_fields:
            if not isinstance(response_json[f], list):
                return False

        # 2. Number validation check
        allowed = self.extract_numbers(analytics_output) | self.extract_numbers(root_cause_output)
        
        # Include standard index references, list numbering, and years
        allowed.update(float(i) for i in range(0, 50))
        allowed.update(float(y) for y in range(2020, 2035))

        observed = self.extract_numbers(response_json)

        for num in observed:
            # Tolerates percentages stated as decimals (e.g. 0.12 vs 12)
            if num not in allowed and (num * 100.0) not in allowed and (num / 100.0) not in allowed:
                return False

        return True

response_validator = ResponseValidator()
