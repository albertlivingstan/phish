import React from 'react';
import type { Verdict } from '../types';

export const VerdictBadge: React.FC<{ verdict: Verdict | string }> = ({ verdict }) => {
  const styles: Record<string, string> = {
    Legitimate: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
    Suspicious: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
    Phishing: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
    'Unknown / Insufficient Evidence': 'bg-slate-500/20 text-slate-300 border-slate-500/40',
  };
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-semibold border ${
        styles[verdict] || styles['Unknown / Insufficient Evidence']
      }`}
    >
      {verdict}
    </span>
  );
};

export const RiskScoreBar: React.FC<{ score: number; level: string }> = ({ score, level }) => {
  const color =
    score >= 75
      ? 'bg-rose-500'
      : score >= 50
      ? 'bg-orange-500'
      : score >= 25
      ? 'bg-amber-400'
      : 'bg-emerald-500';

  return (
    <div className="space-y-1.5">
      <div className="flex items-baseline justify-between">
        <span className="text-3xl font-bold tracking-tight text-white">{score}</span>
        <span className="text-xs font-medium text-slate-400">/ 100 · {level}</span>
      </div>
      <div className="h-2.5 w-full bg-slate-800 rounded-full overflow-hidden">
        <div className={`h-full ${color} transition-all duration-500`} style={{ width: `${score}%` }} />
      </div>
    </div>
  );
};
