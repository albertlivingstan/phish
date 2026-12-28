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
  ShieldCheck,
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
    <div className="min-h-screen flex bg-[#09090b] text-zinc-100">
      {/* Sidebar */}
      <aside className="w-64 shrink-0 border-r border-white/[0.08] bg-[#0c0e12] flex flex-col">
        <div className="p-5 border-b border-white/[0.08] flex items-center gap-3">
          <div className="h-9 w-9 rounded-lg bg-indigo-500/15 border border-indigo-500/30 flex items-center justify-center text-indigo-400">
            <ShieldCheck className="h-5 w-5" />
          </div>
          <div>
            <div className="font-semibold tracking-tight text-white text-sm">PhishGuard AI</div>
            <div className="text-[11px] text-zinc-400">Threat Intelligence SOC</div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1 overflow-y-auto">
          {navItems.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm font-medium transition-colors ${
                  isActive
                    ? 'bg-white/[0.08] text-white border border-white/[0.08]'
                    : 'text-zinc-400 hover:text-zinc-100 hover:bg-white/[0.04]'
                }`
              }
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span>{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="p-4 border-t border-white/[0.08] text-xs">
          {user ? (
            <div className="flex items-center justify-between gap-2">
              <div className="truncate">
                <div className="font-medium text-zinc-200 truncate">{user.username}</div>
                <div className="text-zinc-500 uppercase text-[10px]">{user.role}</div>
              </div>
              <button
                onClick={onLogout}
                className="px-2.5 py-1 rounded bg-zinc-900 border border-white/[0.08] hover:bg-zinc-800 text-zinc-300"
              >
                Sign out
              </button>
            </div>
          ) : (
            <div className="text-zinc-400">
              Guest session ·{' '}
              <NavLink to="/users" className="text-indigo-400 hover:underline">
                Sign in
              </NavLink>
            </div>
          )}
        </div>
      </aside>

      {/* Main content */}
      <main className="flex-1 min-w-0 overflow-y-auto">
        <div className="max-w-7xl mx-auto p-6 lg:p-8 space-y-6">{children}</div>
      </main>
    </div>
  );
};
