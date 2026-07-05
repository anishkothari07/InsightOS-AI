import React, { useState, useEffect, useRef } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import {
  Sparkles,
  Send,
  User,
  Bot,
  RefreshCw,
  HelpCircle,
  AlertCircle,
  MessageSquare,
  ChevronRight,
  Copy,
  Check,
  Plus,
  BarChart,
} from 'lucide-react';
import {
  ResponsiveContainer,
  BarChart as RechartsBarChart,
  Bar,
  LineChart as RechartsLineChart,
  Line,
  PieChart as RechartsPieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
} from 'recharts';

interface Session {
  id: number;
  title: string;
  created_at: string;
}

interface Message {
  role: 'user' | 'assistant';
  content: string;
  generated_sql?: string;
  execution_time?: number;
  timings?: {
    sql_generation: number;
    query_execution: number;
    analytics: number;
    root_cause: number;
    insights: number;
    business_advisor: number;
    total: number;
  };
  query_results?: {
    columns: string[];
    rows: any[][];
  };
  chart?: {
    type: string;
    xKey: string;
    yKey: string;
    data: any[];
  };
  analytics?: {
    metrics: any;
    kpis: any;
    trends: any;
    anomalies: any;
  };
  root_cause?: {
    primary_cause: string;
    supporting_factors: string[];
    affected_metrics: any[];
    confidence: number;
    reasoning: string[];
    explanation: string;
    contributions: any;
  };
  insights?: {
    summary: string;
    findings: string[];
    risks: string[];
    opportunities: string[];
    recommendations: string[];
    follow_up_questions: string[];
  };
  recommendations?: {
    recommendations: any[];
    priority_actions: any[];
    confidence_summary: any;
  };
}

