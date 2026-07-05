import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.db import Base, get_db
from app.auth import create_access_token

# Setup a local test MySQL database
from app.config import settings
from sqlalchemy import text

db_url = settings.DATABASE_URL
parts = db_url.rsplit("/", 1)
base_url = parts[0]
test_db_name = "test_insightos"
SQLALCHEMY_DATABASE_URL = f"{base_url}/{test_db_name}"

# Pre-create test database if it doesn't exist
temp_engine = create_engine(base_url)
with temp_engine.connect() as conn:
    conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {test_db_name}"))
temp_engine.dispose()

engine = create_engine(SQLALCHEMY_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Override database dependency in FastAPI
def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

@pytest.fixture(scope="module", autouse=True)
def setup_db():
    # Create tables
    Base.metadata.create_all(bind=engine)
    yield
    # Drop tables
    Base.metadata.drop_all(bind=engine)

client = TestClient(app)

def test_health_check():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"

def test_user_registration_and_login():
    # 1. Register a new tenant admin
    reg_payload = {
        "email": "admin@insightos.ai",
        "password": "securepassword123",
        "full_name": "Administrator",
        "role": "org_admin",
        "org_name": "InsightOS Enterprise Ltd"
    }
    response = client.post("/api/auth/register", json=reg_payload)
    assert response.status_code == 201
    user_data = response.json()
    assert user_data["email"] == "admin@insightos.ai"
    assert user_data["role"] == "org_admin"
    assert "id" in user_data

    # 2. Login with registered credentials
    login_payload = {
        "username": "admin@insightos.ai",
        "password": "securepassword123"
      }
    response = client.post("/api/auth/login", data=login_payload)
    assert response.status_code == 200
    token_data = response.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"

def test_dashboard_stats():
    # Login to acquire token
    login_payload = {
        "username": "admin@insightos.ai",
        "password": "securepassword123"
    }
    login_res = client.post("/api/auth/login", data=login_payload)
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Fetch stats
    response = client.get("/api/dashboards/stats", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "kpis" in data
    assert "revenue_trend" in data
    assert "recent_transactions" in data
    assert data["kpis"]["revenue"]["value"] > 0

def test_database_connection_tester():
    login_payload = {
        "username": "admin@insightos.ai",
        "password": "securepassword123"
    }
    login_res = client.post("/api/auth/login", data=login_payload)
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Test database connectivity mock validation
    payload = {
        "type": "postgresql",
        "connection_details": {
            "host": "localhost",
            "port": "5432",
            "username": "postgres",
            "database": "insightos"
        }
    }
    response = client.post("/api/datasources/test", json=payload, headers=headers)
    assert response.status_code == 200
    assert response.json()["success"] is True

def test_time_series_forecasting():
    login_payload = {
        "username": "admin@insightos.ai",
        "password": "securepassword123"
    }
    login_res = client.post("/api/auth/login", data=login_payload)
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Execute dynamic forecasting query
    response = client.get("/api/forecasting?metric=revenue&months=6", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["metric"] == "revenue"
    assert "prediction_data" in data
    assert len(data["prediction_data"]) == 6

def test_ai_insights_chat():
    login_payload = {
        "username": "admin@insightos.ai",
        "password": "securepassword123"
    }
    login_res = client.post("/api/auth/login", data=login_payload)
    token = login_res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # Post an analytical question
    payload = {"question": "Why did sales decrease?"}
    response = client.post("/api/insights/chat", json=payload, headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert "answer" in data
    assert "suggested_questions" in data
    assert len(data["suggested_questions"]) > 0
