import React, { useState, useEffect } from 'react';
import api from '../../services/api';
import { Button } from './Button';
import {
  Sparkles,
  RefreshCw,
  Bookmark,
  BookmarkCheck,
  Download,
  History,
  AlertCircle,
  ChevronDown,
  X
} from 'lucide-react';

interface InsightCardProps {
  kpis: any;
  filters: {
    region: string;
    category: string;
    start_date: string;
    end_date: string;
  };
}

export const InsightCard: React.FC<InsightCardProps> = ({ kpis, filters }) => {
  const [insight, setInsight] = useState<string>('');
  const [insightId, setInsightId] = useState<number | null>(null);
  const [isBookmarked, setIsBookmarked] = useState<boolean>(false);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  
  // History states
  const [showHistory, setShowHistory] = useState<boolean>(false);
  const [historyList, setHistoryList] = useState<any[]>([]);

  const fetchInsight = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const res = await api.post('/insights/insight-engine', {
        kpis: kpis || {},
        filters: filters
      });
      setInsight(res.data.answer);
      setInsightId(res.data.id);
      setIsBookmarked(res.data.is_bookmarked);
    } catch (err) {
      console.error(err);
      setError('AI Insight Engine is currently offline.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleToggleBookmark = async () => {
    if (insightId === null) return;
    try {
      const res = await api.post(`/insights/${insightId}/bookmark`);
      setIsBookmarked(res.data.is_bookmarked);
    } catch (err) {
      console.error(err);
    }
  };

  const handleExport = async () => {
    if (insightId === null) return;
    try {
      const res = await api.post(`/insights/${insightId}/export`);
      
      // Export as JSON file download
      const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(res.data.data, null, 2));
      const downloadAnchor = document.createElement('a');
      downloadAnchor.setAttribute("href", dataStr);
      downloadAnchor.setAttribute("download", `insight_export_${insightId}.json`);
      document.body.appendChild(downloadAnchor);
      downloadAnchor.click();
      downloadAnchor.remove();
    } catch (err) {
      console.error(err);
    }
  };

  const handleToggleHistory = async () => {
    if (!showHistory) {
      try {
        const res = await api.get('/insights/history');
        // Filter out prompt-less queries or keep specific ones
        setHistoryList(res.data.filter((h: any) => h.question.includes('Dashboard Insight')));
      } catch (err) {
        console.error(err);
      }
    }
    setShowHistory(!showHistory);
  };

  useEffect(() => {
    if (kpis && Object.keys(kpis).length > 0) {
      fetchInsight();
    }
  }, [filters, kpis]);

  const formatText = (text: string) => {
    return text.split('\n').map((line, idx) => {
      let formattedLine = line;
      formattedLine = formattedLine.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
      if (line.startsWith('1. ') || line.startsWith('2. ') || line.startsWith('3. ')) {
        return (
          <li key={idx} className="ml-4 list-decimal py-1 leading-relaxed" dangerouslySetInnerHTML={{ __html: formattedLine.slice(3) }} />
        );
      }
      return (
        <p key={idx} className="py-1 leading-relaxed" dangerouslySetInnerHTML={{ __html: formattedLine }} />
      );
    });
  };

  if (isLoading) {
    return (
      <div className="p-5 rounded-2xl border border-slate-200 dark:border-dark-border/40 bg-white dark:bg-dark-card shadow-sm animate-pulse space-y-3">
        <div className="flex justify-between items-center">
          <div className="h-4 w-32 bg-slate-200 dark:bg-slate-800 rounded" />
          <div className="h-7 w-20 bg-slate-200 dark:bg-slate-800 rounded" />
        </div>
        <div className="space-y-2 pt-2">
          <div className="h-3 w-full bg-slate-200 dark:bg-slate-800 rounded" />
          <div className="h-3 w-5/6 bg-slate-200 dark:bg-slate-800 rounded" />
          <div className="h-3 w-4/5 bg-slate-200 dark:bg-slate-800 rounded" />
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-5 rounded-2xl border border-red-500/30 bg-red-950/15 text-red-400 flex items-start gap-3">
        <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
        <div className="flex-1 space-y-2">
          <div className="font-bold text-sm">Insight Generator Connection Issue</div>
          <p className="text-xs leading-relaxed">{error}</p>
          <Button variant="outline" onClick={fetchInsight} className="mt-2 text-red-400 border-red-500/25 hover:bg-red-500/10">
            <RefreshCw className="w-3.5 h-3.5 mr-1" /> Retry Generating
          </Button>
        </div>
      </div>
    );
  }

  return (
    <div className="relative p-5 rounded-2xl border border-slate-200 dark:border-dark-border/40 bg-white dark:bg-dark-card shadow-sm space-y-4">
      {/* Header bar controls */}
      <div className="flex justify-between items-center border-b border-slate-100 dark:border-dark-border/20 pb-3">
        <div className="flex items-center gap-2">
          <div className="p-1.5 rounded-lg brand-gradient text-white">
            <Sparkles className="w-4 h-4 animate-pulse" />
          </div>
          <div>
            <h3 className="text-xs font-bold text-slate-800 dark:text-slate-100 uppercase tracking-wider">AI Executive Insights</h3>
            <p className="text-[10px] text-slate-400">Contextual Dashboard Analysis</p>
          </div>
        </div>

        <div className="flex items-center gap-1">
          {/* History */}
          <Button variant="outline" onClick={handleToggleHistory} className="p-1.5 text-[10px]">
            <History className="w-3.5 h-3.5" />
          </Button>

          {/* Bookmark */}
          <Button variant="outline" onClick={handleToggleBookmark} disabled={!insightId} className="p-1.5 text-[10px]">
            {isBookmarked ? (
              <BookmarkCheck className="w-3.5 h-3.5 text-emerald-500 fill-emerald-500" />
            ) : (
              <Bookmark className="w-3.5 h-3.5 text-slate-400" />
            )}
          </Button>

          {/* Export */}
          <Button variant="outline" onClick={handleExport} disabled={!insightId} className="p-1.5 text-[10px]">
            <Download className="w-3.5 h-3.5 text-slate-400" />
          </Button>

          {/* Refresh */}
          <Button variant="outline" onClick={fetchInsight} className="p-1.5 text-[10px]">
            <RefreshCw className="w-3.5 h-3.5 text-slate-400" />
          </Button>
        </div>
      </div>

      {/* Main insight markdown text */}
      <div className="text-xs text-slate-700 dark:text-slate-300 leading-relaxed font-normal space-y-1.5">
        {formatText(insight)}
      </div>

      {/* History popover dropdown */}
      {showHistory && (
        <div className="absolute top-16 right-5 z-10 w-80 max-h-80 overflow-y-auto bg-slate-900 border border-slate-800 rounded-xl p-4 shadow-xl space-y-3">
          <div className="flex justify-between items-center border-b border-slate-800 pb-2">
            <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">Insight History Log</span>
            <button onClick={() => setShowHistory(false)} className="text-slate-400 hover:text-slate-200">
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
          
          <div className="space-y-2">
            {historyList.map((hist) => (
              <div 
                key={hist.id} 
                onClick={() => {
                  setInsight(hist.answer);
                  setInsightId(hist.id);
                  setIsBookmarked(hist.is_bookmarked);
                  setShowHistory(false);
                }}
                className="p-2.5 rounded-lg border border-slate-800 bg-slate-950/60 hover:bg-slate-800/80 cursor-pointer transition-colors text-[11px] space-y-1 text-slate-300"
              >
                <div className="flex justify-between text-[9px] text-slate-500 font-bold">
                  <span>ID #{hist.id}</span>
                  <span>{new Date(hist.created_at).toLocaleDateString()}</span>
                </div>
                <p className="truncate text-slate-200 font-semibold">{hist.question}</p>
                <p className="line-clamp-2 text-slate-400 leading-normal">{hist.answer.replace(/\*\*/g, '')}</p>
              </div>
            ))}
            {historyList.length === 0 && (
              <div className="text-center py-4 text-slate-500 text-[10px]">No historical insights recorded yet.</div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
export default InsightCard;
