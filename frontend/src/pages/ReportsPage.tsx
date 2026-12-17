import React, { useEffect, useState } from 'react';
import { FileDown, FileText } from 'lucide-react';
import { api } from '../api/client';
import { VerdictBadge } from '../components/RiskBadge';
import type { ScanResult } from '../types';

export const ReportsPage: React.FC = () => {
  const [scans, setScans] = useState<ScanResult[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api
      .getScanHistory({ page: 1, page_size: 20 })
      .then((res) => setScans(res.items))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Security Reports & PDF Export</h1>
        <p className="text-sm text-slate-400">
          Download structured PDF reports containing risk breakdown, SHAP attributions, and limitations.
        </p>
      </div>

      <div className="soc-card p-6">
        {loading ? (
          <div className="text-sm text-slate-400">Loading available scan reports...</div>
        ) : scans.length === 0 ? (
          <div className="text-sm text-slate-400">No scans found. Run a scan first to generate PDF reports.</div>
        ) : (
          <div className="space-y-3">
            {scans.map((s) => (
              <div
                key={s.scan_id}
                className="flex flex-wrap items-center justify-between gap-4 p-4 rounded-lg bg-black/60 border border-emerald-500/20"
              >
                <div className="space-y-1 min-w-0 flex-1">
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-emerald-400 shrink-0" />
                    <span className="font-mono text-xs text-slate-200 truncate">{s.url}</span>
                  </div>
                  <div className="flex items-center gap-3 text-xs text-slate-400">
                    <VerdictBadge verdict={s.verdict} />
                    <span>Score: {s.risk_score}/100</span>
                    <span>{new Date(s.created_at).toLocaleString()}</span>
                  </div>
                </div>
                <a
                  href={api.downloadPdfReportUrl(s.scan_id)}
                  target="_blank"
                  rel="noreferrer"
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-black font-semibold text-xs"
                >
                  <FileDown className="h-4 w-4" />
                  Export PDF
                </a>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};
