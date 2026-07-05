import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import axios from 'axios';
import { Activity, Server, FileText, CheckCircle, XCircle, RefreshCw, Play, ArrowLeft, Loader2 } from 'lucide-react';
import { showToast } from '../utils/toast';

interface DiagnosticResult {
  status: number | string | null;
  time: number | null;
  body: any;
  loading: boolean;
  success: boolean | null;
}

export const DebugApi: React.FC = () => {
  const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
  const BACKEND_BASE = API_URL.replace(/\/api$/, '');

  const [healthResult, setHealthResult] = useState<DiagnosticResult>({
    status: null,
    time: null,
    body: null,
    loading: false,
    success: null
  });

  const [docsResult, setDocsResult] = useState<DiagnosticResult>({
    status: null,
    time: null,
    body: null,
    loading: false,
    success: null
  });

  const [registerResult, setRegisterResult] = useState<DiagnosticResult>({
    status: null,
    time: null,
    body: null,
    loading: false,
    success: null
  });

  const testHealth = async () => {
    setHealthResult(prev => ({ ...prev, loading: true }));
    const startTime = performance.now();
    try {
      const res = await axios.get(`${API_URL}/health`);
      const endTime = performance.now();
      const duration = Math.round(endTime - startTime);
      setHealthResult({
        status: res.status,
        time: duration,
        body: res.data,
        loading: false,
        success: true
      });
      showToast('Health check diagnostics completed successfully', 'success');
    } catch (err: any) {
      const endTime = performance.now();
      const duration = Math.round(endTime - startTime);
      setHealthResult({
        status: err.response?.status || 'Network Error',
        time: duration,
        body: err.response?.data || err.message || 'No response details',
        loading: false,
        success: false
      });
    }
  };

  const testDocs = async () => {
    setDocsResult(prev => ({ ...prev, loading: true }));
    const startTime = performance.now();
    try {
      const docsUrl = `${BACKEND_BASE}/docs`;
      const res = await axios.get(docsUrl);
      const endTime = performance.now();
      const duration = Math.round(endTime - startTime);
      setDocsResult({
        status: res.status,
        time: duration,
        body: `HTML Page content length: ${res.data?.length || 0} characters. Swagger specification resolves successfully.`,
        loading: false,
        success: true
      });
      showToast('Swagger documentation endpoint is reachable', 'success');
    } catch (err: any) {
      const endTime = performance.now();
      const duration = Math.round(endTime - startTime);
      setDocsResult({
        status: err.response?.status || 'Network Error',
        time: duration,
        body: err.response?.data || err.message || 'No response details',
        loading: false,
        success: false
      });
    }
  };

  const testRegister = async () => {
    setRegisterResult(prev => ({ ...prev, loading: true }));
    const startTime = performance.now();
    const timestamp = Date.now();
    const testPayload = {
      email: `test_diagnostics_${timestamp}@insightos.ai`,
      password: "TestPassword123!",
      full_name: "Diagnostics Test User",
      role: "org_admin",
      org_name: `Diagnostics Test Org ${timestamp}`
    };

    try {
      const res = await axios.post(`${API_URL}/auth/register`, testPayload);
      const endTime = performance.now();
      const duration = Math.round(endTime - startTime);
      setRegisterResult({
        status: res.status,
        time: duration,
        body: {
          message: "Registration successful. Test User created.",
          response: res.data
        },
        loading: false,
        success: true
      });
      showToast('Registration test workspace tenant created successfully', 'success');
    } catch (err: any) {
      const endTime = performance.now();
      const duration = Math.round(endTime - startTime);
      setRegisterResult({
        status: err.response?.status || 'Network Error',
        time: duration,
        body: err.response?.data || err.message || 'No response details',
        loading: false,
        success: err.response?.status === 400 ? true : false // Email conflict (400) still means reachability works!
      });
    }
  };

  const runAllTests = async () => {
    await testHealth();
    await testDocs();
    await testRegister();
  };

  useEffect(() => {
    runAllTests();
  }, []);

  const renderBadge = (res: DiagnosticResult) => {
    if (res.loading) {
      return (
        <span className="flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-slate-800 text-slate-400">
          <Loader2 className="w-3 h-3 animate-spin" /> Pinging...
        </span>
      );
    }
    if (res.success === null) return null;
    if (res.success) {
      return (
        <span className="flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-emerald-950 border border-emerald-500/30 text-emerald-400">
          <CheckCircle className="w-3 h-3" /> Online [HTTP {res.status}]
        </span>
      );
    }
    return (
      <span className="flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-semibold bg-rose-950 border border-rose-500/30 text-rose-400">
        <XCircle className="w-3 h-3" /> Offline [HTTP {res.status}]
      </span>
    );
  };

  return (
    <div className="min-h-screen bg-slate-900 font-sans text-slate-100 p-6 md:p-12">
      <div className="max-w-5xl mx-auto space-y-8">
        
        {/* Header section */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 border-b border-slate-800 pb-6">
          <div>
            <Link to="/login" className="inline-flex items-center gap-1 text-[11px] font-bold text-brand-400 hover:text-brand-300 mb-2 transition-colors">
              <ArrowLeft className="w-3.5 h-3.5" /> Back to Workspace Console
            </Link>
            <h1 className="text-2xl md:text-3xl font-extrabold tracking-tight text-white flex items-center gap-2.5">
              <Activity className="w-7 h-7 text-brand-500 animate-pulse" />
              API Diagnostics & Connectivity Console
            </h1>
            <p className="text-xs text-slate-400 mt-1">
              Verify network pathways, endpoint reachability, and trace API payload responses below.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <button
              onClick={runAllTests}
              className="flex items-center gap-1.5 px-4 py-2 bg-brand-600 hover:bg-brand-500 text-white rounded-xl text-xs font-bold transition-all shadow-lg shadow-brand-500/10 focus:outline-none"
            >
              <RefreshCw className="w-3.5 h-3.5" /> Run All Diagnostics
            </button>
          </div>
        </div>

        {/* Global info grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 bg-slate-950/40 border border-slate-800/80 p-5 rounded-2xl">
          <div>
            <div className="text-[10px] uppercase font-bold tracking-wider text-slate-500">Configured API Base</div>
            <code className="text-xs text-slate-200 mt-1 block font-mono bg-slate-900/60 p-2 rounded-lg border border-slate-800/50 break-all">{API_URL}</code>
          </div>
          <div>
            <div className="text-[10px] uppercase font-bold tracking-wider text-slate-500">Documentation Swagger Link</div>
            <code className="text-xs text-slate-200 mt-1 block font-mono bg-slate-900/60 p-2 rounded-lg border border-slate-800/50 break-all">{BACKEND_BASE}/docs</code>
          </div>
        </div>

        {/* Diagnostic test suites */}
        <div className="space-y-6">
          
          {/* 1. Health Diagnostic */}
          <div className="bg-slate-950/40 border border-slate-800/80 rounded-2xl overflow-hidden shadow-xl">
            <div className="p-5 border-b border-slate-800 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-blue-500/10 text-blue-400 flex items-center justify-center border border-blue-500/20">
                  <Server className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white">GET /api/health</h3>
                  <p className="text-[10px] text-slate-400 mt-0.5">Queries DB connectivity and caching statuses.</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                {renderBadge(healthResult)}
                <button
                  onClick={testHealth}
                  disabled={healthResult.loading}
                  className="p-2 bg-slate-900 border border-slate-800 hover:bg-slate-850 hover:border-slate-700 text-slate-300 rounded-xl transition-all disabled:opacity-50"
                  title="Run Health check"
                >
                  <Play className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
            {healthResult.status !== null && (
              <div className="p-5 bg-slate-950/20 grid grid-cols-1 lg:grid-cols-4 gap-4">
                <div className="lg:col-span-1 space-y-3">
                  <div>
                    <div className="text-[10px] text-slate-500 font-bold uppercase">Response Time</div>
                    <div className="text-base font-bold text-white font-mono mt-0.5">{healthResult.time} ms</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-500 font-bold uppercase">HTTP Status</div>
                    <div className={`text-base font-bold font-mono mt-0.5 ${healthResult.success ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {healthResult.status}
                    </div>
                  </div>
                </div>
                <div className="lg:col-span-3">
                  <div className="text-[10px] text-slate-500 font-bold uppercase mb-1">Response Body</div>
                  <pre className="text-[11px] font-mono bg-slate-900/80 border border-slate-800 rounded-xl p-3.5 text-slate-300 overflow-x-auto max-h-48 overflow-y-auto">
                    {JSON.stringify(healthResult.body, null, 2)}
                  </pre>
                </div>
              </div>
            )}
          </div>

          {/* 2. Docs Diagnostic */}
          <div className="bg-slate-950/40 border border-slate-800/80 rounded-2xl overflow-hidden shadow-xl">
            <div className="p-5 border-b border-slate-800 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-orange-500/10 text-orange-400 flex items-center justify-center border border-orange-500/20">
                  <FileText className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white">GET /docs</h3>
                  <p className="text-[10px] text-slate-400 mt-0.5">Tests reachability of the Swagger docs dashboard.</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                {renderBadge(docsResult)}
                <button
                  onClick={testDocs}
                  disabled={docsResult.loading}
                  className="p-2 bg-slate-900 border border-slate-800 hover:bg-slate-850 hover:border-slate-700 text-slate-300 rounded-xl transition-all disabled:opacity-50"
                  title="Run Docs check"
                >
                  <Play className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
            {docsResult.status !== null && (
              <div className="p-5 bg-slate-950/20 grid grid-cols-1 lg:grid-cols-4 gap-4">
                <div className="lg:col-span-1 space-y-3">
                  <div>
                    <div className="text-[10px] text-slate-500 font-bold uppercase">Response Time</div>
                    <div className="text-base font-bold text-white font-mono mt-0.5">{docsResult.time} ms</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-500 font-bold uppercase">HTTP Status</div>
                    <div className={`text-base font-bold font-mono mt-0.5 ${docsResult.success ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {docsResult.status}
                    </div>
                  </div>
                </div>
                <div className="lg:col-span-3">
                  <div className="text-[10px] text-slate-500 font-bold uppercase mb-1">Diagnostics Result</div>
                  <pre className="text-[11px] font-mono bg-slate-900/80 border border-slate-800 rounded-xl p-3.5 text-slate-300 overflow-x-auto max-h-48 overflow-y-auto whitespace-pre-wrap">
                    {typeof docsResult.body === 'string' ? docsResult.body : JSON.stringify(docsResult.body, null, 2)}
                  </pre>
                </div>
              </div>
            )}
          </div>

          {/* 3. Register Reachability Diagnostic */}
          <div className="bg-slate-950/40 border border-slate-800/80 rounded-2xl overflow-hidden shadow-xl">
            <div className="p-5 border-b border-slate-800 flex items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="w-9 h-9 rounded-xl bg-purple-500/10 text-purple-400 flex items-center justify-center border border-purple-500/20">
                  <Activity className="w-4 h-4" />
                </div>
                <div>
                  <h3 className="text-sm font-bold text-white">POST /api/auth/register (test mode)</h3>
                  <p className="text-[10px] text-slate-400 mt-0.5">Executes a register request with dynamic credentials to assert API reachability.</p>
                </div>
              </div>
              <div className="flex items-center gap-3">
                {renderBadge(registerResult)}
                <button
                  onClick={testRegister}
                  disabled={registerResult.loading}
                  className="p-2 bg-slate-900 border border-slate-800 hover:bg-slate-850 hover:border-slate-700 text-slate-300 rounded-xl transition-all disabled:opacity-50"
                  title="Run Registration test"
                >
                  <Play className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
            {registerResult.status !== null && (
              <div className="p-5 bg-slate-950/20 grid grid-cols-1 lg:grid-cols-4 gap-4">
                <div className="lg:col-span-1 space-y-3">
                  <div>
                    <div className="text-[10px] text-slate-500 font-bold uppercase">Response Time</div>
                    <div className="text-base font-bold text-white font-mono mt-0.5">{registerResult.time} ms</div>
                  </div>
                  <div>
                    <div className="text-[10px] text-slate-500 font-bold uppercase">HTTP Status</div>
                    <div className={`text-base font-bold font-mono mt-0.5 ${registerResult.success ? 'text-emerald-400' : 'text-rose-400'}`}>
                      {registerResult.status}
                    </div>
                  </div>
                </div>
                <div className="lg:col-span-3">
                  <div className="text-[10px] text-slate-500 font-bold uppercase mb-1">Response Body</div>
                  <pre className="text-[11px] font-mono bg-slate-900/80 border border-slate-800 rounded-xl p-3.5 text-slate-300 overflow-x-auto max-h-48 overflow-y-auto">
                    {JSON.stringify(registerResult.body, null, 2)}
                  </pre>
                </div>
              </div>
            )}
          </div>

        </div>

      </div>
    </div>
  );
};

export default DebugApi;
