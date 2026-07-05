import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db import Base, get_db
from app.auth import create_access_token
from app.models import Organization, User
from app.services.root_cause.dependency_graph import dependency_graph
from app.services.root_cause.contributing_factors import contributing_factors_calculator
from app.services.root_cause.explanation_builder import explanation_builder
from app.services.root_cause.rules import (
    DemandReductionRule,
    PricingChangeRule,
    CostIncreaseRule,
    RetentionIssueRule,
    InventoryIssueRule,
    MarketingIssueRule
)
from app.services.root_cause.root_cause_engine import root_cause_engine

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
        org = Organization(id=99, name="Root Cause Testing Org")
        db.add(org)
        db.commit()
        
        user = User(
            id=99,
            email="rc_test@insightos.ai",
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
    token = create_access_token(data={"sub": "rc_test@insightos.ai", "org_id": 99, "role": "org_admin", "user_id": 99})
    return {"Authorization": f"Bearer {token}"}

client = TestClient(app)

# 1. Test Dependency Graph
def test_dependency_graph():
    deps = dependency_graph.get_dependencies("Revenue")
    assert "Orders" in deps
    assert "Average Order Value" in deps

    descendants = dependency_graph.get_all_descendants("Revenue")
    assert "Orders" in descendants
    assert "Customers" in descendants
    assert "New Customers" in descendants

# 2. Test Contributing Factors Calculator
def test_contributing_factors():
    # Setup test input
    kpis = {
        "Revenue": {"percentage_change": -12.0, "current_value": 880, "previous_value": 1000},
        "Orders": {"percentage_change": -8.0, "current_value": 92, "previous_value": 100},
        "Customers": {"percentage_change": -5.0, "current_value": 95, "previous_value": 100}
    }
    metrics = {
        "Repeat Customer Rate": 35.0,
        "New Customers": 15,
        "Total Customers": 50
    }
    
    res = contributing_factors_calculator.calculate_contributions(kpis, metrics)
    
    # Revenue Contributors
    rev_contr = res["Revenue"]["Contributors"]
    # Verify contribution percentages sum to 100%
    assert sum(c["Contribution"] for c in rev_contr) == pytest.approx(100.0)
    
    # Find orders contributor
    ord_c = next(c for c in rev_contr if c["metric"] == "Orders")
    assert ord_c["percentage_change"] == -8.0
    assert ord_c["Contribution"] > 0

# 3. Test Business Rules Evaluation
def test_rules_evaluation():
    kpis_demand = {
        "Revenue": {"percentage_change": -10.0},
        "Orders": {"percentage_change": -5.0}
    }
    metrics = {
        "Repeat Customer Rate": 55.0,
        "New Customers": 20
    }
    
    # Test Demand Reduction
    rule_demand = DemandReductionRule()
    res_demand = rule_demand.evaluate(kpis_demand, metrics)
    assert res_demand is not None
    assert res_demand["rule_name"] == "Demand Reduction"
    assert res_demand["confidence"] > 0
    
    # Test Cost Increase (Revenue stable, profit drops)
    kpis_cost = {
        "Revenue": {"percentage_change": 0.5},
        "Profit": {"percentage_change": -10.0}
    }
    rule_cost = CostIncreaseRule()
    res_cost = rule_cost.evaluate(kpis_cost, metrics)
    assert res_cost is not None
    assert res_cost["rule_name"] == "Cost Increase"
    
    # Test Pricing Change (Revenue drops, profit stable)
    kpis_price = {
        "Revenue": {"percentage_change": -8.0},
        "Profit": {"percentage_change": 0.2}
    }
    rule_price = PricingChangeRule()
    res_price = rule_price.evaluate(kpis_price, metrics)
    assert res_price is not None
    assert res_price["rule_name"] == "Pricing Change"
    
    # Test Retention Issue (Customers drop, low repeat rate)
    kpis_ret = {
        "Customers": {"percentage_change": -6.0}
    }
    metrics_ret = {
        "Repeat Customer Rate": 25.0
    }
    rule_ret = RetentionIssueRule()
    res_ret = rule_ret.evaluate(kpis_ret, metrics_ret)
    assert res_ret is not None
    assert res_ret["rule_name"] == "Retention Issue"

# 4. Test Orchestrated Root Cause Engine
def test_root_cause_engine():
    analytics_data = {
        "kpis": {
            "Revenue": {"percentage_change": -15.0, "current_value": 850, "previous_value": 1000},
            "Orders": {"percentage_change": -10.0, "current_value": 90, "previous_value": 100},
            "Customers": {"percentage_change": -5.0, "current_value": 95, "previous_value": 100}
        },
        "metrics": {
            "Repeat Customer Rate": 30.0,
            "New Customers": 10,
            "Total Customers": 40
        },
        "anomalies": {
            "revenue": [{"type": "drop", "period": "2026-06", "value": 850}]
        }
    }
    
    res = root_cause_engine.analyze_root_cause(analytics_data)
    assert res["primary_cause"] == "Demand Reduction"
    assert "explanation" in res
    assert "Executive Summary" in res["explanation"]
    assert "Root Cause" in res["explanation"]
    assert len(res["affected_metrics"]) == 3
    assert res["confidence"] > 0.6  # Boosted by anomaly

# 5. Test Endpoint Analyze Wrapper
def test_api_root_cause_endpoint(auth_headers):
    payload = {
        "kpis": {
            "Revenue": {"percentage_change": 0.5, "current_value": 1005, "previous_value": 1000},
            "Profit": {"percentage_change": -12.0, "current_value": 352, "previous_value": 400}
        },
        "metrics": {
            "Repeat Customer Rate": 60.0
        },
        "anomalies": {}
    }
    
    response = client.post("/api/root-cause/analyze", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["primary_cause"] == "Cost Increase"
    assert "explanation" in data
    assert len(data["affected_metrics"]) == 1
    assert data["affected_metrics"][0]["metric"] == "Profit"
