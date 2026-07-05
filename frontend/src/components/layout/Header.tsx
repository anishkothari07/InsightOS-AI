import React, { useState } from 'react';
import { useAuth } from '../../context/AuthContext';
import { useTheme } from '../../context/ThemeContext';
import { Menu, Sun, Moon, User as UserIcon, LogOut, Settings, ChevronDown, Bell } from 'lucide-react';
import { Link } from 'react-router-dom';

interface HeaderProps {
  sidebarCollapsed: boolean;
  setSidebarCollapsed: (collapsed: boolean) => void;
}

export const Header: React.FC<HeaderProps> = ({ sidebarCollapsed, setSidebarCollapsed }) => {
  const { user, org, logout } = useAuth();
  const { theme, toggleTheme } = useTheme();
  const [dropdownOpen, setDropdownOpen] = useState(false);

  const getBreadcrumb = () => {
    const path = window.location.pathname;
    if (path === '/') return 'Dashboard Overview';
    if (path === '/datasources') return 'Data Connections';
    if (path === '/analytics') return 'Performance Analytics';
    if (path === '/reports') return 'System Ledger Reports';
    if (path === '/alerts') return 'Metric Anomaly Alerts';
    if (path === '/forecasting') return 'ML Time-Series Forecasting';
    if (path === '/insights') return 'InsightOS AI Advisor';
    if (path === '/users') return 'Tenant User Management';
    if (path === '/settings') return 'Platform Workspace Settings';
    return 'Analytics Console';
  };

  return (
    <header className="h-16 sticky top-0 z-10 border-b flex items-center justify-between px-6 bg-white border-slate-200 dark:bg-dark-card dark:border-dark-border/60 transition-colors duration-200">
      {/* Left items: sidebar toggle & breadcrumbs */}
      <div className="flex items-center gap-4">
        <button
          onClick={() => setSidebarCollapsed(!sidebarCollapsed)}
          className="p-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-dark-bg text-slate-500 dark:text-slate-400 transition-colors"
          aria-label="Toggle Sidebar"
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-400 dark:text-slate-500 font-medium">
            {org?.name || 'Workspace'}
          </span>
          <span className="text-xs text-slate-300 dark:text-slate-600">/</span>
          <h2 className="text-sm font-semibold text-slate-700 dark:text-slate-200">
            {getBreadcrumb()}
          </h2>
        </div>
      </div>

      {/* Right controls: Theme Toggle, Notifications, User Dropdown */}
      <div className="flex items-center gap-3">
        {/* Theme toggle button */}
        <button
          onClick={toggleTheme}
          className="p-2 rounded-lg border border-slate-200 hover:bg-slate-50 text-slate-500 dark:border-dark-border dark:hover:bg-dark-bg dark:text-slate-400 transition-all"
          title="Toggle Theme"
        >
          {theme === 'dark' ? <Sun className="w-4 h-4 text-amber-400" /> : <Moon className="w-4 h-4 text-indigo-500" />}
        </button>

        {/* Notifications Icon (Visual Indicator) */}
        <Link
          to="/alerts"
          className="p-2 rounded-lg border border-slate-200 hover:bg-slate-50 text-slate-500 dark:border-dark-border dark:hover:bg-dark-bg dark:text-slate-400 transition-all relative"
        >
          <Bell className="w-4 h-4" />
          <span className="absolute top-1.5 right-1.5 w-2 h-2 bg-red-500 rounded-full animate-pulse"></span>
        </Link>

        {/* User profile Menu dropdown */}
        <div className="relative">
          <button
            onClick={() => setDropdownOpen(!dropdownOpen)}
            className="flex items-center gap-2 p-1.5 rounded-lg border border-slate-200 hover:bg-slate-50 dark:border-dark-border dark:hover:bg-dark-bg text-slate-600 dark:text-slate-300 transition-all"
          >
            <div className="w-6 h-6 rounded-full bg-brand-500/10 border border-brand-500/20 text-brand-500 flex items-center justify-center font-bold text-xs">
              {user?.full_name?.charAt(0) || user?.email.charAt(0).toUpperCase()}
            </div>
            <span className="text-xs font-medium max-w-[100px] truncate hidden md:inline">
              {user?.full_name || 'My Profile'}
            </span>
            <ChevronDown className="w-4 h-4 text-slate-400 dark:text-slate-500" />
          </button>

          {dropdownOpen && (
            <>
              {/* Overlay background to dismiss */}
              <div
                className="fixed inset-0 z-30"
                onClick={() => setDropdownOpen(false)}
              ></div>
              <div className="absolute right-0 mt-2 w-52 rounded-xl border shadow-lg py-1.5 bg-white border-slate-200 text-slate-700 dark:bg-dark-card dark:border-dark-border dark:text-slate-200 z-40 animate-slide-up">
                <div className="px-4 py-2 border-b border-slate-100 dark:border-dark-border">
                  <div className="text-xs font-bold truncate">
                    {user?.full_name || 'Signed In'}
                  </div>
                  <div className="text-[10px] text-slate-400 dark:text-slate-500 truncate">
                    {user?.email}
                  </div>
                </div>

                <Link
                  to="/settings"
                  className="flex items-center gap-2 px-4 py-2 text-xs hover:bg-slate-50 dark:hover:bg-dark-bg transition-colors"
                  onClick={() => setDropdownOpen(false)}
                >
                  <Settings className="w-4 h-4 text-slate-400" />
                  Workspace Settings
                </Link>

                <button
                  onClick={() => {
                    setDropdownOpen(false);
                    logout();
                  }}
                  className="w-full flex items-center gap-2 px-4 py-2 text-xs text-red-500 hover:bg-red-50/50 dark:hover:bg-red-500/10 transition-colors text-left border-t border-slate-100 dark:border-dark-border mt-1"
                >
                  <LogOut className="w-4 h-4" />
                  Sign Out
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </header>
  );
};
