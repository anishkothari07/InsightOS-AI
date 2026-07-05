import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db import Base, get_db
from app.auth import create_access_token
from app.models import Organization, User
from app.services.business_advisor.recommendation_rules import recommendation_registry
from app.services.business_advisor.impact_estimator import impact_estimator
from app.services.business_advisor.action_prioritizer import prioritizer
from app.services.business_advisor.advisor_engine import advisor_engine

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
        org = Organization(id=99, name="Advisor Testing Org")
        db.add(org)
        db.commit()
        
        user = User(
            id=99,
            email="advisor_test@insightos.ai",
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
    token = create_access_token(data={"sub": "advisor_test@insightos.ai", "org_id": 99, "role": "org_admin", "user_id": 99})
    return {"Authorization": f"Bearer {token}"}

client = TestClient(app)

# 1. Test Modular Recommendation Rules
def test_recommendation_rules():
    # Acquisition Rule Trigger
    analytics_acq = {
        "kpis": {
            "Revenue": {"percentage_change": -10.0},
            "Orders": {"percentage_change": -8.0}
        }
    }
    root_cause = {"primary_cause": "Demand Reduction"}
    
    recs_acq = recommendation_registry.evaluate_rules(analytics_acq, root_cause)
    assert len(recs_acq) >= 1
    # Check that Acquisition rule matched
    acq_rec = next(r for r in recs_acq if r["category"] == "Marketing")
    assert acq_rec["title"] == "Launch targeted customer acquisition campaigns"
    
    # Cost Control Rule Trigger
    analytics_cost = {
        "kpis": {
            "Revenue": {"percentage_change": 0.5},
            "Profit": {"percentage_change": -10.0}
        }
    }
    recs_cost = recommendation_registry.evaluate_rules(analytics_cost, root_cause)
    cost_rec = next(r for r in recs_cost if r["category"] == "Finance")
    assert "cost" in cost_rec["title"].lower()

# 2. Test Impact Estimator
def test_impact_estimator():
    rec_mkt = {"category": "Marketing", "priority": "High"}
    est_mkt = impact_estimator.estimate_impact(rec_mkt)
    assert est_mkt["expected_revenue_impact"] == "+8% to +15%"
    assert est_mkt["time_to_impact"] == "45-90 days"
    assert est_mkt["confidence"] == 0.83  # 0.78 + 0.05

    rec_cs = {"category": "Customer Success", "priority": "Medium"}
    est_cs = impact_estimator.estimate_impact(rec_cs)
    assert est_cs["expected_revenue_impact"] == "+5% to +8%"
    assert est_cs["confidence"] == 0.82

# 3. Test Action Prioritizer
def test_action_prioritizer():
    recs = [
        {"title": "Low Priority Action", "priority": "Low", "confidence": 0.8, "category": "Pricing"},
        {"title": "High Priority Action", "priority": "High", "confidence": 0.9, "category": "Marketing"}
    ]
    kpis = {"Revenue": {"percentage_change": -10.0}} # 1 declining KPI
    
    ranked = prioritizer.prioritize(recs, kpis)
    assert ranked[0]["title"] == "High Priority Action"
    assert ranked[1]["title"] == "Low Priority Action"

    priority_actions = prioritizer.extract_priority_actions(ranked)
    assert len(priority_actions) == 2

# 4. Test Advisor Engine
def test_advisor_engine():
    analytics = {
        "kpis": {
            "Revenue": {"percentage_change": -8.0, "current_value": 920, "previous_value": 1000},
            "Orders": {"percentage_change": -6.0, "current_value": 94, "previous_value": 100}
        },
        "metrics": {
            "Repeat Customer Rate": 35.0
        }
    }
    root_cause = {"primary_cause": "Demand Reduction"}
    
    result = advisor_engine.generate_recommendations(analytics, root_cause)
    assert "recommendations" in result
    assert "priority_actions" in result
    assert "confidence_summary" in result
    
    recs = result["recommendations"]
    assert len(recs) >= 2  # Acquisition and Retention should trigger
    assert recs[0]["expected_revenue_impact"] is not None
    assert recs[0]["category"] in ["Marketing", "Customer Success"]

# 5. Test Advisor API Endpoint
def test_api_advisor_endpoint(auth_headers):
    payload = {
        "analytics": {
            "kpis": {
                "Revenue": {"percentage_change": 0.5, "current_value": 1005, "previous_value": 1000},
                "Profit": {"percentage_change": -12.0, "current_value": 352, "previous_value": 400}
            },
            "metrics": {}
        },
        "root_cause": {
            "primary_cause": "Cost Increase"
        }
    }

    response = client.post("/api/business-advisor/analyze", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "recommendations" in data
    assert "priority_actions" in data
    assert "confidence_summary" in data
    assert data["recommendations"][0]["category"] == "Finance"
