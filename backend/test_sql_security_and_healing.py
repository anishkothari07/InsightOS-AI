import pytest
from unittest.mock import patch, MagicMock
from sqlalchemy import create_engine, Column, Integer, String, Float
from sqlalchemy.orm import sessionmaker, declarative_base

from app.services.ai.sql_validator import SQLValidator
from app.services.ai.query_executor import query_executor
from app.services.ai.sql_generator import sql_generator
from app.services.sql_pipeline import (
    NaturalLanguageSQLPipeline,
    SQLValidatorService,
    ReadOnlyQueryExecutor,
    ChartGeneratorService,
    ISchemaRetriever,
    ILLMService,
)

SAMPLE_SCHEMA = {
    "sales": {
        "columns": {
            "id": "INTEGER",
            "organization_id": "INTEGER",
            "amount": "FLOAT",
            "city": "VARCHAR",
            "date": "DATE",
        },
        "primary_keys": ["id"],
        "foreign_keys": [],
    },
    "users": {
        "columns": {
            "id": "INTEGER",
            "organization_id": "INTEGER",
            "email": "VARCHAR",
        },
        "primary_keys": ["id"],
        "foreign_keys": [],
    },
}


@pytest.mark.parametrize(
    "bad_sql",
    [
        "DROP TABLE sales;",
        "DELETE FROM sales WHERE id = 1;",
        "UPDATE sales SET amount = 0 WHERE id = 1;",
        "INSERT INTO sales (id, organization_id, amount) VALUES (1, 1, 100);",
        "ALTER TABLE sales ADD COLUMN hack VARCHAR(10);",
        "TRUNCATE TABLE sales;",
        "GRANT SELECT ON sales TO public;",
        "SELECT * FROM sales; DROP TABLE users;",
        "SELECT * FROM sales; SELECT * FROM users;",
        "WITH d AS (DELETE FROM sales RETURNING *) SELECT * FROM d;",
    ],
)
def test_ast_blocks_mutations_and_multistatements(bad_sql):
    validator = SQLValidator()
    with pytest.raises(ValueError) as exc:
        validator.validate_ast(bad_sql, schema=SAMPLE_SCHEMA, dialect="postgres")
    assert "Security Alert" in str(exc.value)


def test_ast_verifies_tables_and_columns():
    validator = SQLValidator()

    # Unknown table
    with pytest.raises(ValueError) as exc:
        validator.validate_ast(
            "SELECT id FROM secret_table WHERE organization_id = :org_id",
            schema=SAMPLE_SCHEMA,
            dialect="postgres",
        )
    assert "does not exist" in str(exc.value)

    # Unknown column
    with pytest.raises(ValueError) as exc:
        validator.validate_ast(
            "SELECT id, nonexistent_col FROM sales WHERE organization_id = :org_id",
            schema=SAMPLE_SCHEMA,
            dialect="postgres",
        )
    assert "does not exist" in str(exc.value)

    # Qualified unknown column
    with pytest.raises(ValueError) as exc:
        validator.validate_ast(
            "SELECT s.password_hash FROM sales s WHERE s.organization_id = :org_id",
            schema=SAMPLE_SCHEMA,
            dialect="postgres",
        )
    assert "does not exist" in str(exc.value)


def test_ast_injects_and_caps_limit_1000():
    validator = SQLValidator()

    sql_no_limit = "SELECT id, amount FROM sales WHERE organization_id = :org_id"
    out_pg = validator.validate_ast(sql_no_limit, schema=SAMPLE_SCHEMA, dialect="postgres")
    assert "LIMIT 1000" in out_pg
    assert ":org_id" in out_pg

    sql_small_limit = "SELECT id, amount FROM sales WHERE organization_id = :org_id LIMIT 25"
    out_small = validator.validate_ast(sql_small_limit, schema=SAMPLE_SCHEMA, dialect="postgres")
    assert "LIMIT 25" in out_small

    sql_huge_limit = "SELECT id, amount FROM sales WHERE organization_id = :org_id LIMIT 50000"
    out_capped = validator.validate_ast(sql_huge_limit, schema=SAMPLE_SCHEMA, dialect="postgres")
    assert "LIMIT 1000" in out_capped
    assert "50000" not in out_capped


