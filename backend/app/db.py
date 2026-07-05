from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from app.config import settings
import logging

logger = logging.getLogger(__name__)

engine = create_engine(
    settings.DATABASE_URL,
    pool_size=20,
    max_overflow=40,
    pool_pre_ping=True,
    pool_recycle=3600
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer

# Resolve oauth2 scheme prefix dynamically from settings
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl=f"{settings.API_V1_STR}/auth/login"
)

def get_db():
    db = SessionLocal()
    try:
        from app.context import tenant_context, user_context
        from app.services.tenant_session import TenantSession
        tenant_id = tenant_context.get()
        role = user_context.get()
        if tenant_id is not None and role != "super_admin":
            yield TenantSession(db, tenant_id)
        else:
            yield db
    finally:
        db.close()

def get_tenant_db(token: str = Depends(oauth2_scheme), db = Depends(get_db)):
    from jose import jwt, JWTError
    from app.services.tenant_session import TenantSession

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        org_id: int = payload.get("org_id")
        if org_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
        
    from app.services.tenant_session import TenantSession
    if isinstance(db, TenantSession):
        return db
    return TenantSession(db, org_id)
