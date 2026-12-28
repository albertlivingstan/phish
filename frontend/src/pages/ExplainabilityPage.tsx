import React from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { BrainCircuit, Info } from 'lucide-react';
import type { ScanResult } from '../types';

export const ExplainabilityPage: React.FC<{ latestScan: ScanResult | null }> = ({ latestScan }) => {
  if (!latestScan || !latestScan.explanations) {
    return (
      <div className="soc-card p-8 text-center space-y-3">
        <BrainCircuit className="h-10 w-10 text-indigo-400 mx-auto" />
        <h2 className="text-lg font-semibold text-white">No Active Scan Selected</h2>
        <p className="text-sm text-slate-400">
          Run a URL scan first to inspect SHAP feature attributions and LIME local decision rules.
        </p>
        <Link
          to="/scanner"
          className="inline-block px-4 py-2 rounded-lg bg-indigo-600 text-white font-semibold text-sm"
        >
          Go to URL Scanner
        </Link>
      </div>
    );
  }

  const { explanations } = latestScan;
  const shapData = explanations.shap.top_features.map((f) => ({
    name: f.feature,
    shap: f.shap_value,
    value: f.value,
    description: f.description,
  }));

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="space-y-6"
    >
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Explainable AI (SHAP & LIME)</h1>
        <p className="text-sm text-slate-400 font-mono truncate">{latestScan.url}</p>
      </div>

      {/* Confidence & Summary */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="soc-card p-5">
          <div className="text-xs uppercase text-slate-400">Model Confidence</div>
          <div className="text-2xl font-bold text-white mt-1">
            {explanations.confidence.level} ({(explanations.confidence.score * 100).toFixed(1)}%)
          </div>
          <div className="text-xs text-slate-400 mt-1">
            SHAP base value: {explanations.shap.base_value}
          </div>
        </div>
        <div className="soc-card p-5">
          <div className="text-xs uppercase text-rose-400 font-semibold">Why Flagged (Phishing Signals)</div>
          <ul className="mt-2 space-y-1 text-xs text-slate-300">
            {explanations.why_phishing.length > 0 ? (
              explanations.why_phishing.map((r, i) => <li key={i}>• {r}</li>)
            ) : (
              <li className="text-slate-500">No strong phishing risk contributors.</li>
            )}
          </ul>
        </div>
        <div className="soc-card p-5">
          <div className="text-xs uppercase text-indigo-400 font-semibold">Why Legitimate (Benign Signals)</div>
          <ul className="mt-2 space-y-1 text-xs text-slate-300">
            {explanations.why_legitimate.length > 0 ? (
              explanations.why_legitimate.map((r, i) => <li key={i}>• {r}</li>)
            ) : (
              <li className="text-slate-500">No strong benign contributors.</li>
            )}
          </ul>
        </div>
      </div>

      {/* SHAP Feature Importance Chart */}
      <div className="soc-card p-6">
        <h2 className="text-base font-semibold text-white mb-4">
          SHAP Local Feature Attributions (Red = Phishing Risk, Green = Legitimate Signal)
        </h2>
        <div className="h-80">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={shapData} layout="vertical" margin={{ left: 130, right: 20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#27272a" />
              <XAxis type="number" stroke="#94a3b8" fontSize={12} />
              <YAxis type="category" dataKey="name" stroke="#cbd5e1" fontSize={12} width={125} />
              <Tooltip
                contentStyle={{ backgroundColor: '#111318', borderColor: '#27272a', borderRadius: 8 }}
              />
              <Bar dataKey="shap" name="SHAP Impact">
                {shapData.map((entry, idx) => (
                  <Cell key={idx} fill={entry.shap >= 0 ? '#f43f5e' : '#10b981'} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* LIME Rules & Limitations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="soc-card p-6 space-y-3">
          <h2 className="text-base font-semibold text-white">LIME Local Surrogate Rules</h2>
          <div className="space-y-2">
            {explanations.lime.top_rules.map((item, i) => (
              <div
                key={i}
                className="flex items-center justify-between p-2.5 rounded bg-zinc-950/70 border border-white/[0.08] text-xs"
              >
                <span className="font-mono text-slate-200">{item.rule}</span>
                <span className={item.weight >= 0 ? 'text-rose-400 font-semibold' : 'text-indigo-400 font-semibold'}>
                  {item.weight >= 0 ? '+' : ''}
                  {item.weight.toFixed(4)}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="soc-card p-6 space-y-3">
          <h2 className="text-base font-semibold text-white flex items-center gap-2">
            <Info className="h-4 w-4 text-amber-400" />
            Model Limitations & Uncertainty
          </h2>
          <ul className="space-y-2 text-xs text-slate-300 list-disc list-inside">
            {explanations.limitations.map((lim, i) => (
              <li key={i}>{lim}</li>
            ))}
          </ul>
        </div>
      </div>
    </motion.div>
  );
};
