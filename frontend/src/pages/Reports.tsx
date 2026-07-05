import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Modal } from '../components/ui/Modal';
import {
  FileText,
  Download,
  Calendar,
  Clock,
  Plus,
  RefreshCw,
  AlertTriangle,
  CheckCircle,
  TrendingUp,
  FileSpreadsheet,
  AlertCircle,
  Eye,
  Layers,
  Sparkles,
  Info,
  Check
} from 'lucide-react';

interface Report {
  id: number;
  name: string;
  type: string;
  schedule: string;
  created_by: string;
  created_at: string;
}

export const Reports: React.FC = () => {
  const [reports, setReports] = useState<Report[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Dialogs
  const [isGenModalOpen, setIsGenModalOpen] = useState(false);
  const [isSchedModalOpen, setIsSchedModalOpen] = useState(false);
  const [isPreviewOpen, setIsPreviewOpen] = useState(false);
  const [selectedReport, setSelectedReport] = useState<Report | null>(null);

  // Form Fields
  const [name, setName] = useState('');
  const [type, setType] = useState('executive');
  const [schedule, setSchedule] = useState('Every Monday 9 AM');

  // Triggering visual success states
  const [successMsg, setSuccessMsg] = useState<string | null>(null);
  const [processingId, setProcessingId] = useState<number | null>(null);

  const fetchReports = async () => {
    setIsLoading(true);
    try {
      const res = await api.get('/reports');
      setReports(res.data);
    } catch (err: any) {
      console.error(err);
      setError('Could not download compiled report ledger.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchReports();
  }, []);

  const handleCreateReport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name) return;

    try {
      await api.post('/reports', {
        name,
        type,
        schedule: 'None'
      });
      setIsGenModalOpen(false);
      setName('');
      setSuccessMsg('New report compiled successfully.');
      fetchReports();
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (err: any) {
      setError('Error compiling report.');
    }
  };

  const handleScheduleReport = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name || !schedule) return;

    try {
      await api.post('/reports/schedule', {
        name,
        type,
        schedule
      });
      setIsSchedModalOpen(false);
      setName('');
      setSuccessMsg('Report scheduled successfully.');
      fetchReports();
      setTimeout(() => setSuccessMsg(null), 3000);
    } catch (err: any) {
      setError('Error setting up scheduler rules.');
    }
  };

  const handleDownloadExcel = async (reportId: number, reportName: string) => {
    setProcessingId(reportId);
    try {
      const response = await api.get(`/reports/download/${reportId}/excel`, {
        responseType: 'blob'
      });
      
      const blob = new Blob([response.data], { 
        type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' 
      });
      const link = document.createElement('a');
      link.href = window.URL.createObjectURL(blob);
      link.download = `${reportName.toLowerCase().replace(/ /g, '_')}_audit.xlsx`;
      link.click();
    } catch (err) {
      console.error(err);
      setError('Failed downloading spreadsheet file.');
    } finally {
      setProcessingId(null);
    }
  };

  const handleDownloadPdf = async (reportId: number, reportName: string) => {
    setProcessingId(reportId);
    try {
      const response = await api.get(`/reports/download/${reportId}/pdf`, {
        responseType: 'blob'
      });
      
      // In this setup, we stream the printable HTML compiled PDF representation
      const blob = new Blob([response.data], { type: 'text/html' });
      const url = window.URL.createObjectURL(blob);
      
      // Open print frame directly
      const win = window.open(url, '_blank');
      if (win) {
        win.onload = () => win.print();
      }
    } catch (err) {
      console.error(err);
      setError('Failed compiling print ledger.');
    } finally {
      setProcessingId(null);
    }
  };

  const handleOpenPreview = (report: Report) => {
    setSelectedReport(report);
    setIsPreviewOpen(true);
  };

  const getReportBadgeStyle = (reportType: string) => {
    switch (reportType) {
      case 'executive': return 'bg-indigo-500/10 text-indigo-500';
      case 'monthly': return 'bg-purple-500/10 text-purple-500';
      case 'weekly': return 'bg-blue-500/10 text-blue-500';
      default: return 'bg-emerald-500/10 text-emerald-500';
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header sections */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
            System Analytical Reports
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Generate printable PDF performance dashboards, download raw Excel ledger spreadsheets, or schedule routines.
          </p>
        </div>
        
        <div className="flex gap-2">
          <Button onClick={() => setIsGenModalOpen(true)} className="flex items-center gap-1 py-1.5 text-xs font-semibold">
            <Plus className="w-4 h-4" />
            Compile New Report
          </Button>
          <Button variant="secondary" onClick={() => setIsSchedModalOpen(true)} className="flex items-center gap-1 py-1.5 text-xs font-semibold">
            <Calendar className="w-4 h-4" />
            Schedule Routine
          </Button>
        </div>
      </div>

      {/* Error and Success Feedback banner */}
      {successMsg && (
        <div className="flex items-center gap-2.5 p-3.5 bg-emerald-950/20 border border-emerald-500/30 rounded-xl text-emerald-400 text-xs animate-fade-in">
          <CheckCircle className="w-4 h-4 shrink-0" />
          <span>{successMsg}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2.5 p-3.5 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs animate-fade-in">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Reports table list */}
      <Card className="overflow-hidden border-slate-200 dark:border-dark-border/40">
        <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40 flex justify-between items-center">
          <CardTitle>Compiled Analytics Ledgers</CardTitle>
          <Button variant="outline" onClick={fetchReports} className="p-1 px-2.5 text-[10px]">
            <RefreshCw className="w-3.5 h-3.5 mr-1" />
            Sync Ledger
          </Button>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs border-collapse">
            <thead>
              <tr className="bg-slate-50 dark:bg-dark-bg text-slate-500 border-b border-slate-100 dark:border-dark-border/40 font-bold">
                <th className="p-3">Report name</th>
                <th className="p-3">Type</th>
                <th className="p-3">Schedule</th>
                <th className="p-3">Generated By</th>
                <th className="p-3">Created Date</th>
                <th className="p-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-dark-border/40">
              {reports.map((report) => (
                <tr key={report.id} className="hover:bg-slate-50/50 dark:hover:bg-dark-bg/30 transition-colors">
                  <td className="p-3 font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                    <FileText className="w-4 h-4 text-brand-500" />
                    {report.name}
                  </td>
                  <td className="p-3">
                    <span className={`inline-block px-2 py-0.5 rounded-full text-[9px] font-bold uppercase ${getReportBadgeStyle(report.type)}`}>
                      {report.type}
                    </span>
                  </td>
                  <td className="p-3 text-slate-400 flex items-center gap-1.5 mt-1">
                    <Clock className="w-3.5 h-3.5" />
                    {report.schedule}
                  </td>
                  <td className="p-3">{report.created_by}</td>
                  <td className="p-3 text-slate-400">{new Date(report.created_at).toLocaleDateString()}</td>
                  <td className="p-3 text-right">
                    <div className="flex justify-end gap-1.5">
                      <Button
                        variant="secondary"
                        onClick={() => handleOpenPreview(report)}
                        className="py-1 px-2.5 text-[10px] flex items-center gap-1 border-slate-200 hover:bg-slate-50"
                      >
                        <Eye className="w-3.5 h-3.5" />
                        Preview
                      </Button>
                      <Button
                        variant="secondary"
                        onClick={() => handleDownloadExcel(report.id, report.name)}
                        isLoading={processingId === report.id}
                        className="py-1 px-2.5 text-[10px] flex items-center gap-1"
                      >
                        <FileSpreadsheet className="w-3.5 h-3.5" />
                        Excel
                      </Button>
                      <Button
                        variant="outline"
                        onClick={() => handleDownloadPdf(report.id, report.name)}
                        isLoading={processingId === report.id}
                        className="py-1 px-2.5 text-[10px] flex items-center gap-1"
                      >
                        <Download className="w-3.5 h-3.5" />
                        Print PDF
                      </Button>
                    </div>
                  </td>
                </tr>
              ))}
              {reports.length === 0 && !isLoading && (
                <tr>
                  <td colSpan={6} className="p-8 text-center text-slate-400">No reports generated yet. Click compile to initialize.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Compile Report Modal */}
      <Modal
        isOpen={isGenModalOpen}
        onClose={() => setIsGenModalOpen(false)}
        title="Compile On-Demand Report"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setIsGenModalOpen(false)} className="text-xs">
              Cancel
            </Button>
            <Button onClick={handleCreateReport} className="text-xs" disabled={!name}>
              Compile Report
            </Button>
          </div>
        }
      >
        <form className="space-y-4 text-xs">
          <div className="space-y-1">
            <label className="font-semibold text-slate-300">Report Title</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Q2 Marketing and Sales Audit"
              className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
            />
          </div>

          <div className="space-y-1">
            <label className="font-semibold text-slate-300">Report Template Structure</label>
            <select
              value={type}
              onChange={(e) => setType(e.target.value)}
              className="w-full px-3 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white"
            >
              <option value="executive">Executive Summary</option>
              <option value="monthly">Monthly Performance Breakdown</option>
              <option value="weekly">Weekly Operational Ledger</option>
              <option value="daily">Daily Traffic & Transaction Audit</option>
            </select>
          </div>
        </form>
      </Modal>

      {/* Schedule Report Modal */}
      <Modal
        isOpen={isSchedModalOpen}
        onClose={() => setIsSchedModalOpen(false)}
        title="Schedule Auto-Compile Routine"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setIsSchedModalOpen(false)} className="text-xs">
              Cancel
            </Button>
            <Button onClick={handleScheduleReport} className="text-xs" disabled={!name || !schedule}>
              Save Schedule
            </Button>
          </div>
        }
      >
        <form className="space-y-4 text-xs">
          <div className="space-y-1">
            <label className="font-semibold text-slate-300">Routine Report Title</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Weekly Customer Acquisition Summary"
              className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Report Type</label>
              <select
                value={type}
                onChange={(e) => setType(e.target.value)}
                className="w-full px-3 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white"
              >
                <option value="weekly">Weekly Operational Ledger</option>
                <option value="monthly">Monthly Performance Breakdown</option>
                <option value="daily">Daily Traffic Audit</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Trigger Frequency</label>
              <select
                value={schedule}
                onChange={(e) => setSchedule(e.target.value)}
                className="w-full px-3 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white"
              >
                <option value="Every Monday 9 AM">Every Monday 9 AM</option>
                <option value="Every Friday 5 PM">Every Friday 5 PM</option>
                <option value="First Day of Month 1 AM">First Day of Month 1 AM</option>
                <option value="Daily 11:30 PM">Daily 11:30 PM</option>
              </select>
            </div>
          </div>
        </form>
      </Modal>

      {/* HTML Preview Modal */}
      {selectedReport && (
        <Modal
          isOpen={isPreviewOpen}
          onClose={() => setIsPreviewOpen(false)}
          title={`Report Live Preview: ${selectedReport.name}`}
          footer={
            <div className="flex justify-end gap-2">
              <Button variant="secondary" onClick={() => setIsPreviewOpen(false)} className="text-xs">
                Close Preview
              </Button>
              <Button onClick={() => handleDownloadPdf(selectedReport.id, selectedReport.name)} className="text-xs">
                <Download className="w-3.5 h-3.5 mr-1" />
                Print PDF
              </Button>
            </div>
          }
        >
          <div className="p-5 border border-slate-800 bg-slate-950 rounded-xl space-y-6 text-xs text-slate-300 max-h-[70vh] overflow-y-auto">
            {/* Template Header */}
            <div className="border-b border-slate-800 pb-4 flex justify-between items-start">
              <div>
                <h2 className="text-sm font-black text-brand-500 uppercase tracking-wider">InsightOS AI Executive Audit</h2>
                <p className="text-[10px] text-slate-400">Template ID: EXP-EXEC-2026</p>
              </div>
              <span className="text-[10px] px-2 py-0.5 rounded-full font-bold uppercase bg-indigo-500/15 text-indigo-400">
                {selectedReport.type}
              </span>
            </div>

            {/* 1. Executive Summary */}
            <div className="space-y-2">
              <h3 className="font-bold text-slate-200 uppercase tracking-wide flex items-center gap-1.5">
                <Info className="w-4 h-4 text-brand-500" />
                1. Executive Summary
              </h3>
              <p className="leading-relaxed text-slate-400 pl-5">
                This document synthesizes operational and database performance metrics for the active workspace. 
                Average transaction volumes indicate a stable revenue trajectory with localized supply chain disruptions 
                affecting the East region hardware licensing category.
              </p>
            </div>

            {/* 2. KPIs */}
            <div className="space-y-2">
              <h3 className="font-bold text-slate-200 uppercase tracking-wide flex items-center gap-1.5">
                <Layers className="w-4 h-4 text-emerald-500" />
                2. Key Performance Indicators (KPIs)
              </h3>
              <div className="grid grid-cols-3 gap-3 pl-5">
                <div className="p-3 bg-slate-900 border border-slate-800 rounded-lg">
                  <div className="text-[10px] text-slate-500 font-bold uppercase">Revenue YTD</div>
                  <div className="text-sm font-black text-slate-200 mt-1">$1,245,000</div>
                  <div className="text-[9px] text-emerald-500 mt-1">▲ +3.75%</div>
                </div>
                <div className="p-3 bg-slate-900 border border-slate-800 rounded-lg">
                  <div className="text-[10px] text-slate-500 font-bold uppercase">Active Orders</div>
                  <div className="text-sm font-black text-slate-200 mt-1">8,450</div>
                  <div className="text-[9px] text-emerald-500 mt-1">▲ +3.05%</div>
                </div>
                <div className="p-3 bg-slate-900 border border-slate-800 rounded-lg">
                  <div className="text-[10px] text-slate-500 font-bold uppercase">Gross Profit</div>
                  <div className="text-sm font-black text-slate-200 mt-1">68.4%</div>
                  <div className="text-[9px] text-slate-400 mt-1">Baseline Standard</div>
                </div>
              </div>
            </div>

            {/* 3. Charts & Forecast */}
            <div className="space-y-2">
              <h3 className="font-bold text-slate-200 uppercase tracking-wide flex items-center gap-1.5">
                <TrendingUp className="w-4 h-4 text-amber-500" />
                3. Charts & Forecast (ARIMA/Prophet)
              </h3>
              <div className="pl-5 space-y-3">
                {/* Simulated CSS Chart */}
                <div className="p-3 bg-slate-900 border border-slate-800 rounded-lg space-y-2">
                  <span className="text-[9px] text-slate-500 uppercase font-bold">Predicted Trajectory Curve</span>
                  <div className="h-10 flex items-end gap-1.5 pt-2">
                    <div className="bg-brand-500/20 w-full h-4 rounded-t" />
                    <div className="bg-brand-500/40 w-full h-6 rounded-t" />
                    <div className="bg-brand-500/60 w-full h-8 rounded-t" />
                    <div className="bg-brand-500 w-full h-10 rounded-t" />
                  </div>
                </div>
                <p className="text-[11px] text-slate-400 leading-relaxed">
                  ARIMA models predict a steady <strong>+4.5%</strong> scaling curve over the next 3 months, with confidence intervals capping volatility risks to <strong>8% Width</strong>.
                </p>
              </div>
            </div>

            {/* 4. AI Insights */}
            <div className="space-y-2">
              <h3 className="font-bold text-slate-200 uppercase tracking-wide flex items-center gap-1.5">
                <Sparkles className="w-4 h-4 text-purple-500" />
                4. AI Insights & Diagnostics
              </h3>
              <div className="pl-5 p-3 bg-brand-500/5 rounded-xl border border-brand-500/10 text-slate-400 leading-relaxed">
                Logistics constraint in East Region shipping hubs is generating a minor MRR drop. Database query latency 
                can be reduced from 82ms to 6ms by migrating heavy transactional queries to Summary tables.
              </div>
            </div>

            {/* 5. Recommendations & Risks */}
            <div className="grid grid-cols-2 gap-4 pl-5">
              <div className="space-y-1.5">
                <span className="text-[10px] text-slate-500 font-bold uppercase">5. Recommendations</span>
                <ul className="list-disc pl-4 text-slate-400 space-y-1">
                  <li>Deploy pre-aggregated cache tables.</li>
                  <li>Onboard fallback carrier for East lanes.</li>
                </ul>
              </div>
              <div className="space-y-1.5">
                <span className="text-[10px] text-red-400 font-bold uppercase">6. Risk Factors</span>
                <ul className="list-disc pl-4 text-slate-400 space-y-1">
                  <li>Customs latency at East ports.</li>
                  <li>Max db pool limit saturation under stress.</li>
                </ul>
              </div>
            </div>

            {/* 7. Actions */}
            <div className="space-y-2 border-t border-slate-800 pt-4 pl-5">
              <span className="text-[10px] text-slate-500 font-bold uppercase">7. Immediate Actions Plan</span>
              <div className="flex items-center gap-2 text-slate-400">
                <div className="w-4 h-4 border border-emerald-500 bg-emerald-500/10 text-emerald-400 flex items-center justify-center rounded">
                  <Check className="w-3 h-3" />
                </div>
                <span>Configure connection pool size = 50</span>
              </div>
            </div>
          </div>
        </Modal>
      )}
    </div>
  );
};
export default Reports;
