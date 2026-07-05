import re
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.services.ai.schema_service import schema_service

class SQLValidator:
    def validate(self, db: Session, sql: str, org_id: int) -> None:
        """
        Validates the generated SQL statement for security, syntax correctness,
        and database entity presence. Raises ValueError for any validation failure.
        """
        # 1. Strip comments
        clean_sql = re.sub(r'--.*$', '', sql, flags=re.MULTILINE)
        clean_sql = re.sub(r'/\*.*?\*/', '', clean_sql, flags=re.DOTALL).strip()
        
        if not clean_sql:
            raise ValueError("SQL validation failed: Query is empty.")

        # 2. Reject non-SELECT/WITH statements
        if not re.match(r"^\s*\(?\s*(select|with)\b", clean_sql, re.IGNORECASE):
            raise ValueError("Security Alert: Only SELECT and WITH statements are permitted.")

        # 3. Reject mutation keywords
        forbidden_patterns = [
            r"\bdrop\b",
            r"\bdelete\b",
            r"\bupdate\b",
            r"\balter\b",
            r"\btruncate\b",
            r"\bcreate\b",
            r"\binsert\b",
            r"\bgrant\b",
            r"\brevoke\b",
            r"\breplace\b"
        ]
        
        for pattern in forbidden_patterns:
            if re.search(pattern, clean_sql, re.IGNORECASE):
                raise ValueError(f"Security Alert: SQL query contains forbidden database operation matching '{pattern.strip(r'b')}'")

        # 4. Check for database tables and columns presence
        schema = schema_service.get_schema(db)
        words = set(re.findall(r"\b[a-zA-Z_][a-zA-Z0-9_]*\b", clean_sql.lower()))
        
        # Check tables
        # Extract tables that are queried
        # If the query contains any word that matches schema tables, it's valid.
        # But let's verify if there is at least one schema table referenced in the query.
        # This prevents referencing completely imaginary tables.
        found_schema_table = False
        for table in schema.keys():
            if table.lower() in words:
                found_schema_table = True
                break
                
        if not found_schema_table and schema:
            raise ValueError("Database Validation Error: The query does not reference any valid tables from the active schema.")

        # 5. Database-level validation using EXPLAIN
        try:
            # We wrap the sql in an EXPLAIN statement to run it through the query planner.
            # This validates syntax, table/column existence, and database permissions.
            explain_stmt = text(f"EXPLAIN {clean_sql}")
            db.execute(explain_stmt, {"org_id": org_id})
        except Exception as e:
            error_str = str(e).lower()
            # Parse DB exception message to return user-friendly errors
            if "table" in error_str and "doesn't exist" in error_str:
                matches = re.search(r"table\s+'[^']+'\s+doesn't\s+exist", str(e), re.IGNORECASE)
                err_msg = matches.group(0) if matches else "Table does not exist."
                raise ValueError(f"Database Validation Error: {err_msg}")
            elif "unknown column" in error_str:
                matches = re.search(r"unknown\s+column\s+'[^']+'\s+in\s+'[^']+'", str(e), re.IGNORECASE)
                err_msg = matches.group(0) if matches else "Column does not exist in table."
                raise ValueError(f"Database Validation Error: {err_msg}")
            else:
                # Extract clean error message without traceback or driver metadata
                clean_msg = str(e).split("[SQL:")[0].strip()
                # Clean up SQLAlchemy wrapper prefix
                if "pymysql.err." in clean_msg:
                    clean_msg = clean_msg.split("pymysql.err.")[-1]
                raise ValueError(f"SQL Syntax Error: {clean_msg}")

sql_validator = SQLValidator()
