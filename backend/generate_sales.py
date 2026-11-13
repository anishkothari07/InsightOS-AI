import os
import sys
import time
import argparse
from datetime import datetime
from typing import Optional
import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

# Add backend root directory to sys path to resolve app imports
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from app.config import settings


def get_memory_usage() -> float:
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


def generate_sales_dataframe(
    num_rows: int,
    num_orgs: int = 4,
    seed: int = 42,
    inject_anomalies: bool = True,
    anomaly_org: int = 1,
    anomaly_month: str = "2026-06",
    anomaly_type: str = "drop",
    start_date: datetime = datetime(2024, 1, 1),
    end_date: datetime = datetime(2026, 12, 31),
) -> pd.DataFrame:
    """
    Generates a vectorized multi-tenant enterprise sales DataFrame with:
      - Smooth sinusoidal + holiday Q4/Q1 seasonality + weekend effect + YoY drift
      - Multi-tenant scale heterogeneity across `num_orgs` organizations
      - Optional injectable localized anomalies (drop, spike, or price_shock)
    """
    rng = np.random.default_rng(seed)

    cities = np.array(["Bangalore", "Mumbai", "Delhi", "Chennai", "Hyderabad", "Pune"])
    payment_methods = np.array(["UPI", "Credit Card", "Debit Card", "Net Banking", "Cash"])
    customer_types = np.array(["New", "Returning", "Premium"])
    sales_channels = np.array(["Online", "Store", "Mobile App", "Partner"])
    statuses = np.array(["Completed", "Cancelled", "Refunded", "Pending"])
    status_weights = np.array([0.85, 0.05, 0.03, 0.07])
    product_prices = np.array([500.0, 120.0, 2500.0, 1500.0, 75.0, 300.0])
    product_ids = np.array([1, 2, 3, 4, 5, 6])

    days_diff = max(1, (end_date - start_date).days)
    org_choices = np.arange(1, max(1, num_orgs) + 1)
    org_weights = np.linspace(1.5, 0.8, len(org_choices))
    org_weights /= org_weights.sum()

    org_ids = rng.choice(org_choices, size=num_rows, p=org_weights)
    days_offsets = rng.integers(0, days_diff, size=num_rows)
    dates = pd.to_datetime(start_date) + pd.to_timedelta(days_offsets, unit="D")

    # Realistic seasonality: smooth annual harmonic + holiday surges + weekend boost + YoY growth
    day_of_year = dates.dayofyear.to_numpy()
    months = dates.month.to_numpy()
    dow = dates.dayofweek.to_numpy()
    years_elapsed = (dates - pd.to_datetime(start_date)).days.to_numpy() / 365.25

    harmonic = 1.0 + 0.18 * np.sin(2.0 * np.pi * (day_of_year - 80) / 365.25)
    holiday_mult = np.ones(num_rows)
    holiday_mult[np.isin(months, [11, 12])] = 1.35
    holiday_mult[months == 1] = 0.78
    weekend_mult = np.where(dow >= 5, 1.12, 1.0)
    growth_mult = 1.0 + 0.08 * years_elapsed
    tenant_scale = 0.85 + 0.12 * (org_ids % 4)

    seasonality_mult = harmonic * holiday_mult * weekend_mult * growth_mult * tenant_scale

    prod_idx = rng.integers(0, len(product_ids), size=num_rows)
    prod_id_col = product_ids[prod_idx]
    base_prices = product_prices[prod_idx]

    quantities = rng.integers(1, 11, size=num_rows)
    price_noise = rng.uniform(0.92, 1.08, size=num_rows)
    unit_prices = base_prices * seasonality_mult * price_noise

    cities_col = rng.choice(cities, size=num_rows)
    payment_col = rng.choice(payment_methods, size=num_rows)
    cust_type_col = rng.choice(customer_types, size=num_rows, p=[0.30, 0.50, 0.20])
    channel_col = rng.choice(sales_channels, size=num_rows, p=[0.45, 0.25, 0.20, 0.10])
    status_col = rng.choice(statuses, size=num_rows, p=status_weights)
    customer_ids = rng.integers(1000, 20001, size=num_rows)

    # Inject deterministic dimensional anomaly for Root-Cause / SHAP / PVM verification
    if inject_anomalies and anomaly_month:
        period_str = dates.strftime("%Y-%m")
        mask = (
            (org_ids == anomaly_org)
            & (period_str == anomaly_month)
            & (cities_col == "Bangalore")
            & (channel_col == "Online")
        )
        if mask.any():
            if anomaly_type == "spike":
                quantities = np.where(mask, np.maximum(1, np.round(quantities * 2.4).astype(int)), quantities)
                unit_prices = np.where(mask, unit_prices * 1.10, unit_prices)
            elif anomaly_type == "price_shock":
                unit_prices = np.where(mask, unit_prices * 0.62, unit_prices)
            else:  # "drop"
                quantities = np.where(mask, np.maximum(1, np.round(quantities * 0.40).astype(int)), quantities)
                unit_prices = np.where(mask, unit_prices * 0.80, unit_prices)

    amounts = np.round(unit_prices * quantities, 2)
    margin_rates = rng.uniform(0.38, 0.72, size=num_rows)
    if inject_anomalies and anomaly_month and anomaly_type == "price_shock":
        period_str = dates.strftime("%Y-%m")
        mask = (
            (org_ids == anomaly_org)
            & (period_str == anomaly_month)
            & (cities_col == "Bangalore")
            & (channel_col == "Online")
        )
        margin_rates = np.where(mask, margin_rates * 0.65, margin_rates)
    profits = np.round(amounts * margin_rates, 2)

    return pd.DataFrame(
        {
            "organization_id": org_ids.astype(int),
            "date": dates,
            "customer_id": customer_ids.astype(int),
            "product_id": prod_id_col.astype(int),
            "city": cities_col,
            "quantity": quantities.astype(int),
            "amount": amounts,
            "profit": profits,
            "payment_method": payment_col,
            "customer_type": cust_type_col,
            "sales_channel": channel_col,
            "status": status_col,
        }
    )


