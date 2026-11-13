# InsightOS AI — Autonomous Multi-Tenant BI & Decision Intelligence Platform

InsightOS AI is a production-grade, multi-tenant Business Intelligence and Decision Intelligence platform combining AST-hardened Text-to-SQL with self-healing query repair, quantitative Root-Cause Analysis (PVM variance decomposition + LightGBM/SHAP attribution), and rolling-origin backtested time-series forecasting.

---

## System Architecture

```mermaid
flowchart TD
    UI["React + TypeScript + Recharts UI (Frontend)"] -->|JWT Bearer Auth| API["FastAPI Router Layer"]
    API --> TS["TenantSession Context & RBAC Isolation"]

    subgraph TextToSQL ["Text-to-SQL & Self-Healing Pipeline"]
        Q["Natural Language Question + Chat History"] --> GEN["sql_generator.py (Gemini LLM / Schema Context)"]
        GEN --> VAL["sql_validator.py (sqlglot AST Parser + Schema Check + LIMIT 1000)"]
        VAL --> EXEC["query_executor.py (Parameterized :org_id Execution)"]
        EXEC -->|Syntax / Execution Error| HEAL["1-Retry Self-Healing Loop (Traceback + Schema -> sql_generator.regenerate_sql)"]
        HEAL --> VAL
    end

    TS --> TextToSQL
    EXEC --> AN["Analytics Engine (Normalizer, Metrics, KPIs, Trends, Z-Score Anomalies)"]

    subgraph Diagnostics ["Statistical Root-Cause & Decision Engine"]
        AN --> PVM["Price-Volume-Mix (PVM) Decomposition"]
        AN --> RULES["Deterministic Business Rules Engine"]
        AN --> SHAP["LightGBM / DecisionTree + SHAP TreeExplainer"]
        PVM --> EXP["explanation_builder.py & Grounded LLM Insights"]
        RULES --> EXP
        SHAP --> EXP
    end

    TS --> FC["Forecasting Service (Rolling-Origin CV vs. Seasonal Naive + 80%/95% CIs)"]
    API --> DB[("MySQL / PostgreSQL (Multi-Tenant Tables + Summaries)")]
    API --> REDIS[("Redis Cache")]
```

---

## Security Guardrails

