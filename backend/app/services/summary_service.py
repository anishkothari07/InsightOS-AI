from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import func
from sqlalchemy.dialects.mysql import insert
from app.models import Sale, CitySalesSummary, MonthlySalesSummary, Organization, DashboardTotalSales

def refresh_city_summary(db: Session, organization_id: int):
    """
    Incrementally aggregates sales records into city_sales_summary for a specific organization
    using MySQL ON DUPLICATE KEY UPDATE.
    """
    # 1. Determine watermark: latest sales.date processed
    watermark = db.query(func.max(CitySalesSummary.last_updated)).filter(
        CitySalesSummary.organization_id == organization_id
    ).scalar()
    
    if watermark is None:
        watermark = datetime(1970, 1, 1)
        
    # 2. Query new sales records aggregated by city
    new_sales = db.query(
        Sale.organization_id,
        Sale.city,
        func.sum(Sale.amount).label("revenue"),
        func.count(Sale.id).label("orders"),
        func.sum(Sale.profit).label("profit"),
        func.max(Sale.date).label("max_date")
    ).filter(
        Sale.organization_id == organization_id,
        Sale.date > watermark
    ).group_by(
        Sale.organization_id,
        Sale.city
    ).all()
    
    if not new_sales:
        return
        
    # 3. Build insert list
    insert_data = [
        {
            "organization_id": r.organization_id,
            "city": r.city,
            "revenue": r.revenue or 0.0,
            "orders": r.orders or 0,
            "profit": r.profit or 0.0,
            "last_updated": r.max_date
        }
        for r in new_sales
    ]
    
    # 4. Perform bulk UPSERT (ON DUPLICATE KEY UPDATE)
    stmt = insert(CitySalesSummary)
    on_dup = stmt.on_duplicate_key_update(
        revenue=CitySalesSummary.revenue + stmt.inserted.revenue,
        orders=CitySalesSummary.orders + stmt.inserted.orders,
        profit=CitySalesSummary.profit + stmt.inserted.profit,
        last_updated=stmt.inserted.last_updated
    )
    db.execute(on_dup, insert_data)
    db.commit()


def refresh_monthly_summary(db: Session, organization_id: int):
    """
    Incrementally aggregates sales records into monthly_sales_summary for a specific organization
    using MySQL ON DUPLICATE KEY UPDATE.
    """
    # 1. Determine watermark: latest sales.date processed
    watermark = db.query(func.max(MonthlySalesSummary.last_updated)).filter(
        MonthlySalesSummary.organization_id == organization_id
    ).scalar()
    
    if watermark is None:
        watermark = datetime(1970, 1, 1)
        
    # 2. Query new sales records aggregated by month
    new_sales = db.query(
        Sale.organization_id,
        func.date_format(Sale.date, '%Y-%m').label("month"),
        func.sum(Sale.amount).label("revenue"),
        func.count(Sale.id).label("orders"),
        func.sum(Sale.profit).label("profit"),
        func.max(Sale.date).label("max_date")
    ).filter(
        Sale.organization_id == organization_id,
        Sale.date > watermark
    ).group_by(
        Sale.organization_id,
        func.date_format(Sale.date, '%Y-%m')
    ).all()
    
    if not new_sales:
        return
        
    # 3. Build insert list
    insert_data = [
        {
            "organization_id": r.organization_id,
            "month": r.month,
            "revenue": r.revenue or 0.0,
            "orders": r.orders or 0,
            "profit": r.profit or 0.0,
            "last_updated": r.max_date
        }
        for r in new_sales
    ]
    
    # 4. Perform bulk UPSERT (ON DUPLICATE KEY UPDATE)
    stmt = insert(MonthlySalesSummary)
    on_dup = stmt.on_duplicate_key_update(
        revenue=MonthlySalesSummary.revenue + stmt.inserted.revenue,
        orders=MonthlySalesSummary.orders + stmt.inserted.orders,
        profit=MonthlySalesSummary.profit + stmt.inserted.profit,
        last_updated=stmt.inserted.last_updated
    )
    db.execute(on_dup, insert_data)
    db.commit()


def refresh_total_sales_count(db: Session, organization_id: int):
    """
    Incrementally updates the row count in dashboard_total_sales for a specific organization
    using MySQL ON DUPLICATE KEY UPDATE.
    """
    # 1. Determine watermark: latest sales.date processed
    watermark = db.query(func.max(DashboardTotalSales.last_updated)).filter(
        DashboardTotalSales.organization_id == organization_id
    ).scalar()
    
    if watermark is None:
        watermark = datetime(1970, 1, 1)
        
    # 2. Count new sales records
    new_count = db.query(func.count(Sale.id)).filter(
        Sale.organization_id == organization_id,
        Sale.date > watermark
    ).scalar() or 0
    
    # 3. Get the latest sales.date watermark for the new records
    max_date = db.query(func.max(Sale.date)).filter(
        Sale.organization_id == organization_id,
        Sale.date > watermark
    ).scalar()
    
    if new_count <= 0:
        return
        
    # 4. Perform UPSERT (ON DUPLICATE KEY UPDATE)
    stmt = insert(DashboardTotalSales).values(
        organization_id=organization_id,
        row_count=new_count,
        last_updated=max_date
    )
    on_dup = stmt.on_duplicate_key_update(
        row_count=DashboardTotalSales.row_count + stmt.inserted.row_count,
        last_updated=stmt.inserted.last_updated
    )
    db.execute(on_dup)
    db.commit()


def refresh_all_summaries(db: Session):
    """
    Helper to incrementally refresh summaries across all organizations.
    """
    org_ids = [org.id for org in db.query(Organization.id).all()]
    for org_id in org_ids:
        refresh_city_summary(db, org_id)
        refresh_monthly_summary(db, org_id)
        refresh_total_sales_count(db, org_id)
