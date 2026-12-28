import React, { useState } from 'react';
import { Radar, Loader2, CheckCircle2, AlertTriangle } from 'lucide-react';
import { api } from '../api/client';
import type { ScanResult } from '../types';

export const ThreatIntelPage: React.FC = () => {
  const [url, setUrl] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [data, setData] = useState<{
    threat_intelligence: ScanResult['threat_intelligence'];
    domain_intelligence: ScanResult['domain_intelligence'];
  } | null>(null);

  const handleLookup = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!url.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const res = await api.lookupThreatIntel(url.trim());
      setData(res);
    } catch (err: any) {
      setError(err.message || 'Lookup failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Threat Intelligence Lookup</h1>
        <p className="text-sm text-slate-400">
          Query OpenPhish, Google Safe Browsing, VirusTotal, DNS, TLS, and WHOIS records.
        </p>
      </div>

      <form onSubmit={handleLookup} className="soc-card p-6 flex flex-col sm:flex-row gap-3">
        <input
          type="text"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          placeholder="https://suspicious-domain.example/login"
          className="soc-input flex-1"
          required
        />
        <button
          type="submit"
          disabled={loading}
          className="px-6 py-2.5 rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold text-sm flex items-center justify-center gap-2"
        >
          {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Radar className="h-4 w-4" />}
          Lookup Reputation
        </button>
      </form>

      {error && <div className="soc-card p-4 text-rose-300 text-sm border-rose-500/40">{error}</div>}

      {data && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {data.threat_intelligence.providers.map((p) => (
              <div key={p.provider} className="soc-card p-5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-white text-sm">{p.provider}</span>
                  {p.matched ? (
                    <AlertTriangle className="h-4 w-4 text-rose-400" />
                  ) : (
                    <CheckCircle2 className="h-4 w-4 text-indigo-400" />
                  )}
                </div>
                <div className="text-xs text-slate-400">
                  Status: <span className="text-slate-200">{p.status}</span>
                </div>
                <div className="text-xs text-slate-300">{p.details}</div>
              </div>
            ))}
          </div>

          <div className="soc-card p-6 space-y-3">
            <h2 className="text-base font-semibold text-white">Domain & Network Intelligence</h2>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div className="p-4 rounded bg-zinc-950/70 border border-white/[0.08] space-y-1">
                <div className="text-slate-400 uppercase font-semibold">DNS Records</div>
                <div>Status: {data.domain_intelligence.dns.status}</div>
                <div>MX Present: {data.domain_intelligence.dns.has_mx_record ? 'Yes' : 'No'}</div>
                <div className="truncate">IPs: {data.domain_intelligence.dns.resolved_ips.join(', ') || 'None'}</div>
              </div>
              <div className="p-4 rounded bg-zinc-950/70 border border-white/[0.08] space-y-1">
                <div className="text-slate-400 uppercase font-semibold">TLS Certificate</div>
                <div>Status: {data.domain_intelligence.ssl.status}</div>
                <div>Issuer: {data.domain_intelligence.ssl.ssl_issuer || 'N/A'}</div>
                <div>Days to Expiry: {data.domain_intelligence.ssl.ssl_days_to_expiry ?? 'N/A'}</div>
              </div>
              <div className="p-4 rounded bg-zinc-950/70 border border-white/[0.08] space-y-1">
                <div className="text-slate-400 uppercase font-semibold">WHOIS Metadata</div>
                <div>Status: {data.domain_intelligence.whois.status}</div>
                <div>Age (days): {data.domain_intelligence.whois.domain_age_days ?? 'Unavailable'}</div>
                <div>Registrar: {data.domain_intelligence.whois.registrar || 'N/A'}</div>
              </div>
            </div>
            <div className="text-[11px] text-slate-400">
              Last checked: {data.threat_intelligence.checked_at} {data.threat_intelligence.cached ? '(cached)' : ''}
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
