from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from app.models import Sale, MonthlySalesSummary
import random

def seed_tenant_sales_data(db: Session, organization_id: int):
    """
    Seeds partition-optimized sales records and aggregates them into the monthly summary table
    to ensure the dashboard has real, structured data to query.
    """
    # Check if data already exists to avoid duplicate seeding
    summary_count = db.query(MonthlySalesSummary).filter(MonthlySalesSummary.organization_id == organization_id).count()
    if summary_count > 0:
        return
        
    cities = ["North - Chicago", "West - Seattle", "South - Austin", "East - Boston", "North - Detroit", "West - San Francisco"]
    products = [
        {"id": 1, "name": "SaaS Platform Pro License", "category": "Enterprise SaaS", "base_price": 500.0},
        {"id": 2, "name": "High-Throughput API Key", "category": "API Subscriptions", "base_price": 120.0},
        {"id": 3, "name": "Cloud Deployment Package", "category": "Consulting Packs", "base_price": 2500.0},
        {"id": 4, "name": "Data Analytics Core Edge", "category": "Hardware Nodes", "base_price": 1500.0}
    ]

    # Generate sale records over a 3-year timeline (2024, 2025, 2026, 2027)
    sales = []
    summary_map = {} # Key: "YYYY-MM", Value: {"revenue": 0.0, "orders": 0, "profit": 0.0}
    
    start_date = datetime(2024, 1, 1)
    end_date = datetime(2027, 6, 1)
    current_date = start_date
    
    # We will generate a steady flow of sales
    while current_date <= end_date:
        # Generate 1-5 sales per day
        daily_sales_count = random.randint(1, 5)
        for _ in range(daily_sales_count):
            prod = random.choice(products)
            amount = prod["base_price"] * random.uniform(0.9, 1.3)
            profit = amount * random.uniform(0.5, 0.75) # 50-75% profit margin
            
            sale = Sale(
                date=current_date,
                organization_id=organization_id,
                customer_id=random.randint(1001, 1050),
                city=random.choice(cities),
                product_id=prod["id"],
                amount=round(amount, 2)
            )
            sales.append(sale)
            
            # Aggregate locally for MonthlySalesSummary
            month_key = current_date.strftime("%Y-%m")
            if month_key not in summary_map:
                summary_map[month_key] = {"revenue": 0.0, "orders": 0, "profit": 0.0}
            
            summary_map[month_key]["revenue"] += amount
            summary_map[month_key]["orders"] += 1
            summary_map[month_key]["profit"] += profit
            
        current_date += timedelta(days=1)
        
    # Bulk insert sales
    db.bulk_save_objects(sales)
    db.commit()
    
    # Bulk insert summaries
    summaries = []
    for month, stats in summary_map.items():
        summary = MonthlySalesSummary(
            organization_id=organization_id,
            month=month,
            revenue=round(stats["revenue"], 2),
            orders=stats["orders"],
            profit=round(stats["profit"], 2)
        )
        summaries.append(summary)
        
    db.bulk_save_objects(summaries)
    db.commit()
