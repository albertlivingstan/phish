import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  AlertCircle,
  Code2,
  FileCode,
  Globe,
  Layers,
  Lock,
  Radar,
  Search,
  ShieldCheck,
  Loader2,
} from 'lucide-react';
import { api } from '../api/client';
import { RiskScoreBar, VerdictBadge } from '../components/RiskBadge';
import { AttackAnatomyVisualizer, LiveScanPipeline } from '../components/ThreatTraceAnimation';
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
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="space-y-6"
    >
      <div>
        <h1 className="text-2xl font-semibold text-white tracking-tight">URL Security Scanner</h1>
        <p className="text-sm text-zinc-400 mt-1">
          Real-time hybrid analysis combining XGBoost, CharCNN-BiLSTM, SHAP/LIME, DNS/TLS/WHOIS, Static HTML Inspection, and Threat Intelligence.
        </p>
      </div>

      <form onSubmit={handleScan} className="soc-card p-5 space-y-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="h-4 w-4 text-zinc-400 absolute left-3.5 top-3.5 pointer-events-none" />
            <input
              type="text"
              value={url}
              onChange={(e) => setUrl(e.target.value)}
              placeholder="Enter any URL to analyze (e.g. https://example.com/login)"
              className="soc-input w-full pl-10 text-sm"
              required
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="px-5 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 disabled:opacity-50 text-white font-medium text-sm flex items-center justify-center gap-2 transition-colors"
          >
            {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <ShieldCheck className="h-4 w-4" />}
            {loading ? 'Analyzing...' : 'Analyze URL'}
          </button>
        </div>

        <label className="flex items-start gap-2.5 text-xs text-zinc-400 cursor-pointer select-none">
          <input
            type="checkbox"
            checked={enableActiveFetch}
            onChange={(e) => setEnableActiveFetch(e.target.checked)}
            className="mt-0.5 rounded border-zinc-700 bg-zinc-900 text-indigo-500"
          />
          <span>
            <span className="text-zinc-200 font-medium">Opt-in Static HTML Inspection</span> — SSRF-hardened (blocks private/internal IPs, never executes JavaScript, never submits forms, 5s timeout, 512KB limit).
          </span>
        </label>

        {error && (
          <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-300 text-sm flex items-center gap-2">
            <AlertCircle className="h-4 w-4 shrink-0" />
            <span>{error}</span>
          </div>
        )}
      </form>

      {loading && <LiveScanPipeline url={url} />}

      {!loading && result && (
        <div className="space-y-6">
          <AttackAnatomyVisualizer result={result} />

          {/* Detection Verdict & Evidence-Aware Risk Score */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
            <div className="soc-card p-5 lg:col-span-2 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="text-xs font-medium uppercase tracking-wider text-zinc-400">
                  Detection Verdict
                </span>
                <VerdictBadge verdict={result.verdict} />
              </div>
              <div className="font-mono text-sm text-zinc-200 break-all">{result.url}</div>
              <div className="grid grid-cols-3 gap-3 text-xs">
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">Classical ML ({result.classical_model_name})</div>
                  <div className="text-lg font-semibold text-white mt-0.5">
                    {(result.evidence_breakdown.ml_probability * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">CharCNN-BiLSTM</div>
                  <div className="text-lg font-semibold text-white mt-0.5">
                    {(result.evidence_breakdown.dl_probability * 100).toFixed(1)}%
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">Hybrid Fusion</div>
                  <div className="text-lg font-semibold text-indigo-400 mt-0.5">
                    {(result.evidence_breakdown.hybrid_probability * 100).toFixed(1)}%
                  </div>
                </div>
              </div>

              {/* Evidence Point Contributions */}
              <div className="pt-2 border-t border-white/[0.06] grid grid-cols-3 gap-3 text-xs">
                <div>
                  <span className="text-zinc-400">ML Contribution: </span>
                  <span className="font-semibold text-zinc-200">
                    +{result.evidence_breakdown.ml_contribution_points} pts
                  </span>
                </div>
                <div>
                  <span className="text-zinc-400">Rule Indicators: </span>
                  <span className="font-semibold text-zinc-200">
                    +{result.evidence_breakdown.rule_contribution_points} pts
                  </span>
                </div>
                <div>
                  <span className="text-zinc-400">Threat Intel: </span>
                  <span className="font-semibold text-zinc-200">
                    +{result.evidence_breakdown.threat_intel_contribution_points} pts
                  </span>
                </div>
              </div>
            </div>

            <div className="soc-card p-5 flex flex-col justify-between">
              <div className="text-xs font-medium uppercase tracking-wider text-zinc-400 mb-2">
                Evidence-Aware Risk Score
              </div>
              <RiskScoreBar score={result.risk_score} level={result.risk_level} />
              <div className="mt-4 flex gap-2">
                <Link
                  to="/explainability"
                  className="flex-1 text-center py-2 rounded-lg bg-zinc-900 border border-white/[0.08] hover:bg-zinc-800 text-xs font-medium text-zinc-200"
                >
                  View SHAP &amp; LIME
                </Link>
                <a
                  href={api.downloadPdfReportUrl(result.scan_id)}
                  target="_blank"
                  rel="noreferrer"
                  className="flex-1 text-center py-2 rounded-lg bg-zinc-900 border border-white/[0.08] hover:bg-zinc-800 text-xs font-medium text-zinc-200"
                >
                  Export PDF
                </a>
              </div>
            </div>
          </div>

          {/* Domain & Network Intel + Threat Intelligence Providers */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="soc-card p-5 space-y-3">
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <Lock className="h-4 w-4 text-indigo-400" />
                Domain &amp; Network Intelligence
              </h2>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">DNS Resolution</div>
                  <div className="font-medium text-zinc-200 mt-1">{result.domain_intelligence.dns.status}</div>
                  <div className="text-[11px] text-zinc-500 truncate mt-0.5">
                    {result.domain_intelligence.dns.resolved_ips.join(', ') || 'No IPs'}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">TLS Certificate</div>
                  <div className="font-medium text-zinc-200 mt-1">
                    {result.domain_intelligence.ssl.status}
                    {result.domain_intelligence.ssl.ssl_days_to_expiry !== null
                      ? ` (${result.domain_intelligence.ssl.ssl_days_to_expiry}d left)`
                      : ''}
                  </div>
                  <div className="text-[11px] text-zinc-500 truncate mt-0.5">
                    {result.domain_intelligence.ssl.ssl_issuer || 'No issuer'}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">WHOIS Domain Age</div>
                  <div className="font-medium text-zinc-200 mt-1">
                    {result.domain_intelligence.whois.whois_available
                      ? `${result.domain_intelligence.whois.domain_age_days} days`
                      : 'Unavailable (not penalized)'}
                  </div>
                  <div className="text-[11px] text-zinc-500 truncate mt-0.5">
                    {result.domain_intelligence.whois.registrar || 'Registrar unavailable'}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">MX Mail Record</div>
                  <div className="font-medium text-zinc-200 mt-1">
                    {result.domain_intelligence.dns.has_mx_record ? 'Present' : 'Not detected'}
                  </div>
                  <div className="text-[11px] text-zinc-500 mt-0.5">
                    Public IPs only: {result.domain_intelligence.dns.all_ips_public ? 'Yes' : 'No'}
                  </div>
                </div>
              </div>
            </div>

            <div className="soc-card p-5 space-y-3">
              <h2 className="text-sm font-semibold text-white flex items-center gap-2">
                <Radar className="h-4 w-4 text-indigo-400" />
                Threat Intelligence &amp; Rule Indicators
              </h2>
              <div className="space-y-2">
                {(result.threat_intelligence.providers || []).map((p) => (
                  <div
                    key={p.provider}
                    className="flex items-center justify-between p-2.5 rounded-lg bg-zinc-950/70 border border-white/[0.06] text-xs"
                  >
                    <div>
                      <div className="font-medium text-zinc-200">{p.provider}</div>
                      <div className="text-[11px] text-zinc-400">{p.details}</div>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded text-[11px] font-medium ${
                        p.matched
                          ? 'bg-rose-500/15 text-rose-300'
                          : p.configured
                          ? 'bg-emerald-500/15 text-emerald-300'
                          : 'bg-zinc-800 text-zinc-400'
                      }`}
                    >
                      {p.matched ? 'Matched' : p.status}
                    </span>
                  </div>
                ))}
              </div>
              {result.evidence_breakdown.rule_indicators.length > 0 && (
                <ul className="list-disc list-inside text-amber-300 text-xs space-y-1 pt-1">
                  {result.evidence_breakdown.rule_indicators.map((flag, i) => (
                    <li key={i}>{flag}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {/* Opt-In Static HTML Content Inspection Panel */}
          <div className="soc-card p-5 space-y-3">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <FileCode className="h-4 w-4 text-indigo-400" />
              Static HTML &amp; DOM Inspection ({result.content_analysis.status})
            </h2>
            {result.content_analysis.performed ? (
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">HTTP Status / Redirects</div>
                  <div className="font-medium text-zinc-200 mt-1">
                    {result.content_analysis.http_status} · {result.content_analysis.redirect_count} redirect(s)
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">Forms / Password Fields</div>
                  <div className="font-medium text-zinc-200 mt-1">
                    {result.content_analysis.form_count} forms · {result.content_analysis.password_form_count} password
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">Hidden iFrames</div>
                  <div className="font-medium text-zinc-200 mt-1">
                    {result.content_analysis.hidden_iframe_count}
                  </div>
                </div>
                <div className="p-3 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-zinc-400">Suspicious JS Patterns</div>
                  <div className="font-medium text-zinc-200 mt-1">
                    {result.content_analysis.suspicious_js_patterns?.length
                      ? result.content_analysis.suspicious_js_patterns.join(', ')
                      : 'None'}
                  </div>
                </div>
              </div>
            ) : (
              <p className="text-xs text-zinc-400">{result.content_analysis.limitations}</p>
            )}
          </div>

          {/* Complete 20-Feature Lexical Telemetry Grid */}
          <div className="soc-card p-5 space-y-3">
            <h2 className="text-sm font-semibold text-white flex items-center gap-2">
              <Code2 className="h-4 w-4 text-indigo-400" />
              Extracted Lexical Features ({Object.keys(result.lexical_features || {}).length} signals)
            </h2>
            <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-5 gap-2.5 text-xs">
              {Object.entries(result.lexical_features || {}).map(([key, val]) => (
                <div key={key} className="p-2.5 rounded-lg bg-zinc-950/70 border border-white/[0.06]">
                  <div className="text-[11px] text-zinc-400 truncate" title={key}>
                    {key}
                  </div>
                  <div className="font-mono font-medium text-zinc-100 mt-0.5">
                    {Number.isInteger(val) ? val : val.toFixed(4)}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </motion.div>
  );
};