def generate_data(
    num_rows: int,
    engine,
    num_orgs: int = 4,
    seed: int = 42,
    inject_anomalies: bool = True,
    anomaly_org: int = 1,
    anomaly_month: str = "2026-06",
    anomaly_type: str = "drop",
) -> int:
    print(f"Starting optimized generation of {num_rows:,} multi-tenant rows (orgs={num_orgs}, anomalies={inject_anomalies})...")

    org_names = {
        1: "Ellipsonic",
        2: "Client A",
        3: "Client B",
        4: "Client C",
    }
    for oid in range(5, num_orgs + 1):
        org_names[oid] = f"Tenant {oid}"

    with engine.begin() as conn:
        for org_id in range(1, num_orgs + 1):
            org_name = org_names[org_id]
            res = conn.execute(text("SELECT id, name FROM organizations WHERE id = :id"), {"id": org_id}).first()
            if not res:
                conn.execute(
                    text("INSERT INTO organizations (id, name, created_at) VALUES (:id, :name, :created_at)"),
                    {"id": org_id, "name": org_name, "created_at": datetime.utcnow()},
                )
                print(f"Created Organization ID: {org_id} ({org_name})")
            elif res.name != org_name:
                conn.execute(
                    text("UPDATE organizations SET name = :name WHERE id = :id"),
                    {"id": org_id, "name": org_name},
                )

    chunk_size = 100000
    batch_size = 10000
    total_inserted = 0
    start_time = time.time()
    num_chunks = (num_rows + chunk_size - 1) // chunk_size

    print(f"Generating and inserting in {num_chunks} chunk(s)...")
    with engine.connect() as conn:
        for chunk_idx in range(num_chunks):
            current_chunk_size = min(chunk_size, num_rows - total_inserted)
            if current_chunk_size <= 0:
                break

            df = generate_sales_dataframe(
                num_rows=current_chunk_size,
                num_orgs=num_orgs,
                seed=seed + chunk_idx,
                inject_anomalies=inject_anomalies,
                anomaly_org=anomaly_org,
                anomaly_month=anomaly_month,
                anomaly_type=anomaly_type,
            )

            for start in range(0, len(df), batch_size):
                batch_df = df.iloc[start : start + batch_size]
                batch = batch_df.to_dict(orient="records")
                conn.execute(
                    text(
                        """
                        INSERT INTO sales (organization_id, date, customer_id, product_id, city, quantity, amount, profit, payment_method, customer_type, sales_channel, status)
                        VALUES (:organization_id, :date, :customer_id, :product_id, :city, :quantity, :amount, :profit, :payment_method, :customer_type, :sales_channel, :status)
                        """
                    ),
                    batch,
                )
                conn.commit()

                total_inserted += len(batch)
                elapsed = max(1e-6, time.time() - start_time)
                speed = total_inserted / elapsed
                mem = get_memory_usage()
                print(
                    f"Inserted {total_inserted:,}/{num_rows:,} | Elapsed: {elapsed:.2f}s | Speed: {speed:.0f} rows/s | RAM: {mem:.1f} MB",
                    flush=True,
                )

    total_time = time.time() - start_time
    print(f"\nSuccessfully generated and inserted {total_inserted:,} rows in {total_time:.2f} seconds.")

    # Refresh summary tables
    from sqlalchemy.orm import sessionmaker
    from app.services.summary_service import refresh_all_summaries

    print("Refreshing summary tables...")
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


