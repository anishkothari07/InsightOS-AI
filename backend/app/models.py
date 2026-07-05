from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, Text, JSON, Float, event, DDL, Index, UniqueConstraint
from sqlalchemy.orm import relationship
from datetime import datetime
from app.db import Base
from app.config import settings
from sqlalchemy.ext.hybrid import hybrid_property

class Organization(Base):
    __tablename__ = "organizations"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    domain = Column(String(255), unique=True, index=True, nullable=True)
    branding_config = Column(JSON, default=dict)  # Stores custom colors, logo urls, etc.
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    users = relationship("User", back_populates="organization", cascade="all, delete-orphan")
    datasources = relationship("DataSource", back_populates="organization", cascade="all, delete-orphan")
    dashboards = relationship("Dashboard", back_populates="organization", cascade="all, delete-orphan")
    reports = relationship("Report", back_populates="organization", cascade="all, delete-orphan")
    alerts = relationship("Alert", back_populates="organization", cascade="all, delete-orphan")
    forecasts = relationship("Forecast", back_populates="organization", cascade="all, delete-orphan")
    insights = relationship("InsightHistory", back_populates="organization", cascade="all, delete-orphan")
    monthly_sales_summaries = relationship("MonthlySalesSummary", back_populates="organization", cascade="all, delete-orphan")
    city_sales_summaries = relationship("CitySalesSummary", back_populates="organization", cascade="all, delete-orphan")
    dashboard_total_sales = relationship("DashboardTotalSales", back_populates="organization", uselist=False, cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="organization", cascade="all, delete-orphan")
    analyst_sessions = relationship("AnalystChatSession", back_populates="organization", cascade="all, delete-orphan")


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(String(50), default="viewer")  # super_admin, org_admin, analyst, viewer
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    
    # Relationships
    organization = relationship("Organization", back_populates="users")
    insights = relationship("InsightHistory", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    analyst_sessions = relationship("AnalystChatSession", back_populates="user", cascade="all, delete-orphan")

    # Enterprise Compatibility Properties
    @hybrid_property
    def org_id(self):
        return self.organization_id

    @org_id.setter
    def org_id(self, value):
        self.organization_id = value

    @hybrid_property
    def password_hash(self):
        return self.hashed_password

    @password_hash.setter
    def password_hash(self, value):
        self.hashed_password = value

    @hybrid_property
    def name(self):
        return self.full_name

    @name.setter
    def name(self, value):
        self.full_name = value


class DataSource(Base):
    __tablename__ = "datasources"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # postgresql, mysql, sqlserver, excel, csv
    connection_details = Column(JSON, default=dict)  # Host, database, credentials (encrypted or plain mock), filename
    status = Column(String(50), default="disconnected")  # connected, disconnected, error
    last_sync = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="datasources")


class Dashboard(Base):
    __tablename__ = "dashboards"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    config_json = Column(JSON, default=dict)  # Layout, widgets, selected metrics
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="dashboards")


class Report(Base):
    __tablename__ = "reports"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    type = Column(String(50), nullable=False)  # daily, weekly, monthly, executive
    schedule = Column(String(255), nullable=True)  # cron expression or description like "Every Monday 9 AM"
    created_by = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="reports")


class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    metric = Column(String(50), nullable=False)  # revenue, sales, customers, etc.
    condition = Column(String(50), nullable=False)  # greater_than, less_than, anomaly
    threshold = Column(Float, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="alerts")

    # Enterprise Compatibility Properties
    @hybrid_property
    def org_id(self):
        return self.organization_id

    @org_id.setter
    def org_id(self, value):
        self.organization_id = value


class Forecast(Base):
    __tablename__ = "forecasts"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    metric = Column(String(50), nullable=False)  # revenue, sales, customers
    historical_data = Column(JSON, default=list)  # [{'date': '2026-01-01', 'value': 100}]
    prediction_data = Column(JSON, default=list)  # [{'date': '2026-07-01', 'value': 120, 'lower_bound': 110, 'upper_bound': 130}]
    confidence_score = Column(Float, default=0.95)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="forecasts")

    # Enterprise Compatibility Properties
    @hybrid_property
    def org_id(self):
        return self.organization_id

    @org_id.setter
    def org_id(self, value):
        self.organization_id = value


