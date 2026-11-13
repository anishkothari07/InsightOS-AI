import logging
import re
from typing import Dict, Any, Optional, Set, Tuple
import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.services.ai.schema_service import schema_service

logger = logging.getLogger(__name__)

MAX_ROW_LIMIT = 1000

# AST expression types explicitly forbidden anywhere in the query tree
FORBIDDEN_AST_NODES: Tuple[type, ...] = tuple(
    node_cls
    for node_cls in (
        getattr(exp, "Drop", None),
        getattr(exp, "Delete", None),
        getattr(exp, "Update", None),
        getattr(exp, "Insert", None),
        getattr(exp, "Alter", None),
        getattr(exp, "TruncateTable", None),
        getattr(exp, "Grant", None),
        getattr(exp, "Revoke", None),
        getattr(exp, "Create", None),
        getattr(exp, "Merge", None),
        getattr(exp, "Command", None),
        getattr(exp, "Commit", None),
        getattr(exp, "Rollback", None),
        getattr(exp, "Transaction", None),
        getattr(exp, "Set", None),
        getattr(exp, "Pragma", None),
        getattr(exp, "Use", None),
        getattr(exp, "Copy", None),
        getattr(exp, "LoadData", None),
        getattr(exp, "Call", None),
    )
    if node_cls is not None
)

ALLOWED_ROOT_NODES: Tuple[type, ...] = (
    exp.Select,
    exp.Union,
    exp.Intersect,
    exp.Except,
    exp.Subquery,
)


def _detect_sqlglot_dialect(db: Optional[Session]) -> str:
    """Maps SQLAlchemy dialect name to a sqlglot dialect string."""
    if db is not None and getattr(db, "bind", None) is not None:
        dialect_name = getattr(db.bind.dialect, "name", "mysql").lower()
        if dialect_name in ("postgresql", "postgres"):
            return "postgres"
        if dialect_name == "sqlite":
            return "sqlite"
    return "mysql"


def _restore_named_placeholders(rendered_sql: str, ast: exp.Expression, dialect: str) -> str:
    """
    Sqlglot's postgres generator renders `:org_id` as `%(org_id)s`.
    Restore SQLAlchemy `:name` bind parameter syntax when needed.
    """
    if dialect != "postgres":
        return rendered_sql
    for placeholder in ast.find_all(exp.Placeholder):
        if placeholder.name:
            rendered_sql = rendered_sql.replace(f"%({placeholder.name})s", f":{placeholder.name}")
    return rendered_sql


