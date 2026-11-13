import logging
from typing import Dict, Any, Optional
from app.services.ai.gemini_client import gemini_client

logger = logging.getLogger(__name__)


class SQLGenerator:
    def _format_schema(self, schema: Dict[str, Any]) -> str:
        schema_dump = ""
        for table, meta in schema.items():
            schema_dump += f"Table: {table}\n"
            schema_dump += "  Columns:\n"
            for col, col_type in meta.get("columns", {}).items():
                schema_dump += f"    - {col} ({col_type})\n"
            if meta.get("primary_keys"):
                schema_dump += f"  Primary Keys: {', '.join(meta['primary_keys'])}\n"
            if meta.get("foreign_keys"):
                schema_dump += "  Foreign Keys:\n"
                for fk in meta["foreign_keys"]:
                    schema_dump += (
                        f"    - {', '.join(fk['constrained_columns'])} -> "
                        f"{fk['referred_table']}({', '.join(fk['referred_columns'])})\n"
                    )
            schema_dump += "\n"
        return schema_dump

    def _clean_sql_output(self, raw_sql: str) -> str:
        cleaned_sql = raw_sql.strip()
        if cleaned_sql.startswith("```"):
            lines = cleaned_sql.splitlines()
            if lines[0].strip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip().startswith("```"):
                lines = lines[:-1]
            cleaned_sql = "\n".join(lines).strip()
        return cleaned_sql.rstrip(";") + ";"

    def _system_instruction(self) -> str:
        return (
            "You are a secure database assistant. Your goal is to translate natural language questions "
            "into valid, read-only SQL statements based strictly on the provided schema. "
            "Never generate statements like INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, GRANT, or CREATE. "
            "Always enforce tenant isolation by referencing organization_id = :org_id where applicable."
        )

    def generate_sql(
        self,
        question: str,
        schema: Dict[str, Any],
        history: Optional[str] = None,
    ) -> str:
        """
        Generates read-only SELECT or WITH SQL statements using the Gemini API.
        """
        schema_dump = self._format_schema(schema)

        prompt = f"""
Given the following database schema metadata:

{schema_dump}

Rules for SQL generation:
1. Only generate read-only SELECT or WITH statements.
2. NEVER generate any mutating statement (INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, GRANT, CREATE, etc.).
3. Scope the query to the organization using organization_id = :org_id parameter (e.g. `sales.organization_id = :org_id`).
4. Output ONLY the raw SQL query. Do NOT explain the query, do NOT include any prefix text, and do NOT wrap the output in markdown code blocks (e.g., do not write ```sql ... ```). Output the query as clean, raw text.
5. Pay attention to dates and include a LIMIT 1000 clause when returning row-level results.

{"Conversation History (use for context if the user is asking a follow-up question):" if history else ""}
{history if history else ""}

Question: {question}
SQL Query:"""

        raw_sql = gemini_client.generate_text(prompt, self._system_instruction())
        cleaned_sql = self._clean_sql_output(raw_sql)

        logger.info(f"Generated SQL for question '{question}': {cleaned_sql}")
        return cleaned_sql

    def regenerate_sql(
        self,
        question: str,
        schema: Dict[str, Any],
        failed_sql: str,
        error_traceback: str,
        history: Optional[str] = None,
    ) -> str:
        """
        Self-healing SQL regeneration: passes the failed SQL, database error traceback,
        and active schema context back to the LLM to produce a corrected query.
        """
        schema_dump = self._format_schema(schema)

        prompt = f"""
The previously generated SQL query failed during validation or database execution.
Fix the SQL query using the exact database schema and error traceback below.

Database Schema Metadata:
{schema_dump}

Original Question: {question}

Failed SQL Query:
{failed_sql}

Database Error / Traceback:
{error_traceback}

{"Conversation History:" if history else ""}
{history if history else ""}

Rules:
1. Output ONLY a valid, read-only SELECT or WITH SQL query compatible with the schema above.
2. Enforce tenant isolation using `organization_id = :org_id` where applicable.
3. Include a `LIMIT 1000` clause if no smaller limit is specified.
4. Do NOT wrap output in markdown code fences or add explanatory prose.

Corrected SQL Query:"""

        raw_sql = gemini_client.generate_text(prompt, self._system_instruction())
        cleaned_sql = self._clean_sql_output(raw_sql)

        logger.info(f"Regenerated SQL after error for question '{question}': {cleaned_sql}")
        return cleaned_sql


sql_generator = SQLGenerator()
