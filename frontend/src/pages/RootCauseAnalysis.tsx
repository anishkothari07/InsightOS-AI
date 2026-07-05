import React, { useState, useEffect } from 'react';
import api from '../services/api';
import { Card, CardTitle, CardContent } from '../components/ui/Card';
import { Button } from '../components/ui/Button';
import {
  TrendingDown,
  ChevronDown,
  ChevronRight,
  RefreshCw,
  GitFork,
  Activity,
  AlertTriangle,
  HelpCircle,
  FolderDot,
  FileCode2,
  DollarSign
} from 'lucide-react';

interface RootCauseNode {
  name: string;
  value: number;
  percentage_change: number;
  status: 'healthy' | 'warning' | 'critical';
  children?: RootCauseNode[];
}

const RenderTreeNode: React.FC<{ node: RootCauseNode; parentValue?: number; depth: number }> = ({ node, parentValue, depth }) => {
  const [isExpanded, setIsExpanded] = useState(depth < 3); // auto-expand first few levels
  
  const hasChildren = node.children && node.children.length > 0;
  
  const getStatusColor = (status: string) => {
    switch (status) {
      case 'critical': return 'border-red-500 bg-red-500/10 text-red-400';
      case 'warning': return 'border-amber-500 bg-amber-500/10 text-amber-400';
      default: return 'border-emerald-500 bg-emerald-500/10 text-emerald-400';
    }
  };

  const getWeightPercentage = () => {
    if (!parentValue) return null;
    const ratio = (node.value / parentValue) * 100;
    return Math.min(100, Math.round(ratio));
  };

  const weight = getWeightPercentage();

  return (
    <div className="space-y-2 select-none animate-slide-up">
      {/* Node Row */}
      <div 
        onClick={() => hasChildren && setIsExpanded(!isExpanded)}
        className={`flex items-center gap-3 p-3 rounded-xl border transition-all duration-150 cursor-pointer bg-slate-900/40 hover:bg-slate-900/80 ${
          isExpanded && hasChildren ? 'shadow-md shadow-brand-500/5' : ''
        } ${
          node.status === 'critical' ? 'border-red-500/30' : node.status === 'warning' ? 'border-amber-500/30' : 'border-slate-800'
        }`}
        style={{ marginLeft: `${depth * 20}px` }}
      >
        {/* Toggle Arrow */}
        {hasChildren ? (
          <span className="text-slate-400">
            {isExpanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
          </span>
        ) : (
          <span className="w-4 h-4 shrink-0 flex items-center justify-center">
            <span className="w-1.5 h-1.5 rounded-full bg-slate-600" />
          </span>
        )}

        {/* Icon */}
        <div className={`p-1.5 rounded-lg border ${getStatusColor(node.status)}`}>
          {depth === 0 ? (
            <DollarSign className="w-4 h-4" />
          ) : depth === 5 ? (
            <AlertTriangle className="w-4 h-4 animate-pulse" />
          ) : (
            <GitFork className="w-4 h-4" />
          )}
        </div>

        {/* Info */}
        <div className="flex-1 flex flex-col md:flex-row md:items-center justify-between gap-2">
          <div>
            <span className="text-xs font-semibold text-slate-200">{node.name}</span>
            {weight !== null && (
              <span className="text-[10px] text-slate-500 ml-2 font-mono">
                Contribution: {weight}%
              </span>
            )}
          </div>
          
          <div className="flex items-center gap-3 text-right">
            <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded font-mono ${
              node.percentage_change < 0 ? 'bg-red-500/10 text-red-500' : 'bg-emerald-500/10 text-emerald-500'
            }`}>
              {node.percentage_change > 0 ? '+' : ''}{node.percentage_change}%
            </span>
            <span className="text-xs font-black text-slate-300 font-mono">
              ${node.value.toLocaleString()}
            </span>
          </div>
        </div>
      </div>

      {/* Contribution meter */}
      {weight !== null && isExpanded && (
        <div className="h-1 w-full bg-slate-800 rounded-full overflow-hidden" style={{ marginLeft: `${depth * 20 + 32}px`, maxWidth: '200px' }}>
          <div 
            className={`h-full ${node.status === 'critical' ? 'bg-red-500' : 'bg-amber-500'}`}
            style={{ width: `${weight}%` }}
          />
        </div>
      )}

      {/* Render children */}
      {hasChildren && isExpanded && (
        <div className="border-l border-slate-800/80 ml-6 pl-1 space-y-2 mt-1">
          {node.children!.map((child, idx) => (
            <RenderTreeNode 
              key={idx} 
              node={child} 
              parentValue={node.value} 
              depth={depth + 1} 
            />
          ))}
        </div>
      )}
    </div>
  );
};

export const RootCauseAnalysis: React.FC = () => {
  const [treeData, setTreeData] = useState<RootCauseNode | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchTreeData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.get('/root-cause/tree');
      setTreeData(res.data);
    } catch (err) {
      console.error(err);
      setError('Could not fetch diagnostic tree. Validate backend server.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchTreeData();
  }, []);

  return (
    <div className="space-y-6 animate-fade-in">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-800 dark:text-slate-100">
            Root Cause Diagnosis Engine
          </h1>
          <p className="text-xs text-slate-400 mt-1">
            Drill down into revenue anomalies across Region, Category, Product, and Customer Segments to trace root business causes.
          </p>
        </div>

        <Button onClick={fetchTreeData} className="text-xs py-2">
          <RefreshCw className="w-3.5 h-3.5 mr-1" />
          Re-Analyze Causes
        </Button>
      </div>

      {error && (
        <div className="flex items-center gap-2.5 p-3.5 bg-red-950/20 border border-red-500/30 rounded-xl text-red-400 text-xs">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {isLoading ? (
        <div className="flex flex-col items-center justify-center min-h-[40vh] gap-3">
          <RefreshCw className="w-8 h-8 text-brand-500 animate-spin" />
          <span className="text-xs font-semibold text-slate-500">Traversing segment hierarchies...</span>
        </div>
      ) : (
        treeData && (
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
            {/* Tree Visualization Card */}
            <Card className="lg:col-span-3 border-slate-200 dark:border-dark-border/40 overflow-hidden">
              <div className="mb-4 pb-2 border-b border-slate-100 dark:border-dark-border/40 flex justify-between items-center">
                <CardTitle>Anatomy Diagnostic Tree</CardTitle>
                <span className="text-[10px] bg-red-500/10 text-red-500 px-2 py-0.5 rounded font-bold uppercase tracking-wider">
                  Trace View
                </span>
              </div>
              
              <div className="p-2 space-y-4 overflow-x-auto min-w-[500px]">
                <RenderTreeNode node={treeData} depth={0} />
              </div>
            </Card>

            {/* Diagnostics Stats Card */}
            <div className="space-y-6">
              <Card className="border-slate-200 dark:border-dark-border/40 bg-gradient-to-br from-slate-900 to-slate-950">
                <div className="mb-4 pb-2 border-b border-slate-800">
                  <span className="text-[10px] uppercase font-bold text-slate-500 tracking-wider">Root Cause Analysis</span>
                  <CardTitle className="text-white mt-1">Diagnostic Log</CardTitle>
                </div>

                <div className="space-y-4 text-xs">
                  <div className="p-3 bg-red-950/15 border border-red-500/20 rounded-xl space-y-1">
                    <span className="text-[10px] text-red-400 font-bold uppercase">Primary Leak</span>
                    <p className="font-semibold text-slate-200">East Region Electronics</p>
                    <p className="text-[11px] text-slate-400 leading-relaxed mt-1">
                      Accounting for <strong>$25,000</strong> of total drop, driven specifically by <strong>Smart Monitor Pro</strong> licenses.
                    </p>
                  </div>

                  <div className="p-3 bg-amber-950/15 border border-amber-500/20 rounded-xl space-y-1">
                    <span className="text-[10px] text-amber-400 font-bold uppercase">Secondary Leak</span>
                    <p className="font-semibold text-slate-200">West Region Consulting</p>
                    <p className="text-[11px] text-slate-400 leading-relaxed mt-1">
                      Accounting for <strong>$15,000</strong> drop inside Mid-Market Cloud integration service agreements.
                    </p>
                  </div>

                  <div className="pt-2 text-slate-400 leading-relaxed text-[11px] space-y-1">
                    <div className="flex justify-between">
                      <span>Analyzed Nodes:</span>
                      <strong className="text-slate-200">24</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Trace Depth:</span>
                      <strong className="text-slate-200">6 Levels</strong>
                    </div>
                    <div className="flex justify-between">
                      <span>Status:</span>
                      <strong className="text-emerald-500">Trace Confirmed</strong>
                    </div>
                  </div>
                </div>
              </Card>
            </div>
          </div>
        )
      )}
    </div>
  );
};
export default RootCauseAnalysis;
