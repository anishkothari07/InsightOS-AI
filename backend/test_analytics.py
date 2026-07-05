import pytest
import pandas as pd
import numpy as np
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db import Base, get_db
from app.auth import create_access_token
from app.models import Organization, User
from app.services.analytics.data_normalizer import data_normalizer
from app.services.analytics.metrics_engine import metrics_engine, Metric, MetricsEngine
from app.services.analytics.trend_analyzer import trend_analyzer
from app.services.analytics.anomaly_detector import anomaly_detector
from app.services.analytics.kpi_engine import kpi_engine
from app.services.analytics.analytics_engine import analytics_engine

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
        org = Organization(id=99, name="Analytics Testing Org")
        db.add(org)
        db.commit()
        
        user = User(
            id=99,
            email="analytics_test@insightos.ai",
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
    token = create_access_token(data={"sub": "analytics_test@insightos.ai", "org_id": 99, "role": "org_admin", "user_id": 99})
    return {"Authorization": f"Bearer {token}"}

client = TestClient(app)

# 1. Test Data Normalizer
def test_data_normalizer():
    # Test formats: List of Dictionaries
    list_data = [
        {"date": "2026-01-01", "amount": "1000.50", "profit": 400, "customer": "CUST1"},
        {"date": "2026-01-02", "amount": None, "profit": None, "customer": None}
    ]
    df1 = data_normalizer.normalize(list_data)
    assert not df1.empty
    assert "revenue" in df1.columns
    assert "profit" in df1.columns
    assert "customer_id" in df1.columns
    assert df1.loc[0, "revenue"] == 1000.50
    assert df1.loc[1, "revenue"] == 0.0
    assert df1.loc[1, "customer_id"] == "Unknown"

    # Test formats: Columns & Rows Dict
    dict_data = {
        "columns": ["Date", "Sales", "Qty"],
        "rows": [
            ["2026-02-01", 500, 5],
            ["2026-02-02", 300, None]
        ]
    }
    df2 = data_normalizer.normalize(dict_data)
    assert not df2.empty
    assert "revenue" in df2.columns
    assert "quantity" in df2.columns
    assert df2.loc[0, "revenue"] == 500.0
    assert df2.loc[1, "quantity"] == 0.0

# 2. Test Metric Registry and Calculations
def test_metrics_engine():
    data = [
        {"date": "2026-01-01", "revenue": 1000.0, "profit": 600.0, "quantity": 10, "customer_id": "C1", "category": "Tech", "city": "Blr", "orders": 1},
        {"date": "2026-01-15", "revenue": 2000.0, "profit": 1200.0, "quantity": 20, "customer_id": "C2", "category": "Tech", "city": "Blr", "orders": 1},
        {"date": "2026-02-01", "revenue": 1500.0, "profit": 900.0, "quantity": 15, "customer_id": "C1", "category": "Office", "city": "Mum", "orders": 1}
    ]
    df = data_normalizer.normalize(data)
    
    # Default metric calculations
    res = metrics_engine.calculate_metrics(df)
    assert res["Total Revenue"] == 4500.0
    assert res["Total Profit"] == 2700.0
    assert res["Profit Margin"] == 60.0
    assert res["Average Order Value"] == 1500.0
    assert res["Average Items Per Order"] == 15.0
    assert res["Repeat Customer Rate"] == 50.0  # C1 appears twice out of 2 unique customers
    assert len(res["Top Customers"]) > 0
    assert len(res["Top Categories"]) > 0
    assert res["Month-over-Month Growth"] == -50.0  # Feb (1500) vs Jan (3000)

    # Test Custom Metric Registration
    engine_custom = MetricsEngine()
    engine_custom.register_metric("Average Revenue", "revenue", "mean")
    res_custom = engine_custom.calculate_metrics(df)
    assert res_custom["Average Revenue"] == 1500.0

# 3. Test Trend Direction and Seasonality
def test_trend_analyzer():
    # Increasing Trend
    inc_data = [{"date": f"2026-{m:02d}-01", "revenue": m * 100} for m in range(1, 6)]
    df_inc = data_normalizer.normalize(inc_data)
    res_inc = trend_analyzer.analyze_trend(df_inc)
    assert res_inc["direction"] == "Increasing"
    assert res_inc["slope"] > 0

    # Declining Trend
    dec_data = [{"date": f"2026-{m:02d}-01", "revenue": (10 - m) * 100} for m in range(1, 6)]
    df_dec = data_normalizer.normalize(dec_data)
    res_dec = trend_analyzer.analyze_trend(df_dec)
    assert res_dec["direction"] == "Declining"
    assert res_dec["slope"] < 0

    # Seasonality check (Autocorrelation)
    # Generate 15 points with a clear loop periodicity of 4
    cyclic_data = []
    for idx in range(16):
        m = idx % 4
        # Add date and value
        val = 1000 if m == 0 else (200 if m == 1 else (500 if m == 2 else 100))
        cyclic_data.append({"date": f"2026-{(idx%12)+1:02d}-01", "revenue": val})
    df_cyclic = data_normalizer.normalize(cyclic_data)
    res_cyclic = trend_analyzer.analyze_trend(df_cyclic)
    assert res_cyclic["seasonal_pattern"] is True
    assert res_cyclic["detected_lag"] == 4

# 4. Test Anomaly Detector (Z-Score outliers)
def test_anomaly_detector():
    # Create 10 data points, with one huge spike at index 5
    normal_values = [100, 110, 95, 105, 100, 1000, 90, 100, 115, 100]
    data = [{"date": f"2026-07-{d:02d}", "revenue": val} for d, val in enumerate(normal_values, start=1)]
    df = data_normalizer.normalize(data)
    
    anom_res = anomaly_detector.detect_anomalies(df, threshold=1.5)
    assert len(anom_res["revenue"]) == 1
    assert anom_res["revenue"][0]["type"] == "spike"
    assert anom_res["revenue"][0]["value"] == 1000.0

# 5. Test KPI Engine
def test_kpi_engine():
    data = [
        {"date": "2026-01-01", "revenue": 1000, "profit": 500},
        {"date": "2026-02-01", "revenue": 1200, "profit": 400}
    ]
    df = data_normalizer.normalize(data)
    kpis = kpi_engine.generate_kpis(df)
    
    # Revenue is up (1000 -> 1200, +20%)
    assert kpis["Revenue"]["current_value"] == 1200
    assert kpis["Revenue"]["previous_value"] == 1000
    assert kpis["Revenue"]["percentage_change"] == 20.0
    assert kpis["Revenue"]["trend"] == "up"
    assert kpis["Revenue"]["status"] == "Good"

    # Profit is down (500 -> 400, -20%)
    assert kpis["Profit"]["percentage_change"] == -20.0
    assert kpis["Profit"]["trend"] == "down"
    assert kpis["Profit"]["status"] == "Critical"

# 6. Test Analytics Endpoint
def test_api_analytics_endpoint(auth_headers):
    payload = [
        {"date": "2026-01-01", "amount": 1000, "profit": 500, "customer": "C1"},
        {"date": "2026-02-01", "amount": 1100, "profit": 550, "customer": "C2"}
    ]
    response = client.post("/api/analytics/analyze", json=payload, headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert "metrics" in data
    assert "kpis" in data
    assert "trends" in data
    assert "anomalies" in data
    assert data["metrics"]["Total Revenue"] == 2100.0
    assert data["kpis"]["Revenue"]["current_value"] == 1100.0
