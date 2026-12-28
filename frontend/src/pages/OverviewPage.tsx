import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import { AlertTriangle, CheckCircle2, ShieldAlert, ScanSearch } from 'lucide-react';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import { AnimatedCounter } from '../components/AnimatedCounter';
import { VerdictBadge } from '../components/RiskBadge';
import type { AnalyticsOverview } from '../types';

export const OverviewPage: React.FC = () => {
  const [data, setData] = useState<AnalyticsOverview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getAnalyticsOverview()
      .then(setData)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="text-zinc-400 text-sm animate-pulse">Loading SOC telemetry...</div>;
  }

  if (error) {
    return (
      <div className="soc-card p-6 border-rose-500/30 text-rose-300 text-sm">
        Failed to load analytics overview: {error}
      </div>
    );
  }

  const stats = [
    { label: 'Total URLs Scanned', value: data?.total_scans ?? 0, icon: ScanSearch, color: 'text-indigo-400' },
    { label: 'Phishing Detected', value: data?.phishing_detected ?? 0, icon: ShieldAlert, color: 'text-rose-400' },
    { label: 'Legitimate URLs', value: data?.legitimate_urls ?? 0, icon: CheckCircle2, color: 'text-emerald-400' },
    { label: 'High-Risk Websites', value: data?.high_risk_websites ?? 0, icon: AlertTriangle, color: 'text-amber-400' },
  ];

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="space-y-6"
    >
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-white tracking-tight">SOC Overview</h1>
          <p className="text-sm text-zinc-400 mt-1">
            Real-time phishing detection telemetry and threat trend analytics.
          </p>
        </div>
        <Link
          to="/scanner"
          className="px-4 py-2 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-medium text-sm transition-colors"
        >
          Scan New URL
        </Link>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {stats.map(({ label, value, icon: Icon, color }, idx) => (
          <motion.div
            key={label}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: idx * 0.07, duration: 0.3 }}
            whileHover={{ y: -2 }}
            className="soc-card p-5 flex items-center justify-between transition-shadow hover:shadow-lg"
          >
            <div>
              <div className="text-xs font-medium text-zinc-400">{label}</div>
              <div className="text-3xl font-semibold text-white mt-1">
                <AnimatedCounter value={value} />
              </div>
            </div>
            <div className={`p-2.5 rounded-lg bg-zinc-900 border border-white/[0.06] ${color}`}>
              <Icon className="h-5 w-5" />
            </div>
          </motion.div>
        ))}
      </div>

      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.25, duration: 0.35 }}
        className="soc-card p-6"
      >
        <h2 className="text-sm font-semibold text-white mb-4">Daily Detection Trends</h2>
        {data && data.daily_trends.length > 0 ? (
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.daily_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
                <XAxis dataKey="date" stroke="#71717a" fontSize={12} />
                <YAxis stroke="#71717a" fontSize={12} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: '#111318', borderColor: '#27272a', borderRadius: 8 }} />
                <Area type="monotone" dataKey="phishing" stackId="1" stroke="#f43f5e" fill="#f43f5e" fillOpacity={0.35} name="Phishing" />
                <Area type="monotone" dataKey="suspicious" stackId="1" stroke="#f59e0b" fill="#f59e0b" fillOpacity={0.3} name="Suspicious" />
                <Area type="monotone" dataKey="legitimate" stackId="1" stroke="#10b981" fill="#10b981" fillOpacity={0.25} name="Legitimate" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        ) : (
          <div className="text-sm text-zinc-400 py-12 text-center">
            No scans recorded yet. Run a URL scan to populate real detection trends.
          </div>
        )}
      </motion.div>

      <motion.div
        initial={{ opacity: 0, y: 12 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.35, duration: 0.35 }}
        className="soc-card p-6"
      >
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-semibold text-white">Recent Security Scans</h2>
          <Link to="/history" className="text-xs text-indigo-400 hover:underline">
            View all history →
          </Link>
        </div>
        {data && data.recent_scans.length > 0 ? (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs uppercase text-zinc-400 border-b border-white/[0.08]">
                <tr>
                  <th className="py-2.5 pr-4">Target URL</th>
                  <th className="py-2.5 pr-4">Verdict</th>
                  <th className="py-2.5 pr-4">Risk Score</th>
                  <th className="py-2.5">Scanned At</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/[0.06]">
                {data.recent_scans.map((s) => (
                  <tr key={s.scan_id} className="hover:bg-white/[0.02] transition-colors">
                    <td className="py-3 pr-4 max-w-md truncate font-mono text-xs text-zinc-200">{s.url}</td>
                    <td className="py-3 pr-4">
                      <VerdictBadge verdict={s.verdict} />
                    </td>
                    <td className="py-3 pr-4 font-medium text-zinc-200">{s.risk_score}/100</td>
                    <td className="py-3 text-xs text-zinc-400">{new Date(s.created_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="text-sm text-zinc-400 py-6">No recent scans available.</div>
        )}
      </motion.div>
    </motion.div>
  );
};