class InsightHistory(Base):
    __tablename__ = "insight_histories"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    question = Column(String(255), nullable=False)
    answer = Column(Text, nullable=False)
    is_bookmarked = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="insights")
    user = relationship("User", back_populates="insights")

    # Enterprise Compatibility Properties
    @hybrid_property
    def org_id(self):
        return self.organization_id

    @org_id.setter
    def org_id(self, value):
        self.organization_id = value


class AnalystChatSession(Base):
    __tablename__ = "analyst_chat_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    title = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="analyst_sessions")
    user = relationship("User", back_populates="analyst_sessions")
    messages = relationship("AnalystChatMessage", back_populates="session", cascade="all, delete-orphan")

    # Enterprise Compatibility Properties
    @hybrid_property
    def org_id(self):
        return self.organization_id

    @org_id.setter
    def org_id(self, value):
        self.organization_id = value


class AnalystChatMessage(Base):
    __tablename__ = "analyst_chat_messages"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("analyst_chat_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(50), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    generated_sql = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    session = relationship("AnalystChatSession", back_populates="messages")


class MonthlySalesSummary(Base):
    __tablename__ = "monthly_sales_summary"
    
    __table_args__ = (
        UniqueConstraint('organization_id', 'month', name='uq_monthly_summary'),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    month = Column(String(50), nullable=False, index=True)  # e.g., "2026-06"
    revenue = Column(Float, default=0.0)
    orders = Column(Integer, default=0)
    profit = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="monthly_sales_summaries")


class CitySalesSummary(Base):
    __tablename__ = "city_sales_summary"
    
    __table_args__ = (
        UniqueConstraint('organization_id', 'city', name='uq_city_summary'),
    )
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    city = Column(String(100), nullable=False, index=True)
    revenue = Column(Float, default=0.0)
    orders = Column(Integer, default=0)
    profit = Column(Float, default=0.0)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="city_sales_summaries")


class DashboardTotalSales(Base):
    __tablename__ = "dashboard_total_sales"
    
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), primary_key=True)
    row_count = Column(Integer, default=0, nullable=False)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="dashboard_total_sales")


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    action = Column(String(100), nullable=False, index=True)
    ip_address = Column(String(50), nullable=True)
    device = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    organization = relationship("Organization", back_populates="audit_logs")
    user = relationship("User", back_populates="audit_logs")


class Sale(Base):
    __tablename__ = "sales"
    
    __table_args__ = (
        Index('idx_composite_city_amount', 'city', 'amount'),
        Index('idx_composite_customer_amount', 'customer_id', 'amount'),
        Index('idx_composite_date_amount', 'date', 'amount'),
    )
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    date = Column(DateTime, primary_key=True, nullable=False, index=True)
    organization_id = Column(Integer, nullable=False, index=True) # Logical tenant scoping (MySQL partition tables do not allow FK)
    customer_id = Column(Integer, nullable=False, index=True)
    city = Column(String(100), nullable=False, index=True)
    product_id = Column(Integer, nullable=False, index=True)
    quantity = Column(Integer, nullable=False, default=1)
    amount = Column(Float, nullable=False, index=True)
    profit = Column(Float, nullable=False, default=0.0)
    payment_method = Column(String(50), nullable=False, default='Credit Card')
    customer_type = Column(String(50), nullable=False, default='New')
    sales_channel = Column(String(50), nullable=False, default='Online')
    status = Column(String(50), nullable=False, default='Completed')

# Register DDL Listener for Year-based RANGE partitioning on create
partition_ddl = DDL(
    "ALTER TABLE sales PARTITION BY RANGE (YEAR(date)) ("
    "  PARTITION p2024 VALUES LESS THAN (2025),"
    "  PARTITION p2025 VALUES LESS THAN (2026),"
    "  PARTITION p2026 VALUES LESS THAN (2027),"
    "  PARTITION p2027 VALUES LESS THAN (2028),"
    "  PARTITION p_future VALUES LESS THAN MAXVALUE"
    ")"
)

def check_and_partition(target, connection, **kw):
    if connection.dialect.name == "mysql":
        connection.execute(partition_ddl)

event.listen(Sale.__table__, "after_create", check_and_partition)
