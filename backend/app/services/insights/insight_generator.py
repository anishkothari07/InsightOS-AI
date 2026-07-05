import json
import logging
import httpx
import os
from typing import Dict, Any

from app.services.insights.prompt_builder import prompt_builder
from app.services.insights.response_validator import response_validator

logger = logging.getLogger(__name__)

class AIInsightGenerator:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model = "gemini-2.5-flash"
        self.url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"

    def generate_insights(self, analytics_output: Dict[str, Any], root_cause_output: Dict[str, Any]) -> Dict[str, Any]:
        """
        Queries Gemini 2.5 Flash with the metric state and returns validated JSON insights.
        Falls back to a deterministic engine upon validation failure or API key absence.
        """
        prompt = prompt_builder.build_prompt(analytics_output, root_cause_output)
        
        if not self.api_key:
            logger.warning("No Gemini API key found. Using deterministic fallback.")
            return self._fallback_deterministic(analytics_output, root_cause_output)

        headers = {"Content-Type": "application/json"}
        params = {"key": self.api_key}
        payload = {
            "contents": [{"parts": [{"text": prompt}]}]
        }

        try:
            resp = httpx.post(self.url, json=payload, headers=headers, params=params, timeout=30.0)
            if resp.status_code == 200:
                res_json = resp.json()
                candidates = res_json.get("candidates", [])
                if candidates:
                    content = candidates[0].get("content", {})
                    parts = content.get("parts", [])
                    if parts:
                        text_output = parts[0].get("text", "").strip()
                        
                        # Strip markdown JSON wrappers
                        if text_output.startswith("```"):
                            lines = text_output.splitlines()
                            if lines[0].startswith("```"):
                                lines = lines[1:]
                            if lines[-1].startswith("```"):
                                lines = lines[:-1]
                            text_output = "\n".join(lines).strip()

                        parsed = json.loads(text_output)
                        if response_validator.validate_response(parsed, analytics_output, root_cause_output):
                            logger.info("Successfully validated LLM insight output.")
                            return parsed
                        else:
                            logger.warning("AI insight output failed metric verification checks.")
            else:
                logger.error(f"Gemini API returned status {resp.status_code}: {resp.text}")
        except Exception as e:
            logger.error(f"Exception during Gemini API execution: {str(e)}")

        # Fallback if API fails, times out, or yields invalid numbers
        return self._fallback_deterministic(analytics_output, root_cause_output)

    def _fallback_deterministic(self, analytics: Dict[str, Any], root_cause: Dict[str, Any]) -> Dict[str, Any]:
        """
        A strict, rule-based diagnostic generator ensuring zero number hallucinations.
        """
        kpis = analytics.get("kpis", {})
        rev_kpi = kpis.get("Revenue", {})
        prof_kpi = kpis.get("Profit", {})
        
        rev_pct = rev_kpi.get("percentage_change", 0.0)
        prof_pct = prof_kpi.get("percentage_change", 0.0)
        primary = root_cause.get("primary_cause", "Unclassified Variation")

        summary = (
            f"Operational diagnostics trace performance shifts to {primary}. "
            f"Overall Revenue trends changed by {rev_pct}% MoM, with Profit margins shifting by {prof_pct}%."
        )

        findings = [
            f"Top-line Revenue growth shifted by {rev_pct}%.",
            f"Overall Profit margins adjusted by {prof_pct}%."
        ]

        risks = []
        if rev_pct < -1.0:
            risks.append(f"Revenue contraction of {rev_pct}% restricts acquisition resources.")
        if prof_pct < -1.0:
            risks.append(f"Profit decline of {prof_pct}% impacts general margins.")
        if not risks:
            risks.append("No critical contraction triggers active in top-level indices.")

        opportunities = [
            "Adjust regional campaigns according to high growth hubs.",
            "Review customer loyalty discounts to improve customer return counts."
        ]

        recommendations = [
            f"Establish workflow checks targeting primary cause {primary}.",
            "Optimize margin structures across active products."
        ]

        follow_ups = [
            f"What specific conditions triggered {primary} in the latest period?",
            f"How will a further shift in margins affect the {rev_pct}% revenue target?"
        ]

        return {
            "summary": summary,
            "findings": findings,
            "risks": risks,
            "opportunities": opportunities,
            "recommendations": recommendations,
            "follow_up_questions": follow_ups
        }

insight_generator = AIInsightGenerator()