const COLORS = ['#385eff', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6'];

interface CollapsibleCardProps {
  title: string;
  icon: React.ReactNode;
  children: React.ReactNode;
  defaultExpanded?: boolean;
}

const CollapsibleCard: React.FC<CollapsibleCardProps> = ({ title, icon, children, defaultExpanded = false }) => {
  const [isOpen, setIsOpen] = useState(defaultExpanded);
  return (
    <div className="border border-slate-200 dark:border-dark-border/40 rounded-2xl overflow-hidden bg-white dark:bg-slate-900 shadow-sm transition-all">
      <button
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="w-full px-5 py-3.5 flex justify-between items-center bg-slate-50/50 dark:bg-dark-bg/20 hover:bg-slate-100/45 dark:hover:bg-dark-bg/40 transition-colors border-b border-slate-200/60 dark:border-dark-border/20 text-xs font-bold text-slate-800 dark:text-slate-100"
      >
        <div className="flex items-center gap-2">
          {icon}
          <span>{title}</span>
        </div>
        <span className="text-slate-400 text-xs">{isOpen ? '▼' : '►'}</span>
      </button>
      {isOpen && (
        <div className="p-5 bg-white dark:bg-slate-900 border-t-0 animate-fade-in">
          {children}
        </div>
      )}
    </div>
  );
};

export const AIDataAnalyst: React.FC = () => {
  const [sessions, setSessions] = useState<Session[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<number | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [copiedIdx, setCopiedIdx] = useState<number | null>(null);
  
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const suggestedQuestions = [
    'Show top customers this month',
    'Compare this quarter with last quarter',
    'Which city generated maximum revenue?',
    'Which products are declining?',
    'Why did revenue decrease?'
  ];

  const fetchSessions = async () => {
    try {
      const res = await api.get('/data-analyst/sessions');
      setSessions(res.data);
      if (res.data.length > 0 && activeSessionId === null) {
        setActiveSessionId(res.data[0].id);
      }
    } catch (err) {
      console.error(err);
      setError('Could not fetch analyst chat history.');
    }
  };

  const fetchMessages = async (sessId: number) => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.get(`/data-analyst/sessions/${sessId}/messages`);
      // Parse historical messages safely
      const parsed: Message[] = res.data.map((msg: any) => ({
        role: msg.role,
        content: msg.content,
        generated_sql: msg.generated_sql
      }));
      setMessages(parsed);
    } catch (err) {
      console.error(err);
      setError('Failed loading conversation history.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchSessions();
  }, []);

  useEffect(() => {
    if (activeSessionId !== null) {
      fetchMessages(activeSessionId);
    }
  }, [activeSessionId]);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleCreateSession = async () => {
    try {
      const res = await api.post('/data-analyst/sessions', {
        title: `Analytics Thread #${sessions.length + 1}`
      });
      setSessions((prev) => [res.data, ...prev]);
      setActiveSessionId(res.data.id);
      setMessages([]);
    } catch (err) {
      console.error(err);
    }
  };

  const handleSend = async (query: string) => {
    if (!query.trim()) return;

    let sessId = activeSessionId;
    if (sessId === null) {
      try {
        const res = await api.post('/data-analyst/sessions', { title: query.slice(0, 30) });
        setSessions([res.data]);
        sessId = res.data.id;
        setActiveSessionId(sessId);
      } catch (err) {
        setError('Error creating chat session.');
        return;
      }
    }

    const userMsg: Message = { role: 'user', content: query };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);
    setError(null);

    try {
      const res = await api.post('/ai/analyze', { session_id: sessId, question: query });
      const data = res.data;

      const botMsg: Message = {
        role: 'assistant',
        content: data.insights?.summary || 'No summary generated.',
        generated_sql: data.generated_sql,
        execution_time: data.execution_time,
        query_results: data.query_results,
        chart: data.chart,
        analytics: data.analytics,
        root_cause: data.root_cause,
        insights: data.insights,
        recommendations: data.recommendations,
        timings: data.timings
      };

      setMessages((prev) => [...prev, botMsg]);
      fetchSessions();
    } catch (err: any) {
      console.error(err);
      setError(err.response?.data?.detail || 'Pipeline orchestration failed.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleCopySql = (sql: string, idx: number) => {
    navigator.clipboard.writeText(sql);
    setCopiedIdx(idx);
    setTimeout(() => setCopiedIdx(null), 2000);
  };

  const formatTextMarkdown = (text: string) => {
    return text.split('\n').map((line, idx) => {
      let formattedLine = line;
      formattedLine = formattedLine.replace(/\*\*(.*?)\*\//g, '<strong>$1</strong>');
      formattedLine = formattedLine.replace(/`(.*?)`/g, '<code class="bg-slate-100 dark:bg-slate-800 px-1 rounded font-mono text-brand-400">$1</code>');
      
      if (line.startsWith('1. ') || line.startsWith('2. ') || line.startsWith('3. ') || line.startsWith('4. ')) {
        return (
          <li key={idx} className="ml-4 list-decimal py-1 leading-relaxed text-slate-700 dark:text-slate-300" dangerouslySetInnerHTML={{ __html: formattedLine.slice(3) }} />
        );
      }
      return (
        <p key={idx} className="py-1 leading-relaxed text-slate-700 dark:text-slate-300" dangerouslySetInnerHTML={{ __html: formattedLine }} />
      );
    });
  };

  const renderExecutionResult = (msg: Message) => {
    if (!msg.query_results) return null;
    const { columns, rows } = msg.query_results;
    return (
      <div className="overflow-x-auto max-h-60 mt-3 border border-slate-200 dark:border-dark-border/30 rounded-xl bg-slate-50 dark:bg-dark-bg/20">
        <table className="w-full text-left text-[11px] border-collapse">
          <thead>
            <tr className="bg-slate-100 dark:bg-dark-bg/50 text-slate-400 font-bold border-b border-slate-200 dark:border-dark-border/40">
              {columns.map((col, cIdx) => (
                <th key={cIdx} className="p-2.5">{col}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row, rIdx) => (
              <tr key={rIdx} className="border-b border-slate-200/40 dark:border-dark-border/10 last:border-0 hover:bg-slate-250/10">
                {row.map((cell, cIdx) => (
                  <td key={cIdx} className="p-2.5 font-medium text-slate-700 dark:text-slate-200">
                    {typeof cell === 'number' && cell > 1000 ? cell.toLocaleString() : String(cell)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  };

  return (
    <div className="h-[calc(100vh-10rem)] flex border border-slate-200 dark:border-dark-border/60 bg-white dark:bg-dark-card rounded-2xl shadow-sm overflow-hidden animate-fade-in">
      {/* Sidebar history */}
      <div className="w-64 border-r border-slate-100 dark:border-dark-border/40 bg-slate-50/50 dark:bg-dark-bg/10 flex flex-col justify-between shrink-0">
        <div className="p-4 space-y-4">
          <Button onClick={handleCreateSession} className="w-full text-xs font-bold py-2 flex items-center justify-center gap-1">
            <Plus className="w-4 h-4" />
            New Thread
          </Button>
          
          <div className="space-y-1 overflow-y-auto max-h-[calc(100vh-22rem)]">
            <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider px-2">History Threads</span>
            {sessions.map((sess) => (
              <button
                key={sess.id}
                onClick={() => setActiveSessionId(sess.id)}
                className={`w-full text-left px-3 py-2.5 rounded-lg text-xs font-medium transition-all flex items-center gap-2 truncate ${
                  activeSessionId === sess.id
                    ? 'bg-brand-600/10 text-brand-500 border border-brand-500/20'
                    : 'text-slate-500 hover:bg-slate-100 dark:hover:bg-dark-bg/40'
                }`}
              >
                <MessageSquare className="w-3.5 h-3.5 shrink-0" />
                <span className="truncate">{sess.title}</span>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Main chat viewport */}
      <div className="flex-1 flex flex-col justify-between bg-slate-50/10 dark:bg-dark-bg/5">
        {/* Header bar */}
        <div className="px-6 py-4 border-b border-slate-100 dark:border-dark-border/40 flex justify-between items-center bg-slate-50/50 dark:bg-dark-bg/25">
          <div className="flex items-center gap-2.5">
            <div className="brand-gradient w-8 h-8 rounded-lg flex items-center justify-center shadow-lg shadow-brand-500/20 text-white font-bold">
              <Sparkles className="w-4.5 h-4.5" />
            </div>
            <div>
              <h1 className="text-sm font-bold text-slate-800 dark:text-slate-100">
                AI Business Analyst Agent
              </h1>
              <p className="text-[10px] text-slate-400">Integrated Decision Diagnostic & Insight Pipeline</p>
            </div>
          </div>
        </div>

        {/* Messages list */}
        <div className="flex-1 p-6 overflow-y-auto space-y-6 scroll-smooth">
          {messages.length === 0 && !isLoading && (
            <div className="flex flex-col items-center justify-center h-full max-w-lg mx-auto text-center space-y-4">
              <div className="brand-gradient w-12 h-12 rounded-2xl flex items-center justify-center text-white text-2xl shadow-xl shadow-brand-500/10">
                <Bot className="w-6 h-6" />
              </div>
              <h3 className="font-bold text-slate-800 dark:text-slate-100 text-sm">Ask your Enterprise SQL Pipeline</h3>
              <p className="text-xs text-slate-400 leading-relaxed">
                Connect your business queries to read-only validated SQL engines. Ask about top revenue drivers, declining products, or regional performance curves.
              </p>
              
              <div className="grid grid-cols-1 gap-2 w-full pt-4">
                {suggestedQuestions.map((q, idx) => (
                  <button
                    key={idx}
                    onClick={() => handleSend(q)}
                    className="px-3.5 py-2.5 text-left border border-slate-200 dark:border-dark-border rounded-xl bg-white dark:bg-dark-card hover:bg-slate-50 dark:hover:bg-dark-bg text-xs font-medium text-slate-500 dark:text-slate-400 hover:text-brand-500 dark:hover:text-brand-400 transition-all flex items-center justify-between"
                  >
                    <span>{q}</span>
                    <ChevronRight className="w-4 h-4" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex gap-4 max-w-5xl ${msg.role === 'user' ? 'ml-auto flex-row-reverse' : 'w-full'}`}
            >
              {/* Avatar icon */}
              <div className={`w-8 h-8 rounded-full shrink-0 flex items-center justify-center font-bold text-xs ${
                msg.role === 'user'
                  ? 'bg-slate-250 text-slate-700 dark:bg-slate-800 dark:text-slate-300'
                  : 'brand-gradient text-white'
              }`}>
                {msg.role === 'user' ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
              </div>

              {/* Chat item content */}
              <div className="flex-1 space-y-4">
                {msg.role === 'user' ? (
                  <div className="bg-brand-600 border border-brand-500 text-white rounded-2xl rounded-tr-none px-4 py-3 text-xs ml-auto max-w-xl inline-block shadow-sm">
                    {msg.content}
                  </div>
                ) : (
                  <div className="space-y-4 w-full">
                    {/* Collapsible SQL Block */}
                    {msg.generated_sql && (
                      <CollapsibleCard
                        title="Generated SQL Query"
                        icon={<Copy className="w-4 h-4 text-blue-500" />}
                      >
                        <div className="flex justify-between items-center mb-3">
                          <span className="text-[10px] text-slate-400 font-bold uppercase">Safe Read-only Code</span>
                          <button
                            type="button"
                            onClick={() => handleCopySql(msg.generated_sql!, idx)}
                            className="text-[10px] font-bold text-brand-500 hover:text-brand-400 flex items-center gap-1.5"
                          >
                            {copiedIdx === idx ? <Check className="w-3.5 h-3.5 text-emerald-500" /> : <Copy className="w-3.5 h-3.5" />}
                            Copy
                          </button>
                        </div>
                        <pre className="p-4 font-mono text-[11px] bg-slate-950 text-blue-400 rounded-xl overflow-x-auto whitespace-pre-wrap leading-relaxed select-all">
                          {msg.generated_sql}
                        </pre>
                        {renderExecutionResult(msg)}
                      </CollapsibleCard>
                    )}

                    {/* Pipeline timings summary */}
                    {msg.timings && (
                      <CollapsibleCard
                        title={`Execution Performance Timings (Total: ${msg.timings.total}s)`}
                        icon={<RefreshCw className="w-4 h-4 text-sky-500" />}
                      >
                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3 bg-slate-950 text-slate-100 rounded-xl font-mono text-[10px]">
                          <div>SQL Gen: <span className="text-blue-400">{msg.timings.sql_generation}s</span></div>
                          <div>Query Exec: <span className="text-emerald-400">{msg.timings.query_execution}s</span></div>
                          <div>Analytics: <span className="text-purple-400">{msg.timings.analytics}s</span></div>
                          <div>Root Cause: <span className="text-pink-400">{msg.timings.root_cause}s</span></div>
                          <div>Insights: <span className="text-amber-400">{msg.timings.insights}s</span></div>
                          <div>Advisor: <span className="text-teal-400">{msg.timings.business_advisor}s</span></div>
                          <div className="col-span-2 font-bold text-white border-t border-slate-800 pt-1">Total Time: <span className="text-brand-400">{msg.timings.total}s</span></div>
                        </div>
                      </CollapsibleCard>
                    )}

                    {/* Chart visual rendering */}
                    {msg.chart && msg.chart.type !== 'none' && (
                      <div className="p-5 border border-slate-200 dark:border-dark-border/40 rounded-2xl bg-white dark:bg-slate-900 shadow-sm space-y-3">
                        <div className="text-[10px] text-slate-400 font-bold uppercase tracking-wider flex items-center gap-1.5">
                          <BarChart className="w-3.5 h-3.5 text-brand-500" />
                          Recommended Visual ({msg.chart.type})
                        </div>
                        <div className="h-56 w-full text-[10px]">
                          <ResponsiveContainer width="100%" height="100%">
                            {msg.chart.type === 'line' ? (
                              <RechartsLineChart data={msg.chart.data} margin={{ left: -30 }}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#334155" />
                                <XAxis dataKey="name" stroke="#94A3B8" />
                                <YAxis stroke="#94A3B8" />
                                <Tooltip contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '6px' }} />
                                <Line type="monotone" dataKey="value" name="Value" stroke="#385eff" strokeWidth={2.5} dot={{ r: 3 }} />
                              </RechartsLineChart>
                            ) : msg.chart.type === 'pie' ? (
                              <RechartsPieChart>
                                <Pie
                                  data={msg.chart.data}
                                  cx="50%"
                                  cy="50%"
                                  innerRadius={35}
                                  outerRadius={60}
                                  paddingAngle={3}
                                  dataKey="value"
                                >
                                  {msg.chart.data.map((_, index) => (
                                    <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                                  ))}
                                </Pie>
                                <Tooltip contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '6px' }} />
                              </RechartsPieChart>
                            ) : (
                              <RechartsBarChart data={msg.chart.data} margin={{ left: -30 }}>
                                <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#334155" />
                                <XAxis dataKey="name" stroke="#94A3B8" />
                                <YAxis stroke="#94A3B8" />
                                <Tooltip contentStyle={{ backgroundColor: '#1E293B', border: 'none', borderRadius: '6px' }} />
                                <Bar dataKey="value" name="Value" fill="#385eff" radius={[4, 4, 0, 0]}>
                                  {msg.chart.data.map((_, idx) => (
                                    <Cell key={`cell-${idx}`} fill={COLORS[idx % COLORS.length]} />
                                  ))}
                                </Bar>
                              </RechartsBarChart>
                            )}
                          </ResponsiveContainer>
                        </div>
                      </div>
                    )}

                    {/* Analytics KPIs */}
                    {msg.analytics?.kpis && (
                      <CollapsibleCard
                        title="Analytics KPIs"
                        icon={<BarChart className="w-4 h-4 text-indigo-500" />}
                        defaultExpanded
                      >
                        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4 pt-2">
                          {Object.entries(msg.analytics.kpis).map(([name, kpi]: [string, any]) => {
                            const isUp = kpi.trend === 'up';
                            const isDown = kpi.trend === 'down';
                            const statusColor = kpi.status === 'Good' ? 'text-emerald-500 bg-emerald-500/10' :
                                               kpi.status === 'Warning' ? 'text-amber-500 bg-amber-500/10' : 'text-rose-500 bg-rose-500/10';
                            return (
                              <div key={name} className="p-4 bg-slate-50 dark:bg-dark-bg/40 border border-slate-200 dark:border-dark-border/40 rounded-xl space-y-1 shadow-sm">
                                <span className="text-[10px] text-slate-400 font-bold uppercase">{name}</span>
                                <div className="flex justify-between items-baseline">
                                  <span className="text-sm font-extrabold text-slate-800 dark:text-slate-100">${kpi.current_value.toLocaleString()}</span>
                                  <span className={`text-[9px] px-1.5 py-0.5 rounded font-bold ${statusColor}`}>
                                    {isUp ? '↑' : isDown ? '↓' : '•'} {Math.abs(kpi.percentage_change)}%
                                  </span>
                                </div>
                                <div className="text-[9px] text-slate-400">Previous: ${kpi.previous_value.toLocaleString()}</div>
                              </div>
                            );
                          })}
                        </div>
                      </CollapsibleCard>
                    )}

                    {/* Root Cause Analysis */}
                    {msg.root_cause && (
                      <CollapsibleCard
                        title={`Root Cause Analysis: ${msg.root_cause.primary_cause}`}
                        icon={<AlertCircle className="w-4 h-4 text-rose-500" />}
                        defaultExpanded
                      >
                        <div className="space-y-4 pt-2">
                          <div className="p-3.5 bg-rose-500/5 border border-rose-500/10 rounded-xl text-xs text-slate-700 dark:text-slate-200">
                            <span className="font-extrabold text-rose-500 uppercase tracking-wider text-[10px] block mb-1">Primary Driving Factor</span>
                            {msg.root_cause.primary_cause}
                          </div>
                          
                          {/* Contributions breakdown */}
                          {msg.root_cause.contributions && (
                            <div className="space-y-2">
                              <span className="font-bold text-slate-400 text-[10px] uppercase tracking-wider">Relative Contributions</span>
                              <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
                                {Object.entries(msg.root_cause.contributions).map(([parent, data]: [string, any]) => (
                                  <div key={parent} className="p-3 bg-slate-50 dark:bg-dark-bg/20 border border-slate-200 dark:border-dark-border/10 rounded-xl text-[11px] shadow-sm">
                                    <div className="font-bold text-slate-800 dark:text-slate-100 mb-2 border-b border-slate-200 dark:border-dark-border/10 pb-1 flex justify-between">
                                      <span>{parent}</span>
                                      <span className={data.percentage_change < 0 ? "text-rose-500" : "text-emerald-500"}>{data.percentage_change}%</span>
                                    </div>
                                    <div className="space-y-1.5">
                                      {data.Contributors.map((c: any, cIdx: number) => (
                                        <div key={cIdx} className="flex justify-between items-center text-[10px]">
                                          <span className="text-slate-400 font-medium">{c.metric} ({c.percentage_change}%)</span>
                                          <span className="font-extrabold text-slate-700 dark:text-slate-200">{c.Contribution}%</span>
                                        </div>
                                      ))}
                                    </div>
                                  </div>
                                ))}
                              </div>
                            </div>
                          )}
                          
                          {/* Traced details */}
                          {msg.root_cause.explanation && (
                            <div className="p-4 bg-slate-50 dark:bg-dark-bg/30 border border-slate-200 dark:border-dark-border/20 rounded-xl text-xs space-y-2 leading-relaxed">
                              {formatTextMarkdown(msg.root_cause.explanation)}
                            </div>
                          )}
                        </div>
                      </CollapsibleCard>
                    )}

                    {/* AI Executive Summary */}
                    {msg.insights && (
                      <CollapsibleCard
                        title="AI Executive Summary"
                        icon={<Sparkles className="w-4 h-4 text-amber-500" />}
                        defaultExpanded
                      >
                        <div className="space-y-4 pt-2 text-xs">
                          <div className="p-4 bg-slate-50 dark:bg-dark-bg/30 border border-slate-200 dark:border-dark-border/20 rounded-xl text-slate-700 dark:text-slate-200 leading-relaxed font-medium">
                            {msg.insights.summary}
                          </div>

                          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            {/* Key Findings */}
                            <div className="space-y-2">
                              <span className="font-bold text-slate-400 text-[10px] uppercase">Key Findings</span>
                              <ul className="space-y-1.5 bg-slate-50 dark:bg-dark-bg/20 p-3.5 border border-slate-200 dark:border-dark-border/10 rounded-xl shadow-sm">
                                {msg.insights.findings.map((f: string, fIdx: number) => (
                                  <li key={fIdx} className="list-disc ml-4 text-slate-700 dark:text-slate-200 py-0.5">{f}</li>
                                ))}
                              </ul>
                            </div>
                            
                            {/* Risks & Opportunities */}
                            <div className="space-y-2">
                              <span className="font-bold text-slate-400 text-[10px] uppercase">Risks & Opportunities</span>
                              <div className="space-y-2">
                                <div className="bg-rose-500/5 border border-rose-500/10 p-3.5 rounded-xl shadow-sm">
                                  <span className="font-extrabold text-[9px] text-rose-500 uppercase block mb-1">Risks</span>
                                  {msg.insights.risks.map((r: string, rIdx: number) => <p key={rIdx} className="text-slate-700 dark:text-slate-200 leading-normal">{r}</p>)}
                                </div>
                                <div className="bg-emerald-500/5 border border-emerald-500/10 p-3.5 rounded-xl shadow-sm">
                                  <span className="font-extrabold text-[9px] text-emerald-500 uppercase block mb-1">Opportunities</span>
                                  {msg.insights.opportunities.map((o: string, oIdx: number) => <p key={oIdx} className="text-slate-700 dark:text-slate-200 leading-normal">{o}</p>)}
                                </div>
                              </div>
                            </div>
                          </div>
                        </div>
                      </CollapsibleCard>
                    )}

                    {/* Priority Recommendations */}
                    {msg.recommendations?.recommendations && (
                      <CollapsibleCard
                        title="Actionable Advisor Recommendations"
                        icon={<Bot className="w-4 h-4 text-teal-500" />}
                        defaultExpanded
                      >
                        <div className="space-y-4 pt-2">
                          {msg.recommendations.confidence_summary && (
                            <div className="flex gap-4 items-center p-3 bg-slate-50 dark:bg-dark-bg/20 border border-slate-200 dark:border-dark-border/20 rounded-xl text-xs shadow-sm">
                              <div>Reliability: <span className="font-extrabold text-brand-500">{msg.recommendations.confidence_summary.reliability_rating}</span></div>
                              <div className="text-slate-400">|</div>
                              <div>Avg Confidence: <span className="font-extrabold text-slate-800 dark:text-slate-100">{Math.round(msg.recommendations.confidence_summary.average_confidence * 100)}%</span></div>
                              <div className="text-slate-400">|</div>
                              <div>Actions: <span className="font-extrabold text-slate-800 dark:text-slate-100">{msg.recommendations.confidence_summary.recommendation_count}</span></div>
                            </div>
                          )}
                          
                          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                            {msg.recommendations.recommendations.map((rec: any, rIdx: number) => {
                              const priorityColor = rec.priority === 'High' ? 'bg-rose-500/10 text-rose-500 border border-rose-500/20' : 'bg-amber-500/10 text-amber-500 border border-amber-500/20';
                              return (
                                <div key={rIdx} className="p-4 border border-slate-200 dark:border-dark-border/40 bg-slate-50/50 dark:bg-dark-bg/10 rounded-xl space-y-3 flex flex-col justify-between shadow-sm">
                                  <div className="space-y-2">
                                    <div className="flex justify-between items-center">
                                      <span className="text-[9px] px-2 py-0.5 bg-slate-200/50 dark:bg-dark-bg text-slate-500 dark:text-slate-400 rounded-full font-bold uppercase tracking-wider">{rec.category}</span>
                                      <span className={`text-[9px] px-2 py-0.5 rounded-full font-bold uppercase tracking-wider ${priorityColor}`}>{rec.priority} Priority</span>
                                    </div>
                                    <h4 className="font-extrabold text-slate-800 dark:text-slate-100 text-xs leading-snug">{rec.title}</h4>
                                    <p className="text-[11px] text-slate-500 leading-normal">{rec.reason}</p>
                                  </div>
                                  
                                  <div className="pt-3 border-t border-slate-200/60 dark:border-dark-border/20 grid grid-cols-3 gap-2 text-[10px]">
                                    <div>
                                      <span className="text-slate-400 block font-medium uppercase text-[8px]">Revenue Impact</span>
                                      <span className="font-bold text-emerald-500">{rec.expected_revenue_impact}</span>
                                    </div>
                                    <div>
                                      <span className="text-slate-400 block font-medium uppercase text-[8px]">Timeline</span>
                                      <span className="font-bold text-slate-700 dark:text-slate-200">{rec.time_to_impact}</span>
                                    </div>
                                    <div>
                                      <span className="text-slate-400 block font-medium uppercase text-[8px]">Monitor KPI</span>
                                      <span className="font-bold text-slate-700 dark:text-slate-200">{rec.suggested_kpi}</span>
                                    </div>
                                  </div>
                                </div>
                              );
                            })}
                          </div>
                        </div>
                      </CollapsibleCard>
                    )}

                    {/* Follow-up natural language questions */}
                    {msg.insights?.follow_up_questions && (
                      <div className="pt-2 flex flex-wrap gap-2">
                        {msg.insights.follow_up_questions.map((q: string, qIdx: number) => (
                          <button
                            key={qIdx}
                            onClick={() => handleSend(q)}
                            className="px-3 py-1.5 border border-slate-200 dark:border-dark-border bg-slate-50 dark:bg-dark-bg text-[10px] font-bold text-brand-500 rounded-full hover:bg-brand-600 hover:text-white transition-all shadow-sm"
                          >
                            {q}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}

          {/* AI Loader */}
          {isLoading && (
            <div className="flex gap-4 max-w-4xl animate-pulse">
              <div className="w-8 h-8 rounded-full shrink-0 brand-gradient text-white flex items-center justify-center">
                <Bot className="w-4 h-4" />
              </div>
              <div className="bg-white border border-slate-200 dark:bg-slate-900 dark:border-dark-border/80 p-4 rounded-2xl rounded-tl-none flex items-center gap-1.5 shadow-sm">
                <span className="w-2 h-2 bg-brand-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
                <span className="w-2 h-2 bg-brand-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
                <span className="w-2 h-2 bg-brand-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
                <span className="text-[10px] text-slate-400 font-bold ml-2">Running E2E SQL & Analytics Diagnostic Pipeline...</span>
              </div>
            </div>
          )}

          {error && (
            <div className="flex items-center gap-2 p-3 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs max-w-md mx-auto justify-center">
              <AlertCircle className="w-4 h-4" />
              <span>{error}</span>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input form */}
        <div className="p-4 border-t border-slate-100 dark:border-dark-border/40 bg-slate-50/50 dark:bg-dark-bg/25">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              handleSend(input);
            }}
            className="flex gap-2 max-w-5xl mx-auto"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask the Business Analyst: 'Show top customers this month' or write customized SELECT..."
              className="flex-1 text-input py-2.5"
              disabled={isLoading}
            />
            <Button type="submit" disabled={!input.trim() || isLoading} className="shrink-0 p-2.5">
              <Send className="w-4.5 h-4.5" />
            </Button>
          </form>
        </div>
      </div>
    </div>
  );
};

export default AIDataAnalyst;
