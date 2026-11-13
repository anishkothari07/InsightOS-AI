import time
import logging
import traceback
from typing import Dict, Any, Optional, Tuple
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.ai.schema_service import schema_service
from app.services.ai.sql_generator import sql_generator
from app.services.ai.sql_validator import sql_validator

logger = logging.getLogger(__name__)


class QueryExecutor:
    def execute(self, db: Session, sql: str, org_id: int) -> Dict[str, Any]:
        """
        Executes a SELECT query within the organization scope.
        Returns:
            Dict containing:
                - columns: List of column names
                - rows: List of lists containing row values
                - execution_time: Query execution time in seconds (float)
                - row_count: Number of rows returned (int)
        """
        start_time = time.time()
        stmt = text(sql)
        params = {"org_id": org_id} if ":org_id" in sql else {}

        logger.info(f"Executing SQL query for Org {org_id}...")
        try:
            result = db.execute(stmt, params)
            columns = list(result.keys())
            rows = [list(row) for row in result.fetchall()]
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass
            raise

        execution_time = time.time() - start_time
        row_count = len(rows)

        logger.info(f"Query completed in {execution_time:.4f}s. Row count: {row_count}")

        return {
            "columns": columns,
            "rows": rows,
            "execution_time": round(execution_time, 4),
            "row_count": row_count,
        }

    def execute_with_retry(
        self,
        db: Session,
        sql: str,
        org_id: int,
        question: Optional[str] = None,
        schema: Optional[Dict[str, Any]] = None,
        history: Optional[str] = None,
        max_retries: int = 1,
    ) -> Tuple[Dict[str, Any], str, bool]:
        """
        Executes SQL with a 1-retry self-healing loop:
        If validation or database execution raises a syntax or execution error,
        passes the error traceback and schema context back to sql_generator to
        regenerate and re-validate the SQL before failing.

        Returns:
            (exec_result_dict, final_sql, healed_bool)
        """
        current_sql = sql
        healed = False

        for attempt in range(max_retries + 1):
            try:
                validated = sql_validator.validate(db, current_sql, org_id)
                if isinstance(validated, str):
                    current_sql = validated
                exec_res = self.execute(db, current_sql, org_id)
                return exec_res, current_sql, healed
            except Exception as exc:
                # Never self-heal explicit security policy violations (e.g., DROP/DELETE/multi-statement)
                if isinstance(exc, ValueError) and str(exc).startswith("Security Alert:"):
                    raise

                if attempt >= max_retries or not question:
                    raise

                tb_str = traceback.format_exc()
                logger.warning(
                    "SQL attempt %d failed (%s). Triggering self-healing SQL regeneration.",
                    attempt + 1,
                    exc,
                )
                try:
                    db.rollback()
                except Exception:
                    pass

                active_schema = schema if schema is not None else schema_service.get_schema(db)
                current_sql = sql_generator.regenerate_sql(
                    question=question,
                    schema=active_schema,
                    failed_sql=current_sql,
                    error_traceback=tb_str,
                    history=history,
                )
                healed = True

        # Unreachable, but satisfies type checkers
        raise RuntimeError("SQL execution failed after self-healing retry.")


query_executor = QueryExecutor()
