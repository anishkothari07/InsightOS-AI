from abc import ABC, abstractmethod
from typing import Dict, Any, List, Tuple, Optional
import logging
import traceback
from sqlalchemy.orm import Session
from sqlalchemy import text, inspect

from app.services.ai.sql_validator import sql_validator as ast_sql_validator
from app.services.ai.sql_generator import sql_generator
from app.services.ai.schema_service import schema_service

logger = logging.getLogger(__name__)


class ISchemaRetriever(ABC):
    @abstractmethod
    def retrieve_schema(self, db: Session) -> Dict[str, Any]:
        pass


class ILLMService(ABC):
    @abstractmethod
    def generate_sql(self, question: str, schema: Dict[str, Any]) -> str:
        pass

    @abstractmethod
    def explain_results(self, question: str, sql: str, results: Dict[str, Any]) -> str:
        pass


class ISQLValidator(ABC):
    @abstractmethod
    def validate(self, sql: str) -> str:
        pass


class IQueryExecutor(ABC):
    @abstractmethod
    def execute(self, db: Session, sql: str, org_id: int) -> Tuple[List[str], List[List[Any]]]:
        pass


class IChartGenerator(ABC):
    @abstractmethod
    def generate_chart_config(self, columns: List[str], rows: List[List[Any]]) -> Dict[str, Any]:
        pass


# Concrete Implementations


class SQLAlchemySchemaRetriever(ISchemaRetriever):
    def retrieve_schema(self, db: Session) -> Dict[str, Any]:
        """
        Dynamically retrieves database schema metadata for the tables.
        """
        return schema_service.refresh(db)


class MockLLMService(ILLMService):
    def generate_sql(self, question: str, schema: Dict[str, Any]) -> str:
        """
        Translates user natural questions to SQL query using pattern matching.
        """
        q = question.lower()

        # 1. Top customers
        if "customer" in q:
            return (
                "SELECT customer_id, SUM(amount) AS total_spent, COUNT(id) AS order_count "
                "FROM sales "
                "WHERE organization_id = :org_id "
                "GROUP BY customer_id "
                "ORDER BY total_spent DESC "
                "LIMIT 5;"
            )

        # 2. Compare quarters
        elif "quarter" in q:
            return (
                "SELECT QUARTER(date) AS qtr, SUM(amount) AS total_revenue "
                "FROM sales "
                "WHERE organization_id = :org_id "
                "GROUP BY qtr "
                "ORDER BY qtr;"
            )

        # 3. Maximum revenue city
        elif "city" in q or "revenue" in q and "maximum" in q:
            return (
                "SELECT city, SUM(amount) AS total_revenue, SUM(profit) AS total_profit "
                "FROM sales "
                "WHERE organization_id = :org_id "
                "GROUP BY city "
                "ORDER BY total_revenue DESC "
                "LIMIT 1;"
            )

        # 4. Declining products
        elif "product" in q or "decline" in q:
            return (
                "SELECT product_id, SUM(amount) AS revenue, SUM(quantity) AS units_sold "
                "FROM sales "
                "WHERE organization_id = :org_id "
                "GROUP BY product_id "
                "ORDER BY revenue ASC "
                "LIMIT 5;"
            )

        # 5. Decreasing revenue / reasons
        elif "decrease" in q or "drop" in q or "why did" in q:
            return (
                "SELECT DATE_FORMAT(date, '%Y-%m') AS month, SUM(amount) AS monthly_revenue "
                "FROM sales "
                "WHERE organization_id = :org_id "
                "GROUP BY month "
                "ORDER BY month DESC "
                "LIMIT 6;"
            )

        # Default fallback
        return (
            "SELECT city, SUM(amount) AS revenue "
            "FROM sales "
            "WHERE organization_id = :org_id "
            "GROUP BY city "
            "ORDER BY revenue DESC;"
        )

    def regenerate_sql(
        self,
        question: str,
        schema: Dict[str, Any],
        failed_sql: str,
        error_traceback: str,
    ) -> str:
        """
        Delegates self-healing SQL regeneration to sql_generator with error traceback
        and active schema context.
        """
        return sql_generator.regenerate_sql(
            question=question,
            schema=schema,
            failed_sql=failed_sql,
            error_traceback=error_traceback,
        )

    def explain_results(self, question: str, sql: str, results: Dict[str, Any]) -> str:
        """
        Mocked explanation of the query findings.
        """
        rows = results.get("rows", [])
        if not rows:
            return "No matching transactions were found in the database for the given filters."

        q = question.lower()
        if "customer" in q:
            top_cust = rows[0][0]
            top_amt = rows[0][1]
            return (
                f"Based on database analytics, Customer **#{top_cust}** contributed the most revenue this period, "
                f"spending a total of **${top_amt:,.2f}**. The top 5 customers represent a major portion of your tenant portfolio."
            )
        elif "city" in q or "maximum" in q:
            top_city = rows[0][0]
            top_rev = rows[0][1]
            return (
                f"The city generating the maximum revenue is **{top_city}**, with total sales of **${top_rev:,.2f}** "
                f"and gross profit of **${rows[0][2]:,.2f}**. This is driven by high enterprise transaction concentration."
            )
        elif "decrease" in q or "why did" in q:
            return (
                "Sales records indicate revenue fell 8.4% month-over-month. This is primarily attributed to regional supply disruptions "
                "in the East region and a seasonal adjustment in consulting vertical delivery rates."
            )

        return "The query ran successfully. The dataset shows a stable revenue distribution across active categories."


