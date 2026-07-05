import React from 'react';
import { NavLink } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';
import {
  LayoutDashboard,
  Database,
  BarChart3,
  FileText,
  Bell,
  TrendingUp,
  Sparkles,
  Users as UsersIcon,
  Settings as SettingsIcon,
  LogOut,
  ShieldAlert,
  Zap,
  GitFork,
  Lightbulb,
  MessageSquare
} from 'lucide-react';

interface SidebarProps {
  collapsed: boolean;
  setCollapsed: (collapsed: boolean) => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ collapsed }) => {
  const { user, org, logout } = useAuth();

  const getRoleLabel = (role?: string) => {
    switch (role) {
      case 'super_admin': return 'Super Admin';
      case 'org_admin': return 'Org Admin';
      case 'analyst': return 'Analyst';
      default: return 'Viewer';
    }
  };

  const navItems = [
    { name: 'Dashboard', path: '/', icon: LayoutDashboard },
    { name: 'Data Sources', path: '/datasources', icon: Database },
    { name: 'Analytics', path: '/analytics', icon: BarChart3 },
    { name: 'Reports', path: '/reports', icon: FileText },
    { name: 'Alerts', path: '/alerts', icon: Bell },
    { name: 'Forecasting', path: '/forecasting', icon: TrendingUp },
    { name: 'AI Insights', path: '/insights', icon: Sparkles },
    { name: 'AI Data Analyst', path: '/data-analyst', icon: MessageSquare },
    { name: 'Root Cause', path: '/root-cause', icon: GitFork },
    { name: 'Business Advisor', path: '/business-advisor', icon: Lightbulb },
    { name: 'Users', path: '/users', icon: UsersIcon, roles: ['super_admin', 'org_admin'] },
    { name: 'Audit Logs', path: '/audit-logs', icon: ShieldAlert, roles: ['super_admin', 'org_admin'] },
    { name: 'Benchmarks', path: '/benchmarks', icon: Zap },
    { name: 'Settings', path: '/settings', icon: SettingsIcon },
  ];

  // Filter routes based on user roles
  const filteredNavItems = navItems.filter(
    (item) => !item.roles || (user && item.roles.includes(user.role))
  );

  return (
    <aside
      className={`fixed top-0 left-0 z-20 h-screen transition-all duration-300 border-r flex flex-col justify-between bg-slate-900 border-slate-800 text-slate-300 ${
        collapsed ? 'w-20' : 'w-64'
      }`}
    >
      <div>
        {/* Workspace Brand Title */}
        <div className="h-16 flex items-center px-4 border-b border-slate-800 gap-3">
          <div className="brand-gradient w-10 h-10 rounded-lg flex items-center justify-center shadow-lg shadow-brand-500/20 text-white font-black text-xl shrink-0">
            I
          </div>
          {!collapsed && (
            <div className="flex flex-col overflow-hidden animate-fade-in">
              <span className="font-bold text-white tracking-wide text-sm font-sans truncate">
                InsightOS AI
              </span>
              <span className="text-[10px] text-slate-500 font-medium tracking-wider uppercase truncate">
                {org?.name || 'Workspace'}
              </span>
            </div>
          )}
        </div>

        {/* User context card info */}
        {!collapsed && user && (
          <div className="p-4 mx-3 mt-4 rounded-xl bg-slate-800/40 border border-slate-800/80 flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-indigo-500/10 border border-indigo-500/30 text-indigo-400 flex items-center justify-center font-bold text-base">
              {user.full_name?.charAt(0) || user.email.charAt(0).toUpperCase()}
            </div>
            <div className="flex flex-col overflow-hidden">
              <span className="text-sm font-semibold text-slate-200 truncate">
                {user.full_name || 'User Profile'}
              </span>
              <span className="text-[10px] text-slate-400 font-medium flex items-center gap-1">
                <ShieldAlert className="w-3 h-3 text-brand-400" />
                {getRoleLabel(user.role)}
              </span>
            </div>
          </div>
        )}

        {/* Navigation list links */}
        <nav className="mt-6 px-3 space-y-1">
          {filteredNavItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                className={({ isActive }) =>
                  `flex items-center px-3 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 group gap-3 ${
                    isActive
                      ? 'bg-brand-600 text-white shadow-md shadow-brand-500/10'
                      : 'text-slate-400 hover:bg-slate-800/60 hover:text-slate-200'
                  }`
                }
              >
                <Icon className="w-5 h-5 shrink-0" />
                {!collapsed && <span className="truncate">{item.name}</span>}
              </NavLink>
            );
          })}
        </nav>
      </div>

      {/* Logout button footer */}
      <div className="p-3 border-t border-slate-800">
        <button
          onClick={logout}
          className="w-full flex items-center px-3 py-2.5 text-sm font-medium text-slate-400 hover:bg-red-500/10 hover:text-red-400 rounded-lg transition-all duration-200 gap-3"
        >
          <LogOut className="w-5 h-5 shrink-0" />
          {!collapsed && <span>Log Out</span>}
        </button>
      </div>
    </aside>
  );
};
