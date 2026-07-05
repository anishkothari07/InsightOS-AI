import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/Button';
import { Mail, Lock, AlertCircle, ArrowRight } from 'lucide-react';
import axios from 'axios';

export const Login: React.FC = () => {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  
  const { login } = useAuth();
  const navigate = useNavigate();

  const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!email || !password) {
      setError('Please provide both email and password.');
      return;
    }

    setError(null);
    setIsLoading(true);

    try {
      const params = new URLSearchParams();
      params.append('username', email);
      params.append('password', password);

      const response = await axios.post(`${API_URL}/auth/login`, params, {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
      });

      const { access_token } = response.data;
      await login(access_token);
      navigate('/');
    } catch (err: any) {
      console.error(err);
      setError(
        err.response?.data?.detail || 
        'Could not authenticate credentials. Check connection settings.'
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center p-4 bg-slate-900 font-sans text-slate-100 transition-colors duration-200">
      <div className="w-full max-w-md bg-slate-950/40 border border-slate-800/80 backdrop-blur-md rounded-2xl shadow-xl overflow-hidden animate-slide-up">
        {/* Banner header logo */}
        <div className="p-8 text-center border-b border-slate-900 bg-slate-950/20">
          <div className="brand-gradient w-12 h-12 rounded-xl mx-auto flex items-center justify-center shadow-lg shadow-brand-500/20 text-white font-extrabold text-2xl mb-4">
            I
          </div>
          <h2 className="text-xl font-bold tracking-tight text-white">
            Welcome back to InsightOS
          </h2>
          <p className="text-xs text-slate-400 mt-1.5">
            Log in to manage datasets, track metrics, and query AI insights.
          </p>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} className="p-8 space-y-4">
          {error && (
            <div className="flex items-center gap-2.5 p-3.5 bg-red-950/30 border border-red-500/30 rounded-xl text-red-400 text-xs animate-fade-in">
              <AlertCircle className="w-4 h-4 shrink-0" />
              <span>{error}</span>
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

          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <label className="text-xs font-semibold text-slate-300">
                Password
              </label>
              <Link
                to="/forgot-password"
                className="text-[10px] font-bold text-brand-400 hover:text-brand-300 transition-colors"
              >
                Forgot Password?
              </Link>
            </div>
            <div className="relative">
              <Lock className="absolute left-3 top-2.5 w-4 h-4 text-slate-500" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full pl-10 pr-3 py-2 bg-slate-900 border border-slate-800/80 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-all text-xs text-white"
              />
            </div>
          </div>

          <Button
            type="submit"
            isLoading={isLoading}
            className="w-full py-2.5 mt-2 flex items-center justify-center gap-1 text-xs"
          >
            Authenticate Profile
            <ArrowRight className="w-4 h-4" />
          </Button>

          <div className="text-center pt-4 border-t border-slate-900 mt-6">
            <span className="text-[10px] text-slate-400">
              New to our platform?{' '}
            </span>
            <Link
              to="/register"
              className="text-[10px] font-bold text-brand-400 hover:text-brand-300 transition-colors"
            >
              Scaffold Workspace Tenant
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
};
