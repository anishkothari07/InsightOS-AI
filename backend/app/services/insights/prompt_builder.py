import os
from typing import Dict, Any

class PromptBuilder:
    def __init__(self):
        # Locate backend/app/prompts directory
        self.prompt_dir = os.path.abspath(
            os.path.join(os.path.dirname(__file__), "..", "..", "prompts")
        )

    def load_template(self, filename: str) -> str:
        """
        Loads prompt template from the prompts folder.
        """
        path = os.path.join(self.prompt_dir, f"{filename}.txt")
        if not os.path.exists(path):
            raise FileNotFoundError(f"Prompt template not found at {path}")
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()

    def build_prompt(self, analytics_output: Dict[str, Any], root_cause_output: Dict[str, Any]) -> str:
        """
        Assembles templates and raw outputs into a unified prompt string.
        """
        summary_guide = self.load_template("executive_summary")
        rec_guide = self.load_template("recommendations")

        prompt = f"""You are an executive business analyst. Your job is to translate deterministic analytics output and root cause diagnostics into readable executive insights.

### INSTRUCTIONS:
1. All numbers, percentages, and metrics mentioned in your output MUST match the supplied input values EXACTLY.
2. DO NOT invent, interpolate, or fabricate any new numerical metrics.
3. Cite exact Price-Volume-Mix (PVM) variance figures (`price_effect`, `volume_effect`, `mix_interaction_effect`) and ranked SHAP dimensional drivers (`shap_attributions.ranked_drivers`) when present in `Root Cause Engine`.
4. The response must be structured strictly as a JSON object matching the schema below.

### INPUT DATA:
Analytics Engine:
{analytics_output}

Root Cause Engine:
{root_cause_output}

### GUIDELINES:
{summary_guide}

{rec_guide}

### SCHEMA FORMAT REQUIRED (JSON):
{{
  "summary": "Concise paragraph summarizing performance details.",
  "findings": ["Finding statement 1 with exact numbers", "Finding statement 2"],
  "risks": ["Identified risk based on declining metrics"],
  "opportunities": ["Growth opportunities"],
  "recommendations": ["Action item 1", "Action item 2"],
  "follow_up_questions": ["NL question 1?", "NL question 2?"]
}}

Return ONLY the valid JSON object. No Markdown codeblocks or surrounding text.
"""
        return prompt

prompt_builder = PromptBuilder()
