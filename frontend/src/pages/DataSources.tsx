import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import { Modal } from '../components/ui/Modal';
import {
  Database,
  Plus,
  RefreshCw,
  Trash2,
  Edit2,
  FileSpreadsheet,
  AlertCircle,
  CheckCircle,
  Unplug,
  UploadCloud,
  Loader2,
  Play
} from 'lucide-react';

interface DataSource {
  id: number;
  name: string;
  type: string;
  connection_details: any;
  status: string;
  last_sync: string;
}

export const DataSources: React.FC = () => {
  const [sources, setSources] = useState<DataSource[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  // Dialogs
  const [isDbModalOpen, setIsDbModalOpen] = useState(false);
  const [isFileModalOpen, setIsFileModalOpen] = useState(false);
  const [editingSource, setEditingSource] = useState<DataSource | null>(null);

  // Form Fields
  const [name, setName] = useState('');
  const [dbType, setDbType] = useState('postgresql');
  const [host, setHost] = useState('localhost');
  const [port, setPort] = useState('5432');
  const [username, setUsername] = useState('postgres');
  const [password, setPassword] = useState('');
  const [database, setDatabase] = useState('insightos');
  
  // File Upload fields
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [uploadName, setUploadName] = useState('');
  const [uploading, setUploading] = useState(false);
  
  // Test connection feedback state
  const [testResult, setTestResult] = useState<{ success: boolean; message: string } | null>(null);
  const [testing, setTesting] = useState(false);

  const fetchSources = async () => {
    setIsLoading(true);
    try {
      const res = await api.get('/datasources');
      setSources(res.data);
    } catch (err: any) {
      console.error(err);
      setError('Could not download active datasource registry.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchSources();
  }, []);

  const handleOpenAddDb = () => {
    setEditingSource(null);
    setName('PostgreSQL Warehouse');
    setDbType('postgresql');
    setHost('localhost');
    setPort('5432');
    setUsername('postgres');
    setPassword('');
    setDatabase('insightos_prod');
    setTestResult(null);
    setIsDbModalOpen(true);
  };

  const handleOpenEditDb = (source: DataSource) => {
    setEditingSource(source);
    setName(source.name);
    setDbType(source.type);
    setHost(source.connection_details.host || '');
    setPort(source.connection_details.port || '');
    setUsername(source.connection_details.username || '');
    setPassword('');
    setDatabase(source.connection_details.database || '');
    setTestResult(null);
    setIsDbModalOpen(true);
  };

  const handleTestConnection = async () => {
    setTesting(true);
    setTestResult(null);
    try {
      const res = await api.post('/datasources/test', {
        type: dbType,
        connection_details: { host, port, username, password, database }
      });
      setTestResult(res.data);
    } catch (err: any) {
      setTestResult({
        success: false,
        message: err.response?.data?.detail || 'Test verification failed.'
      });
    } finally {
      setTesting(false);
    }
  };

  const handleSaveDb = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      const payload = {
        name,
        type: dbType,
        connection_details: { host, port, username, password, database }
      };

      if (editingSource) {
        await api.put(`/datasources/${editingSource.id}`, payload);
      } else {
        await api.post('/datasources', payload);
      }
      setIsDbModalOpen(false);
      fetchSources();
    } catch (err: any) {
      setError('Error saving database connection settings.');
    }
  };

  const handleDeleteSource = async (id: number) => {
    if (!confirm('Are you sure you want to disconnect this data source?')) return;
    try {
      await api.delete(`/datasources/${id}`);
      fetchSources();
    } catch (err: any) {
      setError('Error removing connection.');
    }
  };

  const handleUploadFile = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile || !uploadName) return;

    setUploading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append('file', selectedFile);
      formData.append('name', uploadName);

      await api.post('/datasources/upload', formData, {
        headers: {
          'Content-Type': 'multipart/form-data',
        },
      });
      
      setIsFileModalOpen(false);
      setSelectedFile(null);
      setUploadName('');
      fetchSources();
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed processing spreadsheet upload.');
    } finally {
      setUploading(false);
    }
  };

  const getSourceIcon = (type: string) => {
    if (type === 'excel' || type === 'csv') return <FileSpreadsheet className="w-5 h-5 text-emerald-500" />;
    return <Database className="w-5 h-5 text-brand-500" />;
  };

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header section */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
            Connected Business Data Sources
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Connect production databases or upload CSV/Excel files to synchronize schemas automatically.
          </p>
        </div>
        
        <div className="flex gap-2">
          <Button onClick={handleOpenAddDb} className="flex items-center gap-1 py-1.5 text-xs font-semibold">
            <Plus className="w-4 h-4" />
            Connect Database
          </Button>
          <Button variant="secondary" onClick={() => setIsFileModalOpen(true)} className="flex items-center gap-1 py-1.5 text-xs font-semibold">
            <UploadCloud className="w-4 h-4" />
            Upload Ledger File
          </Button>
        </div>
      </div>

      {/* Main sources list grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {sources.map((source) => (
          <Card key={source.id} hoverable className="flex flex-col justify-between h-48">
            <CardContent className="pt-2">
              <div className="flex items-center justify-between mb-3">
                <div className="flex items-center gap-2.5">
                  <div className="p-2 bg-slate-100 dark:bg-slate-800 rounded-lg">
                    {getSourceIcon(source.type)}
                  </div>
                  <div>
                    <h3 className="font-bold text-sm text-slate-800 dark:text-slate-100 truncate max-w-[150px]">
                      {source.name}
                    </h3>
                    <span className="text-[10px] text-slate-400 uppercase font-medium">
                      {source.type}
                    </span>
                  </div>
                </div>

                {/* Status Dot */}
                <div className="flex items-center gap-1.5">
                  <span className={`w-2.5 h-2.5 rounded-full ${
                    source.status === 'connected' 
                      ? 'bg-emerald-500 shadow-md shadow-emerald-500/20 animate-pulse' 
                      : 'bg-red-500'
                  }`}></span>
                  <span className="text-[10px] font-bold text-slate-400 capitalize">
                    {source.status}
                  </span>
                </div>
              </div>

              {/* Connection Detail Details */}
              <div className="space-y-1 mt-4 text-[11px] text-slate-400">
                {source.type === 'excel' || source.type === 'csv' ? (
                  <>
                    <div className="truncate">File: {source.connection_details.file_name}</div>
                    <div>Rows Count: {source.connection_details.row_count?.toLocaleString()} lines</div>
                  </>
                ) : (
                  <>
                    <div className="truncate">Endpoint: {source.connection_details.host}:{source.connection_details.port}</div>
                    <div className="truncate">Database Name: {source.connection_details.database}</div>
                  </>
                )}
                <div className="text-[9px] italic mt-2">
                  Last Checked: {new Date(source.last_sync).toLocaleString()}
                </div>
              </div>
            </CardContent>

            {/* Actions Panel */}
            <div className="border-t border-slate-100 dark:border-dark-border/40 pt-3 mt-3 flex items-center justify-between">
              <span className="text-[10px] text-brand-500 font-bold uppercase tracking-wider">
                Sync Active
              </span>
              <div className="flex gap-1">
                {source.type !== 'excel' && source.type !== 'csv' && (
                  <button
                    onClick={() => handleOpenEditDb(source)}
                    className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-dark-bg text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors"
                    title="Edit Credentials"
                  >
                    <Edit2 className="w-3.5 h-3.5" />
                  </button>
                )}
                <button
                  onClick={() => handleDeleteSource(source.id)}
                  className="p-1.5 rounded-lg hover:bg-red-50/50 dark:hover:bg-red-500/10 text-slate-400 hover:text-red-500 transition-colors"
                  title="Remove Connection"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            </div>
          </Card>
        ))}

        {sources.length === 0 && !isLoading && (
          <Card className="col-span-full py-12 flex flex-col items-center justify-center text-center gap-3">
            <Unplug className="w-12 h-12 text-slate-400" />
            <h3 className="font-bold text-slate-800 dark:text-slate-100">No active data connections</h3>
            <p className="text-xs text-slate-400 max-w-sm">
              Connect database layers or upload CSV files to query BI insights.
            </p>
            <Button onClick={handleOpenAddDb} className="mt-2 text-xs">
              <Plus className="w-4 h-4 mr-1" />
              Establish First Connection
            </Button>
          </Card>
        )}
      </div>

      {/* DB Setup Modal Dialog */}
      <Modal
        isOpen={isDbModalOpen}
        onClose={() => setIsDbModalOpen(false)}
        title={editingSource ? 'Modify Database Credentials' : 'Connect SQL Server / Database'}
        footer={
          <div className="flex justify-between w-full">
            <Button
              variant="outline"
              type="button"
              onClick={handleTestConnection}
              isLoading={testing}
              className="text-xs"
            >
              Test connection
            </Button>
            <div className="flex gap-2">
              <Button variant="secondary" onClick={() => setIsDbModalOpen(false)} className="text-xs">
                Cancel
              </Button>
              <Button onClick={handleSaveDb} className="text-xs">
                Save connection
              </Button>
            </div>
          </div>
        }
      >
        <form className="space-y-4 text-xs">
          {testResult && (
            <div className={`flex items-center gap-2.5 p-3 rounded-xl border ${
              testResult.success 
                ? 'bg-emerald-950/20 border-emerald-500/30 text-emerald-400' 
                : 'bg-red-950/20 border-red-500/30 text-red-400'
            }`}>
              {testResult.success ? <CheckCircle className="w-4 h-4 shrink-0" /> : <AlertCircle className="w-4 h-4 shrink-0" />}
              <span>{testResult.message}</span>
            </div>
          )}

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Connection Label</label>
              <input
                type="text"
                required
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="PostgreSQL Prod Warehouse"
                className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
              />
            </div>
            
            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Database Engine</label>
              <select
                value={dbType}
                onChange={(e) => setDbType(e.target.value)}
                className="w-full px-3 py-2.5 bg-slate-900 border border-slate-800 rounded-lg text-white"
              >
                <option value="postgresql">PostgreSQL</option>
                <option value="mysql">MySQL</option>
                <option value="sqlserver">Microsoft SQL Server</option>
              </select>
            </div>
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div className="col-span-2 space-y-1">
              <label className="font-semibold text-slate-300">Host IP/URL</label>
              <input
                type="text"
                required
                value={host}
                onChange={(e) => setHost(e.target.value)}
                placeholder="localhost"
                className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
              />
            </div>
            
            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Port</label>
              <input
                type="text"
                required
                value={port}
                onChange={(e) => setPort(e.target.value)}
                placeholder="5432"
                className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 gap-4">
            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Username</label>
              <input
                type="text"
                required
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                placeholder="postgres"
                className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
              />
            </div>
            
            <div className="space-y-1">
              <label className="font-semibold text-slate-300">Password</label>
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="font-semibold text-slate-300">Database Name</label>
            <input
              type="text"
              required
              value={database}
              onChange={(e) => setDatabase(e.target.value)}
              placeholder="insightos"
              className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
            />
          </div>
        </form>
      </Modal>

      {/* Spreadsheet Upload Modal */}
      <Modal
        isOpen={isFileModalOpen}
        onClose={() => setIsFileModalOpen(false)}
        title="Upload Excel or CSV Sheet"
        footer={
          <div className="flex justify-end gap-2">
            <Button variant="secondary" onClick={() => setIsFileModalOpen(false)} className="text-xs">
              Cancel
            </Button>
            <Button onClick={handleUploadFile} isLoading={uploading} className="text-xs" disabled={!selectedFile || !uploadName}>
              Process File
            </Button>
          </div>
        }
      >
        <form className="space-y-4 text-xs">
          <div className="space-y-1">
            <label className="font-semibold text-slate-300">Data Source Label</label>
            <input
              type="text"
              required
              value={uploadName}
              onChange={(e) => setUploadName(e.target.value)}
              placeholder="May Regional Sales CSV"
              className="w-full px-3 py-2 bg-slate-900 border border-slate-800 rounded-lg text-white"
            />
          </div>

          <div className="space-y-1">
            <label className="font-semibold text-slate-300">Spreadsheet File</label>
            <div className="border-2 border-dashed border-slate-800 hover:border-brand-500 rounded-xl p-8 text-center transition-colors bg-slate-950/20 relative">
              <input
                type="file"
                accept=".csv, .xls, .xlsx"
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (file) {
                    setSelectedFile(file);
                    if (!uploadName) setUploadName(file.name.split('.')[0]);
                  }
                }}
                className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
              />
              <UploadCloud className="w-10 h-10 text-slate-500 mx-auto mb-2" />
              {selectedFile ? (
                <div className="text-brand-400 font-bold">{selectedFile.name}</div>
              ) : (
                <div className="text-slate-400">Drag files here or click to browse</div>
              )}
              <div className="text-[10px] text-slate-500 mt-1">Supports CSV, XLS, or XLSX files up to 25MB</div>
            </div>
          </div>
        </form>
      </Modal>
    </div>
  );
};
