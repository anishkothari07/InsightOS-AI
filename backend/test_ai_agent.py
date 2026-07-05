import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from unittest.mock import patch, MagicMock

from app.main import app
from app.db import Base, get_db
from app.auth import create_access_token
from app.config import settings
from app.models import Organization, User, AnalystChatSession, AnalystChatMessage
from app.services.ai.schema_service import schema_service
from app.services.ai.sql_generator import sql_generator
from app.services.ai.sql_validator import sql_validator
from app.services.ai.query_executor import query_executor
from app.services.ai.chart_selector import chart_selector
from app.services.ai.insight_generator import insight_generator
from app.services.ai.gemini_client import gemini_client

# Setup isolated test database scope
from sqlalchemy import text
db_url = settings.DATABASE_URL
parts = db_url.rsplit("/", 1)
base_url = parts[0]
test_db_name = "test_insightos"
SQLALCHEMY_DATABASE_URL = f"{base_url}/{test_db_name}"

temp_engine = create_engine(base_url)
with temp_engine.connect() as conn:
    conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {test_db_name}"))
temp_engine.dispose()

engine = create_engine(SQLALCHEMY_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    # Setup tables
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    # Seed a test organization and user
    org = Organization(id=99, name="AI Testing Org")
    db.add(org)
    db.commit()
    
    user = User(
        id=99,
        email="ai_test@insightos.ai",
        hashed_password="hashed_password",
        role="org_admin",
        organization_id=99
    )
    db.add(user)
    db.commit()
    db.close()
    
    yield
    
    # Drop tables
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def auth_headers():
    token = create_access_token(data={"sub": "ai_test@insightos.ai", "org_id": 99, "role": "org_admin", "user_id": 99})
    return {"Authorization": f"Bearer {token}"}

client = TestClient(app)

# 1. Test Schema Discovery Service
def test_schema_loading():
    db = TestingSessionLocal()
    try:
        schema = schema_service.refresh(db)
        assert len(schema) > 0
        assert "users" in schema
        assert "organizations" in schema
        assert "columns" in schema["users"]
        assert "primary_keys" in schema["users"]
        assert "id" in schema["users"]["columns"]
    finally:
        db.close()

# 2. Test SQL Generation with Gemini API
@patch("app.services.ai.gemini_client.GeminiClient.generate_text")
def test_sql_generation(mock_generate):
    mock_generate.return_value = "SELECT * FROM sales WHERE organization_id = :org_id;"
    
    schema = {
        "sales": {
            "columns": {"id": "INTEGER", "organization_id": "INTEGER", "amount": "FLOAT"},
            "primary_keys": ["id"],
            "foreign_keys": []
        }
    }
    
    sql = sql_generator.generate_sql("Show all sales", schema)
    assert "SELECT" in sql
    assert ":org_id" in sql
    mock_generate.assert_called_once()

# 3. Test SQL Validator and Injection Prevention
def test_sql_validator_and_safety():
    db = TestingSessionLocal()
    try:
        # Valid select statement
        valid_sql = "SELECT id, email FROM users WHERE organization_id = :org_id;"
        sql_validator.validate(db, valid_sql, 99) # Should pass without raising error
        
        # Mutating statement (should raise error)
        invalid_sql = "DELETE FROM users WHERE id = 1;"
        with pytest.raises(ValueError) as exc:
            sql_validator.validate(db, invalid_sql, 99)
        assert "Only SELECT and WITH statements are permitted" in str(exc.value)
        
        # Dangerous DROP keyword injection (should raise error)
        dangerous_sql = "SELECT * FROM users; DROP TABLE sales;"
        with pytest.raises(ValueError) as exc:
            sql_validator.validate(db, dangerous_sql, 99)
        assert "contains forbidden database operation" in str(exc.value) or "Only SELECT and WITH" in str(exc.value)
        
        # Non-existent table validation
        nonexistent_sql = "SELECT * FROM nonexistent_table WHERE organization_id = :org_id;"
        with pytest.raises(ValueError) as exc:
            sql_validator.validate(db, nonexistent_sql, 99)
        assert "Database Validation Error" in str(exc.value) or "does not reference any valid tables" in str(exc.value)
    finally:
        db.close()

# 4. Test Conversation Memory and follow-ups
@patch("app.services.ai.gemini_client.GeminiClient.generate_text")
def test_conversation_memory(mock_generate):
    db = TestingSessionLocal()
    try:
        # Create a mock session
        session = AnalystChatSession(organization_id=99, user_id=99, title="Memory Test Session")
        db.add(session)
        db.commit()
        db.refresh(session)
        
        # Add a past user question and assistant answer
        msg1 = AnalystChatMessage(session_id=session.id, role="user", content="Show revenue by month.")
        msg2 = AnalystChatMessage(session_id=session.id, role="assistant", content="Summary results...", generated_sql="SELECT DATE_FORMAT(date, '%Y-%m') AS month, SUM(amount) FROM sales GROUP BY month;")
        db.add_all([msg1, msg2])
        db.commit()
        
        # Check that follow-up request carries session history
        mock_generate.return_value = "SELECT SUM(amount) FROM sales WHERE city = 'Bangalore' AND organization_id = :org_id;"
        
        headers = {"Authorization": f"Bearer {create_access_token(data={'sub': 'ai_test@insightos.ai', 'org_id': 99, 'role': 'org_admin', 'user_id': 99})}"}
        payload = {
            "question": "Only for Bangalore.",
            "session_id": session.id
        }
        
        response = client.post("/api/ai/query", json=payload, headers=headers)
        assert response.status_code == 200
        data = response.json()
        assert data["session_id"] == session.id
        
        # Verify history text was formatted and passed down to LLM call
        call_arg = mock_generate.call_args_list[0][0][0]
        assert "Show revenue by month." in call_arg
        assert "SELECT DATE_FORMAT(date, '%Y-%m')" in call_arg
        assert "Only for Bangalore." in call_arg
        
    finally:
        db.close()

# 5. Full REST API Endpoint test
@patch("app.services.ai.gemini_client.GeminiClient.generate_text")
def test_full_ai_query_flow(mock_generate, auth_headers):
    # Mock Gemini behavior for sql generator and insight generator
    # The first call is for SQL query generation, the second call is for Insight generation
    mock_generate.side_effect = [
        "SELECT id, email FROM users WHERE organization_id = :org_id;",  # SQL generator output
        "### Executive Summary\nSummary info\n### Key Findings\n- Found test user\n### Business Insights\n- Insights here" # Insight generator output
    ]
    
    payload = {
        "question": "Give me user details"
    }
    
    response = client.post("/api/ai/query", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["question"] == "Give me user details"
    assert "users" in data["sql"]
    assert len(data["data"]) == 1
    assert data["data"][0]["email"] == "ai_test@insightos.ai"
    assert "insights" in data
    assert "Executive Summary" in data["insights"]
    assert "chart" in data
    assert data["chart"]["type"] == "Table"