def run_benchmarks(engine, num_rows: int):
    print("\n==================================================")
    print("RUNNING DATABASE QUERY BENCHMARKS                 ")
    print("==================================================")

    dialect_name = engine.dialect.name.lower()
    month_expr = (
        "strftime('%Y-%m', date)"
        if dialect_name == "sqlite"
        else ("TO_CHAR(date, 'YYYY-MM')" if "postgres" in dialect_name else "DATE_FORMAT(date, '%Y-%m')")
    )

    queries = {
        "COUNT(*)": "SELECT COUNT(*) FROM sales",
        "SUM(amount)": "SELECT SUM(amount) FROM sales",
        "GROUP BY city": "SELECT city, SUM(amount) FROM sales GROUP BY city",
        "TOP customers": "SELECT customer_id, SUM(amount) AS total FROM sales GROUP BY customer_id ORDER BY total DESC LIMIT 5",
        "Monthly revenue": f"SELECT {month_expr} AS month, SUM(amount) FROM sales GROUP BY month ORDER BY month",
    }

    results = []
    with engine.connect() as conn:
        for name, query in queries.items():
            start = time.time()
            conn.execute(text(query)).fetchall()
            elapsed_ms = (time.time() - start) * 1000
            results.append((name, elapsed_ms))
            print(f"Executed '{name}' in {elapsed_ms:.2f} ms")

    print("\nBenchmark results for markdown:")
    print("| Query Type | Execution Time (ms) |")
    print("| --- | --- |")
    for name, elapsed in results:
        print(f"| {name} | {elapsed:.2f} ms |")

    return results


def _parse_rows(rows_arg: str) -> int:
    rows_str = rows_arg.strip().lower()
    if rows_str.endswith("k"):
        return int(float(rows_str[:-1]) * 1000)
    if rows_str.endswith("m"):
        return int(float(rows_str[:-1]) * 1000000)
    return int(rows_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Synthetic Multi-Tenant Enterprise Sales Data Generator")
    parser.add_argument("--rows", type=str, default="100k", help="Number of rows to generate (e.g. 100k, 500k, 1m)")
    parser.add_argument("--orgs", type=int, default=4, help="Number of tenant organizations to seed")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic random seed")
    parser.add_argument("--clear", action="store_true", help="Clear sales table before generation")
    parser.add_argument("--no-anomalies", action="store_true", help="Disable anomaly injection")
    parser.add_argument("--anomaly-org", type=int, default=1, help="Organization ID for injected anomaly")
    parser.add_argument("--anomaly-month", type=str, default="2026-06", help="YYYY-MM month for injected anomaly")
    parser.add_argument("--anomaly-type", type=str, default="drop", choices=["drop", "spike", "price_shock"])
    parser.add_argument("--db-url", type=Optional[str] if False else str, default="", help="Override SQLAlchemy DB URL")
    parser.add_argument("--skip-benchmarks", action="store_true", help="Skip post-seed query benchmarks")
    args = parser.parse_args()

    num_rows = _parse_rows(args.rows)
    target_url = args.db_url or settings.DATABASE_URL
    engine = create_engine(target_url)

    from app.models import Base

    print("Initializing database tables if missing...")
    Base.metadata.create_all(bind=engine)

    if args.clear:
        print("Clearing sales table...", flush=True)
        with engine.begin() as conn:
            if engine.dialect.name.lower() == "sqlite":
                conn.execute(text("DELETE FROM sales;"))
                conn.execute(text("DELETE FROM dashboard_total_sales;"))
            else:
                conn.execute(text("TRUNCATE TABLE sales;"))
                conn.execute(text("TRUNCATE TABLE dashboard_total_sales;"))
        print("Sales table cleared successfully.", flush=True)

    generate_data(
        num_rows=num_rows,
        engine=engine,
        num_orgs=args.orgs,
        seed=args.seed,
        inject_anomalies=not args.no_anomalies,
        anomaly_org=args.anomaly_org,
        anomaly_month=args.anomaly_month,
        anomaly_type=args.anomaly_type,
    )

    if not args.skip_benchmarks:
        run_benchmarks(engine, num_rows)
