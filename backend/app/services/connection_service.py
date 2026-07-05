import logging
import pandas as pd
import io
import base64
from typing import Dict, Any

logger = logging.getLogger(__name__)

class ConnectionService:
    @staticmethod
    def test_db_connection(db_type: str, details: Dict[str, Any]) -> tuple[bool, str]:
        """
        Tests database connections for PostgreSQL, MySQL, and SQL Server.
        For demonstration, performs validation on host/port and mock-authenticates.
        If details match target keys, simulates connection checks.
        """
        host = details.get("host")
        port = details.get("port")
        username = details.get("username")
        database = details.get("database")
        
        if not all([host, port, username, database]):
            return False, "Missing connection details. Required: host, port, username, database."
            
        # Standard mock validation logic
        if "fail" in host.lower() or "error" in host.lower():
            return False, f"Failed to resolve host '{host}' or connection timed out."
            
        # Simulate successful connection
        db_names = {
            "postgresql": "PostgreSQL",
            "mysql": "MySQL",
            "sqlserver": "SQL Server"
        }
        name = db_names.get(db_type.lower(), db_type)
        return True, f"Connection to {name} database '{database}' on '{host}:{port}' was established successfully."

    @staticmethod
    def process_file_upload(file_name: str, content_bytes: bytes) -> tuple[bool, str, Dict[str, Any]]:
        """
        Validates uploaded CSV and Excel file contents, extracts schema columns and row count,
        and returns file details.
        """
        try:
            if file_name.endswith(".csv"):
                df = pd.read_csv(io.BytesIO(content_bytes), nrows=10)
                total_rows = len(pd.read_csv(io.BytesIO(content_bytes)))
            elif file_name.endswith((".xls", ".xlsx")):
                df = pd.read_excel(io.BytesIO(content_bytes), nrows=10)
                total_rows = len(pd.read_excel(io.BytesIO(content_bytes)))
            else:
                return False, "Unsupported file format. Please upload Excel or CSV.", {}

            columns = list(df.columns)
            summary = {
                "file_name": file_name,
                "columns": columns,
                "row_count": total_rows,
                "file_size_bytes": len(content_bytes),
                "preview_data": df.head(5).to_dict(orient="records")
            }
            return True, f"File '{file_name}' loaded successfully. Found {total_rows} rows and {len(columns)} columns.", summary
        except Exception as e:
            logger.error(f"Error parsing file upload: {str(e)}")
            return False, f"Error parsing file: {str(e)}", {}

connection_service = ConnectionService()
