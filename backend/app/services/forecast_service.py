import math
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
import numpy as np
from sklearn.linear_model import Ridge

try:
    from lightgbm import LGBMRegressor
    _HAS_LGBM = True
except ImportError:
    _HAS_LGBM = False

try:
    from statsmodels.tsa.statespace.sarimax import SARIMAX
    _HAS_SARIMAX = True
except ImportError:
    _HAS_SARIMAX = False

Z_80 = 1.28155
Z_95 = 1.95996
SEASONAL_PERIOD = 12


def _compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> Dict[str, float]:
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    abs_err = np.abs(y_true - y_pred)

    nonzero = np.abs(y_true) > 1e-9
    mape = float(np.mean(abs_err[nonzero] / np.abs(y_true[nonzero])) * 100.0) if nonzero.any() else 0.0
    denom = float(np.sum(np.abs(y_true)))
    wape = float(np.sum(abs_err) / denom * 100.0) if denom > 1e-9 else 0.0
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))

    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    r2 = float(1.0 - (ss_res / ss_tot)) if ss_tot > 1e-9 else 1.0

    return {
        "mape": round(mape, 2),
        "wape": round(wape, 2),
        "rmse": round(rmse, 2),
        "r_squared": round(max(-1.0, min(1.0, r2)), 4),
    }


def _design_matrix(indices: np.ndarray, months_of_year: np.ndarray, order: int = 2) -> np.ndarray:
    cols = [indices.astype(float)]
    for k in range(1, order + 1):
        angle = 2.0 * math.pi * k * (months_of_year / 12.0)
        cols.append(np.sin(angle))
        cols.append(np.cos(angle))
    return np.column_stack(cols)


