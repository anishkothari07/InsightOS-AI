import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { InsightCard } from '../components/ui/InsightCard';
import {
  RevenueTrendChart,
  SalesByRegionChart,
  ProductPerformanceChart,
  CustomerGrowthChart,
  ForecastIntervalChart
} from '../components/charts/DashboardCharts';
import {
  DollarSign,
  ShoppingCart,
  Users as UsersIcon,
  TrendingUp,
  Percent,
  Calendar,
  Filter,
  RefreshCw,
  AlertTriangle,
  ArrowRight
} from 'lucide-react';
import { Link } from 'react-router-dom';

export const Dashboard: React.FC = () => {
  // Filters
  const [region, setRegion] = useState('');
  const [category, setCategory] = useState('');
  const [startDate, setStartDate] = useState('');
  const [endDate, setEndDate] = useState('');
  
  // States
  const [stats, setStats] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchStats = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params: any = {};
      if (region) params.region = region;
      if (category) params.category = category;
      if (startDate) params.start_date = startDate;
      if (endDate) params.end_date = endDate;
      
      const res = await api.get('/dashboards/stats', { params });
      setStats(res.data);
    } catch (err: any) {
      console.error(err);
      setError('Failed to fetch dashboard intelligence. Verify backend status.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchStats();
  }, [region, category, startDate, endDate]);

  const clearFilters = () => {
    setRegion('');
    setCategory('');
    setStartDate('');
    setEndDate('');
  };

  if (isLoading && !stats) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[70vh] gap-3">
        <RefreshCw className="w-8 h-8 text-brand-500 animate-spin" />
        <span className="text-xs font-semibold text-slate-500">Consolidating dashboard intelligence...</span>
      </div>
    );
  }

  if (error && !stats) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[70vh] gap-3 max-w-md mx-auto text-center">
        <AlertTriangle className="w-10 h-10 text-red-500" />
        <h3 className="font-bold text-slate-800 dark:text-slate-100">Analytics Connection Issue</h3>
        <p className="text-xs text-slate-400">{error}</p>
        <Button onClick={fetchStats} className="mt-2">Retry Loading Console</Button>
      </div>
    );
  }

  const kpis = stats?.kpis || {};

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Filters Bar */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 p-4 rounded-xl border border-slate-200 dark:border-dark-border/60 bg-white dark:bg-dark-card shadow-sm transition-all">
        <div className="flex items-center gap-2 text-slate-700 dark:text-slate-200">
          <Filter className="w-4 h-4 text-brand-500" />
          <span className="text-xs font-bold uppercase tracking-wider">Dashboard Filters</span>
        </div>
        
        <div className="grid grid-cols-2 md:grid-cols-4 gap-2 items-center flex-1 lg:max-w-4xl lg:justify-end">
          {/* Date Picker Start */}
          <div className="relative">
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full text-[11px] px-2.5 py-1.5 bg-slate-50 dark:bg-dark-bg border border-slate-200 dark:border-dark-border text-slate-700 dark:text-slate-300 rounded-lg outline-none"
            />
          </div>

          {/* Region selector */}
          <select
            value={region}
            onChange={(e) => setRegion(e.target.value)}
            className="text-[11px] px-2.5 py-1.5 bg-slate-50 dark:bg-dark-bg border border-slate-200 dark:border-dark-border text-slate-700 dark:text-slate-300 rounded-lg outline-none"
          >
            <option value="">All Regions</option>
            <option value="North">North</option>
            <option value="West">West</option>
            <option value="South">South</option>
            <option value="East">East</option>
          </select>

          {/* Category selector */}
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="text-[11px] px-2.5 py-1.5 bg-slate-50 dark:bg-dark-bg border border-slate-200 dark:border-dark-border text-slate-700 dark:text-slate-300 rounded-lg outline-none"
          >
            <option value="">All Categories</option>
            <option value="SaaS">Enterprise SaaS</option>
            <option value="Hardware">Hardware Nodes</option>
            <option value="Services">Consulting Packs</option>
          </select>

          {/* Clear filters button */}
          {(region || category || startDate || endDate) && (
            <Button variant="outline" onClick={clearFilters} className="py-1.5 text-[10px]">
              Clear Filters
            </Button>
          )}
        </div>
      </div>

      {/* AI Insights Card Row */}
      {stats && (
        <InsightCard 
          kpis={stats.kpis} 
          filters={{ region, category, start_date: startDate, end_date: endDate }} 
        />
      )}

      {/* KPI Cards Grid */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        {/* Revenue KPI */}
        <Card hoverable className="relative overflow-hidden">
          <div className="absolute right-4 top-4 bg-brand-500/10 p-2 rounded-lg text-brand-500">
            <DollarSign className="w-5 h-5" />
          </div>
          <CardContent className="pt-2">
            <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Gross Revenue</div>
            <div className="text-2xl font-black text-slate-800 dark:text-slate-100 mt-1.5">
              ${kpis.revenue?.value.toLocaleString()}
            </div>
            <div className={`text-[10px] font-bold mt-2 flex items-center gap-1 ${
              kpis.revenue?.trend === 'up' ? 'text-emerald-500' : 'text-red-500'
            }`}>
              {kpis.revenue?.change} vs target
            </div>
          </CardContent>
        </Card>

        {/* Orders KPI */}
        <Card hoverable className="relative overflow-hidden">
          <div className="absolute right-4 top-4 bg-emerald-500/10 p-2 rounded-lg text-emerald-500">
            <ShoppingCart className="w-5 h-5" />
          </div>
          <CardContent className="pt-2">
            <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Purchase Orders</div>
            <div className="text-2xl font-black text-slate-800 dark:text-slate-100 mt-1.5">
              {kpis.orders?.value.toLocaleString()}
            </div>
            <div className={`text-[10px] font-bold mt-2 flex items-center gap-1 ${
              kpis.orders?.trend === 'up' ? 'text-emerald-500' : 'text-red-500'
            }`}>
              {kpis.orders?.change} monthly avg
            </div>
          </CardContent>
        </Card>

        {/* Customers KPI */}
        <Card hoverable className="relative overflow-hidden">
          <div className="absolute right-4 top-4 bg-amber-500/10 p-2 rounded-lg text-amber-500">
            <UsersIcon className="w-5 h-5" />
          </div>
          <CardContent className="pt-2">
            <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Acquired Clients</div>
            <div className="text-2xl font-black text-slate-800 dark:text-slate-100 mt-1.5">
              {kpis.customers?.value.toLocaleString()}
            </div>
            <div className={`text-[10px] font-bold mt-2 flex items-center gap-1 ${
              kpis.customers?.trend === 'up' ? 'text-emerald-500' : 'text-red-500'
            }`}>
              {kpis.customers?.change} YTD growth
            </div>
          </CardContent>
        </Card>

        {/* Profit KPI */}
        <Card hoverable className="relative overflow-hidden">
          <div className="absolute right-4 top-4 bg-purple-500/10 p-2 rounded-lg text-purple-500">
            <TrendingUp className="w-5 h-5" />
          </div>
          <CardContent className="pt-2">
            <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">Net Profit</div>
            <div className="text-2xl font-black text-slate-800 dark:text-slate-100 mt-1.5">
              ${kpis.profit?.value.toLocaleString()}
            </div>
            <div className={`text-[10px] font-bold mt-2 flex items-center gap-1 ${
              kpis.profit?.trend === 'up' ? 'text-emerald-500' : 'text-red-500'
            }`}>
              {kpis.profit?.change} variance
            </div>
          </CardContent>
        </Card>

        {/* Growth Percentage KPI */}
        <Card hoverable className="relative overflow-hidden">
          <div className="absolute right-4 top-4 bg-indigo-500/10 p-2 rounded-lg text-indigo-500">
            <Percent className="w-5 h-5" />
          </div>
          <CardContent className="pt-2">
            <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">YoY Growth</div>
            <div className="text-2xl font-black text-slate-800 dark:text-slate-100 mt-1.5">
              {kpis.growth?.value}%
            </div>
            <div className="text-[10px] font-bold mt-2 text-emerald-500 flex items-center gap-1">
              +3.2% vs baseline
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Trend analysis line/area chart */}
        <Card className="lg:col-span-2">
          <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle>Revenue Trend & Profit Performance</CardTitle>
            <span className="text-[10px] bg-brand-500/10 text-brand-500 px-2 py-0.5 rounded font-bold uppercase tracking-wider">Dynamic Chart</span>
          </div>
          <RevenueTrendChart data={stats?.revenue_trend || []} />
        </Card>

        {/* Sales by Region bar chart */}
        <Card>
          <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle>Sales Distribution by Region</CardTitle>
            <span className="text-[10px] bg-emerald-500/10 text-emerald-500 px-2 py-0.5 rounded font-bold uppercase tracking-wider">Spatial Data</span>
          </div>
          <SalesByRegionChart data={stats?.sales_by_region || []} />
        </Card>
      </div>

      {/* Secondary Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Product Performance pie chart */}
        <Card>
          <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle>Product Performance Mix</CardTitle>
            <span className="text-[10px] bg-purple-500/10 text-purple-500 px-2 py-0.5 rounded font-bold uppercase tracking-wider">Categories</span>
          </div>
          <ProductPerformanceChart data={stats?.product_performance || []} />
        </Card>

        {/* Customer Growth line chart */}
        <Card>
          <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle>Customer Growth Velocity</CardTitle>
            <span className="text-[10px] bg-blue-500/10 text-blue-500 px-2 py-0.5 rounded font-bold uppercase tracking-wider">Velocity</span>
          </div>
          <CustomerGrowthChart data={stats?.customer_growth || []} />
        </Card>

        {/* Forecast Revenue Card */}
        <Card>
          <div className="flex justify-between items-center mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle>Revenue Forecast (Q3 Prediction)</CardTitle>
            <Link to="/forecasting" className="text-[10px] text-brand-500 hover:underline flex items-center gap-1 font-semibold">
              Forecast Console
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          <ForecastIntervalChart data={stats?.monthly_forecast || []} metricLabel="Revenue" />
        </Card>
      </div>

      {/* Tables Row */}
      <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
        {/* Recent Transactions Table */}
        <Card className="xl:col-span-2 overflow-hidden">
          <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle>Recent Business Transactions Ledger</CardTitle>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-50 dark:bg-dark-bg text-slate-500 border-b border-slate-100 dark:border-dark-border/40 font-bold">
                  <th className="p-3">TX ID</th>
                  <th className="p-3">Customer</th>
                  <th className="p-3">Region</th>
                  <th className="p-3">Category</th>
                  <th className="p-3">Amount</th>
                  <th className="p-3">Status</th>
                  <th className="p-3 text-right">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-dark-border/40">
                {stats?.recent_transactions?.map((tx: any) => (
                  <tr key={tx.id} className="hover:bg-slate-50/50 dark:hover:bg-dark-bg/30 transition-colors">
                    <td className="p-3 font-semibold text-slate-800 dark:text-slate-200">{tx.id}</td>
                    <td className="p-3">{tx.customer}</td>
                    <td className="p-3">{tx.region}</td>
                    <td className="p-3">{tx.category}</td>
                    <td className="p-3 font-medium">${tx.amount.toLocaleString()}</td>
                    <td className="p-3">
                      <span className={`inline-block px-2 py-0.5 rounded-full text-[9px] font-bold ${
                        tx.status === 'completed' 
                          ? 'bg-emerald-500/10 text-emerald-500' 
                          : tx.status === 'pending'
                          ? 'bg-amber-500/10 text-amber-500'
                          : 'bg-red-500/10 text-red-500'
                      }`}>
                        {tx.status}
                      </span>
                    </td>
                    <td className="p-3 text-right text-slate-400">{tx.date}</td>
                  </tr>
                ))}
                {(!stats?.recent_transactions || stats.recent_transactions.length === 0) && (
                  <tr>
                    <td colSpan={7} className="p-8 text-center text-slate-400">No records found matching filters.</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>

        {/* Top Customers & Top Products */}
        <div className="space-y-6">
          {/* Top Customers */}
          <Card>
            <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
              <CardTitle>Top Customer Expand Accounts</CardTitle>
            </div>
            <div className="space-y-3">
              {stats?.top_customers?.map((customer: any, idx: number) => (
                <div key={idx} className="flex items-center justify-between text-xs py-1 border-b border-slate-100 dark:border-dark-border/20 last:border-0 pb-2">
                  <div className="flex items-center gap-2.5">
                    <span className="w-5 h-5 rounded-full bg-slate-100 dark:bg-slate-800 font-bold flex items-center justify-center text-slate-500">
                      {idx + 1}
                    </span>
                    <div>
                      <div className="font-semibold text-slate-700 dark:text-slate-200">{customer.name}</div>
                      <div className="text-[10px] text-slate-400">{customer.region} Region</div>
                    </div>
                  </div>
                  <div className="text-right">
                    <div className="font-bold text-slate-800 dark:text-slate-100">${customer.spent.toLocaleString()}</div>
                    <div className="text-[10px] text-slate-400">{customer.orders} orders</div>
                  </div>
                </div>
              ))}
            </div>
          </Card>

          {/* Top Products */}
          <Card>
            <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
              <CardTitle>Top Selling Analytics Products</CardTitle>
            </div>
            <div className="space-y-3">
              {stats?.top_products?.slice(0, 3).map((prod: any, idx: number) => (
                <div key={idx} className="flex items-center justify-between text-xs py-1 border-b border-slate-100 dark:border-dark-border/20 last:border-0 pb-2">
                  <div className="flex flex-col gap-0.5 max-w-[70%]">
                    <span className="font-semibold text-slate-700 dark:text-slate-200 truncate">{prod.name}</span>
                    <span className="text-[10px] text-slate-400">{prod.category}</span>
                  </div>
                  <div className="text-right">
                    <div className="font-bold text-slate-800 dark:text-slate-100">${prod.revenue.toLocaleString()}</div>
                    <div className="text-[10px] text-slate-400">{prod.sales_count} licenses</div>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
};
