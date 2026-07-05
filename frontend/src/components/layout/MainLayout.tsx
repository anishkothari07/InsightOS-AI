import React, { useState } from 'react';
import { Sidebar } from './Sidebar';
import { Header } from './Header';

interface MainLayoutProps {
  children: React.ReactNode;
}

export const MainLayout: React.FC<MainLayoutProps> = ({ children }) => {
  const [collapsed, setCollapsed] = useState(false);

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-dark-bg text-slate-800 dark:text-dark-text transition-colors duration-200">
      {/* Sidebar navigation panel */}
      <Sidebar collapsed={collapsed} setCollapsed={setCollapsed} />
      
      {/* Scrollable content pane */}
      <div
        className={`flex-1 flex flex-col min-h-screen transition-all duration-300 ${
          collapsed ? 'pl-20' : 'pl-64'
        }`}
      >
        <Header sidebarCollapsed={collapsed} setSidebarCollapsed={setCollapsed} />
        <main className="flex-1 p-6 overflow-y-auto bg-slate-50 dark:bg-dark-bg">
          <div className="max-w-7xl mx-auto animate-fade-in">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
};
