import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { useAuth } from '../context/AuthContext';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import {
  Settings as SettingsIcon,
  Building,
  Palette,
  Bell,
  RefreshCw,
  CheckCircle,
  AlertCircle,
  Globe,
  Sliders,
  ShieldCheck
} from 'lucide-react';

export const Settings: React.FC = () => {
  const { org, refreshOrgDetails, user } = useAuth();
  
  const [name, setName] = useState('');
  const [domain, setDomain] = useState('');
  const [primaryColor, setPrimaryColor] = useState('#385eff');
  
  // Notification fields
  const [emailReports, setEmailReports] = useState(true);
  const [anomalyAlerts, setAnomalyAlerts] = useState(true);
  const [webhookUrl, setWebhookUrl] = useState('');

  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  useEffect(() => {
    if (org) {
      setName(org.name);
      setDomain(org.domain || '');
      setPrimaryColor(org.branding_config?.primaryColor || '#385eff');
    }
  }, [org]);

  const handleSaveWorkspace = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!name) return;

    setIsLoading(true);
    setError(null);
    setSuccess(null);
    try {
      await api.put('/organizations/current', {
        name,
        domain,
        branding_config: {
          primaryColor,
          emailReports,
          anomalyAlerts,
          webhookUrl
        }
      });
      await refreshOrgDetails();
      setSuccess('Organization configurations updated successfully.');
      setTimeout(() => setSuccess(null), 3000);
    } catch (err: any) {
      console.error(err);
      setError('Failed updating organization configs.');
    } finally {
      setIsLoading(false);
    }
  };

  const getRoleLabel = (role?: string) => {
    if (role === 'super_admin') return 'Platform Super Admin';
    if (role === 'org_admin') return 'Workspace Admin (Full Control)';
    if (role === 'analyst') return 'Analyst (Modify DataSources)';
    return 'Viewer (Read Only)';
  };

  return (
    <div className="space-y-6 animate-fade-in max-w-4xl mx-auto">
      {/* Header section */}
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
          Platform Workspace Settings
        </h1>
        <p className="text-xs text-slate-400 mt-1">
          Customize organization parameters, configure colors branding details, and toggle alerting pathways.
        </p>
      </div>

      {/* Message feedback banners */}
      {success && (
        <div className="flex items-center gap-2.5 p-3.5 bg-emerald-950/20 border border-emerald-500/30 rounded-xl text-emerald-400 text-xs">
          <CheckCircle className="w-4 h-4 shrink-0" />
          <span>{success}</span>
        </div>
      )}

      {error && (
        <div className="flex items-center gap-2.5 p-3.5 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs">
          <AlertCircle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      <form onSubmit={handleSaveWorkspace} className="space-y-6">
        {/* Organization profile details */}
        <Card>
          <div className="flex items-center gap-2.5 mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <Building className="w-4 h-4 text-brand-500" />
            <CardTitle>Organization Meta Profile</CardTitle>
          </div>
          <CardContent className="space-y-4 text-xs">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="space-y-1.5">
                <label className="font-semibold text-slate-300">Workspace / Tenant Name</label>
                <input
                  type="text"
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  disabled={user?.role !== 'org_admin' && user?.role !== 'super_admin'}
                  className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white disabled:opacity-50"
                />
              </div>
              <div className="space-y-1.5">
                <label className="font-semibold text-slate-300">Corporate Domain (Internal Redirect)</label>
                <div className="relative">
                  <Globe className="absolute left-3 top-2.5 w-4 h-4 text-slate-500" />
                  <input
                    type="text"
                    value={domain}
                    onChange={(e) => setDomain(e.target.value)}
                    disabled={user?.role !== 'org_admin' && user?.role !== 'super_admin'}
                    placeholder="company.com"
                    className="w-full pl-10 pr-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white disabled:opacity-50"
                  />
                </div>
              </div>
            </div>
          </CardContent>
        </Card>

        {/* Branding details */}
        <Card>
          <div className="flex items-center gap-2.5 mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <Palette className="w-4 h-4 text-brand-500" />
            <CardTitle>Interface Colors & Branding</CardTitle>
          </div>
          <CardContent className="space-y-4 text-xs">
            <div className="flex items-center gap-4">
              <div className="space-y-1.5">
                <label className="font-semibold text-slate-300">Primary Brand Accent</label>
                <div className="flex items-center gap-3">
                  <input
                    type="color"
                    value={primaryColor}
                    onChange={(e) => setPrimaryColor(e.target.value)}
                    disabled={user?.role !== 'org_admin' && user?.role !== 'super_admin'}
                    className="w-10 h-10 bg-transparent border-0 cursor-pointer outline-none rounded-lg overflow-hidden"
                  />
                  <input
                    type="text"
                    value={primaryColor}
                    onChange={(e) => setPrimaryColor(e.target.value)}
                    disabled={user?.role !== 'org_admin' && user?.role !== 'super_admin'}
                    className="px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white font-mono uppercase w-32"
                  />
                </div>
              </div>
              <p className="text-slate-400 max-w-md mt-4">
                This color is applied across button backgrounds, sidebar navigation highlights, and graphical highlights.
              </p>
            </div>
          </CardContent>
        </Card>

        {/* Notification settings */}
        <Card>
          <div className="flex items-center gap-2.5 mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <Bell className="w-4 h-4 text-brand-500" />
            <CardTitle>Incident Alerts Preferences</CardTitle>
          </div>
          <CardContent className="space-y-4 text-xs text-slate-300">
            <div className="space-y-3">
              <label className="flex items-center gap-2.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={emailReports}
                  onChange={(e) => setEmailReports(e.target.checked)}
                  disabled={user?.role !== 'org_admin' && user?.role !== 'super_admin'}
                  className="w-4 h-4 rounded text-brand-600 focus:ring-brand-500 bg-slate-900 border-slate-800"
                />
                <span>Auto-dispatch Scheduled PDF Reports via email attachment</span>
              </label>

              <label className="flex items-center gap-2.5 cursor-pointer">
                <input
                  type="checkbox"
                  checked={anomalyAlerts}
                  onChange={(e) => setAnomalyAlerts(e.target.checked)}
                  disabled={user?.role !== 'org_admin' && user?.role !== 'super_admin'}
                  className="w-4 h-4 rounded text-brand-600 focus:ring-brand-500 bg-slate-900 border-slate-800"
                />
                <span>Trigger instant email notifications for high Anomaly Deviations</span>
              </label>
            </div>

            <div className="space-y-1.5 pt-3">
              <label className="font-semibold text-slate-300">Incident Webhook Dispatcher URL</label>
              <input
                type="text"
                value={webhookUrl}
                onChange={(e) => setWebhookUrl(e.target.value)}
                disabled={user?.role !== 'org_admin' && user?.role !== 'super_admin'}
                placeholder="https://hooks.slack.com/services/..."
                className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white disabled:opacity-50"
              />
            </div>
          </CardContent>
        </Card>

        {/* Security / role details card */}
        <Card>
          <div className="flex items-center gap-2.5 mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40">
            <ShieldCheck className="w-4 h-4 text-brand-500" />
            <CardTitle>Session Access Audit</CardTitle>
          </div>
          <CardContent className="space-y-2 text-xs">
            <div>Signed In User: <span className="font-bold text-slate-800 dark:text-slate-100">{user?.full_name} ({user?.email})</span></div>
            <div>Access Rights Level: <span className="font-bold text-brand-500">{getRoleLabel(user?.role)}</span></div>
            <div className="text-[10px] text-slate-400 italic pt-1">
              Note: To update credentials or access scopes, please consult your corporate Super Admin.
            </div>
          </CardContent>
        </Card>

        {/* Save button */}
        {(user?.role === 'org_admin' || user?.role === 'super_admin') && (
          <div className="flex justify-end">
            <Button type="submit" isLoading={isLoading} className="px-6 py-2.5 text-xs font-semibold">
              Save Workspace Settings
            </Button>
          </div>
        )}
      </form>
    </div>
  );
};
