import os
import sys
import time
import argparse
import random
from datetime import datetime, timedelta
from sqlalchemy import create_engine, text
from faker import Faker

# Add root directory to sys path to resolve app imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.config import settings

def get_memory_usage():
    """
    Returns the current process resident memory usage in MB.
    Falls back to 0.0 if psutil is not available.
    """
    try:
        import psutil
        process = psutil.Process(os.getpid())
        return process.memory_info().rss / (1024 * 1024)
    except ImportError:
        return 0.0

def generate_data(num_rows, engine):
    print(f"Starting optimized generation of {num_rows:,} rows...")
    import numpy as np
    import pandas as pd
    
    # Ensure organizations 1, 2, 3, 4 exist with correct names in the database
    org_names = {
        1: "Ellipsonic",
        2: "Client A",
        3: "Client B",
        4: "Client C"
    }
    with engine.begin() as conn:
        for org_id, org_name in org_names.items():
            res = conn.execute(text("SELECT id, name FROM organizations WHERE id = :id"), {"id": org_id}).first()
            if not res:
                conn.execute(
                    text("INSERT INTO organizations (id, name, created_at) VALUES (:id, :name, :created_at)"),
                    {"id": org_id, "name": org_name, "created_at": datetime.utcnow()}
                )
                print(f"Created missing Organization ID: {org_id} ({org_name})")
            elif res.name != org_name:
                conn.execute(
                    text("UPDATE organizations SET name = :name WHERE id = :id"),
                    {"id": org_id, "name": org_name}
                )
                print(f"Updated Organization ID {org_id} name to: {org_name}")

    cities = ["Bangalore", "Mumbai", "Delhi", "Chennai", "Hyderabad", "Pune"]
    payment_methods = ["UPI", "Credit Card", "Debit Card", "Net Banking", "Cash"]
    customer_types = ["New", "Returning", "Premium"]
    sales_channels = ["Online", "Store", "Mobile App", "Partner"]
    
    statuses = ["Completed", "Cancelled", "Refunded", "Pending"]
    status_weights = [0.85, 0.05, 0.03, 0.07]
    
    products = [
        {"id": 1, "base_price": 500.0},
        {"id": 2, "base_price": 120.0},
        {"id": 3, "base_price": 2500.0},
        {"id": 4, "base_price": 1500.0},
        {"id": 5, "base_price": 75.0},
        {"id": 6, "base_price": 300.0}
    ]

    start_date = datetime(2024, 1, 1)
    end_date = datetime(2026, 12, 31)
    days_diff = (end_date - start_date).days

    chunk_size = 100000  # Generate in chunks of 100,000 for memory efficiency
    batch_size = 10000   # Insert in batches of 10,000
    
    total_inserted = 0
    start_time = time.time()
    
    num_chunks = (num_rows + chunk_size - 1) // chunk_size
    print(f"Generating and inserting in {num_chunks} chunks...")
    
    with engine.connect() as conn:
        for chunk_idx in range(num_chunks):
            current_chunk_size = min(chunk_size, num_rows - total_inserted)
            if current_chunk_size <= 0:
                break
                
            # Vectorized generation using numpy
            org_ids = np.random.choice([1, 2, 3, 4], size=current_chunk_size)
            days_offsets = np.random.randint(0, days_diff, size=current_chunk_size)
            
            # Fast generation of dates using pandas date range offsets
            dates = pd.to_datetime(start_date) + pd.to_timedelta(days_offsets, unit='D')
            
            # Monthly seasonality multipliers
            months = dates.month
            multipliers = np.ones(current_chunk_size)
            multipliers[np.isin(months, [11, 12])] = 1.8
            multipliers[months == 1] = 0.7
            
            prod_indices = np.random.randint(0, len(products), size=current_chunk_size)
            prod_ids = np.array([products[idx]["id"] for idx in prod_indices])
            prod_prices = np.array([products[idx]["base_price"] for idx in prod_indices])
            
            quantities = np.random.randint(1, 11, size=current_chunk_size)
            
            # Numeric vectorized operations
            amounts = np.round(prod_prices * quantities * multipliers * np.random.uniform(0.9, 1.1, size=current_chunk_size), 2)
            profits = np.round(amounts * np.random.uniform(0.4, 0.75, size=current_chunk_size), 2)
            
            cities_choice = np.random.choice(cities, size=current_chunk_size)
            payment_choice = np.random.choice(payment_methods, size=current_chunk_size)
            customer_choice = np.random.choice(customer_types, size=current_chunk_size)
            channel_choice = np.random.choice(sales_channels, size=current_chunk_size)
            status_choice = np.random.choice(statuses, p=status_weights, size=current_chunk_size)
            customer_ids = np.random.randint(1000, 20001, size=current_chunk_size)
            
            # Create DataFrame and convert to records list of dicts
            df = pd.DataFrame({
                "organization_id": org_ids.astype(int),
                "date": dates,
                "customer_id": customer_ids.astype(int),
                "product_id": prod_ids.astype(int),
                "city": cities_choice,
                "quantity": quantities.astype(int),
                "amount": amounts,
                "profit": profits,
                "payment_method": payment_choice,
                "customer_type": customer_choice,
                "sales_channel": channel_choice,
                "status": status_choice
            })
            
            # Bulk insert in batches of 10,000 (batch_size)
            for start in range(0, len(df), batch_size):
                batch_df = df.iloc[start : start + batch_size]
                batch = batch_df.to_dict(orient="records")
                conn.execute(
                    text("""
                        INSERT INTO sales (organization_id, date, customer_id, product_id, city, quantity, amount, profit, payment_method, customer_type, sales_channel, status)
                        VALUES (:organization_id, :date, :customer_id, :product_id, :city, :quantity, :amount, :profit, :payment_method, :customer_type, :sales_channel, :status)
                    """),
                    batch
                )
                conn.commit()
                    
                total_inserted += len(batch)
                elapsed = time.time() - start_time
                speed = total_inserted / elapsed
                mem = get_memory_usage()
                print(f"Inserted {total_inserted:,}/{num_rows:,} | Elapsed: {elapsed:.2f}s | Speed: {speed:.0f} rows/s | RAM: {mem:.1f} MB", flush=True)

    total_time = time.time() - start_time
    print(f"\nSuccessfully generated and inserted {total_inserted:,} rows in {total_time:.2f} seconds.")
    
    # Refresh summary tables incrementally
    from sqlalchemy.orm import sessionmaker
    from app.services.summary_service import refresh_all_summaries
    print("Refreshing summary tables incrementally...")
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db = SessionLocal()
    try:
        refresh_all_summaries(db)
        print("Summary tables refreshed successfully.")
    except Exception as e:
        print(f"Error refreshing summary tables: {e}")
    finally:
        db.close()
        
    return total_inserted

