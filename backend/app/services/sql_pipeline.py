from abc import ABC, abstractmethod
from typing import Dict, Any, List, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import text, inspect
import re
from app.models import Sale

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
    def validate(self, sql: str) -> None:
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
        inspector = inspect(db.bind)
        schema_info = {}
        for table_name in inspector.get_table_names():
            columns = inspector.get_columns(table_name)
            schema_info[table_name] = [
                {"name": col["name"], "type": str(col["type"])}
                for col in columns
            ]
        return schema_info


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
        
        # Fallback explanation
        return "The query ran successfully. The dataset shows a stable revenue distribution across active categories."


class SQLValidatorService(ISQLValidator):
    def validate(self, sql: str) -> None:
        """
        Enforces read-only SELECT limits and checks query structures.
        Rejects DROP, DELETE, UPDATE, ALTER, TRUNCATE, CREATE.
        """
        clean_sql = re.sub(r'--.*$', '', sql, flags=re.MULTILINE) # Strip comments
        clean_sql = re.sub(r'/\*.*?\*/', '', clean_sql, flags=re.DOTALL) # Strip multi-line comments
        
        # Check forbidden keywords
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
                raise ValueError(f"Security Alert: SQL query contains forbidden mutation operation matching '{pattern.strip(r'')}'")
                
        # Enforce that query starts with SELECT (ignoring whitespace/parentheses)
        if not re.match(r"^\s*\(?\s*select\b", clean_sql, re.IGNORECASE):
            raise ValueError("Security Alert: Only SELECT queries are permitted for execution.")


class ReadOnlyQueryExecutor(IQueryExecutor):
    def execute(self, db: Session, sql: str, org_id: int) -> Tuple[List[str], List[List[Any]]]:
        """
        Executes SELECT queries within tenant scope.
        Note: We bind organization_id as a parameter to ensure security isolation.
        """
        # Ensure we always pass the org_id parameter to prevent cross-tenant queries if the query references it
        stmt = text(sql)
        params = {"org_id": org_id}
        
        # Execute query
        result = db.execute(stmt, params)
        columns = list(result.keys())
        rows = [list(row) for row in result.fetchall()]
        return columns, rows


class ChartGeneratorService(IChartGenerator):
    def generate_chart_config(self, columns: List[str], rows: List[List[Any]]) -> Dict[str, Any]:
        """
        Analyzes the columns and rows to suggest a chart type.
        """
        if len(columns) < 2 or not rows:
            return {"type": "none", "config": {}}
            
        # Determine numeric column indexes
        numeric_idx = -1
        string_idx = -1
        
        for idx, col in enumerate(columns):
            # Check type of first row item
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
        y_col = columns[numeric_idx]
        
        # If there's a date or month column, use line chart
        type_choice = "bar"
        if any(keyword in x_col.lower() for keyword in ["date", "month", "year", "quarter", "qtr"]):
            type_choice = "line"
        elif len(rows) <= 5:
            type_choice = "pie"
            
        # Structure payload
        chart_data = []
        for row in rows:
            chart_data.append({
                "name": str(row[string_idx]) if string_idx != -1 else str(row[0]),
                "value": row[numeric_idx]
            })
            
        return {
            "type": type_choice,
            "xKey": "name",
            "yKey": "value",
            "data": chart_data
        }


class NaturalLanguageSQLPipeline:
    def __init__(
        self,
        schema_retriever: ISchemaRetriever,
        llm_service: ILLMService,
        sql_validator: ISQLValidator,
        query_executor: IQueryExecutor,
        chart_generator: IChartGenerator
    ):
        self.schema_retriever = schema_retriever
        self.llm_service = llm_service
        self.sql_validator = sql_validator
        self.query_executor = query_executor
        self.chart_generator = chart_generator

    def process_question(self, db: Session, question: str, org_id: int) -> Dict[str, Any]:
        """
        Orchestrates pipeline execution.
        """
        schema = self.schema_retriever.retrieve_schema(db)
        sql = self.llm_service.generate_sql(question, schema)
        
        # Validate query
        self.sql_validator.validate(sql)
        
        # Execute query
        columns, rows = self.query_executor.execute(db, sql, org_id)
        
        # Generate chart configuration
        chart_config = self.chart_generator.generate_chart_config(columns, rows)
        
        # Explain business impact
        explanation = self.llm_service.explain_results(question, sql, {
            "columns": columns,
            "rows": rows
        })
        
        return {
            "generated_sql": sql,
            "columns": columns,
            "rows": rows,
            "chart_config": chart_config,
            "explanation": explanation
        }

# Instantiate pipeline using DI
sql_pipeline = NaturalLanguageSQLPipeline(
    schema_retriever=SQLAlchemySchemaRetriever(),
    llm_service=MockLLMService(),
    sql_validator=SQLValidatorService(),
    query_executor=ReadOnlyQueryExecutor(),
    chart_generator=ChartGeneratorService()
)
