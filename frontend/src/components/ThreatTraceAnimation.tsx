import React, { useEffect, useState } from 'react';
import { motion } from 'framer-motion';
import {
  AlertTriangle,
  BrainCircuit,
  CheckCircle2,
  Globe,
  Lock,
  Radar,
  ShieldAlert,
  ShieldCheck,
  Terminal,
} from 'lucide-react';
import type { ScanResult } from '../types';

const SCAN_STAGES = [
  { id: 'lexical', title: 'Lexical Feature Extraction', detail: 'Analyzing URL structure, entropy & tokens', icon: Terminal },
  { id: 'network', title: 'DNS, TLS & WHOIS Lookup', detail: 'Resolving host & inspecting certificate', icon: Globe },
  { id: 'hybrid', title: 'Hybrid ML + DL Inference', detail: 'Running XGBoost, CharCNN-BiLSTM & SHAP', icon: BrainCircuit },
  { id: 'intel', title: 'Threat Intelligence & Scoring', detail: 'Checking threat feeds & calibrating risk', icon: Radar },
];

export const LiveScanPipeline: React.FC<{ url: string }> = ({ url }) => {
  const [activeStage, setActiveStage] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setActiveStage((prev) => (prev < SCAN_STAGES.length - 1 ? prev + 1 : prev));
    }, 650);
    return () => clearInterval(timer);
  }, []);

  return (
    <motion.div
      initial={{ opacity: 0, y: 6 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="soc-card p-5 space-y-4"
    >
      <div className="flex items-center justify-between">
        <div className="text-xs font-medium text-indigo-400">Analyzing target URL...</div>
        <div className="font-mono text-xs text-zinc-400 truncate max-w-md">{url}</div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
        {SCAN_STAGES.map((stage, idx) => {
          const Icon = stage.icon;
          const isDone = idx < activeStage;
          const isActive = idx === activeStage;
          return (
            <div
              key={stage.id}
              className={`p-3.5 rounded-lg border transition-colors ${
                isActive
                  ? 'bg-indigo-500/10 border-indigo-500/40'
                  : isDone
                  ? 'bg-zinc-900/70 border-white/[0.1]'
                  : 'bg-zinc-950/60 border-white/[0.05] opacity-50'
              }`}
            >
              <div className="flex items-center justify-between mb-1.5">
                <span className="text-[11px] font-medium text-zinc-400">Step {idx + 1}</span>
                {isDone ? (
                  <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400" />
                ) : (
                  <Icon className={`h-3.5 w-3.5 ${isActive ? 'text-indigo-400' : 'text-zinc-500'}`} />
                )}
              </div>
              <div className="text-xs font-semibold text-zinc-100">{stage.title}</div>
              <div className="text-[11px] text-zinc-400 mt-0.5">{stage.detail}</div>
            </div>
          );
        })}
      </div>
    </motion.div>
  );
};

export const AttackAnatomyVisualizer: React.FC<{ result: ScanResult }> = ({ result }) => {
  const isPhishing = result.verdict === 'Phishing';
  const isSuspicious = result.verdict === 'Suspicious';
  const isThreat = isPhishing || isSuspicious;
  const isUnknown = result.verdict === 'Unknown / Insufficient Evidence';

  const lex = result.lexical_features || {};
  const dom = result.domain_intelligence;
  const content = result.content_analysis;
  const eb = result.evidence_breakdown;

  const bannerStyle = isPhishing
    ? 'border-rose-500/40 bg-rose-500/[0.06]'
    : isSuspicious
    ? 'border-amber-500/40 bg-amber-500/[0.06]'
    : isUnknown
    ? 'border-zinc-500/30 bg-zinc-800/30'
    : 'border-emerald-500/30 bg-emerald-500/[0.05]';

  const stages = [
    {
      title: '1. URL Lexical Profile',
      icon: Terminal,
      items: [
        `Length: ${lex.url_length ?? 0} chars`,
        `Suspicious keywords: ${lex.suspicious_keyword_count ?? 0}`,
        `Entropy: ${(lex.url_entropy ?? 0).toFixed(2)} bits`,
        lex.has_ip_address ? 'Raw IP host detected' : lex.is_punycode ? 'Punycode (xn--) detected' : 'Standard hostname',
      ],
    },
    {
      title: '2. Network & Domain Trust',
      icon: Lock,
      items: [
        `DNS: ${dom.dns.status}`,
        `TLS: ${dom.ssl.status}`,
        dom.whois.whois_available
          ? `Domain age: ${dom.whois.domain_age_days} days`
          : 'WHOIS: Unavailable',
        `HTTPS: ${lex.is_https === 1 ? 'Yes' : 'No (HTTP)'}`,
      ],
    },
    {
      title: '3. Content & Rule Signals',
      icon: Globe,
      items: content.performed
        ? [
            `Forms: ${content.form_count ?? 0} (${content.password_form_count ?? 0} password)`,
            `Hidden iframes: ${content.hidden_iframe_count ?? 0}`,
            `Redirects: ${content.redirect_count ?? 0}`,
            `JS flags: ${content.suspicious_js_patterns?.length ?? 0}`,
          ]
        : [
            'Static HTML fetch: Opt-in disabled',
            'Rule engine: Active',
            `Rule flags triggered: ${eb.rule_indicators.length}`,
            'JavaScript execution: Never',
          ],
    },
    {
      title: '4. Model & Threat Feed Verdict',
      icon: isThreat ? ShieldAlert : ShieldCheck,
      items: [
        `Hybrid probability: ${(eb.hybrid_probability * 100).toFixed(1)}%`,
        `XGBoost: ${(eb.ml_probability * 100).toFixed(1)}%`,
        `CharCNN-BiLSTM: ${(eb.dl_probability * 100).toFixed(1)}%`,
        `Threat feed matches: ${eb.threat_intel_matches_count}`,
      ],
    },
  ];

  return (
    <motion.div
      key={result.scan_id}
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className={`soc-card p-5 border ${bannerStyle}`}
    >
      <div className="flex flex-wrap items-center justify-between gap-4 pb-4 mb-4 border-b border-white/[0.08]">
        <div className="flex items-center gap-3">
          <div
            className={`p-2.5 rounded-lg border ${
              isPhishing
                ? 'bg-rose-500/15 border-rose-500/30 text-rose-400'
                : isSuspicious
                ? 'bg-amber-500/15 border-amber-500/30 text-amber-400'
                : isUnknown
                ? 'bg-zinc-500/15 border-zinc-500/30 text-zinc-300'
                : 'bg-emerald-500/15 border-emerald-500/30 text-emerald-400'
            }`}
          >
            {isPhishing ? (
              <ShieldAlert className="h-5 w-5" />
            ) : isSuspicious || isUnknown ? (
              <AlertTriangle className="h-5 w-5" />
            ) : (
              <ShieldCheck className="h-5 w-5" />
            )}
          </div>
          <div>
            <div className="text-xs font-medium text-zinc-400">Threat Assessment Summary</div>
            <h2 className="text-base font-semibold text-white">
              {isPhishing
                ? 'Phishing threat detected — avoid entering credentials'
                : isSuspicious
                ? 'Suspicious indicators detected — verify before proceeding'
                : isUnknown
                ? 'Insufficient evidence — verdict inconclusive'
                : 'Low risk — no phishing indicators detected'}
            </h2>
          </div>
        </div>
        <div className="text-xs font-medium px-3 py-1.5 rounded-md bg-zinc-900 border border-white/[0.08] text-zinc-200">
          Risk Score: <span className="font-semibold text-white">{result.risk_score}/100</span>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
        {stages.map((s) => {
          const Icon = s.icon;
          return (
            <div key={s.title} className="p-3.5 rounded-lg bg-zinc-950/70 border border-white/[0.06] space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold text-zinc-200">{s.title}</span>
                <Icon className="h-3.5 w-3.5 text-zinc-400" />
              </div>
              <ul className="space-y-1 text-[11px] text-zinc-400">
                {s.items.map((item, idx) => (
                  <li key={idx} className="truncate">
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </motion.div>
  );
};
