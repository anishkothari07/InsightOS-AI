import pytest
from app.services.root_cause.contributing_factors import contributing_factors_calculator
from app.services.root_cause.root_cause_engine import root_cause_engine
from app.services.forecast_service import forecast_service
from app.services.analytics import analytics_engine


def test_pvm_variance_decomposition_exact_identity():
    kpis = {
        "Revenue": {"previous_value": 10000.0, "current_value": 8400.0, "percentage_change": -16.0},
        "Quantity": {"previous_value": 200.0, "current_value": 160.0, "percentage_change": -20.0},
        "Orders": {"previous_value": 100.0, "current_value": 80.0, "percentage_change": -20.0},
    }
    pvm = contributing_factors_calculator.calculate_pvm_decomposition(kpis, metrics={})

    # P1 = 10000/200 = 50, P2 = 8400/160 = 52.5 => dP = +2.5, dQ = -40
    assert pvm["p1"] == pytest.approx(50.0)
    assert pvm["p2"] == pytest.approx(52.5)
    assert pvm["price_effect"] == pytest.approx(500.0)      # +2.5 * 200
    assert pvm["volume_effect"] == pytest.approx(-2000.0)   # -40 * 50
    assert pvm["mix_interaction_effect"] == pytest.approx(-100.0)  # +2.5 * -40
    assert pvm["delta_revenue"] == pytest.approx(
        pvm["price_effect"] + pvm["volume_effect"] + pvm["mix_interaction_effect"]
    )
    assert pvm["dominant_driver"] == "Volume"


def test_shap_attribution_across_dimensional_slices():
    # Construct pre-anomaly (Jan-Feb) vs post-anomaly drop (Mar) heavily localized in East / Electronics / Direct
    records = []
    slices = [
        ("East", "Electronics", "Direct", 1200.0, 350.0),
        ("East", "Electronics", "Online", 1100.0, 950.0),
        ("West", "Electronics", "Online", 1000.0, 980.0),
        ("West", "Office", "Direct", 900.0, 890.0),
        ("North", "Office", "Online", 950.0, 940.0),
    ]
    for m_idx, month in enumerate(["2026-01-15", "2026-02-15", "2026-03-15"]):
        for region, category, channel, pre_rev, post_rev in slices:
            rev = post_rev if m_idx == 2 else pre_rev
            records.append({
                "date": month,
                "region": region,
                "category": category,
                "channel": channel,
                "revenue": rev,
                "profit": rev * 0.4,
                "quantity": max(1, int(rev / 50)),
                "orders": 1,
                "customer_id": f"C-{region}-{channel}",
            })

    analytics_out = analytics_engine.analyze_data(records)
    # Inject explicit anomaly for 2026-03 if Z-score threshold didn't trigger on 3 points
    analytics_out["anomalies"] = {
        "revenue": [{"period": "2026-03", "value": 4110.0, "z_score": -2.4, "type": "drop"}]
    }

    rc_out = root_cause_engine.analyze_root_cause(analytics_out)

    assert "pvm_decomposition" in rc_out
    assert rc_out["shap_attributions"] is not None
    shap_info = rc_out["shap_attributions"]
    assert shap_info["model_type"] in ("LightGBM", "DecisionTreeRegressor")
    assert len(shap_info["ranked_drivers"]) > 0
    # Top driver should cite a real dimensional slice and have non-zero |SHAP|
    top_driver = shap_info["ranked_drivers"][0]
    assert top_driver["dimension"] in ("region", "category", "channel")
    assert top_driver["mean_abs_shap"] > 0
    # Explanation should cite both PVM and SHAP statistical drivers
    assert "Price-Volume-Mix (PVM) Variance Decomposition" in rc_out["explanation"]
    assert "SHAP" in rc_out["explanation"]


def test_forecast_backtesting_and_confidence_intervals():
    for model_type in ["Prophet", "ARIMA", "XGBoost", "LSTM"]:
        res = forecast_service.generate_forecast("revenue", periods_months=6, model_type=model_type)

        assert res["mape"] >= 0.0
        assert res["wape"] >= 0.0
        assert res["baseline_mape"] >= 0.0
        assert res["baseline_wape"] >= 0.0
        assert res["backtest_summary"]["baseline_model"] == "SeasonalNaive"
        assert res["backtest_summary"]["origins_evaluated"] >= 6
        assert len(res["prediction_data"]) == 6

        for pt in res["prediction_data"]:
            assert pt["lower_bound_95"] <= pt["lower_bound_80"] <= pt["value"]
            assert pt["value"] <= pt["upper_bound_80"] <= pt["upper_bound_95"]

        assert "80%" in res["confidence_intervals"]
        assert "95%" in res["confidence_intervals"]
        assert len(res["confidence_intervals"]["80%"]) == 6
        assert len(res["confidence_intervals"]["95%"]) == 6