def test_query_executor_self_healing_retry():
    Base = declarative_base()

    class SaleRow(Base):
        __tablename__ = "sales"
        id = Column(Integer, primary_key=True)
        organization_id = Column(Integer)
        amount = Column(Float)
        city = Column(String)

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    db.add(SaleRow(id=1, organization_id=10, amount=250.0, city="Bengaluru"))
    db.commit()

    from app.services.ai.schema_service import schema_service
    schema = schema_service.refresh(db)

    bad_sql = "SELECT nonexistent_column FROM sales WHERE organization_id = :org_id"
    fixed_sql = "SELECT city, amount FROM sales WHERE organization_id = :org_id"

    with patch.object(sql_generator, "regenerate_sql", return_value=fixed_sql) as mock_regen:
        res, final_sql, healed = query_executor.execute_with_retry(
            db=db,
            sql=bad_sql,
            org_id=10,
            question="Show city and amount",
            schema=schema,
            max_retries=1,
        )

    assert healed is True
    assert "LIMIT 1000" in final_sql
    assert res["row_count"] == 1
    assert res["rows"][0] == ["Bengaluru", 250.0]
    mock_regen.assert_called_once()
    # Confirm error traceback and schema were passed to regenerate_sql
    kwargs = mock_regen.call_args.kwargs
    assert kwargs["failed_sql"] == bad_sql
    assert "nonexistent_column" in kwargs["error_traceback"]
    assert "sales" in kwargs["schema"]
    db.close()


def test_sql_pipeline_self_healing_retry():
    Base = declarative_base()

    class SaleRow(Base):
        __tablename__ = "sales"
        id = Column(Integer, primary_key=True)
        organization_id = Column(Integer)
        amount = Column(Float)
        city = Column(String)

    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    SessionLocal = sessionmaker(bind=engine)
    db = SessionLocal()
    db.add(SaleRow(id=1, organization_id=7, amount=420.0, city="Mumbai"))
    db.commit()

    class DummySchemaRetriever(ISchemaRetriever):
        def retrieve_schema(self, db_sess):
            return {
                "sales": {
                    "columns": {"id": "INTEGER", "organization_id": "INTEGER", "amount": "FLOAT", "city": "VARCHAR"},
                    "primary_keys": ["id"],
                    "foreign_keys": [],
                }
            }

    class HealingLLMService(ILLMService):
        def __init__(self):
            self.regen_calls = 0

        def generate_sql(self, question, schema):
            return "SELECT bad_col FROM sales WHERE organization_id = :org_id"

        def regenerate_sql(self, question, schema, failed_sql, error_traceback):
            self.regen_calls += 1
            assert "bad_col" in error_traceback
            assert "sales" in schema
            return "SELECT city, SUM(amount) AS total FROM sales WHERE organization_id = :org_id GROUP BY city"

        def explain_results(self, question, sql, results):
            return "Mumbai generated 420.0."

    llm = HealingLLMService()
    pipeline = NaturalLanguageSQLPipeline(
        schema_retriever=DummySchemaRetriever(),
        llm_service=llm,
        sql_validator=SQLValidatorService(),
        query_executor=ReadOnlyQueryExecutor(),
        chart_generator=ChartGeneratorService(),
        max_retries=1,
    )

    out = pipeline.process_question(db, "Revenue by city", org_id=7)
    assert llm.regen_calls == 1
    assert out["self_healed"] is True
    assert "LIMIT 1000" in out["generated_sql"]
    assert out["rows"] == [["Mumbai", 420.0]]
    db.close()

