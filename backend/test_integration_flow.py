import pytest
from app.services.analytics import analytics_engine
from app.services.root_cause import root_cause_engine
from app.services.insights import insight_generator
from app.services.business_advisor import advisor_engine

def test_end_to_end_data_pipeline():
    """
    Simulates the full end-to-end integration flow of structured data:
    Raw Query Result -> Analytics -> Root Cause -> Insights -> Business Advisor.
    """
    
    # 1. Raw Query Result from AI SQL Agent execution
    # Simulated daily sales dataset showing a clear demand drop in Feb 2026 vs Jan 2026
    raw_query_results = [
        # Jan 2026: Steady high sales volume
        {"date": "2026-01-01", "amount": 1000.0, "profit": 500.0, "quantity": 10, "customer_id": "C1", "orders": 1},
        {"date": "2026-01-10", "amount": 1200.0, "profit": 600.0, "quantity": 12, "customer_id": "C2", "orders": 1},
        {"date": "2026-01-20", "amount": 1100.0, "profit": 550.0, "quantity": 11, "customer_id": "C1", "orders": 1},
        # Feb 2026: Severe drop in orders & volume
        {"date": "2026-02-01", "amount": 400.0, "profit": 200.0, "quantity": 4, "customer_id": "C3", "orders": 1},
        {"date": "2026-02-10", "amount": 500.0, "profit": 250.0, "quantity": 5, "customer_id": "C1", "orders": 1}
    ]

    # 2. Analytics Engine
    analytics_out = analytics_engine.analyze_data(raw_query_results)
    assert "metrics" in analytics_out
    assert "kpis" in analytics_out
    assert "trends" in analytics_out
    assert "anomalies" in analytics_out
    assert analytics_out["metrics"]["Total Revenue"] == 4200.0
    
    # Confirm revenue contracted MoM (Feb revenue = 900 vs Jan = 3300, -72.7%)
    rev_kpi = analytics_out["kpis"]["Revenue"]
    assert rev_kpi["percentage_change"] < 0.0

    # 3. Root Cause Engine
    rc_out = root_cause_engine.analyze_root_cause(analytics_out)
    assert "primary_cause" in rc_out
    assert "explanation" in rc_out
    assert "contributions" in rc_out
    
    # Verify that Demand Reduction is caught or evaluated
    assert rc_out["primary_cause"] in ["Demand Reduction", "Retention Issue", "Unclassified Variation"]
    assert len(rc_out["affected_metrics"]) > 0

    # 4. Insight Generator (using deterministic safe fallback mode for mock key validation)
    insight_out = insight_generator.generate_insights(analytics_out, rc_out)
    assert "summary" in insight_out
    assert "findings" in insight_out
    assert "recommendations" in insight_out

    # 5. Business Advisor
    advisor_out = advisor_engine.generate_recommendations(analytics_out, rc_out)
    assert "recommendations" in advisor_out
    assert "priority_actions" in advisor_out
    assert "confidence_summary" in advisor_out
    
    # Ensure Categories and Impact details are appended correctly
    recs = advisor_out["recommendations"]
    assert len(recs) > 0
    assert recs[0]["category"] in ["Marketing", "Customer Success", "Finance", "Pricing", "Inventory"]
    assert recs[0]["expected_revenue_impact"] is not None
    assert recs[0]["time_to_impact"] is not None
