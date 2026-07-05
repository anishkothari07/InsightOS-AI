import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import {
  RevenueTrendChart,
  SalesByRegionChart,
  ProductPerformanceChart,
  CustomerGrowthChart
} from '../components/charts/DashboardCharts';
import { BarChart3, TrendingUp, RefreshCw, AlertTriangle, Download, ArrowRight, Table } from 'lucide-react';

export const Analytics: React.FC = () => {
  const [stats, setStats] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'trends' | 'regions' | 'products' | 'customers'>('trends');

  const fetchStats = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.get('/dashboards/stats');
      setStats(res.data);
    } catch (err: any) {
      console.error(err);
      setError('Could not pull deep metrics. Check connectivity settings.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, []);

  if (isLoading && !stats) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[70vh] gap-3">
        <RefreshCw className="w-8 h-8 text-brand-500 animate-spin" />
        <span className="text-xs font-semibold text-slate-500">Compiling historical index...</span>
      </div>
    );
  }

  if (error && !stats) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[70vh] gap-3 max-w-md mx-auto text-center">
        <AlertTriangle className="w-10 h-10 text-red-500" />
        <h3 className="font-bold text-slate-800 dark:text-slate-100">Index Load Issue</h3>
        <p className="text-xs text-slate-400">{error}</p>
        <Button onClick={fetchStats} className="mt-2">Retry Loading Analytics</Button>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Page header controls */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
            Performance Analytics Console
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Evaluate time-series cycles, product-category weight variables, and regional breakdowns.
          </p>
        </div>
        
        <div className="flex items-center gap-2">
          <Button variant="outline" onClick={fetchStats} className="flex items-center gap-1 text-[11px] py-1.5">
            <RefreshCw className="w-3.5 h-3.5" />
            Sync Metrics
          </Button>
        </div>
      </div>

      {/* Tabs selectors bar */}
      <div className="flex border-b border-slate-200 dark:border-dark-border/60 gap-1 overflow-x-auto pb-px">
        <button
          onClick={() => setActiveTab('trends')}
          className={`px-4 py-2.5 text-xs font-semibold border-b-2 transition-all ${
            activeTab === 'trends'
              ? 'border-brand-500 text-brand-500'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Trend Analytics
        </button>
        <button
          onClick={() => setActiveTab('regions')}
          className={`px-4 py-2.5 text-xs font-semibold border-b-2 transition-all ${
            activeTab === 'regions'
              ? 'border-brand-500 text-brand-500'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Regional Breaks
        </button>
        <button
          onClick={() => setActiveTab('products')}
          className={`px-4 py-2.5 text-xs font-semibold border-b-2 transition-all ${
            activeTab === 'products'
              ? 'border-brand-500 text-brand-500'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Product Share
        </button>
        <button
          onClick={() => setActiveTab('customers')}
          className={`px-4 py-2.5 text-xs font-semibold border-b-2 transition-all ${
            activeTab === 'customers'
              ? 'border-brand-500 text-brand-500'
              : 'border-transparent text-slate-400 hover:text-slate-200'
          }`}
        >
          Client Accounts Growth
        </button>
      </div>

      {/* Active tab content container */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Visual Chart Area */}
        <Card className="lg:col-span-2">
          <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle className="capitalize">
              {activeTab} Assessment Graphic
            </CardTitle>
            <span className="text-[10px] bg-brand-500/10 text-brand-500 px-2 py-0.5 rounded font-bold uppercase tracking-wider">
              Live Feed
            </span>
          </div>

          {activeTab === 'trends' && <RevenueTrendChart data={stats?.revenue_trend || []} />}
          {activeTab === 'regions' && <SalesByRegionChart data={stats?.sales_by_region || []} />}
          {activeTab === 'products' && <ProductPerformanceChart data={stats?.product_performance || []} />}
          {activeTab === 'customers' && <CustomerGrowthChart data={stats?.customer_growth || []} />}
        </Card>

        {/* Dynamic Context Card Details */}
        <div className="space-y-6">
          {/* Statistical Breakdown Box */}
          <Card>
            <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
              <CardTitle>Metric Audit Assessment</CardTitle>
            </div>
            
            {activeTab === 'trends' && (
              <div className="space-y-3.5 text-xs">
                <p className="text-slate-400">Monthly revenue trends demonstrate steady sequential acceleration during H1 2026.</p>
                <div className="p-3 bg-slate-50 dark:bg-dark-bg/60 rounded-xl border border-slate-100 dark:border-dark-border/40">
                  <div className="font-semibold text-slate-700 dark:text-slate-300">CAGR Growth</div>
                  <div className="text-lg font-black text-brand-500 mt-1">+5.25% Monthly Compounding</div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Peak Month:</span>
                    <span className="font-semibold text-slate-800 dark:text-slate-200">June ($238,000)</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Low Month:</span>
                    <span className="font-semibold text-slate-800 dark:text-slate-200">January ($180,000)</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Average Profit Margin:</span>
                    <span className="font-semibold text-emerald-500">68.4%</span>
                  </div>
                </div>
              </div>
            )}

            {activeTab === 'regions' && (
              <div className="space-y-3.5 text-xs">
                <p className="text-slate-400">Territory segmentation highlights substantial market expansion in the North Region.</p>
                <div className="space-y-2">
                  {stats?.sales_by_region?.map((r: any, idx: number) => (
                    <div key={idx} className="flex items-center justify-between py-1.5 border-b border-slate-100 dark:border-dark-border/10 last:border-0">
                      <span className="font-semibold text-slate-700 dark:text-slate-300">{r.region}</span>
                      <span className="font-bold text-slate-800 dark:text-slate-100">${r.sales.toLocaleString()}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === 'products' && (
              <div className="space-y-3.5 text-xs">
                <p className="text-slate-400">Revenue allocations by vertical core products, driving high contract values.</p>
                <div className="space-y-2">
                  {stats?.product_performance?.map((p: any, idx: number) => (
                    <div key={idx} className="flex justify-between py-1.5 border-b border-slate-100 dark:border-dark-border/10 last:border-0">
                      <span className="text-slate-400 truncate max-w-[60%]">{p.category}</span>
                      <span className="font-semibold text-slate-800 dark:text-slate-200">${p.value.toLocaleString()}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === 'customers' && (
              <div className="space-y-3.5 text-xs">
                <p className="text-slate-400">Customer expansion rates trace positive account expansions.</p>
                <div className="p-3 bg-slate-50 dark:bg-dark-bg/60 rounded-xl border border-slate-100 dark:border-dark-border/40">
                  <div className="font-semibold text-slate-700 dark:text-slate-300">Client Retention Net</div>
                  <div className="text-lg font-black text-emerald-500 mt-1">118.5% NDRA</div>
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Total Accounts:</span>
                    <span className="font-bold text-slate-800 dark:text-slate-100">2,480 Active</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-slate-400">Average Contract Size:</span>
                    <span className="font-bold text-slate-800 dark:text-slate-100">$502 LTV/mo</span>
                  </div>
                </div>
              </div>
            )}
          </Card>
        </div>
      </div>
    </div>
  );
};
