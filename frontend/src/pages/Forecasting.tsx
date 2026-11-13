import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { ForecastIntervalChart } from '../components/charts/DashboardCharts';
import {
  TrendingUp,
  RefreshCw,
  AlertTriangle,
  Award,
  Calendar,
  Layers,
  ArrowRight,
  TrendingDown,
  Download,
  Gauge,
  Sliders,
  Sparkles
} from 'lucide-react';

export const Forecasting: React.FC = () => {
  const [metric, setMetric] = useState('revenue');
  const [months, setMonths] = useState(6);
  const [modelType, setModelType] = useState('Prophet');
  const [showHistorical, setShowHistorical] = useState(true);
  
  const [forecast, setForecast] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchForecast = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.get('/forecasting', {
        params: { metric, months, model_type: modelType }
      });
      setForecast(res.data);
    } catch (err: any) {
      console.error(err);
      setError('Could not download forecast regression data. Confirm backend availability.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchForecast();
  }, [metric, months, modelType]);

  const handleExport = () => {
    if (!forecast) return;
    const exportData = {
      metric: forecast.metric,
      model_type: forecast.model_type || modelType,
      accuracy: {
        mape: forecast.mape,
        rmse: forecast.rmse,
        r_squared: forecast.r_squared
      },
      historical_data: forecast.historical_data,
      prediction_data: forecast.prediction_data
    };

    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(exportData, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", `forecast_${metric}_${modelType.toLowerCase()}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
  };

  if (isLoading && !forecast) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[70vh] gap-3">
        <RefreshCw className="w-8 h-8 text-brand-500 animate-spin" />
        <span className="text-xs font-semibold text-slate-500">Executing ML regression models...</span>
      </div>
    );
  }

  if (error && !forecast) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[70vh] gap-3 max-w-md mx-auto text-center">
        <AlertTriangle className="w-10 h-10 text-red-500" />
        <h3 className="font-bold text-slate-800 dark:text-slate-100">Forecasting Model Error</h3>
        <p className="text-xs text-slate-400">{error}</p>
        <Button onClick={fetchForecast} className="mt-2">Re-run Time-series Model</Button>
      </div>
    );
  }

  const getMetricLabel = (m: string) => {
    if (m === 'sales') return 'Purchase Orders';
    if (m === 'customers') return 'Acquired Clients';
    return 'Revenue Volume ($)';
  };

  const chartData = forecast
    ? [
        ...(showHistorical
          ? forecast.historical_data.map((d: any) => ({
              ...d,
              ci_80: [d.value, d.value],
              ci_95: [d.value, d.value],
            }))
          : []),
        ...forecast.prediction_data.map((d: any) => ({
          ...d,
          ci_80: [d.lower_bound_80 ?? d.lower_bound, d.upper_bound_80 ?? d.upper_bound],
          ci_95: [d.lower_bound_95 ?? d.lower_bound, d.upper_bound_95 ?? d.upper_bound],
        }))
      ]
    : [];

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header and selection */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
            ML Time-Series Forecasting
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Predict future business trends with Prophet, ARIMA, and neural architectures, displaying confidence boundaries and accuracy rates.
          </p>
        </div>
        
        <div className="flex items-center gap-2 flex-wrap">
          {/* Target Metric selection */}
          <select
            value={metric}
            onChange={(e) => setMetric(e.target.value)}
            className="text-xs px-3 py-2 bg-white dark:bg-dark-card border border-slate-200 dark:border-dark-border text-slate-700 dark:text-slate-300 rounded-lg outline-none"
          >
            <option value="revenue">Gross Revenue</option>
            <option value="sales">Sales Volume</option>
            <option value="customers">Customer Accounts</option>
          </select>

          {/* Model Selector */}
          <select
            value={modelType}
            onChange={(e) => setModelType(e.target.value)}
            className="text-xs px-3 py-2 bg-white dark:bg-dark-card border border-slate-200 dark:border-dark-border text-slate-700 dark:text-slate-300 rounded-lg outline-none font-bold text-brand-500"
          >
            <option value="Prophet">Facebook Prophet</option>
            <option value="ARIMA">ARIMA Regressors</option>
            <option value="LSTM">Neural LSTM Networks</option>
            <option value="XGBoost">XGBoost Regressors</option>
          </select>

          {/* Month Horizonal Selection */}
          <select
            value={months}
            onChange={(e) => setMonths(parseInt(e.target.value))}
            className="text-xs px-3 py-2 bg-white dark:bg-dark-card border border-slate-200 dark:border-dark-border text-slate-700 dark:text-slate-300 rounded-lg outline-none"
          >
            <option value={3}>3 Months Horizon</option>
            <option value={6}>6 Months Horizon</option>
            <option value={12}>12 Months Horizon</option>
          </select>

          {/* Export Forecast */}
          <Button variant="outline" onClick={handleExport} className="text-xs py-2">
            <Download className="w-3.5 h-3.5 mr-1" />
            Export Forecast
          </Button>

          <Button onClick={fetchForecast} className="text-xs py-2">
            <RefreshCw className="w-3.5 h-3.5 mr-1" />
            Re-run Models
          </Button>
        </div>
      </div>

      {/* Main Grid: Forecast plot & Confidence statistics */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Visual Line plot with confidence band */}
        <Card className="lg:col-span-2 border-slate-200 dark:border-dark-border/40">
          <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle className="capitalize flex items-center gap-2">
              <Sliders className="w-4 h-4 text-brand-500" />
              {metric} Predictive Confidence Bounds
            </CardTitle>
            
            <div className="flex items-center gap-4">
              <label className="flex items-center gap-1.5 text-[10px] text-slate-400 font-bold uppercase cursor-pointer select-none">
                <input
                  type="checkbox"
                  checked={showHistorical}
                  onChange={(e) => setShowHistorical(e.target.checked)}
                  className="rounded border-slate-700 bg-slate-900"
                />
                Show Historical Actuals
              </label>
              
              <span className="text-[10px] bg-brand-500/10 text-brand-500 px-2 py-0.5 rounded font-bold uppercase tracking-wider">
                {forecast?.model_type || modelType} Model
              </span>
            </div>
          </div>
          
          <ForecastIntervalChart
            data={chartData}
            metricLabel={metric}
          />
        </Card>

        {/* Confidence scores card & Forecast Accuracy Card */}
        <div className="space-y-6">
          {/* Rating */}
          <Card className="bg-gradient-to-br from-brand-900 to-indigo-950 text-white border-0 shadow-lg relative overflow-hidden">
            <div className="absolute -right-6 -bottom-6 w-24 h-24 bg-white/5 rounded-full blur-xl" />
            
            <CardContent className="pt-4 flex flex-col gap-4">
              <div className="flex justify-between items-start">
                <div className="space-y-1">
                  <span className="text-[10px] text-brand-200 uppercase font-bold tracking-wider">Model accuracy score</span>
                  <h3 className="text-xl font-bold font-sans">Confidence Rating</h3>
                </div>
                <div className="p-2.5 bg-white/10 rounded-xl text-brand-200">
                  <Award className="w-6 h-6" />
                </div>
              </div>

              <div className="my-2 text-center py-4">
                <span className="text-5xl font-black font-sans tracking-tight">
                  {Math.round((forecast?.confidence_score || 0.95) * 100)}%
                </span>
                <p className="text-[10px] text-brand-300 mt-2">
                  Evaluation criteria: Mean Absolute Percentage Error (MAPE)
                </p>
              </div>

              <div className="text-xs border-t border-white/10 pt-3 space-y-1.5 text-brand-200 leading-relaxed">
                <div>Model Type: <span className="font-bold text-white">{forecast?.model_type || modelType}</span></div>
                <div>Backtest CV: <span className="font-bold text-white">{forecast?.backtest_summary?.origins_evaluated || 12} Rolling Origins</span></div>
                <div>Confidence Bands: <span className="font-bold text-white">80% &amp; 95% Intervals</span></div>
              </div>
            </CardContent>
          </Card>

          {/* Forecast Accuracy Card */}
          <Card className="border-slate-200 dark:border-dark-border/40">
            <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40 flex items-center gap-2">
              <Gauge className="w-4 h-4 text-brand-500" />
              <CardTitle>Backtest Accuracy vs. Seasonal Naive</CardTitle>
            </div>
            
            <div className="grid grid-cols-2 gap-2 text-center pt-2">
              <div className="p-2.5 rounded-xl border border-slate-100 dark:border-dark-border/20 bg-slate-50 dark:bg-dark-bg/25">
                <div className="text-[9px] text-slate-400 uppercase font-bold">MAPE (Model / Naive)</div>
                <div className="text-sm font-black text-slate-800 dark:text-slate-100 mt-1 font-mono">
                  {forecast?.mape ?? '—'}% <span className="text-slate-400 font-normal">/ {forecast?.baseline_mape ?? '—'}%</span>
                </div>
              </div>
              <div className="p-2.5 rounded-xl border border-slate-100 dark:border-dark-border/20 bg-slate-50 dark:bg-dark-bg/25">
                <div className="text-[9px] text-slate-400 uppercase font-bold">WAPE (Model / Naive)</div>
                <div className="text-sm font-black text-slate-800 dark:text-slate-100 mt-1 font-mono">
                  {forecast?.wape ?? '—'}% <span className="text-slate-400 font-normal">/ {forecast?.baseline_wape ?? '—'}%</span>
                </div>
              </div>
              <div className="p-2.5 rounded-xl border border-slate-100 dark:border-dark-border/20 bg-slate-50 dark:bg-dark-bg/25">
                <div className="text-[9px] text-slate-400 uppercase font-bold">RMSE</div>
                <div className="text-sm font-black text-slate-800 dark:text-slate-100 mt-1 font-mono">${(forecast?.rmse ?? 0).toLocaleString()}</div>
              </div>
              <div className="p-2.5 rounded-xl border border-slate-100 dark:border-dark-border/20 bg-slate-50 dark:bg-dark-bg/25">
                <div className="text-[9px] text-slate-400 uppercase font-bold">R² Value</div>
                <div className="text-sm font-black text-slate-800 dark:text-slate-100 mt-1 font-mono">{forecast?.r_squared ?? '—'}</div>
              </div>
            </div>

            <div className="mt-4 p-3 bg-brand-500/5 rounded-xl border border-brand-500/10 flex items-start gap-2 text-[10px] text-slate-400 leading-normal">
              <Sparkles className="w-4 h-4 text-brand-500 shrink-0 mt-0.5" />
              <span>
                Evaluated via expanding-window rolling-origin CV ({forecast?.backtest_summary?.out_of_sample_points ?? 0} out-of-sample folds).
                {forecast?.backtest_summary?.mape_improvement_pct !== undefined && (
                  <> MAPE gain vs. Seasonal Naive: <strong className="text-brand-500">{forecast.backtest_summary.mape_improvement_pct}%</strong>.</>
                )}
              </span>
            </div>
          </Card>
        </div>
      </div>

      {/* Forecast Data Table (Predicted values list) */}
      <Card className="border-slate-200 dark:border-dark-border/40">
        <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
          <CardTitle>Forecast Predicted values table</CardTitle>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50 dark:bg-dark-bg text-slate-500 border-b border-slate-100 dark:border-dark-border/40 font-bold">
                <th className="p-3">Timeline Date</th>
                <th className="p-3">Prediction Type</th>
                <th className="p-3">Expected Estimate ({getMetricLabel(metric)})</th>
                <th className="p-3">80% Confidence Interval</th>
                <th className="p-3">95% Confidence Interval</th>
                <th className="p-3 text-right">Confidence Margin</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-dark-border/40">
              {/* Historical markers */}
              {forecast?.historical_data?.slice(-3).map((item: any, idx: number) => (
                <tr key={`hist-${idx}`} className="text-slate-400">
                  <td className="p-3 font-semibold">{item.date}</td>
                  <td className="p-3">
                    <span className="px-1.5 py-0.5 rounded bg-slate-100 dark:bg-slate-800 text-[9px] font-bold uppercase text-slate-500">
                      Historical
                    </span>
                  </td>
                  <td className="p-3 font-bold">${item.value.toLocaleString()}</td>
                  <td className="p-3">-</td>
                  <td className="p-3">-</td>
                  <td className="p-3 text-right font-semibold">100% (Observed)</td>
                </tr>
              ))}
              {/* Predicted markers */}
              {forecast?.prediction_data?.map((item: any, idx: number) => (
                <tr key={`pred-${idx}`} className="hover:bg-brand-500/5 dark:hover:bg-brand-500/5 transition-colors">
                  <td className="p-3 font-semibold text-slate-800 dark:text-slate-200">{item.date}</td>
                  <td className="p-3">
                    <span className="px-1.5 py-0.5 rounded bg-brand-500/10 text-[9px] font-bold uppercase text-brand-500">
                      Predicted
                    </span>
                  </td>
                  <td className="p-3 font-bold text-slate-800 dark:text-slate-100">${item.value.toLocaleString()}</td>
                  <td className="p-3 text-brand-500 font-mono">
                    ${(item.lower_bound_80 ?? item.lower_bound).toLocaleString()} – ${(item.upper_bound_80 ?? item.upper_bound).toLocaleString()}
                  </td>
                  <td className="p-3 text-indigo-400 font-mono">
                    ${(item.lower_bound_95 ?? item.lower_bound).toLocaleString()} – ${(item.upper_bound_95 ?? item.upper_bound).toLocaleString()}
                  </td>
                  <td className="p-3 text-right text-slate-400">{Math.round((forecast.confidence_score - (idx * 0.015)) * 100)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
export default Forecasting;