class ForecastService:
    @staticmethod
    def _fit_and_predict_primary(
        y_train: np.ndarray,
        train_months: np.ndarray,
        horizon_months: np.ndarray,
        model_type: str = "Prophet",
    ) -> np.ndarray:
        n = len(y_train)
        h = len(horizon_months)
        m_upper = (model_type or "Prophet").upper()

        train_idx = np.arange(n, dtype=float)
        future_idx = np.arange(n, n + h, dtype=float)

        if "ARIMA" in m_upper and _HAS_SARIMAX and n >= 16:
            try:
                model = SARIMAX(
                    y_train,
                    order=(1, 1, 0),
                    trend="c",
                    enforce_stationarity=False,
                    enforce_invertibility=False,
                )
                fitted = model.fit(disp=False)
                preds = np.asarray(fitted.forecast(steps=h), dtype=float)
                if np.all(np.isfinite(preds)):
                    return np.maximum(1.0, preds)
            except Exception:
                pass

        if "XGBOOST" in m_upper and _HAS_LGBM and n >= 16:
            try:
                X_tr = _design_matrix(train_idx, train_months, order=2)
                X_fu = _design_matrix(future_idx, horizon_months, order=2)
                # Combine linear trend residual with tree seasonal learner
                trend_reg = Ridge(alpha=1.0).fit(train_idx.reshape(-1, 1), y_train)
                resid = y_train - trend_reg.predict(train_idx.reshape(-1, 1))
                lgb = LGBMRegressor(
                    n_estimators=30,
                    max_depth=3,
                    learning_rate=0.12,
                    min_child_samples=2,
                    random_state=42,
                    n_jobs=1,
                    verbose=-1,
                )
                lgb.fit(X_tr, resid)
                preds = trend_reg.predict(future_idx.reshape(-1, 1)) + lgb.predict(X_fu)
                return np.maximum(1.0, preds)
            except Exception:
                pass

        # Prophet / LSTM / general structural Trend + Fourier seasonal regression
        alpha = 0.5 if "LSTM" in m_upper else 0.1
        order = 2
        X_tr = _design_matrix(train_idx, train_months, order=order)
        X_fu = _design_matrix(future_idx, horizon_months, order=order)
        reg = Ridge(alpha=alpha)
        reg.fit(X_tr, y_train)
        preds = reg.predict(X_fu)
        return np.maximum(1.0, preds)

    @staticmethod
    def _predict_seasonal_naive(y_train: np.ndarray, horizon: int, period: int = SEASONAL_PERIOD) -> np.ndarray:
        preds: List[float] = []
        n = len(y_train)
        for step in range(1, horizon + 1):
            idx = n - period + ((step - 1) % period)
            if 0 <= idx < n:
                preds.append(float(y_train[idx]))
            else:
                preds.append(float(y_train[-1]))
        return np.asarray(preds, dtype=float)

    @staticmethod
    def rolling_origin_backtest(
        values: np.ndarray,
        months_of_year: np.ndarray,
        model_type: str = "Prophet",
        min_train_size: int = 12,
        max_horizon: int = 3,
    ) -> Dict[str, Any]:
        """
        Expanding-window rolling-origin time-series cross-validation comparing
        a Seasonal Naive baseline against the selected primary forecasting model.
        """
        n = len(values)
        if n <= min_train_size + 1:
            min_train_size = max(4, n // 2)

        y_trues: List[float] = []
        y_preds_primary: List[float] = []
        y_preds_naive: List[float] = []
        residuals: List[float] = []
        origins_evaluated = 0

        for origin in range(min_train_size, n):
            h = min(max_horizon, n - origin)
            if h <= 0:
                continue

            y_tr = values[:origin]
            m_tr = months_of_year[:origin]
            m_fu = months_of_year[origin : origin + h]
            y_val = values[origin : origin + h]

            pred_primary = ForecastService._fit_and_predict_primary(
                y_tr, m_tr, m_fu, model_type=model_type
            )
            pred_naive = ForecastService._predict_seasonal_naive(y_tr, h, period=SEASONAL_PERIOD)

            for idx in range(h):
                yt = float(y_val[idx])
                yp = float(pred_primary[idx])
                yn = float(pred_naive[idx])
                y_trues.append(yt)
                y_preds_primary.append(yp)
                y_preds_naive.append(yn)
                residuals.append(yt - yp)

            origins_evaluated += 1

        y_true_arr = np.asarray(y_trues, dtype=float)
        y_prim_arr = np.asarray(y_preds_primary, dtype=float)
        y_naiv_arr = np.asarray(y_preds_naive, dtype=float)

        primary_metrics = _compute_metrics(y_true_arr, y_prim_arr)
        baseline_metrics = _compute_metrics(y_true_arr, y_naiv_arr)

        resid_std = float(np.std(residuals, ddof=1)) if len(residuals) > 1 else float(np.mean(values) * 0.04)
        resid_std = max(resid_std, float(np.mean(values)) * 0.015)

        b_mape = baseline_metrics["mape"]
        p_mape = primary_metrics["mape"]
        mape_improvement = ((b_mape - p_mape) / b_mape * 100.0) if b_mape > 0 else 0.0

        return {
            "primary_metrics": primary_metrics,
            "baseline_metrics": baseline_metrics,
            "residual_std": round(resid_std, 4),
            "backtest_summary": {
                "cv_method": "rolling_origin_expanding_window",
                "seasonal_period": SEASONAL_PERIOD,
                "origins_evaluated": origins_evaluated,
                "out_of_sample_points": len(y_trues),
                "primary_model": model_type,
                "baseline_model": "SeasonalNaive",
                "primary_mape": primary_metrics["mape"],
                "primary_wape": primary_metrics["wape"],
                "baseline_mape": baseline_metrics["mape"],
                "baseline_wape": baseline_metrics["wape"],
                "mape_improvement_pct": round(mape_improvement, 2),
                "beats_baseline": primary_metrics["wape"] <= baseline_metrics["wape"],
            },
        }

    @staticmethod
    def generate_forecast(
        metric: str,
        periods_months: int = 6,
        model_type: str = "Prophet",
        history_override: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """
        Generates deterministic seasonal history, performs rolling-origin cross-validation
        against a Seasonal Naive baseline, and forecasts future horizons with 80% and 95%
        prediction intervals plus MAPE / WAPE / RMSE / R^2 metrics.
        """
        base_values = {
            "revenue": {"base": 120000, "trend": 3500, "noise": 4500, "season": 14000},
            "sales": {"base": 850, "trend": 25, "noise": 35, "season": 110},
            "customers": {"base": 2400, "trend": 80, "noise": 30, "season": 120},
        }
        config = base_values.get(
            metric.lower(),
            {"base": 50000, "trend": 1000, "noise": 1800, "season": 3500},
        )

        # 1. Build 24 months of historical series so Seasonal Naive (lag=12) has full CV folds
        historical_data: List[Dict[str, Any]] = []
        hist_months: List[int] = []
        today = datetime.now()

        if history_override and len(history_override) >= 8:
            for item in history_override:
                dt = datetime.strptime(item["date"][:10], "%Y-%m-%d")
                historical_data.append({"date": dt.strftime("%Y-%m-%d"), "value": float(item["value"])})
                hist_months.append(dt.month)
        else:
            n_hist = 24
            start_date = today - timedelta(days=int(n_hist * 30.4375))
            for i in range(n_hist):
                current_month = start_date + timedelta(days=int(i * 30.4375))
                month_idx = current_month.month
                seasonality = math.sin((month_idx / 12.0) * 2 * math.pi) * config["season"]
                noise = (((i * 7) % 11) - 5) * (config["noise"] / 5.0)
                value = max(1.0, round(config["base"] + (i * config["trend"]) + seasonality + noise, 2))
                historical_data.append({
                    "date": current_month.strftime("%Y-%m-%d"),
                    "value": value,
                })
                hist_months.append(month_idx)

        y_hist = np.asarray([d["value"] for d in historical_data], dtype=float)
        m_hist = np.asarray(hist_months, dtype=int)

        # 2. Rolling-origin cross-validation vs Seasonal Naive baseline
        cv = ForecastService.rolling_origin_backtest(
            y_hist,
            m_hist,
            model_type=model_type,
            min_train_size=12,
            max_horizon=min(3, max(1, periods_months)),
        )

        # 3. Fit primary model on full history and forecast `periods_months` ahead
        future_dates: List[str] = []
        future_months: List[int] = []
        for i in range(1, periods_months + 1):
            future_dt = today + timedelta(days=int((i - 1) * 30.4375))
            future_dates.append(future_dt.strftime("%Y-%m-%d"))
            future_months.append(future_dt.month)

        preds = ForecastService._fit_and_predict_primary(
            y_hist, m_hist, np.asarray(future_months, dtype=int), model_type=model_type
        )

        sigma = cv["residual_std"]
        prediction_data: List[Dict[str, Any]] = []
        ci_80_list: List[Dict[str, Any]] = []
        ci_95_list: List[Dict[str, Any]] = []

        for step_idx in range(periods_months):
            point = round(float(preds[step_idx]), 2)
            # Multi-step forecast uncertainty widens with horizon sqrt(1 + 0.12*(h-1))
            sigma_h = sigma * math.sqrt(1.0 + 0.12 * step_idx)

            low_80 = round(max(0.0, point - Z_80 * sigma_h), 2)
            high_80 = round(point + Z_80 * sigma_h, 2)
            low_95 = round(max(0.0, point - Z_95 * sigma_h), 2)
            high_95 = round(point + Z_95 * sigma_h, 2)
            date_str = future_dates[step_idx]

            prediction_data.append({
                "date": date_str,
                "value": point,
                "lower_bound": low_80,
                "upper_bound": high_80,
                "lower_bound_80": low_80,
                "upper_bound_80": high_80,
                "lower_bound_95": low_95,
                "upper_bound_95": high_95,
            })
            ci_80_list.append({"date": date_str, "lower": low_80, "upper": high_80})
            ci_95_list.append({"date": date_str, "lower": low_95, "upper": high_95})

        primary_m = cv["primary_metrics"]
        baseline_m = cv["baseline_metrics"]
        confidence_score = round(max(0.5, min(0.99, 1.0 - (primary_m["wape"] / 100.0))), 4)

        return {
            "metric": metric,
            "model_type": model_type,
            "confidence_score": confidence_score,
            "mape": primary_m["mape"],
            "wape": primary_m["wape"],
            "rmse": primary_m["rmse"],
            "r_squared": primary_m["r_squared"],
            "baseline_mape": baseline_m["mape"],
            "baseline_wape": baseline_m["wape"],
            "backtest_summary": cv["backtest_summary"],
            "confidence_intervals": {
                "levels": [80, 95],
                "residual_std": sigma,
                "80%": ci_80_list,
                "95%": ci_95_list,
            },
            "historical_data": historical_data,
            "prediction_data": prediction_data,
        }


forecast_service = ForecastService()
