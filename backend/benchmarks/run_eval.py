import argparse
import json
import os
import sys
import time
from typing import Any, Dict, List, Tuple
import numpy as np
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Add backend directory to sys.path
BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, BACKEND_DIR)

from app.models import Base, Organization
from app.services.ai.schema_service import schema_service
from app.services.ai.sql_validator import sql_validator
from app.services.ai.query_executor import query_executor
from app.services.ai.sql_generator import sql_generator
from generate_sales import generate_sales_dataframe


def _normalize_cell(val: Any) -> Any:
    if val is None:
        return None
    if isinstance(val, (int, float, np.integer, np.floating)):
        return round(float(val), 2)
    return str(val).strip()


def _results_match(
    gt_rows: List[List[Any]],
    pred_rows: List[List[Any]],
    ordered: bool = True,
) -> bool:
    if len(gt_rows) != len(pred_rows):
        return False
    norm_gt = [tuple(_normalize_cell(c) for c in row) for row in gt_rows]
    norm_pred = [tuple(_normalize_cell(c) for c in row) for row in pred_rows]
    if ordered:
        return norm_gt == norm_pred
    return sorted(norm_gt, key=lambda r: tuple("" if x is None else str(x) for x in r)) == sorted(
        norm_pred, key=lambda r: tuple("" if x is None else str(x) for x in r)
    )


def _setup_benchmark_db(db_url: str, rows_per_seed: int = 10000):
    engine = create_engine(db_url)
    if engine.dialect.name.lower() == "sqlite":
        with engine.begin() as conn:
            conn.execute(
                text(
                    """
                    CREATE TABLE IF NOT EXISTS organizations (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        name VARCHAR(255) NOT NULL,
                        domain VARCHAR(255),
                        branding_config TEXT,
                        created_at DATETIME
                    )
                    """
                )
            )
            conn.execute(
                text(
                    """
                    CREATE TABLE IF NOT EXISTS sales (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        date DATETIME NOT NULL,
                        organization_id INTEGER NOT NULL,
                        customer_id INTEGER NOT NULL,
                        city VARCHAR(100) NOT NULL,
                        product_id INTEGER NOT NULL,
                        quantity INTEGER NOT NULL DEFAULT 1,
                        amount FLOAT NOT NULL,
                        profit FLOAT NOT NULL DEFAULT 0.0,
                        payment_method VARCHAR(50) NOT NULL DEFAULT 'Credit Card',
                        customer_type VARCHAR(50) NOT NULL DEFAULT 'New',
                        sales_channel VARCHAR(50) NOT NULL DEFAULT 'Online',
                        status VARCHAR(50) NOT NULL DEFAULT 'Completed'
                    )
                    """
                )
            )
            conn.execute(text("CREATE INDEX IF NOT EXISTS ix_sales_org_date ON sales (organization_id, date)"))
    else:
        Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    with engine.begin() as conn:
        for oid, name in [(1, "Ellipsonic"), (2, "Client A"), (3, "Client B"), (4, "Client C")]:
            existing = conn.execute(text("SELECT id FROM organizations WHERE id = :id"), {"id": oid}).first()
            if not existing:
                conn.execute(
                    text("INSERT INTO organizations (id, name) VALUES (:id, :name)"),
                    {"id": oid, "name": name},
                )

        existing_sales = conn.execute(text("SELECT COUNT(*) FROM sales")).scalar() or 0
        if existing_sales == 0:
            df = generate_sales_dataframe(
                num_rows=rows_per_seed,
                num_orgs=4,
                seed=42,
                inject_anomalies=True,
                anomaly_org=1,
                anomaly_month="2026-06",
                anomaly_type="drop",
            )
            df.to_sql("sales", con=conn, if_exists="append", index=False, chunksize=2000)

    return engine, SessionLocal


