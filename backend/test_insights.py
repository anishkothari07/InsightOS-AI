import pytest
import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db import Base, get_db
from app.auth import create_access_token
from app.models import Organization, User
from app.services.insights.prompt_builder import prompt_builder
from app.services.insights.response_validator import response_validator
from app.services.insights.insight_generator import insight_generator

# Database setup for endpoint integration testing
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
        org = Organization(id=99, name="Insights Testing Org")
        db.add(org)
        db.commit()
        
        user = User(
            id=99,
            email="insights_test@insightos.ai",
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
    token = create_access_token(data={"sub": "insights_test@insightos.ai", "org_id": 99, "role": "org_admin", "user_id": 99})
    return {"Authorization": f"Bearer {token}"}

client = TestClient(app)

# 1. Test Prompt Builder
def test_prompt_builder():
    analytics = {"kpis": {"Revenue": {"percentage_change": -10.0}}}
    root_cause = {"primary_cause": "Demand Reduction"}
    
    prompt = prompt_builder.build_prompt(analytics, root_cause)
    assert "Demand Reduction" in prompt
    assert "-10.0" in prompt
    assert "JSON" in prompt

# 2. Test Response Validator
def test_response_validator():
    analytics = {"kpis": {"Revenue": {"percentage_change": -15.5}}}
    root_cause = {"primary_cause": "Demand Reduction"}

    valid_response = {
        "summary": "Revenue dropped because of demand issues.",
        "findings": ["Revenue dropped by -15.5% in the period."],
        "risks": ["Revenue drops by -15.5% create risk."],
        "opportunities": ["Seek new sales channels."],
        "recommendations": ["Optimize operations."],
        "follow_up_questions": ["What is causing this decline?"]
    }
    # Matches -15.5% exactly
    assert response_validator.validate_response(valid_response, analytics, root_cause) is True

    # Hallucinated number check (100.2% does not exist in inputs)
    invalid_response = valid_response.copy()
    invalid_response["findings"] = ["Revenue dropped by -100.2% in the period."]
    assert response_validator.validate_response(invalid_response, analytics, root_cause) is False

    # Structure check (missing follow_up_questions)
    broken_structure = {
        "summary": "Revenue dropped because of demand issues.",
        "findings": ["Revenue dropped by -15.5% in the period."],
        "risks": ["Revenue drops by -15.5% create risk."],
        "opportunities": ["Seek new sales channels."],
        "recommendations": ["Optimize operations."]
    }
    assert response_validator.validate_response(broken_structure, analytics, root_cause) is False

# 3. Test Insight Generator and mock Gemini responses
def test_insight_generator_mock(monkeypatch):
    analytics = {
        "kpis": {
            "Revenue": {"percentage_change": -8.4, "current_value": 916000, "previous_value": 1000000}
        }
    }
    root_cause = {"primary_cause": "Pricing Pressure"}

    # Mock success calling Gemini
    def mock_post(*args, **kwargs):
        class MockResponse:
            status_code = 200
            def json(self):
                return {
                    "candidates": [{
                        "content": {
                            "parts": [{
                                "text": """```json
{
  "summary": "Revenue dropped by -8.4% due to pricing pressure.",
  "findings": ["Pricing pressure reduced average order pricing, yielding an -8.4% revenue decline."],
  "risks": ["Discount rates impact long-term margins."],
  "opportunities": ["Target high volume accounts."],
  "recommendations": ["Establish price floors."],
  "follow_up_questions": ["What segments are most price sensitive?"]
}
```"""
                            }]
                        }
                    }]
                }
        return MockResponse()

    monkeypatch.setattr(httpx, "post", mock_post)

    insights = insight_generator.generate_insights(analytics, root_cause)
    assert insights["summary"] == "Revenue dropped by -8.4% due to pricing pressure."
    assert insights["findings"][0] == "Pricing pressure reduced average order pricing, yielding an -8.4% revenue decline."

# 4. Test Error/Hallucination Fallback
def test_insight_generator_fallback(monkeypatch):
    analytics = {
        "kpis": {
            "Revenue": {"percentage_change": -8.4, "current_value": 916000, "previous_value": 1000000}
        }
    }
    root_cause = {"primary_cause": "Pricing Pressure"}

    # Mock hallucinated numbers response
    def mock_post(*args, **kwargs):
        class MockResponse:
            status_code = 200
            def json(self):
                return {
                    "candidates": [{
                        "content": {
                            "parts": [{
                                "text": """{
  "summary": "We had a -50.0% decline",
  "findings": ["Revenue dropped by -50.0%!"],
  "risks": ["Huge risk"],
  "opportunities": ["Scale sales"],
  "recommendations": ["Fire team"],
  "follow_up_questions": ["Why?"]
}"""
                            }]
                        }
                    }]
                }
        return MockResponse()

    monkeypatch.setattr(httpx, "post", mock_post)

    # Validation must reject -50.0% and return deterministic safe fallback
    insights = insight_generator.generate_insights(analytics, root_cause)
    # Checks if values match our safe deterministic fallback values
    assert "-8.4" in insights["summary"]
    assert "Pricing Pressure" in insights["summary"]

# 5. Test Endpoint Insights Wrapper
def test_api_insights_endpoint(auth_headers, monkeypatch):
    # Setup mock
    def mock_post(*args, **kwargs):
        class MockResponse:
            status_code = 200
            def json(self):
                return {
                    "candidates": [{
                        "content": {
                            "parts": [{
                                "text": """{
  "summary": "All indicators stable. MoM Revenue grew by 4.2%.",
  "findings": ["Sales expanded by 4.2%."],
  "risks": ["No active risks."],
  "opportunities": ["Upsell contract options."],
  "recommendations": ["Upsell high contract value buyers."],
  "follow_up_questions": ["What products drive this growth?"]
}"""
                            }]
                        }
                    }]
                }
        return MockResponse()

    monkeypatch.setattr(httpx, "post", mock_post)

    payload = {
        "analytics": {
            "kpis": {
                "Revenue": {"percentage_change": 4.2}
            }
        },
        "root_cause": {
            "primary_cause": "Unclassified Variation"
        }
    }

    response = client.post("/api/insights/generate", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "summary" in data
    assert "findings" in data
    assert "4.2" in data["summary"]
