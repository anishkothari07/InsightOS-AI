import pytest
import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db import Base, get_db
from app.auth import create_access_token
from app.models import Organization, User
from app.services.orchestrator import ai_orchestrator

from app.services.ai.sql_generator import sql_generator
from app.services.ai.sql_validator import sql_validator
from app.services.ai.query_executor import query_executor

# Database setup for endpoints testing
from sqlalchemy import text
from app.config import settings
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
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    
    # Seed user if missing
    user = db.query(User).filter(User.id == 99).first()
    if not user:
        org = Organization(id=99, name="Sprint6 Testing Org")
        db.add(org)
        db.commit()
        
        user = User(
            id=99,
            email="sprint6_test@insightos.ai",
            hashed_password="hashed_password",
            role="org_admin",
            organization_id=99
        )
        db.add(user)
        db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)

@pytest.fixture
def auth_headers():
    token = create_access_token(data={"sub": "sprint6_test@insightos.ai", "org_id": 99, "role": "org_admin", "user_id": 99})
    return {"Authorization": f"Bearer {token}"}

client = TestClient(app)

# 1. Test full orchestrator call and timing records
def test_ai_orchestrator_timings(monkeypatch):
    # Mock SQL Gen & Execution calls
    def mock_generate_sql(*args):
        return "SELECT date, amount AS revenue, profit, quantity, customer_id, id AS orders FROM sales;"
    monkeypatch.setattr(sql_generator, "generate_sql", mock_generate_sql)

    def mock_validate(*args):
        return True
    monkeypatch.setattr(sql_validator, "validate", mock_validate)

    def mock_execute(*args):
        return {
            "columns": ["date", "revenue", "profit", "quantity", "customer_id", "orders"],
            "rows": [
                ["2026-01-01", 1000.0, 500.0, 10, "C1", 1],
                ["2026-02-01", 500.0, 200.0, 5, "C2", 2]
            ],
            "execution_time": 0.05
        }
    monkeypatch.setattr(query_executor, "execute", mock_execute)

    # Mock Gemini post to keep tests deterministic without LLM calls
    def mock_post(*args, **kwargs):
        class MockResponse:
            status_code = 200
            def json(self):
                return {
                    "candidates": [{
                        "content": {
                            "parts": [{
                                "text": """{
  "summary": "Revenue dropped by -50.0% MoM.",
  "findings": ["Revenue dropped by -50.0%."],
  "risks": ["Revenue risk."],
  "opportunities": ["Acquisition plays."],
  "recommendations": ["Optimize bundles."],
  "follow_up_questions": ["Why?"]
}"""
                            }]
                        }
                    }]
                }
        return MockResponse()
    monkeypatch.setattr(httpx, "post", mock_post)

    db = TestingSessionLocal()
    user = db.query(User).filter(User.id == 99).first()

    res = ai_orchestrator.run_analysis("why did sales drop?", db, user)
    db.close()

    assert "generated_sql" in res
    assert "timings" in res
    assert "sql_generation" in res["timings"]
    assert "query_execution" in res["timings"]
    assert "analytics" in res["timings"]
    assert "root_cause" in res["timings"]
    assert "insights" in res["timings"]
    assert "business_advisor" in res["timings"]
    assert res["timings"]["total"] > 0.0

# 2. Test Combined Endpoint analyze wrapper
def test_api_orchestrator_endpoint(auth_headers, monkeypatch):
    # Mock SQL Gen, Validation, Execution, and Gemini post
    def mock_generate_sql(*args):
        return "SELECT date, amount AS revenue, profit, quantity, customer_id, id AS orders FROM sales;"
    monkeypatch.setattr(sql_generator, "generate_sql", mock_generate_sql)

    def mock_validate(*args):
        return True
    monkeypatch.setattr(sql_validator, "validate", mock_validate)

    def mock_execute(*args):
        return {
            "columns": ["date", "revenue", "profit", "quantity", "customer_id", "orders"],
            "rows": [
                ["2026-01-01", 1000.0, 500.0, 10, "C1", 1],
                ["2026-02-01", 500.0, 200.0, 5, "C2", 2]
            ],
            "execution_time": 0.05
        }
    monkeypatch.setattr(query_executor, "execute", mock_execute)

    def mock_post(*args, **kwargs):
        class MockResponse:
            status_code = 200
            def json(self):
                return {
                    "candidates": [{
                        "content": {
                            "parts": [{
                                "text": """{
  "summary": "Revenue dropped by -50.0% MoM.",
  "findings": ["Revenue dropped by -50.0%."],
  "risks": ["Revenue risk."],
  "opportunities": ["Acquisition plays."],
  "recommendations": ["Optimize bundles."],
  "follow_up_questions": ["Why?"]
}"""
                            }]
                        }
                    }]
                }
        return MockResponse()
    monkeypatch.setattr(httpx, "post", mock_post)

    payload = {"question": "why did sales drop?"}
    response = client.post("/api/ai/analyze", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "question" in data
    assert "generated_sql" in data
    assert "timings" in data
    assert "analytics" in data
    assert "root_cause" in data
    assert "insights" in data
    assert "recommendations" in data
