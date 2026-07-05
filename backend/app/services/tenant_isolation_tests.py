import sys
import os
# Inject parent directory into path to allow local execution
sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from fastapi import HTTPException
from app.db import Base
from app.models import Organization, Dashboard, User, Report
from app.services.tenant_session import TenantSession

def run_tenant_isolation_tests():
    print("==================================================")
    print("RUNNING MULTI-TENANT ISOLATION INTEGRATION TESTS  ")
    print("==================================================")
    
    from app.config import settings
    from sqlalchemy import text
    
    # Setup MySQL database specifically for test isolated scope
    db_url = settings.DATABASE_URL
    parts = db_url.rsplit("/", 1)
    base_url = parts[0]
    test_db_name = "test_tenant_isolation"
    
    temp_engine = create_engine(base_url)
    with temp_engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {test_db_name}"))
    temp_engine.dispose()
    
    engine = create_engine(f"{base_url}/{test_db_name}")
    SessionLocal = sessionmaker(bind=engine)
    
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    # 2. Seed test organizations
    org1 = Organization(id=1, name="Acme Corp")
    org2 = Organization(id=2, name="Global Industries")
    db.add_all([org1, org2])
    db.commit()
    print("[1/4] Test organizations seeded successfully (Org 1: Acme, Org 2: Global).")
    
    # 3. Create dashboards in Tenant 1
    dash_org1 = Dashboard(id=101, name="Acme Executive Dashboard", organization_id=1)
    db.add(dash_org1)
    db.commit()
    print("[2/4] Seeded dashboard for Tenant 1.")
    
    # 4. Initialize scoped Tenant Sessions
    session_tenant1 = TenantSession(db, organization_id=1)
    session_tenant2 = TenantSession(db, organization_id=2)
    
    # TEST A: Query Isolation
    print("\n--- TEST A: Evaluating Query Isolation ---")
    dashboards_tenant1 = session_tenant1.query(Dashboard).all()
    dashboards_tenant2 = session_tenant2.query(Dashboard).all()
    
    print(f"Tenant 1 retrieved {len(dashboards_tenant1)} dashboards (Expected: 1).")
    print(f"Tenant 2 retrieved {len(dashboards_tenant2)} dashboards (Expected: 0).")
    
    assert len(dashboards_tenant1) == 1, "Failed: Tenant 1 should retrieve their dashboard."
    assert len(dashboards_tenant2) == 0, "Failed: Tenant 2 should retrieve 0 dashboards from Tenant 1!"
    print("SUCCESS: Query isolation test passed.")
    
    # TEST B: Cross-Tenant Write Prevention
    print("\n--- TEST B: Evaluating Cross-Tenant Write Isolation ---")
    bad_report = Report(name="Illegal Report Injection", organization_id=1) # belongs to Org 1
    
    try:
        # Tenant 2 tries to insert / add a record belonging to Org 1
        session_tenant2.add(bad_report)
        print("Failed: Tenant 2 should not be allowed to save a record belonging to Org 1.")
        sys.exit(1)
    except HTTPException as e:
        print(f"Intercepted cross-tenant write. HTTP Status: {e.status_code} ({e.detail})")
        assert e.status_code == 403, "Failed: Status should be 403 Forbidden on violation."
        print("SUCCESS: Cross-tenant write validation test passed.")
        
    # TEST C: Cross-Tenant Deletion Prevention
    print("\n--- TEST C: Evaluating Cross-Tenant Deletion Isolation ---")
    db.rollback() # Clear bad state
    
    # Fetch Tenant 1 dashboard using raw database to get tracked object
    dash_obj = db.query(Dashboard).filter(Dashboard.id == 101).first()
    
    try:
        # Tenant 2 tries to delete Tenant 1's dashboard object
        session_tenant2.delete(dash_obj)
        print("Failed: Tenant 2 should not be allowed to delete Tenant 1's dashboard.")
        sys.exit(1)
    except HTTPException as e:
        print(f"Intercepted cross-tenant deletion. HTTP Status: {e.status_code} ({e.detail})")
        assert e.status_code == 403, "Failed: Status should be 403 Forbidden on violation."
        print("SUCCESS: Cross-tenant deletion validation test passed.")
        
    print("\n==================================================")
    print("ALL ISOLATION VERIFICATION TESTS PASSED SUCCESSFULLY! ")
    print("==================================================")
    db.close()
    
    # Cleanup database
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    temp_engine = create_engine(base_url)
    with temp_engine.connect() as conn:
        conn.execute(text(f"DROP DATABASE IF EXISTS {test_db_name}"))
    temp_engine.dispose()

if __name__ == "__main__":
    run_tenant_isolation_tests()
