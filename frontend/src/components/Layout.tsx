import type { ReactNode } from 'react';

interface LayoutProps {
  children: ReactNode;
  activeTab: string;
  onTabChange: (tab: string) => void;
}

const tabs = [
  { id: 'dashboard', label: '📊 Dashboard' },
  { id: 'products', label: '📦 Products' },
  { id: 'stock', label: '🏗️ Stock' },
  { id: 'transactions', label: '📋 Transactions' },
  { id: 'reorder', label: '🔄 Reorder' },
];

export default function Layout({ children, activeTab, onTabChange }: LayoutProps) {
  return (
    <div className="flex h-screen bg-slate-50">
      {/* Sidebar */}
      <aside className="w-60 bg-slate-800 text-white flex flex-col shrink-0">
        <div className="px-5 py-6 border-b border-slate-700">
          <h1 className="text-lg font-bold tracking-tight">📦 Inventory</h1>
          <p className="text-xs text-slate-400 mt-1">Management System</p>
        </div>
        <nav className="flex-1 py-3">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              className={`w-full text-left px-5 py-3 text-sm transition-colors ${
                activeTab === tab.id
                  ? 'bg-slate-700 text-white font-semibold border-l-3 border-blue-400'
                  : 'text-slate-300 hover:bg-slate-700/50 hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </nav>
        <div className="px-5 py-4 border-t border-slate-700 text-xs text-slate-500">
          Backend: port 8002
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 overflow-auto">
        <header className="bg-white border-b border-slate-200 px-8 py-4">
          <h2 className="text-xl font-semibold text-slate-800">
            {tabs.find((t) => t.id === activeTab)?.label || 'Inventory'}
          </h2>
        </header>
        <div className="p-8">{children}</div>
      </main>
    </div>
  );
}
