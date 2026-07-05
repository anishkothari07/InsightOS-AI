import React, { useState } from 'react';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import { Button } from '../components/ui/Button';
import { Mail, Lock, User as UserIcon, Building, AlertCircle, ArrowRight } from 'lucide-react';
import axios from 'axios';

export const Register: React.FC = () => {
  const [fullName, setFullName] = useState('');
  const [orgName, setOrgName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);

  const { login } = useAuth();
  const navigate = useNavigate();
  const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
  console.log("API URL =", API_URL);
  console.log(`${API_URL}/auth/register`);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!fullName || !orgName || !email || !password) {
      setError('Please fill in all requested fields.');
      return;
    }

    setError(null);
    setIsLoading(true);

    const full_name = fullName;
    const org_name = orgName;

    try {
      console.log("Sending request...");
      const regResponse = await axios.post(
        `${API_URL}/auth/register`,
        {
          email,
          password,
          full_name,
          role: "org_admin",
          org_name
        }
      );
      console.log("Success", regResponse.data);

      // 2. Automatically log in after registration success
      const params = new URLSearchParams();
      params.append('username', email);
      params.append('password', password);

      const loginResponse = await axios.post(`${API_URL}/auth/login`, params, {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
      });

      const { access_token } = loginResponse.data;
      await login(access_token);
      navigate('/');
    } catch (error: any) {
      console.log("API URL", API_URL);
      console.log("Register URL", `${API_URL}/auth/register`);
      console.log(error.response);
      console.log(error.message);
      
      setError(
        typeof error.response?.data?.detail === "string"
          ? error.response.data.detail
          : JSON.stringify(error.response?.data?.detail)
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
            Scaffold Workspace Tenant
          </h2>
          <p className="text-xs text-slate-400 mt-1.5">
            Set up your organization workspace environment to start consolidating data.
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
              Full Name
            </label>
            <div className="relative">
              <UserIcon className="absolute left-3 top-2.5 w-4 h-4 text-slate-500" />
              <input
                type="text"
                required
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                placeholder="Jane Doe"
                className="w-full pl-10 pr-3 py-2 bg-slate-900 border border-slate-800/80 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-all text-xs text-white"
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-slate-300">
              Organization/Company Name
            </label>
            <div className="relative">
              <Building className="absolute left-3 top-2.5 w-4 h-4 text-slate-500" />
              <input
                type="text"
                required
                value={orgName}
                onChange={(e) => setOrgName(e.target.value)}
                placeholder="Acme Analytics Corp"
                className="w-full pl-10 pr-3 py-2 bg-slate-900 border border-slate-800/80 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-all text-xs text-white"
              />
            </div>
          </div>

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
            <label className="text-xs font-semibold text-slate-300">
              Password
            </label>
            <div className="relative">
              <Lock className="absolute left-3 top-2.5 w-4 h-4 text-slate-500" />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Minimum 8 characters"
                className="w-full pl-10 pr-3 py-2 bg-slate-900 border border-slate-800/80 rounded-xl focus:outline-none focus:ring-2 focus:ring-brand-500/20 focus:border-brand-500 transition-all text-xs text-white"
              />
            </div>
          </div>

          <Button
            type="submit"
            isLoading={isLoading}
            className="w-full py-2.5 mt-2 flex items-center justify-center gap-1 text-xs"
          >
            Create Platform Workspace
            <ArrowRight className="w-4 h-4" />
          </Button>

          <div className="text-center pt-4 border-t border-slate-900 mt-6">
            <span className="text-[10px] text-slate-400">
              Already have a workspace?{' '}
            </span>
            <Link
              to="/login"
              className="text-[10px] font-bold text-brand-400 hover:text-brand-300 transition-colors"
            >
              Sign In
            </Link>
          </div>
        </form>
      </div>
    </div>
  );
};
