from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

# ----------------- Auth & Token Schemas -----------------
class Token(BaseModel):
    access_token: str
    token_type: str
    refresh_token: Optional[str] = None

class TokenData(BaseModel):
    email: Optional[str] = None
    role: Optional[str] = None
    org_id: Optional[int] = None
    user_id: Optional[int] = None

# ----------------- Organization Schemas -----------------
class OrganizationBase(BaseModel):
    name: str
    domain: Optional[str] = None
    branding_config: Optional[Dict[str, Any]] = None

class OrganizationCreate(OrganizationBase):
    pass

class OrganizationUpdate(BaseModel):
    name: Optional[str] = None
    domain: Optional[str] = None
    branding_config: Optional[Dict[str, Any]] = None

class OrganizationResponse(OrganizationBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- User Schemas -----------------
class UserBase(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    role: str = "viewer"  # super_admin, org_admin, analyst, viewer
    is_active: bool = True

class UserCreate(UserBase):
    password: str
    org_name: Optional[str] = None  # Used for new tenant registration

class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None

class UserResponse(UserBase):
    id: int
    organization_id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Data Connection Schemas -----------------
class DataSourceBase(BaseModel):
    name: str
    type: str  # postgresql, mysql, sqlserver, excel, csv
    connection_details: Dict[str, Any]

class DataSourceCreate(DataSourceBase):
    pass

class DataSourceUpdate(BaseModel):
    name: Optional[str] = None
    type: Optional[str] = None
    connection_details: Optional[Dict[str, Any]] = None
    status: Optional[str] = None

class DataSourceResponse(DataSourceBase):
    id: int
    organization_id: int
    status: str
    last_sync: datetime
    created_at: datetime

    class Config:
        from_attributes = True

class ConnectionTestRequest(BaseModel):
    type: str
    connection_details: Dict[str, Any]

class ConnectionTestResponse(BaseModel):
    success: bool
    message: str

# ----------------- Dashboard Schemas -----------------
class DashboardBase(BaseModel):
    name: str
    config_json: Optional[Dict[str, Any]] = None

class DashboardCreate(DashboardBase):
    pass

class DashboardResponse(DashboardBase):
    id: int
    organization_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

# ----------------- Report Schemas -----------------
class ReportBase(BaseModel):
    name: str
    type: str  # daily, weekly, monthly, executive
    schedule: Optional[str] = None

class ReportCreate(ReportBase):
    pass

class ReportResponse(ReportBase):
    id: int
    organization_id: int
    created_by: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ReportScheduleRequest(BaseModel):
    name: str
    type: str
    schedule: str

# ----------------- Alert Schemas -----------------
class AlertBase(BaseModel):
    name: str
    metric: str
    condition: str  # greater_than, less_than, anomaly
    threshold: Optional[float] = None
    is_active: bool = True

class AlertCreate(AlertBase):
    pass

class AlertResponse(AlertBase):
    id: int
    organization_id: int
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- Forecasting Schemas -----------------
class ForecastResponse(BaseModel):
    id: int
    organization_id: int
    metric: str
    historical_data: List[Dict[str, Any]]
    prediction_data: List[Dict[str, Any]]
    confidence_score: float
    model_type: Optional[str] = "Prophet"
    mape: Optional[float] = None
    wape: Optional[float] = None
    rmse: Optional[float] = None
    r_squared: Optional[float] = None
    baseline_mape: Optional[float] = None
    baseline_wape: Optional[float] = None
    backtest_summary: Optional[Dict[str, Any]] = None
    confidence_intervals: Optional[Dict[str, Any]] = None
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- AI Insight & Chat Schemas -----------------
class StructuredAnalyticsRequest(BaseModel):
    kpis: Dict[str, Any]
    filters: Optional[Dict[str, Any]] = None

class InsightHistoryCreate(BaseModel):
    question: str

class InsightHistoryResponse(BaseModel):
    id: int
    organization_id: int
    user_id: int
    question: str
    answer: str
    is_bookmarked: bool
    created_at: datetime

    class Config:
        from_attributes = True

class AIChatResponse(BaseModel):
    answer: str
    suggested_questions: List[str]
    insight_cards: Optional[List[Dict[str, Any]]] = None

# ----------------- Audit Log Schemas -----------------
class AuditLogResponse(BaseModel):
    id: int
    organization_id: int
    user_id: int
    user_email: str
    user_name: str
    action: str
    ip_address: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

# ----------------- AI Data Analyst Schemas -----------------
class AnalystChatSessionCreate(BaseModel):
    title: str

class AnalystChatSessionResponse(BaseModel):
    id: int
    organization_id: int
    user_id: int
    title: str
    created_at: datetime

    class Config:
        from_attributes = True

class AnalystChatMessageResponse(BaseModel):
    id: int
    session_id: int
    role: str
    content: str
    generated_sql: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class AnalystChatRequest(BaseModel):
    session_id: int
    question: str

class QueryExecuteRequest(BaseModel):
    sql: str

class QueryExecuteResponse(BaseModel):
    columns: List[str]
    rows: List[List[Any]]
    row_count: int
    chart_recommendation: Optional[Dict[str, Any]] = None

# ----------------- Root Cause Analysis Schemas -----------------
class RootCauseNode(BaseModel):
    name: str
    value: float
    percentage_change: float
    status: str  # healthy, warning, critical
    children: Optional[List['RootCauseNode']] = None

# ----------------- Business Advisor Schemas -----------------
class RecommendationCard(BaseModel):
    id: int
    recommendation: str
    expected_impact: str
    confidence: float
    priority: str  # high, medium, low
    business_area: str
    suggested_actions: List[str]