def run_evaluation(
    eval_path: str,
    mode: str = "ground_truth_validation",
    db_url: str = "sqlite:///:memory:",
    seed_rows: int = 10000,
    output_json: str = "",
) -> Dict[str, Any]:
    with open(eval_path, "r", encoding="utf-8") as f:
        cases = json.load(f)

    engine, SessionLocal = _setup_benchmark_db(db_url, rows_per_seed=seed_rows)
    db = SessionLocal()
    schema = schema_service.refresh(db)

    latencies_ms: List[float] = []
    category_stats: Dict[str, Dict[str, int]] = {}
    passed = 0
    details: List[Dict[str, Any]] = []

    try:
        for case in cases:
            cid = case["id"]
            cat = case["category"]
            org_id = int(case["org_id"])
            question = case["question"]
            gt_sql = case["ground_truth_sql"]
            ordered = bool(case.get("ordered", True))

            category_stats.setdefault(cat, {"total": 0, "passed": 0})
            category_stats[cat]["total"] += 1

            # Execute ground-truth SQL
            gt_res = query_executor.execute(db, gt_sql, org_id)
            gt_rows = gt_res["rows"]

            # Obtain candidate SQL
            t0 = time.perf_counter()
            error_msg = None
            healed = False
            match = False
            validated_sql = ""

            try:
                if mode == "live":
                    candidate_sql = sql_generator.generate_sql(question, schema)
                else:
                    candidate_sql = gt_sql

                exec_res, validated_sql, healed = query_executor.execute_with_retry(
                    db=db,
                    sql=candidate_sql,
                    org_id=org_id,
                    question=question,
                    schema=schema,
                    max_retries=1,
                )
                match = _results_match(gt_rows, exec_res["rows"], ordered=ordered)
            except Exception as exc:
                error_msg = str(exc)
                match = False

            elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 3)
            latencies_ms.append(elapsed_ms)

            if match:
                passed += 1
                category_stats[cat]["passed"] += 1

            details.append(
                {
                    "id": cid,
                    "category": cat,
                    "passed": match,
                    "self_healed": healed,
                    "latency_ms": elapsed_ms,
                    "error": error_msg,
                }
            )
    finally:
        db.close()
        engine.dispose()

    total = len(cases)
    accuracy_pct = round((passed / total) * 100.0, 2) if total > 0 else 0.0
    p50_ms = round(float(np.percentile(latencies_ms, 50)), 3) if latencies_ms else 0.0
    p95_ms = round(float(np.percentile(latencies_ms, 95)), 3) if latencies_ms else 0.0
    mean_ms = round(float(np.mean(latencies_ms)), 3) if latencies_ms else 0.0

    summary = {
        "mode": mode,
        "total_queries": total,
        "passed_queries": passed,
        "execution_accuracy_pct": accuracy_pct,
        "p50_latency_ms": p50_ms,
        "p95_latency_ms": p95_ms,
        "mean_latency_ms": mean_ms,
        "seed_rows": seed_rows,
        "category_breakdown": {
            cat: {
                **vals,
                "accuracy_pct": round((vals["passed"] / vals["total"]) * 100.0, 2),
            }
            for cat, vals in category_stats.items()
        },
        "details": details,
    }

    print(f"\n=== InsightOS Text-to-SQL Evaluation ({mode}) ===")
    print(f"Dataset Size         : {seed_rows:,} multi-tenant rows")
    print(f"Total Queries        : {total}")
    print(f"Passed Queries       : {passed}")
    print(f"Execution Accuracy   : {accuracy_pct:.2f}%")
    print(f"p50 Query Latency    : {p50_ms:.3f} ms")
    print(f"p95 Query Latency    : {p95_ms:.3f} ms")
    print(f"Mean Query Latency   : {mean_ms:.3f} ms")
    print("\nCategory Breakdown:")
    for cat, stats in summary["category_breakdown"].items():
        print(f"  - {cat:18s}: {stats['passed']}/{stats['total']} ({stats['accuracy_pct']:.2f}%)")

    if output_json:
        with open(output_json, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        print(f"\nSaved detailed results to {output_json}")

    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Text-to-SQL Execution Accuracy & Latency Benchmark")
    parser.add_argument(
        "--eval-file",
        default=os.path.join(os.path.dirname(__file__), "eval_text2sql.json"),
        help="Path to benchmark JSON dataset",
    )
    parser.add_argument(
        "--mode",
        choices=["ground_truth_validation", "live"],
        default="ground_truth_validation",
        help="'ground_truth_validation' runs AST validation + execution on ground-truth SQL; 'live' queries Gemini LLM.",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Shorthand for --mode live (queries Gemini LLM using GEMINI_API_KEY).",
    )
    parser.add_argument("--db-url", default="sqlite:///:memory:", help="SQLAlchemy connection string")
    parser.add_argument("--rows", type=int, default=10000, help="Number of synthetic sales rows to seed if DB is empty")
    parser.add_argument("--output-json", default="", help="Optional path to write JSON benchmark report")
    args = parser.parse_args()

    effective_mode = "live" if args.live else args.mode
    if effective_mode == "live" and not os.getenv("GEMINI_API_KEY"):
        print("ERROR: GEMINI_API_KEY environment variable is not set. Live Gemini eval requires a valid GEMINI_API_KEY.", file=sys.stderr)
        sys.exit(1)

    run_evaluation(
        eval_path=args.eval_file,
        mode=effective_mode,
        db_url=args.db_url,
        seed_rows=args.rows,
        output_json=args.output_json,
    )
