import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { AlertCircle, Globe, Lock, Search, ShieldCheck, Loader2 } from 'lucide-react';
import { api } from '../api/client';
import { RiskScoreBar, VerdictBadge } from '../components/RiskBadge';
import type { ScanResult } from '../types';

interface ScannerPageProps {
  onScanComplete: (scan: ScanResult) => void;
  latestScan: ScanResult | null;
}

export const ScannerPage: React.FC<ScannerPageProps> = ({ onScanComplete, latestScan }) => {
  const [url, setUrl] = useState('');
  const [enableActiveFetch, setEnableActiveFetch] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScanResult | null>(latestScan);

  const handleScan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.scanUrl({
        url: url.trim(),
        enable_active_fetch: enableActiveFetch,
        include_explanations: true,
        include_threat_intel: true,
        include_domain_intel: true,
      });
      setResult(res);
      onScanComplete(res);
    } catch (err: any) {
      setError(err.message || 'Scan failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Real-Time URL Scanner</h1>
        <p className="text-sm text-slate-400">
          Hybrid Classical ML + CharCNN-BiLSTM + Domain Intelligence + Threat Feeds.
        </p>
      </div>

      <form onSubmit={handleScan} className="soc-card p-6 space-y-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3.5" />
            <input
              type="text"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="Enter URL to analyze (e.g. https://example.com/login)"
              className="soc-input w-full pl-10"
              required
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-black font-semibold text-sm flex items-center justify-center gap-2 transition-colors"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            {loading ? 'Analyzing...' : 'Analyze URL'}
          </button>
        </div>

        <label className="flex items-start gap-2.5 text-xs text-slate-300 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={enableActiveFetch}
            onChange={(e) => setEnableActiveFetch(e.target.checked)}
            className="mt-0.5 rounded border-slate-600 bg-black/70 text-emerald-500"
          />
          <span>
            <b>Opt-in Static HTML Content Inspection</b> (SSRF-hardened: blocks internal/private IPs, never executes JavaScript, never submits forms, 5s timeout, 512KB limit).
          </span>
        </label>

        {error && (
          <div className="p-3 rounded-lg bg-rose-500/15 border border-rose-500/40 text-rose-300 text-sm flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </form>

      {result && (
        <div className="space-y-6">
          {/* Top Verdict & Risk Gauge */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="soc-card p-6 lg:col-span-2 space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs uppercase tracking-wider text-slate-400">Detection Verdict</span>
                <VerdictBadge verdict={result.verdict} />
              </div>
              <div className="font-mono text-sm text-emerald-300 break-all">{result.url}</div>
              <div className="grid grid-cols-3 gap-3 pt-2 text-xs">
                <div className="p-3 rounded-lg bg-black/60 border border-emerald-500/20">
                  <div className="text-slate-400">Classical ML ({result.classical_model_name})</div>
                  <div className="text-lg font-bold text-white mt-0.5">
                    {(result.evidence_breakdown.ml_probability * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-black/60 border border-emerald-500/20">
                  <div className="text-slate-400">CharCNN-BiLSTM</div>
                  <div className="text-lg font-bold text-white mt-0.5">
                    {(result.evidence_breakdown.dl_probability * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-black/60 border border-emerald-500/20">
                  <div className="text-slate-400">Hybrid Fusion</div>
                  <div className="text-lg font-bold text-emerald-300 mt-0.5">
                    {(result.evidence_breakdown.hybrid_probability * 100).toFixed(1)}%
                  </div>
                </div>
              </div>
            </div>

            <div className="soc-card p-6 flex flex-col justify-between">
              <div className="text-xs uppercase tracking-wider text-slate-400 mb-2">
                Evidence-Aware Risk Score
              </div>
              <RiskScoreBar score={result.risk_score} level={result.risk_level} />
              <div className="mt-4 flex gap-2">
                <Link
                  to="/explainability"
                  className="flex-1 text-center py-2 rounded-lg bg-zinc-900 hover:bg-emerald-500/15 text-xs font-medium text-emerald-300"
                >
                  View SHAP & LIME
                </Link>
                <a
                  href={api.downloadPdfReportUrl(result.scan_id)}
                  target="_blank"
                  rel="noreferrer"
                  className="flex-1 text-center py-2 rounded-lg bg-zinc-900 hover:bg-emerald-500/15 text-xs font-medium text-slate-200"
                >
                  Export PDF
                </a>
              </div>
            </div>
          </div>

          {/* Evidence Breakdown & Domain Intel */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="soc-card p-6 space-y-3">
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <Lock className="h-4 w-4 text-emerald-400" />
                Domain & Network Intelligence
              </h2>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded bg-black/60 border border-emerald-500/20">
                  <div className="text-slate-400">DNS Resolution</div>
                  <div className="font-semibold text-slate-200 mt-1">
                    {result.domain_intelligence.dns.status}
                  </div>
                </div>
                <div className="p-3 rounded bg-black/60 border border-emerald-500/20">
                  <div className="text-slate-400">TLS Certificate</div>
                  <div className="font-semibold text-slate-200 mt-1">
                    {result.domain_intelligence.ssl.status}
                    {result.domain_intelligence.ssl.ssl_days_to_expiry !== null
                      ? ` (${result.domain_intelligence.ssl.ssl_days_to_expiry}d left)`
                      : ''}
                  </div>
                </div>
                <div className="p-3 rounded bg-black/60 border border-emerald-500/20">
                  <div className="text-slate-400">WHOIS Domain Age</div>
                  <div className="font-semibold text-slate-200 mt-1">
                    {result.domain_intelligence.whois.whois_available
                      ? `${result.domain_intelligence.whois.domain_age_days} days`
                      : 'Unavailable (not penalized)'}
                  </div>
                </div>
                <div className="p-3 rounded bg-black/60 border border-emerald-500/20">
                  <div className="text-slate-400">Static HTML Fetch</div>
                  <div className="font-semibold text-slate-200 mt-1">{result.content_analysis.status}</div>
                </div>
              </div>
            </div>

            <div className="soc-card p-6 space-y-3">
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <Globe className="h-4 w-4 text-emerald-400" />
                Rule Indicators & Threat Intelligence
              </h2>
              <div className="text-xs space-y-2">
                <div>
                  <span className="text-slate-400">Threat Intel Matches: </span>
                  <span className="font-semibold text-slate-200">
                    {result.threat_intelligence.matches.length > 0
                      ? result.threat_intelligence.matches.join(', ')
                      : 'None'}
                  </span>
                </div>
                {result.evidence_breakdown.rule_indicators.length > 0 ? (
                  <ul className="list-disc list-inside text-amber-300 space-y-1">
                    {result.evidence_breakdown.rule_indicators.map((flag, i) => (
                      <li key={i}>{flag}</li>
                    ))}
                  </ul>
                ) : (
                  <div className="text-slate-400">No deterministic rule-based red flags triggered.</div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
