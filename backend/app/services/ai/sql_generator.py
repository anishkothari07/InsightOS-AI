import logging
from typing import Dict, Any, List, Optional
from app.services.ai.gemini_client import gemini_client

logger = logging.getLogger(__name__)

class SQLGenerator:
    def generate_sql(self, question: str, schema: Dict[str, Any], history: Optional[str] = None) -> str:
        """
        Generates read-only SELECT or WITH SQL statements using the Gemini API.
        """
        # Format the schema for the prompt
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
                    schema_dump += f"    - {', '.join(fk['constrained_columns'])} -> {fk['referred_table']}({', '.join(fk['referred_columns'])})\n"
            schema_dump += "\n"

        system_instruction = (
            "You are a secure database assistant. Your goal is to translate natural language questions "
            "into valid, read-only SQL statements based strictly on the provided schema. "
            "Never generate statements like INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, or CREATE. "
            "Always enforce tenant isolation by referencing organization_id = :org_id where applicable."
        )

        prompt = f"""
Given the following database schema metadata:

{schema_dump}

Rules for SQL generation:
1. Only generate read-only SELECT or WITH statements.
2. NEVER generate any mutating statement (INSERT, UPDATE, DELETE, DROP, ALTER, TRUNCATE, CREATE, etc.).
3. Scope the query to the organization using organization_id = :org_id parameter (e.g. `sales.organization_id = :org_id`).
4. Output ONLY the raw SQL query. Do NOT explain the query, do NOT include any prefix text, and do NOT wrap the output in markdown code blocks (e.g., do not write ```sql ... ```). Output the query as clean, raw text.
5. Pay attention to dates: MySQL queries may use DATE_FORMAT(date, '%Y-%m') or QUARTER(date). Use SQL features compatible with MySQL/SQLAlchemy bindings.

{"Conversation History (use for context if the user is asking a follow-up question):" if history else ""}
{history if history else ""}

Question: {question}
SQL Query:"""

        # Call Gemini
        raw_sql = gemini_client.generate_text(prompt, system_instruction)
        
        # Clean any markdown wrapping (just in case the model outputs ```sql or ``` anyway)
        cleaned_sql = raw_sql.strip()
        if cleaned_sql.startswith("```"):
            lines = cleaned_sql.splitlines()
            if lines[0].strip().startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip().startswith("```"):
                lines = lines[:-1]
            cleaned_sql = "\n".join(lines).strip()
            
        # Ensure it finishes with a semicolon if missing, or strip multiple semicolons
        cleaned_sql = cleaned_sql.rstrip(';') + ';'
        
        logger.info(f"Generated SQL for question '{question}': {cleaned_sql}")
        return cleaned_sql

sql_generator = SQLGenerator()