def run_benchmarks(engine, num_rows):
    print("\n==================================================")
    print("RUNNING DATABASE QUERY BENCHMARKS                 ")
    print("==================================================")
    
    queries = {
        "COUNT(*)": "SELECT COUNT(*) FROM sales",
        "SUM(amount)": "SELECT SUM(amount) FROM sales",
        "GROUP BY city": "SELECT city, SUM(amount) FROM sales GROUP BY city",
        "TOP customers": "SELECT customer_id, SUM(amount) AS total FROM sales GROUP BY customer_id ORDER BY total DESC LIMIT 5",
        "Monthly revenue": "SELECT DATE_FORMAT(date, '%Y-%m') AS month, SUM(amount) FROM sales GROUP BY month ORDER BY month"
    }

    results = []
    
    with engine.connect() as conn:
        for name, query in queries.items():
            start = time.time()
            res = conn.execute(text(query)).fetchall()
            elapsed_ms = (time.time() - start) * 1000
            results.append((name, elapsed_ms))
            print(f"Executed '{name}' in {elapsed_ms:.2f} ms")

    # Format output as Markdown Table
    print("\nBenchmark results for markdown:")
    print(f"| Query Type | Execution Time (ms) |")
    print(f"| --- | --- |")
    for name, elapsed in results:
        print(f"| {name} | {elapsed:.2f} ms |")
        
    return results

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthetic Enterprise Sales Data Generator")
    parser.add_argument("--rows", type=str, default="100k", help="Number of rows to generate (e.g. 100k, 1m, 5m, 10m)")
    parser.add_argument("--clear", action="store_true", help="Truncate sales table before generation")
    args = parser.parse_args()

    # Parse rows parameter
    rows_str = args.rows.lower()
    if rows_str.endswith("k"):
        num_rows = int(float(rows_str[:-1]) * 1000)
    elif rows_str.endswith("m"):
        num_rows = int(float(rows_str[:-1]) * 1000000)
    else:
        num_rows = int(rows_str)

    # Establish db engine
    engine = create_engine(settings.DATABASE_URL)
    
    # Ensure all tables are created (including new/modified summary tables)
    from app.models import Base
    print("Initializing database tables if missing...")
    Base.metadata.create_all(bind=engine)
    
    # Handle truncation if requested
    if args.clear:
        print("Clearing sales table...", flush=True)
        with engine.connect() as conn:
            conn.execute(text("TRUNCATE TABLE sales;"))
            conn.execute(text("TRUNCATE TABLE dashboard_total_sales;"))
            conn.commit()
            print("Sales table truncated successfully.", flush=True)
    
    # Run data generator
    generate_data(num_rows, engine)
    
    # Run benchmarks
    run_benchmarks(engine, num_rows)
