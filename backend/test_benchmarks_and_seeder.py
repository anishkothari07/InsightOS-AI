import json
import os
from generate_sales import generate_sales_dataframe
from benchmarks.run_eval import run_evaluation


def test_generate_sales_100k_multi_tenant_with_anomaly():
    df = generate_sales_dataframe(
        num_rows=100000,
        num_orgs=4,
        seed=42,
        inject_anomalies=True,
        anomaly_org=1,
        anomaly_month="2026-06",
        anomaly_type="drop",
    )
    assert len(df) == 100000
    assert set(df["organization_id"].unique()) == {1, 2, 3, 4}

    # Verify seasonal uplift in Q4 (Nov/Dec) vs January
    org1 = df[df["organization_id"] == 1].copy()
    org1["month"] = org1["date"].dt.month
    jan_avg = org1[org1["month"] == 1]["amount"].mean()
    dec_avg = org1[org1["month"] == 12]["amount"].mean()
    assert dec_avg > jan_avg

    # Verify injected anomaly in org 1, 2026-06, Bangalore, Online drops below sibling months
    org1["ym"] = org1["date"].dt.strftime("%Y-%m")
    blr_online = org1[(org1["city"] == "Bangalore") & (org1["sales_channel"] == "Online")]
    jun_avg = blr_online[blr_online["ym"] == "2026-06"]["amount"].mean()
    may_avg = blr_online[blr_online["ym"] == "2026-05"]["amount"].mean()
    assert jun_avg < may_avg * 0.7


def test_text2sql_benchmark_suite_25_queries():
    eval_path = os.path.join(os.path.dirname(__file__), "benchmarks", "eval_text2sql.json")
    with open(eval_path, "r", encoding="utf-8") as f:
        cases = json.load(f)
    assert len(cases) == 25

    summary = run_evaluation(
        eval_path=eval_path,
        mode="ground_truth_validation",
        db_url="sqlite:///:memory:",
        seed_rows=5000,
    )
    assert summary["total_queries"] == 25
    assert summary["execution_accuracy_pct"] == 100.0
    assert summary["p50_latency_ms"] >= 0.0
    assert summary["p95_latency_ms"] >= summary["p50_latency_ms"]

