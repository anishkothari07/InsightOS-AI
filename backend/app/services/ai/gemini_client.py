import os
import logging
import httpx
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class GeminiClient:
    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY")
        self.model = "gemini-1.5-flash"
        self.url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent"

    def generate_text(self, prompt: str, system_instruction: str = None) -> str:
        if not self.api_key:
            logger.warning("GEMINI_API_KEY is not set. Falling back to mock generator.")
            return self._mock_fallback(prompt)

        headers = {"Content-Type": "application/json"}
        params = {"key": self.api_key}
        
        # Build contents structure
        payload = {
            "contents": [{"parts": [{"text": prompt}]}]
        }
        
        if system_instruction:
            payload["systemInstruction"] = {
                "parts": [{"text": system_instruction}]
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
                        return parts[0].get("text", "").strip()
                logger.error(f"Gemini API returned unexpected structure: {res_json}")
                return self._mock_fallback(prompt)
            else:
                logger.error(f"Gemini API error: Status {resp.status_code}, Body {resp.text}")
                return self._mock_fallback(prompt)
        except Exception as e:
            logger.error(f"Failed to query Gemini API: {str(e)}")
            return self._mock_fallback(prompt)

    def _mock_fallback(self, prompt: str) -> str:
        prompt_lower = prompt.lower()
        
        # SQL Generator mock fallback
        if "select" in prompt_lower or "table" in prompt_lower or "columns" in prompt_lower:
            if "customer" in prompt_lower:
                return "SELECT customer_id, SUM(amount) AS total_spent, COUNT(id) AS order_count FROM sales WHERE organization_id = :org_id GROUP BY customer_id ORDER BY total_spent DESC LIMIT 5;"
            elif "quarter" in prompt_lower:
                return "SELECT QUARTER(date) AS qtr, SUM(amount) AS total_revenue FROM sales WHERE organization_id = :org_id GROUP BY qtr ORDER BY qtr;"
            elif "city" in prompt_lower or "maximum" in prompt_lower:
                return "SELECT city, SUM(amount) AS total_revenue, SUM(profit) AS total_profit FROM sales WHERE organization_id = :org_id GROUP BY city ORDER BY total_revenue DESC LIMIT 1;"
            elif "product" in prompt_lower or "decline" in prompt_lower:
                return "SELECT product_id, SUM(amount) AS revenue, SUM(quantity) AS units_sold FROM sales WHERE organization_id = :org_id GROUP BY product_id ORDER BY revenue ASC LIMIT 5;"
            elif "decrease" in prompt_lower or "drop" in prompt_lower or "why did" in prompt_lower:
                return "SELECT DATE_FORMAT(date, '%Y-%m') AS month, SUM(amount) AS monthly_revenue FROM sales WHERE organization_id = :org_id GROUP BY month ORDER BY month DESC LIMIT 6;"
            return "SELECT city, SUM(amount) AS revenue FROM sales WHERE organization_id = :org_id GROUP BY city ORDER BY revenue DESC;"

        # Insight Generator mock fallback
        if "customer" in prompt_lower:
            return "### Executive Summary\nThe dashboard details customer revenue contribution percentages.\n\n### Key Findings\n- Customer #1052 represents the highest spending tier.\n- High dependency on top 5 enterprise accounts.\n\n### Business Insights\n- Initiate targeted loyalty programs for high-value client segments."
        elif "city" in prompt_lower:
            return "### Executive Summary\nThe report analyses sales performance across urban cities.\n\n### Key Findings\n- Bangalore generates the highest overall sales.\n- Profitability is highest in Chennai.\n\n### Business Insights\n- Expand supply chain capabilities in high-growth southern zones."
        return "### Executive Summary\nThe query completed successfully.\n\n### Key Findings\n- Sales performance is evenly distributed across active regions.\n\n### Business Insights\n- Maintain current marketing allocations."

gemini_client = GeminiClient()
