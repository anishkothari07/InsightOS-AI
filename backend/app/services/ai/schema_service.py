from sqlalchemy import inspect
from sqlalchemy.orm import Session
from typing import Dict, Any, List
import logging

logger = logging.getLogger(__name__)

class SchemaService:
    def __init__(self):
        self._cache: Dict[str, Any] = {}

    def get_schema(self, db: Session) -> Dict[str, Any]:
        """
        Returns the cached schema. If the cache is empty, it runs database discovery first.
        """
        if not self._cache:
            self.refresh(db)
        return self._cache

    def refresh(self, db: Session) -> Dict[str, Any]:
        """
        Queries the active database schema via SQLAlchemy inspector and populates/refreshes the cache.
        """
        try:
            logger.info("Discovering database schema from active connection...")
            inspector = inspect(db.bind)
            new_schema = {}
            
            for table_name in inspector.get_table_names():
                # 1. Discover Columns & Types
                columns_info = {}
                for col in inspector.get_columns(table_name):
                    columns_info[col["name"]] = str(col["type"])
                
                # 2. Discover Primary Keys
                pk_info = inspector.get_pk_constraint(table_name)
                pks = pk_info.get("constrained_columns", [])
                
                # 3. Discover Foreign Keys
                fks = []
                for fk in inspector.get_foreign_keys(table_name):
                    fks.append({
                        "constrained_columns": fk.get("constrained_columns", []),
                        "referred_table": fk.get("referred_table"),
                        "referred_columns": fk.get("referred_columns", [])
                    })
                
                new_schema[table_name] = {
                    "columns": columns_info,
                    "primary_keys": pks,
                    "foreign_keys": fks
                }
                
            self._cache = new_schema
            logger.info(f"Database schema cached successfully. Loaded {len(new_schema)} tables.")
        except Exception as e:
            logger.error(f"Error during schema discovery: {str(e)}")
            # Keep old cache on failure
            if not self._cache:
                self._cache = {}
                
        return self._cache

schema_service = SchemaService()
