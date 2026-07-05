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
  TrendingDown,
  ChevronRight,
  TrendingUp,
  LineChart
} from 'lucide-react';

interface ChatMessage {
  id?: number;
  question: string;
  answer: string;
  suggested_questions?: string[];
  insight_cards?: any[];
  created_at?: string;
  isUser: boolean;
  text: string;
}

export const AIInsights: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const suggestedQueries = [
    'Why did sales decrease?',
    'Which region performed best?',
    'Show top customers.'
  ];

  const fetchHistory = async () => {
    setIsLoading(true);
    try {
      const res = await api.get('/insights/history');
      const formatted = res.data.flatMap((h: any) => [
        { isUser: true, text: h.question, question: h.question, answer: '', id: h.id * 2 },
        { isUser: false, text: h.answer, question: '', answer: h.answer, id: h.id * 2 + 1 }
      ]);
      
      if (formatted.length === 0) {
        // Add initial greeting message
        setMessages([
          {
            isUser: false,
            text: "Hello! I am your **InsightOS AI advisor**. I can analyze your metrics, evaluate anomaly thresholds, review data pipelines, and summarize trends from your connected tables. Try asking me one of the queries below to get started:",
            question: '',
            answer: ''
          }
        ]);
      } else {
        setMessages(formatted);
      }
    } catch (err) {
      console.error(err);
      setError('Could not download chat records.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, []);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isLoading]);

  const handleSend = async (query: string) => {
    if (!query.trim()) return;

    // Append user message
    const userMsg: ChatMessage = {
      isUser: true,
      text: query,
      question: query,
      answer: ''
    };
    setMessages((prev) => [...prev, userMsg]);
    setInput('');
    setIsLoading(true);
    setError(null);

    try {
      const res = await api.post('/insights/chat', { question: query });
      
      const botMsg: ChatMessage = {
        isUser: false,
        text: res.data.answer,
        question: '',
        answer: res.data.answer,
        suggested_questions: res.data.suggested_questions,
        insight_cards: res.data.insight_cards
      };
      setMessages((prev) => [...prev, botMsg]);
    } catch (err: any) {
      console.error(err);
      setError('Error communicating with AI advisor. Check server status.');
    } finally {
      setIsLoading(false);
    }
  };

  // Helper to format bot markdown text response
  const formatText = (text: string) => {
    return text.split('\n').map((line, idx) => {
      let formattedLine = line;
      // Bold replacement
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

  const renderCard = (card: any, idx: number) => {
    if (card.type === 'metric_delta') {
      const statusColor = card.data.status === 'critical' ? 'text-red-500 bg-red-500/10' : 'text-emerald-500 bg-emerald-500/10';
      return (
        <div key={idx} className="p-4 rounded-xl border border-slate-200 dark:border-dark-border bg-slate-50 dark:bg-dark-bg/40 max-w-sm mt-3 animate-slide-up">
          <div className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">{card.title}</div>
          <div className="flex items-baseline gap-2.5 mt-2">
            <span className="text-xl font-black text-slate-800 dark:text-slate-100">{card.data.value}</span>
            <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded ${statusColor}`}>{card.data.change}</span>
          </div>
        </div>
      );
    }

    if (card.type === 'distribution') {
      return (
        <div key={idx} className="p-4 rounded-xl border border-slate-200 dark:border-dark-border bg-slate-50 dark:bg-dark-bg/40 max-w-md mt-3 space-y-2.5 animate-slide-up">
          <div className="text-[10px] text-slate-400 font-bold uppercase tracking-wider">{card.title}</div>
          <div className="space-y-1.5">
            {card.data.map((item: any, id: number) => (
              <div key={id} className="flex justify-between items-center text-xs">
                <span className="text-slate-700 dark:text-slate-300 font-medium">{item.category}</span>
                <div className="flex gap-2 font-bold text-slate-800 dark:text-slate-100">
                  <span>${item.revenue.toLocaleString()}</span>
                  <span className="text-red-500 font-semibold">{item.drop}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      );
    }

    if (card.type === 'table') {
      return (
        <div key={idx} className="p-4 rounded-xl border border-slate-200 dark:border-dark-border bg-slate-50 dark:bg-dark-bg/40 max-w-xl mt-3 overflow-hidden animate-slide-up">
          <div className="text-[10px] text-slate-400 font-bold uppercase tracking-wider mb-2.5">{card.title}</div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[11px] border-collapse">
              <thead>
                <tr className="border-b border-slate-200 dark:border-dark-border/60 text-slate-400 font-bold">
                  {card.headers.map((h: string, id: number) => (
                    <th key={id} className="pb-2 pr-2">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {card.rows.map((row: string[], id: number) => (
                  <tr key={id} className="border-b border-slate-100 dark:border-dark-border/20 last:border-0 hover:bg-slate-200/10 transition-colors">
                    {row.map((cell, cId) => (
                      <td key={cId} className="py-2 pr-2 font-medium text-slate-700 dark:text-slate-200">
                        {cId === 2 ? (
                          <span className="px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-500 text-[9px] font-bold">{cell}</span>
                        ) : cId === 3 ? (
                          <span className={`px-1.5 py-0.5 rounded text-[9px] font-bold ${
                            cell === 'High' ? 'bg-red-500/10 text-red-500' : cell === 'Medium' ? 'bg-amber-500/10 text-amber-500' : 'bg-slate-100 dark:bg-slate-800'
                          }`}>{cell}</span>
                        ) : cell}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      );
    }

    return null;
  };

  return (
    <div className="h-[calc(100vh-10rem)] flex flex-col justify-between border border-slate-200 dark:border-dark-border/60 bg-white dark:bg-dark-card rounded-2xl shadow-sm overflow-hidden animate-fade-in">
      {/* Dialog Title bar */}
      <div className="px-6 py-4 border-b border-slate-100 dark:border-dark-border/40 flex justify-between items-center bg-slate-50/50 dark:bg-dark-bg/25">
        <div className="flex items-center gap-2.5">
          <div className="brand-gradient w-8 h-8 rounded-lg flex items-center justify-center shadow-lg shadow-brand-500/20 text-white">
            <Sparkles className="w-4.5 h-4.5" />
          </div>
          <div>
            <h1 className="text-sm font-bold text-slate-800 dark:text-slate-100">
              InsightOS AI Advisor
            </h1>
            <p className="text-[10px] text-slate-400">Natural Language Business Intelligence Agent</p>
          </div>
        </div>
        <Button variant="outline" onClick={fetchHistory} className="p-1.5 text-[10px]">
          <RefreshCw className="w-3.5 h-3.5 mr-1" />
          Reset Chat
        </Button>
      </div>

      {/* Messages Scroll viewport */}
      <div className="flex-1 p-6 overflow-y-auto space-y-6 scroll-smooth bg-slate-50/20 dark:bg-dark-bg/5">
        {messages.map((msg, idx) => (
          <div
            key={idx}
            className={`flex gap-4 max-w-4xl ${msg.isUser ? 'ml-auto flex-row-reverse' : ''}`}
          >
            {/* Avatar */}
            <div className={`w-8 h-8 rounded-full shrink-0 flex items-center justify-center font-bold text-xs ${
              msg.isUser 
                ? 'bg-slate-200 text-slate-700 dark:bg-slate-800 dark:text-slate-300' 
                : 'brand-gradient text-white'
            }`}>
              {msg.isUser ? <User className="w-4 h-4" /> : <Bot className="w-4 h-4" />}
            </div>

            {/* Bubble */}
            <div className={`space-y-2.5 text-xs p-4 rounded-2xl shadow-sm leading-relaxed border ${
              msg.isUser 
                ? 'bg-brand-600 border-brand-500 text-white rounded-tr-none' 
                : 'bg-white border-slate-200 text-slate-800 dark:bg-slate-900 dark:border-dark-border/80 dark:text-slate-100 rounded-tl-none'
            }`}>
              <div className="space-y-1">
                {msg.isUser ? <p>{msg.text}</p> : formatText(msg.text)}
              </div>

              {/* Render dynamic insight cards if present */}
              {msg.insight_cards && (
                <div className="pt-2 space-y-3">
                  {msg.insight_cards.map((card, cIdx) => renderCard(card, cIdx))}
                </div>
              )}

              {/* Render follow-up suggestions */}
              {!msg.isUser && msg.suggested_questions && msg.suggested_questions.length > 0 && (
                <div className="pt-4 mt-4 border-t border-slate-100 dark:border-dark-border/40 space-y-2">
                  <span className="text-[10px] text-slate-400 font-bold uppercase tracking-wider flex items-center gap-1">
                    <HelpCircle className="w-3.5 h-3.5" />
                    Recommended Queries
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {msg.suggested_questions.map((q, qIdx) => (
                      <button
                        key={qIdx}
                        onClick={() => handleSend(q)}
                        className="px-2.5 py-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 dark:border-dark-border dark:hover:bg-dark-bg text-[10px] font-semibold text-slate-500 dark:text-slate-400 hover:text-brand-500 dark:hover:text-brand-400 transition-all text-left flex items-center gap-1"
                      >
                        {q}
                        <ChevronRight className="w-3 h-3" />
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </div>
          </div>
        ))}

        {/* AI Typing indicator */}
        {isLoading && (
          <div className="flex gap-4 max-w-4xl">
            <div className="w-8 h-8 rounded-full shrink-0 brand-gradient text-white flex items-center justify-center">
              <Bot className="w-4 h-4" />
            </div>
            <div className="bg-white border border-slate-200 dark:bg-slate-900 dark:border-dark-border/80 p-4 rounded-2xl rounded-tl-none flex items-center gap-1.5 shadow-sm">
              <span className="w-2 h-2 bg-brand-500 rounded-full animate-bounce" style={{ animationDelay: '0ms' }}></span>
              <span className="w-2 h-2 bg-brand-500 rounded-full animate-bounce" style={{ animationDelay: '150ms' }}></span>
              <span className="w-2 h-2 bg-brand-500 rounded-full animate-bounce" style={{ animationDelay: '300ms' }}></span>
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

      {/* Suggested shortcuts area when chat is empty */}
      {messages.length <= 1 && !isLoading && (
        <div className="px-6 py-3 border-t border-slate-100 dark:border-dark-border/40 bg-slate-50/25 dark:bg-dark-bg/5 space-y-2">
          <div className="flex flex-wrap gap-2 justify-center">
            {suggestedQueries.map((q, idx) => (
              <button
                key={idx}
                onClick={() => handleSend(q)}
                className="px-3.5 py-2 rounded-xl border border-slate-200 bg-white hover:bg-slate-50 dark:border-dark-border dark:bg-dark-card dark:hover:bg-dark-bg text-xs font-semibold text-slate-500 hover:text-brand-500 dark:text-slate-400 dark:hover:text-brand-400 transition-all flex items-center gap-1.5 shadow-sm"
              >
                <MessageSquare className="w-4 h-4 text-brand-500" />
                {q}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Chat Form panel */}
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
            placeholder="Ask AI: 'Why did sales decrease in West?' or 'Show top customers'..."
            className="flex-1 text-input py-2.5"
            disabled={isLoading}
          />
          <Button type="submit" disabled={!input.trim() || isLoading} className="shrink-0 p-2.5">
            <Send className="w-4.5 h-4.5" />
          </Button>
        </form>
      </div>
    </div>
  );
};
