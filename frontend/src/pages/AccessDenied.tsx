import React from 'react';
import { Link } from 'react-router-dom';
import { ShieldAlert, ArrowLeft } from 'lucide-react';
import { Button } from '../components/ui/Button';

export const AccessDenied: React.FC = () => {
  return (
    <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center p-6 text-center text-slate-100 font-sans">
      <div className="max-w-md w-full bg-slate-950/40 border border-slate-800/80 backdrop-blur-md p-8 rounded-2xl shadow-2xl space-y-6 animate-slide-up">
        <div className="w-16 h-16 rounded-2xl bg-red-500/10 border border-red-500/20 mx-auto flex items-center justify-center text-red-500">
          <ShieldAlert className="w-8 h-8" />
        </div>
        <div className="space-y-2">
          <h1 className="text-3xl font-extrabold tracking-tight text-white font-outfit">Access Denied</h1>
          <p className="text-xs text-slate-400 leading-relaxed">
            Your current security authorization level does not grant permissions to view or edit this resource directory.
          </p>
        </div>
        <div className="pt-2">
          <Link to="/">
            <Button className="w-full flex items-center justify-center gap-2 text-xs py-2.5">
              <ArrowLeft className="w-4 h-4" />
              Back to Home Console
            </Button>
          </Link>
        </div>
      </div>
    </div>
  );
};

export default AccessDenied;
