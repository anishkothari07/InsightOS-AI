import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import {
  ResponsiveContainer,
  LineChart,
  Line,
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  Cell
} from 'recharts';
import {
  Zap,
  Activity,
  Cpu,
  Database,
  RefreshCw,
  Users,
  AlertTriangle,
  Play,
  CheckCircle2
} from 'lucide-react';

export const Benchmarks: React.FC = () => {
  const [datasetBenchmarks, setDatasetBenchmarks] = useState<any[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Concurrency stress test execution states
  const [concurrencyLevel, setConcurrencyLevel] = useState<number>(10);
  const [stressTesting, setStressTesting] = useState(false);
  const [stressResult, setStressResult] = useState<any>(null);
  
  // Summary table comparison states
  const [summaryComparison, setSummaryComparison] = useState<any>(null);
  const [isLoadingSummary, setIsLoadingSummary] = useState(false);
  
  // Historical run log to plot concurrency scaling trends
  const [runLog, setRunLog] = useState<any[]>([
    { concurrency: 10, response_time: 24.2, p95_latency: 45.1, failed: 0, cpu: 8.4 },
    { concurrency: 50, response_time: 42.6, p95_latency: 85.3, failed: 0, cpu: 28.1 },
    { concurrency: 100, response_time: 88.1, p95_latency: 162.8, failed: 0, cpu: 52.3 },
    { concurrency: 500, response_time: 260.4, p95_latency: 480.2, failed: 2, cpu: 88.6 }
  ]);

  // Specific size metric explorer states (100K, 1M, 5M, 10M)
  const [selectedSize, setSelectedSize] = useState<string>('1M');
  const [sizeReport, setSizeReport] = useState<any>(null);
  const [isLoadingReport, setIsLoadingReport] = useState<boolean>(false);

  const fetchSizeReport = async (size: string) => {
    setIsLoadingReport(true);
    try {
      const res = await api.get(`/benchmarks/size-report?size=${size}`);
      setSizeReport(res.data);
    } catch (err) {
      console.error(err);
    } finally {
      setIsLoadingReport(false);
    }
  };

  const fetchDatasetBenchmarks = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.get('/benchmarks');
      setDatasetBenchmarks(res.data.dataset_benchmarks || []);
    } catch (err: any) {
      console.error(err);
      setError('Could not download backend database benchmarks.');
    } finally {
      setIsLoading(false);
    }
  };

  const fetchSummaryComparison = async () => {
    setIsLoadingSummary(true);
    try {
      const res = await api.get('/benchmarks/summary-comparison');
      setSummaryComparison(res.data);
    } catch (err: any) {
      console.error(err);
    } finally {
      setIsLoadingSummary(false);
    }
  };

  useEffect(() => {
    fetchDatasetBenchmarks();
    fetchSummaryComparison();
    fetchSizeReport('1M');
  }, []);

  const triggerStressTest = async () => {
    setStressTesting(true);
    setStressResult(null);
    try {
      const res = await api.post(`/benchmarks/run?concurrency=${concurrencyLevel}`);
      setStressResult(res.data);
      
      // Update running log with the new live run
      setRunLog((prev) => {
        // Filter out existing run of the same concurrency to avoid duplicates
        const filtered = prev.filter(r => r.concurrency !== concurrencyLevel);
        return [...filtered, {
          concurrency: res.data.concurrency,
          response_time: res.data.average_response_time_ms,
          p95_latency: res.data.p95_latency_ms,
          failed: res.data.failed_requests,
          cpu: res.data.cpu_usage_percent
        }].sort((a, b) => a.concurrency - b.concurrency);
      });
    } catch (err: any) {
      console.error(err);
      setError('Error compiling live stress concurrency results.');
    } finally {
      setStressTesting(false);
    }
  };

  if (isLoading && datasetBenchmarks.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[70vh] gap-3">
        <RefreshCw className="w-8 h-8 text-brand-500 animate-spin" />
        <span className="text-xs font-semibold text-slate-500">Retrieving system performance data...</span>
      </div>
    );
  }

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
          Enterprise Database & Concurrency Benchmarks
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Monitor system scaling throughput across millions of rows and execute concurrent stress simulations on MySQL connection pools.
        </p>
      </div>

      {error && (
        <div className="flex items-center gap-2.5 p-3.5 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Dataset size benchmarks section */}
      <div>
        <div className="flex items-center gap-2 mb-4 text-slate-800 dark:text-slate-200">
          <Database className="w-4.5 h-4.5 text-brand-500" />
          <h2 className="text-sm font-bold uppercase tracking-wider">Dataset Query Speed Benchmarks</h2>
        </div>
        
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {datasetBenchmarks.map((bench, idx) => (
            <Card key={idx} hoverable className="relative overflow-hidden border-slate-200 dark:border-dark-border/40">
              <div className="absolute top-0 left-0 h-1.5 w-full bg-brand-500" />
              <CardContent className="pt-4">
                <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider">
                  Dataset Size
                </div>
                <div className="text-lg font-black text-slate-800 dark:text-slate-100 mt-1">
                  {bench.dataset_size}
                </div>
                
                <div className="mt-4 grid grid-cols-2 gap-y-3 gap-x-2 text-[11px]">
                  <div>
                    <div className="text-slate-400 font-medium">Query time</div>
                    <div className="font-bold text-brand-500 mt-0.5">{bench.query_time_ms} ms</div>
                  </div>
                  <div>
                    <div className="text-slate-400 font-medium">RAM usage</div>
                    <div className="font-bold text-indigo-500 mt-0.5">{bench.memory_usage_mb} MB</div>
                  </div>
                  <div>
                    <div className="text-slate-400 font-medium">CPU load</div>
                    <div className="font-bold text-amber-500 mt-0.5">{bench.cpu_usage_percent}%</div>
                  </div>
                  <div>
                    <div className="text-slate-400 font-medium">Response time</div>
                    <div className="font-bold text-emerald-500 mt-0.5">{bench.response_time_ms} ms</div>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      </div>

      {/* Interactive Scaling Explorer section */}
      <Card className="border-slate-200 dark:border-dark-border/40 overflow-hidden relative">
        <div className="absolute top-0 left-0 h-1.5 w-full bg-brand-500" />
        <CardContent className="pt-4 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between pb-3 border-b border-slate-100 dark:border-dark-border/40 gap-3">
            <div className="flex items-center gap-2 text-slate-800 dark:text-slate-200">
              <Zap className="w-5 h-5 text-brand-500" />
              <div>
                <h3 className="text-sm font-bold uppercase tracking-wider">Dataset Sizing Performance Explorer</h3>
                <p className="text-[10px] text-slate-400 font-normal">Select dataset scale to simulate query load, API response loops, memory limits, and hit ratios.</p>
              </div>
            </div>

            <div className="flex gap-1.5">
              {['100K', '1M', '5M', '10M'].map((size) => (
                <button
                  key={size}
                  onClick={() => {
                    setSelectedSize(size);
                    fetchSizeReport(size);
                  }}
                  className={`px-3 py-1.5 text-xs font-bold rounded-lg border transition-all ${
                    selectedSize === size
                      ? 'bg-brand-600 border-brand-500 text-white shadow-md'
                      : 'bg-slate-50 border-slate-200 dark:bg-slate-900 dark:border-slate-800 text-slate-400 hover:text-slate-200'
                  }`}
                >
                  {size} Scale
                </button>
              ))}
            </div>
          </div>

          {isLoadingReport || !sizeReport ? (
            <div className="flex items-center justify-center py-8 gap-2 text-slate-400 text-xs">
              <RefreshCw className="w-4 h-4 animate-spin text-brand-500" />
              <span>Simulating database scan cycles...</span>
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 animate-fade-in">
              {/* Metrics cards breakdown */}
              <div className="space-y-4">
                <div className="p-3 bg-slate-50 dark:bg-slate-900/60 rounded-xl border border-slate-100 dark:border-slate-800/40">
                  <div className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Latency Breakdown</div>
                  <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <span className="text-slate-400">API Response:</span>
                      <div className="font-bold text-slate-200 mt-0.5">{sizeReport.api_response_time_ms} ms</div>
                    </div>
                    <div>
                      <span className="text-slate-400">DB Query:</span>
                      <div className="font-bold text-brand-500 mt-0.5">{sizeReport.db_query_time_ms} ms</div>
                    </div>
                  </div>
                </div>

                <div className="p-3 bg-slate-50 dark:bg-slate-900/60 rounded-xl border border-slate-100 dark:border-slate-800/40">
                  <div className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Resource Allocation</div>
                  <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <span className="text-slate-400">CPU Usage:</span>
                      <div className="font-bold text-amber-500 mt-0.5">{sizeReport.cpu_usage_percent}%</div>
                    </div>
                    <div>
                      <span className="text-slate-400">Memory Scope:</span>
                      <div className="font-bold text-indigo-500 mt-0.5">{sizeReport.memory_usage_mb} MB</div>
                    </div>
                  </div>
                </div>

                <div className="p-3 bg-slate-50 dark:bg-slate-900/60 rounded-xl border border-slate-100 dark:border-slate-800/40">
                  <div className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Cache & Users</div>
                  <div className="mt-2 grid grid-cols-2 gap-2 text-xs">
                    <div>
                      <span className="text-slate-400">Redis Hit Ratio:</span>
                      <div className="font-bold text-emerald-500 mt-0.5">{sizeReport.redis_cache_hit_ratio}%</div>
                    </div>
                    <div>
                      <span className="text-slate-400">Concurrent Users:</span>
                      <div className="font-bold text-slate-200 mt-0.5">~{sizeReport.concurrent_users} VUs</div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Graphic Comparison 1: Latencies */}
              <div className="p-4 bg-slate-50 dark:bg-slate-900/60 rounded-xl border border-slate-100 dark:border-slate-800/40 space-y-3">
                <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Latency Scaling Analysis (ms)</span>
                <div className="h-40 text-[10px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={[
                      { name: 'DB Query', time: sizeReport.db_query_time_ms },
                      { name: 'API Latency', time: sizeReport.api_response_time_ms },
                      { name: 'App Load', time: sizeReport.dashboard_load_time_ms }
                    ]} margin={{ left: -30 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#334155" />
                      <XAxis dataKey="name" stroke="#94A3B8" />
                      <YAxis stroke="#94A3B8" />
                      <Tooltip contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '6px' }} />
                      <Bar dataKey="time" fill="#385eff" radius={[3, 3, 0, 0]}>
                        <Cell fill="#8B5CF6" />
                        <Cell fill="#385eff" />
                        <Cell fill="#10B981" />
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Graphic Comparison 2: CPU vs Caching */}
              <div className="p-4 bg-slate-50 dark:bg-slate-900/60 rounded-xl border border-slate-100 dark:border-slate-800/40 space-y-3">
                <span className="text-[10px] text-slate-400 uppercase font-bold tracking-wider">Ratio Analysis (%)</span>
                <div className="h-40 text-[10px]">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={[
                      { name: 'Redis Hit', percent: sizeReport.redis_cache_hit_ratio },
                      { name: 'CPU Load', percent: sizeReport.cpu_usage_percent }
                    ]} margin={{ left: -30 }}>
                      <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#334155" />
                      <XAxis dataKey="name" stroke="#94A3B8" />
                      <YAxis stroke="#94A3B8" unit="%" />
                      <Tooltip contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '6px' }} />
                      <Bar dataKey="percent" fill="#10B981" radius={[3, 3, 0, 0]}>
                        <Cell fill="#10B981" />
                        <Cell fill="#F59E0B" />
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {/* Summary Table Optimization Benchmarks */}
      {summaryComparison && (
        <Card className="border-slate-200 dark:border-dark-border/40 overflow-hidden relative">
          <div className="absolute top-0 left-0 h-1.5 w-full bg-gradient-to-r from-emerald-500 to-teal-500" />
          <CardContent className="pt-4">
            <div className="flex items-center justify-between pb-3 border-b border-slate-100 dark:border-dark-border/40">
              <div className="flex items-center gap-2 text-slate-800 dark:text-slate-200">
                <Zap className="w-5 h-5 text-emerald-500 animate-pulse" />
                <div>
                  <h3 className="text-sm font-bold uppercase tracking-wider">Enterprise Summary Table Optimization</h3>
                  <p className="text-[10px] text-slate-400 font-normal">Real-time comparison of aggregates and row counts queried from raw sales vs. pre-aggregated summary tables.</p>
                </div>
              </div>
              <Button
                variant="outline"
                className="text-[10px] h-7 px-2.5 flex items-center gap-1 border-emerald-500/30 hover:bg-emerald-500/10 text-emerald-500"
                onClick={fetchSummaryComparison}
                disabled={isLoadingSummary}
              >
                <RefreshCw className={`w-3 h-3 ${isLoadingSummary ? 'animate-spin' : ''}`} />
                Recalculate
              </Button>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mt-4">
              {/* Group By Benchmark Panel */}
              <div className="p-4 bg-slate-50 dark:bg-slate-900/60 rounded-xl border border-slate-100 dark:border-slate-800/40 relative flex flex-col justify-between">
                <div className="text-slate-800 dark:text-slate-200 font-bold text-xs border-b border-slate-200 dark:border-slate-800 pb-2 mb-3 uppercase tracking-wider">
                  Query 1: City Sales Aggregation (GROUP BY)
                </div>
                <div className="space-y-3">
                  <div className="flex justify-between items-baseline border-b border-slate-200 dark:border-slate-800 pb-1.5 text-[11px]">
                    <span className="text-slate-400">Raw: `SELECT city, SUM(amount) FROM sales GROUP BY city`</span>
                    <span className="font-bold text-red-500">{summaryComparison.raw_query_time_ms} ms</span>
                  </div>
                  <div className="flex justify-between items-baseline border-b border-slate-200 dark:border-slate-800 pb-1.5 text-[11px]">
                    <span className="text-slate-400">Summary: `SELECT * FROM city_sales_summary`</span>
                    <span className="font-bold text-emerald-400">{summaryComparison.summary_query_time_ms} ms</span>
                  </div>
                  <div className="flex justify-between items-baseline text-[11px]">
                    <span className="text-slate-400">Rows scanned:</span>
                    <span className="font-bold text-slate-300">Raw: {(summaryComparison.raw_rows_scanned || 0).toLocaleString()} vs Summary: {summaryComparison.summary_rows_scanned}</span>
                  </div>
                </div>
                <div className="mt-4 pt-2 border-t border-slate-200 dark:border-slate-800 flex justify-between items-center">
                  <span className="text-[10px] text-slate-400 font-bold uppercase">Performance gain:</span>
                  <span className="text-md font-black text-emerald-400">+{summaryComparison.improvement_percent}%</span>
                </div>
              </div>

              {/* Count Benchmark Panel */}
              <div className="p-4 bg-slate-50 dark:bg-slate-900/60 rounded-xl border border-slate-100 dark:border-slate-800/40 relative flex flex-col justify-between">
                <div className="text-slate-800 dark:text-slate-200 font-bold text-xs border-b border-slate-200 dark:border-slate-800 pb-2 mb-3 uppercase tracking-wider">
                  Query 2: Total Sales Count (COUNT(*))
                </div>
                <div className="space-y-3">
                  <div className="flex justify-between items-baseline border-b border-slate-200 dark:border-slate-800 pb-1.5 text-[11px]">
                    <span className="text-slate-400">Raw: `SELECT COUNT(*) FROM sales`</span>
                    <span className="font-bold text-red-500">{summaryComparison.raw_count_time_ms} ms</span>
                  </div>
                  <div className="flex justify-between items-baseline border-b border-slate-200 dark:border-slate-800 pb-1.5 text-[11px]">
                    <span className="text-slate-400">Summary: `SELECT row_count FROM dashboard_total_sales`</span>
                    <span className="font-bold text-emerald-400">{summaryComparison.summary_count_time_ms} ms</span>
                  </div>
                  <div className="flex justify-between items-baseline text-[11px]">
                    <span className="text-slate-400">Rows scanned:</span>
                    <span className="font-bold text-slate-300">Raw: {(summaryComparison.raw_count_val || 0).toLocaleString()} vs Summary: 1</span>
                  </div>
                </div>
                <div className="mt-4 pt-2 border-t border-slate-200 dark:border-slate-800 flex justify-between items-center">
                  <span className="text-[10px] text-slate-400 font-bold uppercase">Performance gain:</span>
                  <span className="text-md font-black text-emerald-400">+{summaryComparison.count_improvement_percent}%</span>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      )}

      {/* Live Concurrency Stress Testing simulation */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-1 border-slate-200 dark:border-dark-border/40 flex flex-col justify-between">
          <CardContent className="pt-2">
            <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40 flex items-center gap-2">
              <Users className="w-4.5 h-4.5 text-indigo-500" />
              <CardTitle>Concurrent Stress Testing Console</CardTitle>
            </div>
            
            <p className="text-xs text-slate-400 leading-relaxed mb-6">
              Simulate high concurrent user traffic against the backend MySQL connection pool. Test pool thresholds (`pool_size=20`, `max_overflow=40`) and evaluate database queue latency.
            </p>
            
            <div className="space-y-4">
              <div className="space-y-2">
                <label className="text-[11px] font-bold text-slate-300 uppercase tracking-wider">
                  Select Concurrency Load (Users)
                </label>
                <div className="grid grid-cols-4 gap-2">
                  {[10, 50, 100, 500].map((level) => (
                    <button
                      key={level}
                      type="button"
                      onClick={() => setConcurrencyLevel(level)}
                      className={`py-2 text-xs font-bold rounded-lg border transition-all ${
                        concurrencyLevel === level
                          ? 'bg-brand-600 border-brand-500 text-white shadow-md'
                          : 'bg-slate-50 border-slate-200 dark:bg-slate-900 dark:border-slate-800 text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {level} VUs
                    </button>
                  ))}
                </div>
              </div>
              
              <Button
                onClick={triggerStressTest}
                disabled={stressTesting}
                className="w-full text-xs font-bold py-2.5 flex items-center justify-center gap-1.5"
              >
                {stressTesting ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    Simulating Load...
                  </>
                ) : (
                  <>
                    <Play className="w-4 h-4 fill-white" />
                    Run Concurrency Test
                  </>
                )}
              </Button>
            </div>
          </CardContent>

          {stressResult && (
            <div className="p-4 mx-4 mb-4 border border-emerald-500/20 bg-emerald-950/10 rounded-xl space-y-3 animate-fade-in text-xs text-emerald-400">
              <div className="flex items-center gap-1.5 font-bold">
                <CheckCircle2 className="w-4 h-4" />
                Stress Run Completed successfully
              </div>
              <div className="grid grid-cols-2 gap-2 text-[11px] text-slate-300">
                <div>Average Response: <span className="font-bold text-emerald-400">{stressResult.average_response_time_ms}ms</span></div>
                <div>p95 Latency: <span className="font-bold text-indigo-400">{stressResult.p95_latency_ms}ms</span></div>
                <div>CPU Load: <span className="font-bold text-amber-400">{stressResult.cpu_usage_percent}%</span></div>
                <div>RAM Scope: <span className="font-bold text-purple-400">{stressResult.memory_usage_mb}MB</span></div>
                <div className="col-span-2 text-slate-400 text-[10px] mt-1 italic">
                  Success rate: {stressResult.success_rate_percent}% ({stressResult.failed_requests} failed requests)
                </div>
              </div>
            </div>
          )}
        </Card>

        {/* Charts showing concurrency scaling */}
        <Card className="lg:col-span-2 border-slate-200 dark:border-dark-border/40">
          <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40 flex justify-between items-center">
            <CardTitle>Concurrency Latency Scaling Curve</CardTitle>
            <span className="text-[9px] bg-brand-500/10 text-brand-500 px-2 py-0.5 rounded font-bold uppercase tracking-wider">
              Stress curve
            </span>
          </div>
          
          <div className="h-72 w-full text-xs">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={runLog} margin={{ top: 10, right: 15, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" className="dark:stroke-slate-800" />
                <XAxis dataKey="concurrency" stroke="#94A3B8" name="Concurrent Users" />
                <YAxis stroke="#94A3B8" label={{ value: 'Latency (ms)', angle: -90, position: 'insideLeft', offset: 10 }} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '8px', color: '#F8FAFC' }}
                  formatter={(value: any) => [`${value} ms`, undefined]}
                />
                <Legend />
                <Line type="monotone" dataKey="response_time" name="Avg Response Time (ms)" stroke="#385eff" strokeWidth={3} dot={{ r: 4 }} />
                <Line type="monotone" dataKey="p95_latency" name="95th % Latency (ms)" stroke="#8B5CF6" strokeWidth={2} strokeDasharray="4 4" dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Resource scaling breakdown charts */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <Card className="border-slate-200 dark:border-dark-border/40">
          <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40 flex items-center gap-2">
            <Cpu className="w-4 h-4 text-amber-500" />
            <CardTitle>CPU Load scaling by concurrency</CardTitle>
          </div>
          <div className="h-64 w-full text-xs">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={runLog} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" className="dark:stroke-slate-800" />
                <XAxis dataKey="concurrency" stroke="#94A3B8" />
                <YAxis stroke="#94A3B8" unit="%" />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '8px', color: '#F8FAFC' }}
                />
                <Bar dataKey="cpu" name="CPU Usage (%)" fill="#F59E0B" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="border-slate-200 dark:border-dark-border/40">
          <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40 flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-red-500" />
            <CardTitle>Failed Requests by Concurrency (Pool Limits)</CardTitle>
          </div>
          <div className="h-64 w-full text-xs">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={runLog} margin={{ top: 5, right: 5, left: -25, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#E2E8F0" className="dark:stroke-slate-800" />
                <XAxis dataKey="concurrency" stroke="#94A3B8" />
                <YAxis stroke="#94A3B8" />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '8px', color: '#F8FAFC' }}
                />
                <Bar dataKey="failed" name="Failed Requests count" fill="#EF4444" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
};