1. **AST-Level SQL Validation (`backend/app/services/ai/sql_validator.py`)**
   - Uses `sqlglot` AST parsing (replacing fragile regex checks) across PostgreSQL, MySQL, and SQLite dialects.
   - Enforces a strict read-only root allowlist (`SELECT`, `WITH` CTEs, `UNION`/`INTERSECT`/`EXCEPT`) and walks the entire AST to block `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, `GRANT`, `REVOKE`, `CREATE`, `MERGE`, `CALL`, and multi-statement queries.
   - Verifies all referenced physical tables and columns against the live tenant schema from `schema_service.py`.
   - Automatically injects `LIMIT 1000` when absent and caps any user/LLM-supplied `LIMIT > 1000`.
   - Runs database query-planner `EXPLAIN` verification before execution.
2. **1-Retry Self-Healing Execution (`query_executor.py`, `sql_pipeline.py`)**
   - On database syntax or runtime errors, rolls back the failed transaction, captures the error traceback and schema metadata, calls `sql_generator.regenerate_sql(...)`, and re-validates via `sql_validator` before failing. Explicit `Security Alert:` policy violations are never retried.
3. **Multi-Tenant Isolation & Credential Protection**
   - Every request resolves `org_id` from verified HS256 JWT claims and enforces tenant scoping via `TenantSession` (`backend/app/services/tenant_session.py`) and parameterized `:org_id` bindings.
   - External data source credentials are encrypted at rest using Fernet symmetric encryption (`backend/app/services/encryption.py`).

---

## Statistical Methodology

### 1. Quantitative Price-Volume-Mix (PVM) Decomposition
Implemented in `backend/app/services/root_cause/contributing_factors.py`:

$$\Delta \text{Revenue} = (\Delta P \times Q_1) + (\Delta Q \times P_1) + (\Delta P \times \Delta Q)$$

- **Price Effect** $(\Delta P \times Q_1)$: Revenue variance attributable to average unit price / AOV shifts at baseline volume.
- **Volume Effect** $(\Delta Q \times P_1)$: Revenue variance attributable to unit quantity / order volume changes at baseline price.
- **Mix / Interaction Effect** $(\Delta P \times \Delta Q)$: Joint price-volume interaction term.

### 2. Pre- vs. Post-Anomaly SHAP Driver Attribution
- When `anomaly_detector.py` flags a statistical outlier, `contributing_factors.py` partitions dimensional records (`region`, `category`, `channel`) into pre- and post-anomaly windows.
- Trains a deterministic `LightGBM` regressor (`random_state=42`, with `DecisionTreeRegressor` fallback for small samples) and computes `shap.TreeExplainer` values over the post-anomaly slice.
- Ranked dimensional drivers (`mean_abs_shap`, signed `mean_shap_impact`, direction) are passed directly to `explanation_builder.py` and `prompt_builder.py` so executive narratives cite exact statistical drivers.

### 3. Rolling-Origin Backtested Forecasting
Implemented in `backend/app/services/forecast_service.py`:
- Evaluates candidate models (`Prophet` structural Trend + Fourier harmonics, `ARIMA` via `SARIMAX`, `XGBoost` via `LGBMRegressor`, `LSTM`-style regularized harmonics) using **expanding-window rolling-origin cross-validation** against a **Seasonal Naive** ($s = 12$) baseline.
- Reports out-of-fold **MAPE**, **WAPE**, **RMSE**, **$R^2$**, baseline comparison metrics, and horizon-widening **80%** ($z = 1.28155$) and **95%** ($z = 1.95996$) prediction intervals rendered as shaded confidence bands in `frontend/src/pages/Forecasting.tsx`.

---

## Benchmark Results

### Text-to-SQL Execution Benchmark (`backend/benchmarks/run_eval.py`)
Evaluated on **25 business analytics queries** (`backend/benchmarks/eval_text2sql.json`) against **100,000 multi-tenant synthetic sales rows** (generated via `generate_sales.py --rows 100k`):

| Evaluation Mode | Queries | Passed | Execution Accuracy | Latency (p50 / p95) |
| --- | :---: | :---: | :---: | :---: |
| **Ground-Truth AST Validation + Execution** (`--rows 100000`) | 25 | 25 | **100.00%** | **63.63 ms / 214.03 ms** |
| **Live Gemini LLM Generation** (`--rows 100000 --live`) | 25 | — | *Requires `GEMINI_API_KEY`* | *Run locally with key* |

Category breakdown (Ground-Truth AST Validation + Execution):

| Query Category | Queries | Passed | Execution Accuracy |
| --- | :---: | :---: | :---: |
| Aggregations | 8 | 8 | 100.00% |
| Month-over-Month (MoM) Growth | 5 | 5 | 100.00% |
| Cohort Retention | 5 | 5 | 100.00% |
| Window Functions (`RANK`, `LAG`, `PERCENT_RANK`, Running Sum, MA) | 7 | 7 | 100.00% |

### Time-Series Rolling-Origin Backtest (`ForecastService`, 24-month seasonal revenue series)

| Model | MAPE (%) | WAPE (%) | RMSE | $R^2$ | Seasonal Naive Baseline (MAPE / WAPE) |
| --- | :---: | :---: | :---: | :---: | :---: |
| **Prophet (Trend + Fourier)** | 1.65% | 1.64% | 3,463.13 | 0.8330 | 23.09% / 23.06% |
| **LSTM (Regularized Harmonics)** | 1.81% | 1.78% | 3,995.00 | 0.7778 | 23.09% / 23.06% |
| **XGBoost (Trend + LightGBM)** | 2.32% | 2.32% | 4,900.80 | 0.6656 | 23.09% / 23.06% |
| **ARIMA (SARIMAX 1,1,0)** | 3.80% | 3.79% | 8,963.91 | -0.1187 | 23.09% / 23.06% |

---

## Quickstart (Docker Compose)

1. **Configure Environment Variables**
   ```bash
   cp backend/.env.example backend/.env
   cp frontend/.env.example frontend/.env
   # Edit backend/.env to set SECRET_KEY, DB credentials, and optional GEMINI_API_KEY
   ```

2. **Launch Stack**
   ```bash
   docker-compose up --build -d
   ```
   - Frontend: `http://localhost:3000`
   - Backend API & Swagger Docs: `http://localhost:8000/docs`

3. **Seed 100,000+ Multi-Tenant Rows with Seasonality & Injectable Anomalies**
   ```bash
   cd backend
   python generate_sales.py --rows 100k --orgs 4 --anomaly-org 1 --anomaly-month 2026-06 --anomaly-type drop
   ```

4. **Run Tests & Text-to-SQL Benchmarks**
   ```bash
   cd backend
   python -m pytest -v
   python benchmarks/run_eval.py --rows 100000
   # With GEMINI_API_KEY exported for live end-to-end LLM evaluation:
   python benchmarks/run_eval.py --rows 100000 --live
   ```

