import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import {
  FileText,
  Search,
  Filter,
  RefreshCw,
  Clock,
  User,
  ShieldAlert,
  ChevronLeft,
  ChevronRight,
  HelpCircle
} from 'lucide-react';

interface AuditLogItem {
  id: number;
  organization_id: number;
  user_id: number;
  user_email: string;
  user_name: string;
  action: string;
  ip_address: string;
  created_at: string;
}

export const AuditLogs: React.FC = () => {
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [pageSize] = useState(10);
  const [search, setSearch] = useState('');
  const [actionFilter, setActionFilter] = useState('');
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchLogs = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const params: any = {
        page,
        page_size: pageSize
      };
      if (search) params.search = search;
      if (actionFilter) params.action = actionFilter;

      const res = await api.get('/audit-logs', { params });
      setLogs(res.data.items || []);
      setTotal(res.data.total || 0);
    } catch (err: any) {
      console.error(err);
      setError('Could not download tenant audit log database.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchLogs();
  }, [page, actionFilter]);

  const handleSearchSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setPage(1);
    fetchLogs();
  };

  const getActionBadge = (action: string) => {
    switch (action) {
      case 'LOGIN':
        return <span className="px-2 py-0.5 rounded-full bg-emerald-500/10 text-emerald-500 font-bold text-[9px] uppercase">Login</span>;
      case 'DOWNLOAD_REPORT':
        return <span className="px-2 py-0.5 rounded-full bg-indigo-500/10 text-indigo-500 font-bold text-[9px] uppercase">Report Download</span>;
      case 'DELETE_USER':
        return <span className="px-2 py-0.5 rounded-full bg-red-500/10 text-red-500 font-bold text-[9px] uppercase">Delete User</span>;
      case 'CREATE_DATASOURCE':
        return <span className="px-2 py-0.5 rounded-full bg-amber-500/10 text-amber-500 font-bold text-[9px] uppercase">Create Datasource</span>;
      default:
        return <span className="px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-400 font-bold text-[9px] uppercase">{action}</span>;
    }
  };

  const totalPages = Math.ceil(total / pageSize) || 1;

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
            Tenant Audit Logs Trail
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Track user account access, record sheet exports, monitor credentials configurations, and observe system security logs.
          </p>
        </div>
        
        <Button variant="outline" onClick={fetchLogs} className="flex items-center gap-1.5 py-1.5 text-xs font-semibold">
          <RefreshCw className="w-3.5 h-3.5" />
          Refresh Logs
        </Button>
      </div>

      {error && (
        <div className="p-4 bg-red-950/20 border border-red-500/30 text-red-400 rounded-xl text-xs">
          {error}
        </div>
      )}

      {/* Filter and Search controls */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4 p-4 rounded-xl border border-slate-200 dark:border-dark-border/60 bg-white dark:bg-dark-card shadow-sm">
        <form onSubmit={handleSearchSubmit} className="flex items-center gap-2 flex-1 lg:max-w-md">
          <div className="relative flex-1">
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by Action or IP address..."
              className="text-input py-1.5 pl-8 text-xs"
            />
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-2.5 top-2.5" />
          </div>
          <Button type="submit" className="py-1.5 text-xs">Search</Button>
        </form>

        <div className="flex items-center gap-2">
          <Filter className="w-3.5 h-3.5 text-brand-500" />
          <select
            value={actionFilter}
            onChange={(e) => {
              setActionFilter(e.target.value);
              setPage(1);
            }}
            className="text-[11px] px-2.5 py-1.5 bg-slate-50 dark:bg-dark-bg border border-slate-200 dark:border-dark-border text-slate-700 dark:text-slate-300 rounded-lg outline-none"
          >
            <option value="">All Log Actions</option>
            <option value="LOGIN">LOGIN</option>
            <option value="DOWNLOAD_REPORT">DOWNLOAD_REPORT</option>
            <option value="CREATE_DATASOURCE">CREATE_DATASOURCE</option>
            <option value="DELETE_USER">DELETE_USER</option>
          </select>
        </div>
      </div>

      {/* Logs Table */}
      <Card className="overflow-hidden border-slate-200 dark:border-dark-border/40">
        <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
          <CardTitle>System Activity Ledger</CardTitle>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50 dark:bg-dark-bg text-slate-500 border-b border-slate-100 dark:border-dark-border/40 font-bold">
                <th className="p-3">Logged Date</th>
                <th className="p-3">Action Event</th>
                <th className="p-3">Triggered User</th>
                <th className="p-3">User Email</th>
                <th className="p-3 text-right">Client IP Address</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-dark-border/40">
              {logs.map((log) => (
                <tr key={log.id} className="hover:bg-slate-50/50 dark:hover:bg-dark-bg/30 transition-colors">
                  <td className="p-3 text-slate-400 flex items-center gap-1.5">
                    <Clock className="w-3.5 h-3.5 text-slate-400" />
                    {new Date(log.created_at).toLocaleString()}
                  </td>
                  <td className="p-3">{getActionBadge(log.action)}</td>
                  <td className="p-3 font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-1.5">
                    <User className="w-3.5 h-3.5 text-indigo-400" />
                    {log.user_name}
                  </td>
                  <td className="p-3 text-slate-400">{log.user_email}</td>
                  <td className="p-3 text-right text-slate-400 font-mono">{log.ip_address}</td>
                </tr>
              ))}
              {logs.length === 0 && !isLoading && (
                <tr>
                  <td colSpan={5} className="p-8 text-center text-slate-400">
                    No activity logs recorded matching criteria.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination bar */}
        <div className="flex justify-between items-center p-3 border-t border-slate-100 dark:border-dark-border/40 text-xs">
          <span className="text-slate-400">
            Showing Page <span className="font-bold text-slate-200">{page}</span> of <span className="font-bold text-slate-200">{totalPages}</span> ({total} logs total)
          </span>
          
          <div className="flex gap-2">
            <Button
              variant="outline"
              disabled={page <= 1}
              onClick={() => setPage((prev) => Math.max(1, prev - 1))}
              className="py-1 px-2.5 flex items-center gap-1 text-[11px]"
            >
              <ChevronLeft className="w-3.5 h-3.5" />
              Prev
            </Button>
            <Button
              variant="outline"
              disabled={page >= totalPages}
              onClick={() => setPage((prev) => Math.min(totalPages, prev + 1))}
              className="py-1 px-2.5 flex items-center gap-1 text-[11px]"
            >
              Next
              <ChevronRight className="w-3.5 h-3.5" />
            </Button>
          </div>
        </div>
      </Card>
    </div>
  );
};