class SQLValidator:
    def validate_ast(
        self,
        sql: str,
        schema: Optional[Dict[str, Any]] = None,
        dialect: str = "mysql",
    ) -> str:
        """
        Parses and validates a SQL string using sqlglot AST inspection:
          1. Rejects empty and multi-statement queries.
          2. Enforces strictly read-only SELECT / WITH / set-op queries (blocks DROP,
             DELETE, UPDATE, INSERT, ALTER, TRUNCATE, GRANT, CREATE, etc.).
          3. Verifies all referenced physical tables and columns against `schema`.
          4. Injects `LIMIT 1000` if no LIMIT is present (or caps LIMIT > 1000).
        Returns the validated (and LIMIT-enforced) SQL string.
        """
        if not sql or not sql.strip():
            raise ValueError("SQL validation failed: Query is empty.")

        try:
            parsed_statements = [stmt for stmt in sqlglot.parse(sql, read=dialect) if stmt is not None]
        except ParseError as exc:
            raise ValueError(f"SQL Syntax Error: Unable to parse SQL AST ({exc})") from exc

        if not parsed_statements:
            raise ValueError("SQL validation failed: Query is empty.")

        # 1. Inspect every parsed statement for forbidden operations before multi-statement checks
        for stmt in parsed_statements:
            for node in stmt.walk():
                if isinstance(node, FORBIDDEN_AST_NODES):
                    op_name = type(node).__name__.upper()
                    raise ValueError(
                        f"Security Alert: SQL query contains forbidden database operation '{op_name}'. "
                        "Only SELECT and WITH statements are permitted."
                    )

        # 2. Reject multi-statement queries
        if len(parsed_statements) > 1:
            raise ValueError(
                "Security Alert: Multi-statement queries are not permitted. "
                "Only SELECT and WITH statements are permitted."
            )

        ast = parsed_statements[0]

        # 3. Ensure top-level root is a read-only SELECT/WITH/set query
        if not isinstance(ast, ALLOWED_ROOT_NODES):
            raise ValueError("Security Alert: Only SELECT and WITH statements are permitted.")

        # 4. Verify referenced tables and columns against active tenant schema
        if schema:
            self._validate_schema_references(ast, schema)

        # 5. Enforce LIMIT 1000 if missing or exceeding MAX_ROW_LIMIT
        ast = self._enforce_limit(ast)

        validated_sql = ast.sql(dialect=dialect)
        validated_sql = _restore_named_placeholders(validated_sql, ast, dialect)
        return validated_sql

    def _validate_schema_references(self, ast: exp.Expression, schema: Dict[str, Any]) -> None:
        schema_tables: Dict[str, Set[str]] = {
            table_name.lower(): {col.lower() for col in meta.get("columns", {}).keys()}
            for table_name, meta in schema.items()
        }

        cte_names: Set[str] = set()
        cte_col_aliases: Set[str] = set()
        for cte in ast.find_all(exp.CTE):
            if cte.alias_or_name:
                cte_names.add(cte.alias_or_name.lower())
            table_alias = cte.args.get("alias")
            if isinstance(table_alias, exp.TableAlias):
                for col_ident in table_alias.columns:
                    if col_ident.name:
                        cte_col_aliases.add(col_ident.name.lower())

        subquery_aliases: Set[str] = {
            sq.alias.lower() for sq in ast.find_all(exp.Subquery) if sq.alias
        }

        referenced_tables: Set[str] = set()
        alias_to_table: Dict[str, str] = {}

        for table_node in ast.find_all(exp.Table):
            raw_name = (table_node.name or "").strip()
            if not raw_name:
                continue
            t_lower = raw_name.lower()
            if t_lower in cte_names:
                if table_node.alias:
                    cte_names.add(table_node.alias.lower())
                continue
            if t_lower not in schema_tables:
                raise ValueError(
                    f"Database Validation Error: Table '{raw_name}' does not exist in active tenant schema."
                )
            referenced_tables.add(t_lower)
            alias_to_table[t_lower] = t_lower
            if table_node.alias:
                alias_to_table[table_node.alias.lower()] = t_lower

        if not referenced_tables:
            raise ValueError(
                "Database Validation Error: The query does not reference any valid tables from the active schema."
            )

        select_aliases: Set[str] = {
            alias_node.alias.lower()
            for alias_node in ast.find_all(exp.Alias)
            if alias_node.alias
        }
        valid_cols_union: Set[str] = set().union(*(schema_tables[t] for t in referenced_tables))

        for col_node in ast.find_all(exp.Column):
            if isinstance(col_node.this, exp.Star):
                continue
            col_name = (col_node.name or "").strip()
            if not col_name or col_name == "*":
                continue
            c_lower = col_name.lower()

            if col_node.table:
                qualifier = col_node.table.lower()
                if qualifier in cte_names or qualifier in subquery_aliases:
                    continue
                target_table = alias_to_table.get(qualifier)
                if target_table is None:
                    raise ValueError(
                        f"Database Validation Error: Unknown table or alias '{col_node.table}' for column '{col_name}'."
                    )
                if c_lower not in schema_tables[target_table]:
                    raise ValueError(
                        f"Database Validation Error: Column '{col_name}' does not exist in table '{target_table}'."
                    )
            else:
                if (
                    c_lower not in valid_cols_union
                    and c_lower not in select_aliases
                    and c_lower not in cte_col_aliases
                ):
                    raise ValueError(
                        f"Database Validation Error: Column '{col_name}' does not exist in referenced schema tables."
                    )

    def _enforce_limit(self, ast: exp.Expression) -> exp.Expression:
        limit_node = ast.args.get("limit")
        if limit_node is None:
            if hasattr(ast, "limit"):
                return ast.limit(MAX_ROW_LIMIT)
            return ast

        limit_expr = limit_node.expression if hasattr(limit_node, "expression") else None
        if isinstance(limit_expr, exp.Literal) and not limit_expr.is_string:
            try:
                limit_val = int(limit_expr.this)
                if limit_val > MAX_ROW_LIMIT and hasattr(ast, "limit"):
                    return ast.limit(MAX_ROW_LIMIT)
                if limit_val <= 0 and hasattr(ast, "limit"):
                    return ast.limit(MAX_ROW_LIMIT)
            except (TypeError, ValueError):
                pass
        return ast

    def validate(self, db: Session, sql: str, org_id: int) -> str:
        """
        Validates the generated SQL statement using sqlglot AST parsing,
        tenant schema verification, LIMIT 1000 enforcement, and DB EXPLAIN.
        Returns the validated (and LIMIT-enforced) SQL string.
        Raises ValueError for any validation failure.
        """
        dialect = _detect_sqlglot_dialect(db)
        schema = schema_service.get_schema(db) if db is not None else {}

        validated_sql = self.validate_ast(sql, schema=schema, dialect=dialect)

        if db is not None:
            self._explain_query(db, validated_sql, org_id, dialect)

        return validated_sql

    def _explain_query(self, db: Session, sql: str, org_id: int, dialect: str) -> None:
        explain_prefix = "EXPLAIN QUERY PLAN" if dialect == "sqlite" else "EXPLAIN"
        try:
            explain_stmt = text(f"{explain_prefix} {sql}")
            params = {"org_id": org_id} if ":org_id" in sql else {}
            db.execute(explain_stmt, params)
        except Exception as e:
            try:
                db.rollback()
            except Exception:
                pass
            error_str = str(e).lower()
            if "table" in error_str and ("doesn't exist" in error_str or "does not exist" in error_str):
                matches = re.search(r"table\s+'[^']+'\s+doesn't\s+exist", str(e), re.IGNORECASE)
                err_msg = matches.group(0) if matches else str(e).split("[SQL:")[0].strip()
                raise ValueError(f"Database Validation Error: {err_msg}")
            elif "unknown column" in error_str or "column" in error_str and "does not exist" in error_str:
                matches = re.search(r"unknown\s+column\s+'[^']+'\s+in\s+'[^']+'", str(e), re.IGNORECASE)
                err_msg = matches.group(0) if matches else str(e).split("[SQL:")[0].strip()
                raise ValueError(f"Database Validation Error: {err_msg}")
            else:
                clean_msg = str(e).split("[SQL:")[0].strip()
                if "pymysql.err." in clean_msg:
                    clean_msg = clean_msg.split("pymysql.err.")[-1]
                raise ValueError(f"SQL Syntax Error: {clean_msg}")


sql_validator = SQLValidator()
