import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Search, FileDown } from 'lucide-react';
import { api } from '../api/client';
import { VerdictBadge } from '../components/RiskBadge';
import type { ScanResult } from '../types';

export const HistoryPage: React.FC<{ onSelectScan: (s: ScanResult) => void }> = ({ onSelectScan }) => {
  const navigate = useNavigate();
  const [items, setItems] = useState<ScanResult[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState('');
  const [verdict, setVerdict] = useState('');
  const [riskLevel, setRiskLevel] = useState('');
  const [loading, setLoading] = useState(true);

  const loadHistory = async () => {
    setLoading(true);
    try {
      const res = await api.getScanHistory({ search, verdict, risk_level: riskLevel, page: 1, page_size: 30 });
      setItems(res.items);
      setTotal(res.total);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, [verdict, riskLevel]);

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">Scan History</h1>
        <p className="text-sm text-slate-400">Searchable audit trail of analyzed URLs ({total} total).</p>
      </div>

      <div className="soc-card p-4 flex flex-wrap gap-3 items-center">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && loadHistory()}
            placeholder="Filter by URL..."
            className="soc-input w-full pl-9 text-sm"
          />
        </div>
        <select
          value={verdict}
          onChange={(e) => setVerdict(e.target.value)}
          className="soc-input text-sm"
        >
          <option value="">All Verdicts</option>
          <option value="Legitimate">Legitimate</option>
          <option value="Suspicious">Suspicious</option>
          <option value="Phishing">Phishing</option>
          <option value="Unknown / Insufficient Evidence">Unknown / Insufficient Evidence</option>
        </select>
        <select
          value={riskLevel}
          onChange={(e) => setRiskLevel(e.target.value)}
          className="soc-input text-sm"
        >
          <option value="">All Risk Levels</option>
          <option value="Low Risk">Low Risk</option>
          <option value="Moderate Risk">Moderate Risk</option>
          <option value="High Risk">High Risk</option>
          <option value="Critical Risk">Critical Risk</option>
        </select>
        <button
          onClick={loadHistory}
          className="px-4 py-2 rounded-lg bg-emerald-500 text-black font-semibold text-sm"
        >
          Search
        </button>
      </div>

      <div className="soc-card p-6">
        {loading ? (
          <div className="text-sm text-slate-400">Loading history...</div>
        ) : items.length === 0 ? (
          <div className="text-sm text-slate-400">No scans match your filters.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs uppercase text-slate-400 border-b border-emerald-500/20">
                <tr>
                  <th className="py-2.5 pr-4">URL</th>
                  <th className="py-2.5 pr-4">Verdict</th>
                  <th className="py-2.5 pr-4">Risk Score</th>
                  <th className="py-2.5 pr-4">Scanned</th>
                  <th className="py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-emerald-500/15">
                {items.map((item) => (
                  <tr key={item.scan_id} className="hover:bg-emerald-500/5">
                    <td className="py-3 pr-4 max-w-md truncate font-mono text-xs text-slate-200">{item.url}</td>
                    <td className="py-3 pr-4">
                      <VerdictBadge verdict={item.verdict} />
                    </td>
                    <td className="py-3 pr-4 text-xs font-semibold">
                      {item.risk_score}/100 ({item.risk_level})
                    </td>
                    <td className="py-3 pr-4 text-xs text-slate-400">
                      {new Date(item.created_at).toLocaleString()}
                    </td>
                    <td className="py-3 text-right space-x-2">
                      <button
                        onClick={() => {
                          onSelectScan(item);
                          navigate('/explainability');
                        }}
                        className="px-2.5 py-1 rounded bg-zinc-900 hover:bg-emerald-500/15 text-xs text-emerald-300"
                      >
                        Inspect XAI
                      </button>
                      <a
                        href={api.downloadPdfReportUrl(item.scan_id)}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-zinc-900 hover:bg-emerald-500/15 text-xs text-slate-200"
                      >
                        <FileDown className="h-3 w-3" /> PDF
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
};
