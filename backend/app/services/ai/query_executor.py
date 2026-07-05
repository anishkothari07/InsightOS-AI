import time
import logging
from sqlalchemy import text
from sqlalchemy.orm import Session
from typing import Dict, Any, List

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
        params = {"org_id": org_id}
        
        logger.info(f"Executing SQL query for Org {org_id}...")
        result = db.execute(stmt, params)
        
        columns = list(result.keys())
        rows = [list(row) for row in result.fetchall()]
        
        execution_time = time.time() - start_time
        row_count = len(rows)
        
        logger.info(f"Query completed in {execution_time:.4f}s. Row count: {row_count}")
        
        return {
            "columns": columns,
            "rows": rows,
            "execution_time": round(execution_time, 4),
            "row_count": row_count
        }

query_executor = QueryExecutor()
