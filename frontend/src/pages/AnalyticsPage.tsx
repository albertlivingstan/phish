import React, { useEffect, useState } from 'react';
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';

export const AnalyticsPage: React.FC = () => {
  const [perf, setPerf] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api
      .getModelsPerformance()
      .then(setPerf)
      .catch((err) => setError(err.message));
  }, []);

  if (error) {
    return <div className="soc-card p-6 text-rose-300 text-sm">{error}</div>;
  }
  if (!perf) {
    return <div className="text-slate-400 text-sm animate-pulse">Loading experimental metrics...</div>;
  }

  const classicalRows = Object.entries(perf.classical_comparison || {}).map(([name, m]: [string, any]) => ({
    name,
    ...m.test,
    cv_f1: m.cv_f1_mean,
    latency: m.inference_latency_ms,
  }));

  const ablationRows = Object.entries(perf.ablation_unseen_domain_test || {}).map(([name, m]: [string, any]) => ({
    name,
    ...m,
  }));

  const hybridCurve = perf.curves?.['Hybrid Fusion']?.roc_curve || [];
  const hybridPrCurve = perf.curves?.['Hybrid Fusion']?.pr_curve || [];
  const hybridCm = perf.ablation_unseen_domain_test?.hybrid_fusion?.confusion_matrix;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Model Evaluation & Research Analytics</h1>
        <p className="text-sm text-slate-400">
          Experimental metrics on leakage-free unseen-domain test split ({perf.dataset_stats?.splits?.test_unseen_domains?.total ?? '—'} URLs).
        </p>
      </div>

      {/* Classical Model Comparison */}
      <div className="soc-card p-6">
        <h2 className="text-base font-semibold text-white mb-4">Classical ML Model Comparison (Unseen-Domain Test)</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="uppercase text-slate-400 border-b border-emerald-500/20">
              <tr>
                <th className="py-2 pr-4">Model</th>
                <th className="py-2 pr-4">CV F1</th>
                <th className="py-2 pr-4">Accuracy</th>
                <th className="py-2 pr-4">Precision</th>
                <th className="py-2 pr-4">Recall</th>
                <th className="py-2 pr-4">F1-Score</th>
                <th className="py-2 pr-4">ROC-AUC</th>
                <th className="py-2 pr-4">PR-AUC</th>
                <th className="py-2 pr-4">FPR</th>
                <th className="py-2">Latency (ms)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-emerald-500/15">
              {classicalRows.map((r) => (
                <tr key={r.name} className={r.name === perf.best_classical_model ? 'bg-emerald-500/10' : ''}>
                  <td className="py-2.5 pr-4 font-semibold text-white">{r.name}</td>
                  <td className="py-2.5 pr-4">{(r.cv_f1 * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-4">{(r.accuracy * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-4">{(r.precision * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-4">{(r.recall * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-4 font-semibold text-emerald-300">{(r.f1_score * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-4">{r.roc_auc.toFixed(4)}</td>
                  <td className="py-2.5 pr-4">{r.pr_auc.toFixed(4)}</td>
                  <td className="py-2.5 pr-4">{(r.fpr * 100).toFixed(2)}%</td>
                  <td className="py-2.5">{r.latency.toFixed(3)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Ablation Study */}
      <div className="soc-card p-6">
        <h2 className="text-base font-semibold text-white mb-4">Ablation Study: Classical ML vs CharCNN-BiLSTM vs Hybrid Fusion</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="uppercase text-slate-400 border-b border-emerald-500/20">
              <tr>
                <th className="py-2 pr-4">Architecture</th>
                <th className="py-2 pr-4">Accuracy</th>
                <th className="py-2 pr-4">Precision</th>
                <th className="py-2 pr-4">Recall</th>
                <th className="py-2 pr-4">F1-Score</th>
                <th className="py-2 pr-4">ROC-AUC</th>
                <th className="py-2 pr-4">PR-AUC</th>
                <th className="py-2">FNR</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-emerald-500/15">
              {ablationRows.map((r) => (
                <tr key={r.name} className={r.name === 'hybrid_fusion' ? 'bg-emerald-500/10' : ''}>
                  <td className="py-2.5 pr-4 font-semibold text-white">{r.name}</td>
                  <td className="py-2.5 pr-4">{(r.accuracy * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-4">{(r.precision * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-4">{(r.recall * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-4 font-semibold text-emerald-300">{(r.f1_score * 100).toFixed(2)}%</td>
                  <td className="py-2.5 pr-4">{r.roc_auc.toFixed(4)}</td>
                  <td className="py-2.5 pr-4">{r.pr_auc.toFixed(4)}</td>
                  <td className="py-2.5">{(r.fnr * 100).toFixed(2)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* ROC & PR Curves + Confusion Matrix */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="soc-card p-5">
          <h3 className="text-sm font-semibold text-white mb-3">ROC Curve (Hybrid Fusion)</h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={hybridCurve}>
                <CartesianGrid strokeDasharray="3 3" stroke="#14532d" />
                <XAxis dataKey="x" stroke="#94a3b8" fontSize={11} />
                <YAxis dataKey="y" stroke="#94a3b8" fontSize={11} domain={[0, 1]} />
                <Tooltip contentStyle={{ backgroundColor: '#050a07', borderColor: '#166534' }} />
                <Line type="monotone" dataKey="y" stroke="#22c55e" dot={false} strokeWidth={2} name="TPR" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="soc-card p-5">
          <h3 className="text-sm font-semibold text-white mb-3">Precision-Recall Curve (Hybrid Fusion)</h3>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={hybridPrCurve}>
                <CartesianGrid strokeDasharray="3 3" stroke="#14532d" />
                <XAxis dataKey="x" stroke="#94a3b8" fontSize={11} />
                <YAxis dataKey="y" stroke="#94a3b8" fontSize={11} domain={[0, 1]} />
                <Tooltip contentStyle={{ backgroundColor: '#050a07', borderColor: '#166534' }} />
                <Line type="monotone" dataKey="y" stroke="#10b981" dot={false} strokeWidth={2} name="Precision" />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="soc-card p-5 flex flex-col justify-between">
          <h3 className="text-sm font-semibold text-white mb-3">Hybrid Confusion Matrix (Test)</h3>
          {hybridCm ? (
            <div className="grid grid-cols-2 gap-3 text-center text-xs flex-1 items-center">
              <div className="p-4 rounded bg-emerald-500/15 border border-emerald-500/30">
                <div className="text-slate-400">True Negative (TN)</div>
                <div className="text-2xl font-bold text-emerald-300 mt-1">{hybridCm.tn}</div>
              </div>
              <div className="p-4 rounded bg-amber-500/15 border border-amber-500/30">
                <div className="text-slate-400">False Positive (FP)</div>
                <div className="text-2xl font-bold text-amber-300 mt-1">{hybridCm.fp}</div>
              </div>
              <div className="p-4 rounded bg-rose-500/15 border border-rose-500/30">
                <div className="text-slate-400">False Negative (FN)</div>
                <div className="text-2xl font-bold text-rose-300 mt-1">{hybridCm.fn}</div>
              </div>
              <div className="p-4 rounded bg-emerald-500/15 border border-emerald-500/30">
                <div className="text-slate-400">True Positive (TP)</div>
                <div className="text-2xl font-bold text-emerald-300 mt-1">{hybridCm.tp}</div>
              </div>
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
};
