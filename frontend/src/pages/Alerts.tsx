import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Modal } from '../components/ui/Modal';
import {
  Bell,
  Plus,
  Trash2,
  AlertTriangle,
  CheckCircle,
  RefreshCw,
  BellRing,
  Activity,
  Flame,
  UserX
} from 'lucide-react';

interface Alert {
  id: number;
  name: string;
  metric: string;
  condition: string;
  threshold: number | null;
  is_active: boolean;
}

interface TriggeredIncident {
  id: number;
  name: string;
  metric: string;
  condition: string;
  value: string;
  message: string;
  timestamp: string;
  severity: string;
}

export const Alerts: React.FC = () => {
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [incidents, setIncidents] = useState<TriggeredIncident[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Dialog state
  const [isModalOpen, setIsModalOpen] = useState(false);
  
  // Form values
  const [name, setName] = useState('');
  const [metric, setMetric] = useState('revenue');
  const [condition, setCondition] = useState('less_than');
  const [threshold, setThreshold] = useState('');

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const alertsRes = await api.get('/alerts');
      const incidentsRes = await api.get('/alerts/triggered');
      setAlerts(alertsRes.data);
      setIncidents(incidentsRes.data);
    } catch (err: any) {
      console.error(err);
      setError('Could not load alert configurations or incident logs.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleCreateAlert = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name) return;

    try {
      const threshVal = threshold ? parseFloat(threshold) : null;
      await api.post('/alerts', {
        name,
        metric,
        condition,
        threshold: threshVal,
        is_active: true
      });
      
      setIsModalOpen(false);
      setName('');
      setThreshold('');
      fetchData();
    } catch (err: any) {
      setError('Error saving alert rules.');
    }
  };

  const handleDeleteAlert = async (id: number) => {
    if (!confirm('Are you sure you want to delete this alert setup?')) return;
    try {
      await api.delete(`/alerts/${id}`);
      fetchData();
    } catch (err: any) {
      setError('Error deleting alert.');
    }
  };

  const getMetricIcon = (metricType: string) => {
    switch (metricType) {
      case 'anomaly': return <Flame className="w-4 h-4 text-red-500" />;
      case 'churn_risk': return <UserX className="w-4 h-4 text-orange-500" />;
      default: return <Activity className="w-4 h-4 text-brand-500" />;
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header section */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
            Threshold Metric Monitors
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Configure threshold rules (Revenue Drop, Sales Spikes, Anomaly Detection) to track database deviations.
          </p>
        </div>
        
        <div className="flex gap-2">
          <Button onClick={() => setIsModalOpen(true)} className="flex items-center gap-1 py-1.5 text-xs font-semibold">
            <Plus className="w-4 h-4" />
            Create Alert Rule
          </Button>
          <Button variant="outline" onClick={fetchData} className="flex items-center gap-1 py-1.5 text-xs font-semibold">
            <RefreshCw className="w-3.5 h-3.5" />
            Sync Status
          </Button>
        </div>
      </div>

      {error && (
        <div className="flex items-center gap-2.5 p-3.5 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Triggered incidents alert feed */}
      {incidents.length > 0 && (
        <div className="space-y-3">
          <h2 className="text-xs font-bold text-red-500 dark:text-red-400 flex items-center gap-1.5 uppercase tracking-wider">
            <BellRing className="w-4 h-4 animate-bounce" />
            Active Warning Incidents ({incidents.length})
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {incidents.map((inc) => (
              <div
                key={inc.id}
                className="flex items-start gap-3.5 p-4 rounded-xl border bg-red-50/20 border-red-200/50 dark:bg-red-950/10 dark:border-red-900/30"
              >
                <div className="p-2 bg-red-500/10 rounded-lg text-red-500 mt-0.5">
                  <AlertTriangle className="w-4 h-4" />
                </div>
                <div className="space-y-1 text-xs">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-800 dark:text-slate-200">{inc.name}</span>
                    <span className="text-[9px] font-bold px-1.5 py-0.5 rounded bg-red-500/10 text-red-500 uppercase">
                      {inc.severity}
                    </span>
                  </div>
                  <p className="text-slate-400 leading-relaxed text-[11px]">{inc.message}</p>
                  <div className="text-[10px] text-slate-500 font-medium pt-1">
                    Value breached: <span className="font-bold text-red-500">{inc.value}</span> at {new Date(inc.timestamp).toLocaleTimeString()}
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Rules and configs section */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Rules Table */}
        <Card className="lg:col-span-2 overflow-hidden">
          <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle>Metric Monitor Rules</CardTitle>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead>
                <tr className="bg-slate-50 dark:bg-dark-bg text-slate-500 border-b border-slate-100 dark:border-dark-border/40 font-bold">
                  <th className="p-3">Rule name</th>
                  <th className="p-3">Target Metric</th>
                  <th className="p-3">Condition</th>
                  <th className="p-3">Threshold Limit</th>
                  <th className="p-3 text-right">Delete</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-dark-border/40">
                {alerts.map((alert) => (
                  <tr key={alert.id} className="hover:bg-slate-50/50 dark:hover:bg-dark-bg/30 transition-colors">
                    <td className="p-3 font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                      {getMetricIcon(alert.metric)}
                      {alert.name}
                    </td>
                    <td className="p-3 uppercase font-medium text-[10px]">{alert.metric}</td>
                    <td className="p-3 capitalize text-slate-400">{alert.condition.replace('_', ' ')}</td>
                    <td className="p-3 font-bold">
                      {alert.threshold !== null ? `$${alert.threshold.toLocaleString()}` : 'Anomaly Scan'}
                    </td>
                    <td className="p-3 text-right">
                      <button
                        onClick={() => handleDeleteAlert(alert.id)}
                        className="p-1.5 rounded hover:bg-red-50/50 dark:hover:bg-red-500/10 text-slate-400 hover:text-red-500 transition-colors"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        {/* Right side alert statistics summary */}
        <Card>
          <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <CardTitle>System Health Summary</CardTitle>
          </div>

          <div className="space-y-4 text-xs">
            <div className="flex justify-between items-center py-1 border-b border-slate-100 dark:border-dark-border/20">
              <span className="text-slate-400">Total Alert Channels:</span>
              <span className="font-bold text-slate-800 dark:text-slate-100">{alerts.length} Registered</span>
            </div>
            
            <div className="flex justify-between items-center py-1 border-b border-slate-100 dark:border-dark-border/20">
              <span className="text-slate-400">Active Warning Feeds:</span>
              <span className="font-bold text-red-500">{incidents.length} Firing</span>
            </div>

            <div className="flex justify-between items-center py-1 border-b border-slate-100 dark:border-dark-border/20">
              <span className="text-slate-400">Alert Dispatch Targets:</span>
              <span className="font-bold text-slate-800 dark:text-slate-100">Email, Webhook</span>
            </div>

            <div className="p-3 bg-slate-50 dark:bg-dark-bg/60 rounded-xl border border-slate-100 dark:border-dark-border/40 mt-6">
              <h4 className="font-bold text-slate-800 dark:text-slate-300">Anomaly Engine Active</h4>
              <p className="text-[10px] text-slate-400 mt-1">
                Anomaly checks evaluate running variance models every 10 minutes to scan for drops/spikes.
              </p>
            </div>
          </div>
        </Card>
      </div>

      {/* Add Alert Modal */}
      <Modal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
        title="Setup Metric Monitoring Alert"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setIsModalOpen(false)} className="text-xs">
              Cancel
            </Button>
            <Button onClick={handleCreateAlert} className="text-xs" disabled={!name}>
              Save Monitor Rule
            </Button>
          </div>
        }
      >
        <form className="space-y-4 text-xs">
          <div className="space-y-1">
            <label className="font-semibold text-slate-300">Rule Name</label>
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="High Enterprise Churn Spike Warning"
              className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
            />
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Target Metric</label>
              <select
                value={metric}
                onChange={(e) => setMetric(e.target.value)}
                className="w-full px-3 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white"
              >
                <option value="revenue">Revenue Volume</option>
                <option value="sales">Sales Count</option>
                <option value="churn_risk">Churn Risk Probability</option>
                <option value="anomaly">Anomaly Deviation</option>
              </select>
            </div>

            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Condition</label>
              <select
                value={condition}
                onChange={(e) => setCondition(e.target.value)}
                className="w-full px-3 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white"
              >
                <option value="less_than">Less than (&lt;)</option>
                <option value="greater_than">Greater than (&gt;)</option>
                <option value="anomaly">Is Anomaly</option>
              </select>
            </div>
          </div>

          {condition !== 'anomaly' && (
            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Threshold Numerical Value</label>
              <input
                type="number"
                value={threshold}
                onChange={(e) => setThreshold(e.target.value)}
                placeholder="100000"
                className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
              />
            </div>
          )}
        </form>
      </Modal>
    </div>
  );
};
