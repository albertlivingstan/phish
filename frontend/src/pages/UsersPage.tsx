import React, { useState } from 'react';
import { Shield, UserPlus, LogIn } from 'lucide-react';
import { api, setAuthToken } from '../api/client';
import type { UserProfile } from '../types';

interface UsersPageProps {
  user: UserProfile | null;
  onAuthChange: (u: UserProfile | null) => void;
}

export const UsersPage: React.FC<UsersPageProps> = ({ user, onAuthChange }) => {
  const [mode, setMode] = useState<'login' | 'register'>('login');
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [fullName, setFullName] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      if (mode === 'login') {
        const res = await api.login({ username_or_email: username, password });
        setAuthToken(res.access_token);
        onAuthChange(res.user);
      } else {
        const res = await api.register({ username, email, password, full_name: fullName || undefined });
        setAuthToken(res.access_token);
        onAuthChange(res.user);
      }
    } catch (err: any) {
      setError(err.message || 'Authentication failed');
    } finally {
      setLoading(false);
    }
  };

  if (user) {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-white tracking-tight">User Profile & RBAC</h1>
          <p className="text-sm text-slate-400">Authenticated JWT session details.</p>
        </div>

        <div className="soc-card p-6 max-w-xl space-y-4">
          <div className="flex items-center gap-3">
            <div className="p-3 rounded-lg bg-emerald-500/15 text-emerald-400">
              <Shield className="h-6 w-6" />
            </div>
            <div>
              <div className="text-lg font-bold text-white">{user.username}</div>
              <div className="text-xs text-emerald-400 uppercase font-semibold">Role: {user.role}</div>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-3 text-xs pt-2">
            <div className="p-3 rounded bg-black/60 border border-emerald-500/20">
              <div className="text-slate-400">Email</div>
              <div className="text-slate-200 font-medium mt-0.5">{user.email}</div>
            </div>
            <div className="p-3 rounded bg-black/60 border border-emerald-500/20">
              <div className="text-slate-400">Full Name</div>
              <div className="text-slate-200 font-medium mt-0.5">{user.full_name || '—'}</div>
            </div>
          </div>
          <button
            onClick={() => {
              setAuthToken(null);
              onAuthChange(null);
            }}
            className="px-4 py-2 rounded-lg bg-rose-500/20 hover:bg-rose-500/30 border border-rose-500/40 text-rose-300 text-xs font-semibold"
          >
            Sign Out
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">User Access & Authentication</h1>
        <p className="text-sm text-slate-400">Sign in or register an analyst account (JWT + RBAC).</p>
      </div>

      <div className="soc-card p-6 max-w-md space-y-5">
        <div className="flex gap-2 p-1 rounded-lg bg-black/70 border border-emerald-500/20">
          <button
            type="button"
            onClick={() => setMode('login')}
            className={`flex-1 py-2 rounded-md text-xs font-semibold ${
              mode === 'login' ? 'bg-emerald-500 text-black' : 'text-slate-400'
            }`}
          >
            Sign In
          </button>
          <button
            type="button"
            onClick={() => setMode('register')}
            className={`flex-1 py-2 rounded-md text-xs font-semibold ${
              mode === 'register' ? 'bg-emerald-500 text-black' : 'text-slate-400'
            }`}
          >
            Register
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-3">
          <div>
            <label className="block text-xs text-slate-400 mb-1">
              {mode === 'login' ? 'Username or Email' : 'Username'}
            </label>
            <input
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              className="soc-input w-full text-sm"
              required
            />
          </div>

          {mode === 'register' && (
            <>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Email</label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="soc-input w-full text-sm"
                  required
                />
              </div>
              <div>
                <label className="block text-xs text-slate-400 mb-1">Full Name (Optional)</label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="soc-input w-full text-sm"
                />
              </div>
            </>
          )}

          <div>
            <label className="block text-xs text-slate-400 mb-1">Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="soc-input w-full text-sm"
              required
              minLength={mode === 'register' ? 8 : 1}
            />
          </div>

          {error && <div className="text-xs text-rose-400">{error}</div>}

          <button
            type="submit"
            disabled={loading}
            className="w-full py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-black font-semibold text-sm flex items-center justify-center gap-2"
          >
            {mode === 'login' ? <LogIn className="h-4 w-4" /> : <UserPlus className="h-4 w-4" />}
            {loading ? 'Processing...' : mode === 'login' ? 'Sign In' : 'Create Account'}
          </button>
        </form>
      </div>
    </div>
  );
};
