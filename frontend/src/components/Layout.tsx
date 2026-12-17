import React from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  BarChart3,
  BrainCircuit,
  FileText,
  History,
  Radar,
  Search,
  Terminal,
  Users,
} from 'lucide-react';
import type { UserProfile } from '../types';

interface LayoutProps {
  children: React.ReactNode;
  user: UserProfile | null;
  onLogout: () => void;
}

const navItems = [
  { to: '/', label: 'Overview', icon: Activity },
  { to: '/scanner', label: 'URL Scanner', icon: Search },
  { to: '/explainability', label: 'AI Explanation', icon: BrainCircuit },
  { to: '/threat-intel', label: 'Threat Intel', icon: Radar },
  { to: '/history', label: 'Scan History', icon: History },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/reports', label: 'Reports', icon: FileText },
  { to: '/users', label: 'User Access', icon: Users },
];

export const Layout: React.FC<LayoutProps> = ({ children, user, onLogout }) => {
  return (
    <div className="min-h-screen flex bg-[#040705] text-emerald-50">
      {/* Sidebar */}
      <aside className="w-64 shrink-0 border-r border-emerald-500/20 bg-[#050a07]/95 flex flex-col">
        <div className="p-5 border-b border-emerald-500/20 flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-emerald-500/15 border border-emerald-400/50 flex items-center justify-center text-emerald-400 shadow-[0_0_15px_rgba(34,197,94,0.25)]">
            <Terminal className="h-5 w-5" />
          </div>
          <div>
            <div className="font-mono font-bold tracking-tight text-emerald-300 text-base">
              PhishGuard_AI
            </div>
            <div className="font-mono text-[10px] uppercase tracking-widest text-emerald-500/80">
              &gt; HYBRID_SOC_v1.0
            </div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-mono transition-all ${
                  isActive
                    ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/40 shadow-[0_0_12px_rgba(16,185,129,0.15)]'
                    : 'text-zinc-400 hover:text-emerald-300 hover:bg-emerald-500/5'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-emerald-500/20 text-xs font-mono">
          {user ? (
            <div className="flex items-center justify-between gap-2">
              <div className="truncate">
                <div className="font-semibold text-emerald-300 truncate">{user.username}</div>
                <div className="text-emerald-500/70 uppercase text-[10px]">{user.role}</div>
              </div>
              <button
                onClick={onLogout}
                className="px-2.5 py-1 rounded bg-zinc-900 border border-emerald-500/30 hover:bg-emerald-500/15 text-emerald-300"
              >
                Sign out
              </button>
            </div>
          ) : (
            <div className="text-zinc-400">
              Guest ·{' '}
              <NavLink to="/users" className="text-emerald-400 hover:underline">
                Sign in
              </NavLink>
            </div>
          )}
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 min-w-0 overflow-y-auto">
        <div className="max-w-7xl mx-auto p-6 space-y-6">{children}</div>
      </main>
    </div>
  );
};
