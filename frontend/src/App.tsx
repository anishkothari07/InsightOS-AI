import React from 'react';
import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { ThemeProvider } from './context/ThemeContext';
import { MainLayout } from './components/layout/MainLayout';
import { Login } from './pages/Login';
import { Register } from './pages/Register';
import { ForgotPassword } from './pages/ForgotPassword';
import { ResetPassword } from './pages/ResetPassword';
import { Dashboard } from './pages/Dashboard';
import { DataSources } from './pages/DataSources';
import { Analytics } from './pages/Analytics';
import { Reports } from './pages/Reports';
import { Alerts } from './pages/Alerts';
import { Forecasting } from './pages/Forecasting';
import { AIInsights } from './pages/AIInsights';
import { Users } from './pages/Users';
import { Settings } from './pages/Settings';
import { AuditLogs } from './pages/AuditLogs';
import { Benchmarks } from './pages/Benchmarks';
import { AIDataAnalyst } from './pages/AIDataAnalyst';
import { RootCauseAnalysis } from './pages/RootCauseAnalysis';
import { AIBusinessAdvisor } from './pages/AIBusinessAdvisor';
import { DebugApi } from './pages/DebugApi';
import { Loader2 } from 'lucide-react';

// Guard wrapper to direct non-authenticated sessions to login
const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center gap-3.5 text-slate-300">
        <Loader2 className="w-8 h-8 text-brand-500 animate-spin" />
        <span className="text-xs font-semibold tracking-wide">Syncing secure workspace session...</span>
      </div>
    );
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" replace />;
  }

  return <MainLayout>{children}</MainLayout>;
};

// Guard wrapper to redirect logged-in users away from auth pages
const PublicRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen bg-slate-900 flex flex-col items-center justify-center gap-3.5 text-slate-300">
        <Loader2 className="w-8 h-8 text-brand-500 animate-spin" />
        <span className="text-xs font-semibold tracking-wide">Resolving auth gates...</span>
      </div>
    );
  }

  if (isAuthenticated) {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
};

const AppContent: React.FC = () => {
  return (
    <Routes>
      {/* Public Auth routes */}
      <Route
        path="/debug/api"
        element={<DebugApi />}
      />
      <Route
        path="/login"
        element={
          <PublicRoute>
            <Login />
          </PublicRoute>
        }
      />
      <Route
        path="/register"
        element={
          <PublicRoute>
            <Register />
          </PublicRoute>
        }
      />
      <Route
        path="/forgot-password"
        element={
          <PublicRoute>
            <ForgotPassword />
          </PublicRoute>
        }
      />
      <Route
        path="/reset-password"
        element={
          <PublicRoute>
            <ResetPassword />
          </PublicRoute>
        }
      />

      {/* Protected Dashboard console routes */}
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <Dashboard />
          </ProtectedRoute>
        }
      />
      <Route
        path="/datasources"
        element={
          <ProtectedRoute>
            <DataSources />
          </ProtectedRoute>
        }
      />
      <Route
        path="/analytics"
        element={
          <ProtectedRoute>
            <Analytics />
          </ProtectedRoute>
        }
      />
      <Route
        path="/reports"
        element={
          <ProtectedRoute>
            <Reports />
          </ProtectedRoute>
        }
      />
      <Route
        path="/alerts"
        element={
          <ProtectedRoute>
            <Alerts />
          </ProtectedRoute>
        }
      />
      <Route
        path="/forecasting"
        element={
          <ProtectedRoute>
            <Forecasting />
          </ProtectedRoute>
        }
      />
      <Route
        path="/insights"
        element={
          <ProtectedRoute>
            <AIInsights />
          </ProtectedRoute>
        }
      />
      <Route
        path="/data-analyst"
        element={
          <ProtectedRoute>
            <AIDataAnalyst />
          </ProtectedRoute>
        }
      />
      <Route
        path="/root-cause"
        element={
          <ProtectedRoute>
            <RootCauseAnalysis />
          </ProtectedRoute>
        }
      />
      <Route
        path="/business-advisor"
        element={
          <ProtectedRoute>
            <AIBusinessAdvisor />
          </ProtectedRoute>
        }
      />
      <Route
        path="/users"
        element={
          <ProtectedRoute>
            <Users />
          </ProtectedRoute>
        }
      />
      <Route
        path="/settings"
        element={
          <ProtectedRoute>
            <Settings />
          </ProtectedRoute>
        }
      />
      <Route
        path="/audit-logs"
        element={
          <ProtectedRoute>
            <AuditLogs />
          </ProtectedRoute>
        }
      />
      <Route
        path="/benchmarks"
        element={
          <ProtectedRoute>
            <Benchmarks />
          </ProtectedRoute>
        }
      />

      {/* Catch-all redirect */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
};

export const App: React.FC = () => {
  return (
    <Router>
      <ThemeProvider>
        <AuthProvider>
          <AppContent />
        </AuthProvider>
      </ThemeProvider>
    </Router>
  );
};

export default App;
