import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { Button } from '../components/ui/Button';
import { Mail, AlertCircle, CheckCircle2, ArrowLeft } from 'lucide-react';
import axios from 'axios';

export const ForgotPassword: React.FC = () => {
  const [email, setEmail] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const navigate = useNavigate();

  const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email) return;

    setError(null);
    setSuccess(null);
    setIsLoading(true);

    try {
      const response = await axios.post(`${API_URL}/auth/forgot-password?email=${encodeURIComponent(email)}`);
      setSuccess(response.data.message || 'Reset instructions have been sent to your email.');
      // Auto redirect to reset form after 2 seconds
      setTimeout(() => {
        navigate(`/reset-password?email=${encodeURIComponent(email)}`);
      }, 2000);
    } catch (err: any) {
      console.error(err);
      setError(err.response?.data?.detail || 'Failed to request reset instructions.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-slate-900 font-sans text-slate-100">
      <div className="w-full max-w-md bg-slate-950/40 border border-slate-800/80 backdrop-blur-md rounded-2xl shadow-xl overflow-hidden p-8 animate-slide-up">
        <div className="text-center mb-6">
          <h2 className="text-xl font-bold tracking-tight text-white">
            Reset Your Password
          </h2>
          <p className="text-xs text-slate-400 mt-1.5">
            Enter your email address and we'll send you password recovery instructions.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          {error && (
            <div className="flex items-center gap-2.5 p-3.5 bg-red-950/30 border border-red-500/30 rounded-xl text-red-400 text-xs">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}

          {success && (
            <div className="flex items-center gap-2.5 p-3.5 bg-emerald-950/30 border border-emerald-500/30 rounded-xl text-emerald-400 text-xs">
              <CheckCircle2 className="w-4 h-4 shrink-0" />
              <span>{success}</span>
            </div>
          )}

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-300">
              Email Address
            </label>
            <div className="relative">
              <Mail className="absolute left-3 top-2.5 w-4 h-4 text-slate-500" />
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@company.com"
                className="w-full pl-10 pr-3 py-2 bg-slate-900 border border-slate-800/80 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-all text-xs text-white"
              />
            </div>
          </div>

          <Button
            type="submit"
            isLoading={isLoading}
            className="w-full py-2.5 flex items-center justify-center gap-1 text-xs"
          >
            Send Recovery Code
          </Button>

          <div className="text-center pt-4 border-t border-slate-900 mt-6 flex justify-center">
            <Link
              to="/login"
              className="text-[10px] font-bold text-slate-400 hover:text-slate-200 transition-colors flex items-center gap-1.5"
            >
              <ArrowLeft className="w-3.5 h-3.5" />
              Back to Sign In
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
};
