export type Verdict =
  | 'Legitimate'
  | 'Suspicious'
  | 'Phishing'
  | 'Unknown / Insufficient Evidence';

export interface ShapFeatureItem {
  feature: string;
  description: string;
  value: number;
  shap_value: number;
  direction: 'phishing_risk' | 'legitimate_signal';
}

export interface LimeRuleItem {
  rule: string;
  weight: number;
  direction: 'phishing_risk' | 'legitimate_signal';
}

export interface ScanExplanations {
  shap: {
    base_value: number;
    top_features: ShapFeatureItem[];
    all_features: ShapFeatureItem[];
  };
  lime: {
    top_rules: LimeRuleItem[];
  };
  why_phishing: string[];
  why_legitimate: string[];
  confidence: {
    score: number;
    level: string;
  };
  limitations: string[];
}

export interface ThreatProviderResult {
  provider: string;
  configured: boolean;
  matched: boolean;
  status: string;
  details: string;
  feed_size?: number;
  threat_types?: string[];
  malicious_votes?: number;
  suspicious_votes?: number;
}

export interface ScanResult {
  scan_id: string;
  user_id: string;
  url: string;
  verdict: Verdict;
  risk_score: number;
  risk_level: string;
  evidence_breakdown: {
    ml_probability: number;
    dl_probability: number;
    hybrid_probability: number;
    ml_contribution_points: number;
    rule_contribution_points: number;
    threat_intel_contribution_points: number;
    rule_indicators: string[];
    threat_intel_matches_count: number;
  };
  lexical_features: Record<string, number>;
  domain_intelligence: {
    host: string;
    dns: {
      dns_resolved: boolean;
      resolved_ips: string[];
      all_ips_public: boolean;
      has_mx_record: boolean;
      status: string;
    };
    ssl: {
      ssl_checked: boolean;
      ssl_valid: boolean;
      ssl_days_to_expiry: number | null;
      ssl_issuer: string | null;
      status: string;
    };
    whois: {
      whois_available: boolean;
      domain_age_days: number | null;
      registrar: string | null;
      status: string;
    };
  };
  content_analysis: {
    performed: boolean;
    status: string;
    error?: string | null;
    final_url?: string;
    redirect_count?: number;
    domain_mismatch?: boolean;
    http_status?: number | null;
    form_count?: number;
    password_form_count?: number;
    external_form_actions?: string[];
    hidden_iframe_count?: number;
    suspicious_js_patterns?: string[];
    content_risk_flags: string[];
    limitations: string;
  };
  threat_intelligence: {
    url_hash?: string;
    checked_at?: string;
    matches: string[];
    providers: ThreatProviderResult[];
    cached?: boolean;
  };
  explanations: ScanExplanations | null;
  classical_model_name: string;
  model_version: string;
  created_at: string;
}

export interface AnalyticsOverview {
  total_scans: number;
  phishing_detected: number;
  legitimate_urls: number;
  suspicious_urls: number;
  unknown_urls: number;
  high_risk_websites: number;
  daily_trends: {
    date: string;
    total: number;
    phishing: number;
    legitimate: number;
    suspicious: number;
  }[];
  recent_scans: {
    scan_id: string;
    url: string;
    verdict: Verdict;
    risk_score: number;
    risk_level: string;
    created_at: string;
  }[];
}

export interface UserProfile {
  user_id: string;
  username: string;
  email: string;
  full_name?: string | null;
  role: string;
  created_at: string;
}