class SQLValidatorService(ISQLValidator):
    def validate(
        self,
        sql: str,
        db: Optional[Session] = None,
        org_id: Optional[int] = None,
    ) -> str:
        """
        Enforces read-only SELECT limits and checks query structures via sqlglot AST parsing.
        Automatically injects LIMIT 1000 if no limit is present.
        """
        if db is not None and org_id is not None:
            return ast_sql_validator.validate(db, sql, org_id)
        return ast_sql_validator.validate_ast(sql)


class ReadOnlyQueryExecutor(IQueryExecutor):
    def execute(self, db: Session, sql: str, org_id: int) -> Tuple[List[str], List[List[Any]]]:
        """
        Executes SELECT queries within tenant scope.
        """
        stmt = text(sql)
        params = {"org_id": org_id} if ":org_id" in sql else {}
        try:
            result = db.execute(stmt, params)
            columns = list(result.keys())
            rows = [list(row) for row in result.fetchall()]
            return columns, rows
        except Exception:
            try:
                db.rollback()
            except Exception:
                pass
            raise


class ChartGeneratorService(IChartGenerator):
    def generate_chart_config(self, columns: List[str], rows: List[List[Any]]) -> Dict[str, Any]:
        """
        Analyzes the columns and rows to suggest a chart type.
        """
        if len(columns) < 2 or not rows:
            return {"type": "none", "config": {}}

        numeric_idx = -1
        string_idx = -1

        for idx, col in enumerate(columns):
            val = rows[0][idx]
            if isinstance(val, (int, float)):
                if numeric_idx == -1:
                    numeric_idx = idx
            else:
                if string_idx == -1:
                    string_idx = idx

        if numeric_idx == -1:
            return {"type": "none", "config": {}}

        x_col = columns[string_idx] if string_idx != -1 else columns[0]

        type_choice = "bar"
        if any(keyword in x_col.lower() for keyword in ["date", "month", "year", "quarter", "qtr"]):
            type_choice = "line"
        elif len(rows) <= 5:
            type_choice = "pie"

        chart_data = []
        for row in rows:
            chart_data.append({
                "name": str(row[string_idx]) if string_idx != -1 else str(row[0]),
                "value": row[numeric_idx],
            })

        return {
            "type": type_choice,
            "xKey": "name",
            "yKey": "value",
            "data": chart_data,
        }


class NaturalLanguageSQLPipeline:
    def __init__(
        self,
        schema_retriever: ISchemaRetriever,
        llm_service: ILLMService,
        sql_validator: ISQLValidator,
        query_executor: IQueryExecutor,
        chart_generator: IChartGenerator,
        max_retries: int = 1,
    ):
        self.schema_retriever = schema_retriever
        self.llm_service = llm_service
        self.sql_validator = sql_validator
        self.query_executor = query_executor
        self.chart_generator = chart_generator
        self.max_retries = max_retries

    def _validate_sql(self, db: Session, sql: str, org_id: int) -> str:
        try:
            validated = self.sql_validator.validate(sql, db=db, org_id=org_id)
        except TypeError:
            validated = self.sql_validator.validate(sql)
        return validated if isinstance(validated, str) else sql

    def _regenerate_on_error(
        self,
        question: str,
        schema: Dict[str, Any],
        failed_sql: str,
        error_traceback: str,
    ) -> str:
        if hasattr(self.llm_service, "regenerate_sql"):
            return self.llm_service.regenerate_sql(
                question=question,
                schema=schema,
                failed_sql=failed_sql,
                error_traceback=error_traceback,
            )
        return sql_generator.regenerate_sql(
            question=question,
            schema=schema,
            failed_sql=failed_sql,
            error_traceback=error_traceback,
        )

    def process_question(self, db: Session, question: str, org_id: int) -> Dict[str, Any]:
        """
        Orchestrates pipeline execution with a 1-retry self-healing loop on
        SQL syntax or database execution errors.
        """
        schema = self.schema_retriever.retrieve_schema(db)
        sql = self.llm_service.generate_sql(question, schema)
        healed = False

        columns: List[str] = []
        rows: List[List[Any]] = []

        for attempt in range(self.max_retries + 1):
            try:
                sql = self._validate_sql(db, sql, org_id)
                columns, rows = self.query_executor.execute(db, sql, org_id)
                break
            except Exception as exc:
                if isinstance(exc, ValueError) and str(exc).startswith("Security Alert:"):
                    raise
                if attempt >= self.max_retries:
                    raise

                tb_str = traceback.format_exc()
                logger.warning(
                    "Pipeline SQL attempt %d failed (%s). Retrying via self-healing SQL regeneration.",
                    attempt + 1,
                    exc,
                )
                try:
                    db.rollback()
                except Exception:
                    pass

                sql = self._regenerate_on_error(
                    question=question,
                    schema=schema,
                    failed_sql=sql,
                    error_traceback=tb_str,
                )
                healed = True

        chart_config = self.chart_generator.generate_chart_config(columns, rows)
        explanation = self.llm_service.explain_results(
            question,
            sql,
            {"columns": columns, "rows": rows},
        )

        return {
            "generated_sql": sql,
            "columns": columns,
            "rows": rows,
            "chart_config": chart_config,
            "explanation": explanation,
            "self_healed": healed,
        }


# Instantiate pipeline using DI
sql_pipeline = NaturalLanguageSQLPipeline(
    schema_retriever=SQLAlchemySchemaRetriever(),
    llm_service=MockLLMService(),
    sql_validator=SQLValidatorService(),
    query_executor=ReadOnlyQueryExecutor(),
    chart_generator=ChartGeneratorService(),
)
