import logging
from typing import List, Dict, Any
from app.services.ai.gemini_client import gemini_client

logger = logging.getLogger(__name__)

class InsightGenerator:
    def generate_insights(self, question: str, sql: str, columns: List[str], rows: List[List[Any]]) -> str:
        """
        Queries Gemini to produce a structured summary (Executive Summary, Key Findings, Business Insights)
        based strictly on the query execution results without inventing figures.
        """
        # Limit rows display in prompt to avoid token blowout, while representing results
        preview_rows = rows[:50]
        row_str = "\n".join([str(r) for r in preview_rows])
        total_count = len(rows)
        
        system_instruction = (
            "You are a meticulous business analyst. Your job is to describe database query results to users. "
            "Never invent, extrapolate, or hallucinate facts, dates, or numbers. "
            "Only discuss numbers, categories, and rows explicitly present in the data. "
            "Format your response into exactly three Markdown sections: "
            "### Executive Summary, ### Key Findings, and ### Business Insights."
        )

        prompt = f"""
Analyze these database results for a business user.

User Question: {question}
SQL Executed: {sql}

Query Results Columns: {columns}
Query Results Rows (Showing first {len(preview_rows)} of {total_count}):
{row_str}

Format Requirement:
Provide a response with exactly three Markdown headings:
### Executive Summary
### Key Findings
### Business Insights

Do not write any introductory or outro text outside these headings.
Strictly ensure that all numbers and percentages mentioned are derived directly from the query results.
"""

        insights = gemini_client.generate_text(prompt, system_instruction)
        logger.info("Generated business insights.")
        return insights

insight_generator = InsightGenerator()
