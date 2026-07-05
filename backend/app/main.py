from fastapi import FastAPI, Depends, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
import logging
from typing import Optional

from app.config import settings
from app.db import engine, Base, get_db
# Import models to register them with Base
from app import models
from app.schemas import UserCreate, UserResponse, Token
from app.auth import get_current_user
from app.routers import (
    auth, 
    users, 
    organizations, 
    datasources, 
    dashboards, 
    reports, 
    alerts, 
    forecasting, 
    insights,
    audit_logs,
    benchmarks,
    data_analyst,
    root_cause,
    business_advisor,
    ai_agent,
    analytics_router
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize database tables
from sqlalchemy import text

try:
    logger.info("Initializing database tables...")
    try:
        with engine.connect() as conn:
            db_name = conn.execute(text("SELECT DATABASE();")).scalar()
            print("Connected to MySQL successfully", flush=True)
            print(f"Current Database : {db_name}", flush=True)
    except Exception as conn_err:
        error_msg = (
            f"Host: {settings.DB_HOST}\n"
            f"Port: {settings.DB_PORT}\n"
            f"Database: {settings.DB_NAME}\n"
            f"Error Message: {str(conn_err)}"
        )
        raise RuntimeError(f"Database connection failed!\n{error_msg}") from conn_err

    Base.metadata.create_all(bind=engine)
    print("Total Tables Created", flush=True)
    for table_name in Base.metadata.tables.keys():
        print(table_name, flush=True)
        
except Exception as e:
    logger.error(f"Error during database initialization: {str(e)}")
    raise

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="InsightOS AI Backend Services - High Performance BI Platform Core",
    version="1.0.0"
)

from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from jose import jwt, JWTError
from app.context import tenant_context, user_context

class TenantMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        auth_header = request.headers.get("Authorization")
        tenant_id = None
        user_role = None
        
        if auth_header and auth_header.startswith("Bearer "):
            token = auth_header.split(" ")[1]
            try:
                payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
                tenant_id = payload.get("org_id")
                user_role = payload.get("role")
            except JWTError:
                pass
                
        token_t = tenant_context.set(tenant_id)
        token_u = user_context.set(user_role)
        try:
            response = await call_next(request)
            return response
        finally:
            tenant_context.reset(token_t)
            user_context.reset(token_u)

app.add_middleware(TenantMiddleware)

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Route registration
app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(users.router, prefix=settings.API_V1_STR)
app.include_router(organizations.router, prefix=settings.API_V1_STR)
app.include_router(datasources.router, prefix=settings.API_V1_STR)
app.include_router(dashboards.router, prefix=settings.API_V1_STR)
app.include_router(reports.router, prefix=settings.API_V1_STR)
app.include_router(alerts.router, prefix=settings.API_V1_STR)
app.include_router(forecasting.router, prefix=settings.API_V1_STR)
app.include_router(insights.router, prefix=settings.API_V1_STR)
app.include_router(audit_logs.router, prefix=settings.API_V1_STR)
app.include_router(benchmarks.router, prefix=settings.API_V1_STR)
app.include_router(data_analyst.router, prefix=settings.API_V1_STR)
app.include_router(root_cause.router, prefix=settings.API_V1_STR)
app.include_router(business_advisor.router, prefix=settings.API_V1_STR)
app.include_router(ai_agent.router, prefix=settings.API_V1_STR)
app.include_router(analytics_router.router, prefix=settings.API_V1_STR)

# Direct Endpoint Aliases as requested by API requirements
@app.post("/api/login", response_model=Token, tags=["root"])
def api_login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    """Exposes /login directly under /api"""
    return auth.login(form_data, db)

@app.post("/api/register", response_model=UserResponse, tags=["root"])
def api_register(user_in: UserCreate, db: Session = Depends(get_db)):
    """Exposes /register directly under /api"""
    return auth.register(user_in, db)

@app.get("/api/dashboard", tags=["root"])
def api_dashboard(
    start_date: Optional[str] = Query(None),
    end_date: Optional[str] = Query(None),
    region: Optional[str] = Query(None),
    category: Optional[str] = Query(None),
    current_user: models.User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Exposes /dashboard directly under /api"""
    return dashboards.get_stats(start_date, end_date, region, category, current_user, db)

@app.get("/api/health", tags=["root"])
def api_health(db: Session = Depends(get_db)):
    db_status = "disconnected"
    try:
        db.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        logger.error(f"Health check DB error: {str(e)}")
        db_status = "disconnected"

    redis_status = "disconnected"
    try:
        from app.services.cache_service import cache_service
        if cache_service.client and cache_service.client.ping():
            redis_status = "connected"
    except Exception as e:
        logger.error(f"Health check Redis error: {str(e)}")
        redis_status = "disconnected"

    status = "healthy" if db_status == "connected" and redis_status == "connected" else "unhealthy"
    
    return {
        "database": db_status,
        "redis": redis_status,
        "status": status
    }

@app.get("/")
def health_check():
    """
    Service health check endpoint.
    """
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "database": engine.name,
        "timestamp": logging.time.strftime('%Y-%m-%d %H:%M:%S')
    }
