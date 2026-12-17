import type { AnalyticsOverview, ScanResult, UserProfile } from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api';

export function getAuthToken(): string | null {
  return localStorage.getItem('pg_token');
}

export function setAuthToken(token: string | null): void {
  if (token) {
    localStorage.setItem('pg_token', token);
  } else {
    localStorage.removeItem('pg_token');
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getAuthToken();
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!res.ok) {
    const errBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  health: () => request<{ status: string; models_loaded: boolean; classical_model: string | null }>('/health'),

  register: (body: { username: string; email: string; password: string; full_name?: string }) =>
    request<{ access_token: string; user: UserProfile }>('/auth/register', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  login: (body: { username_or_email: string; password: string }) =>
    request<{ access_token: string; user: UserProfile }>('/auth/login', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  me: () => request<UserProfile>('/auth/me'),

  scanUrl: (body: {
    url: string;
    enable_active_fetch?: boolean;
    include_explanations?: boolean;
    include_threat_intel?: boolean;
    include_domain_intel?: boolean;
  }) =>
    request<ScanResult>('/scan', {
      method: 'POST',
      body: JSON.stringify(body),
    }),

  getScanHistory: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') qs.append(k, String(v));
    });
    return request<{ items: ScanResult[]; total: number; page: number; page_size: number }>(
      `/scan/history?${qs.toString()}`
    );
  },

  getScanDetail: (scanId: string) => request<ScanResult>(`/scan/${scanId}`),

  getAnalyticsOverview: () => request<AnalyticsOverview>('/analytics/overview'),

  getModelsPerformance: () => request<any>('/models/performance'),

  lookupThreatIntel: (url: string) =>
    request<{ threat_intelligence: ScanResult['threat_intelligence']; domain_intelligence: ScanResult['domain_intelligence'] }>(
      '/threat-intelligence/lookup',
      {
        method: 'POST',
        body: JSON.stringify({ url }),
      }
    ),

  downloadPdfReportUrl: (scanId: string) => `${API_BASE}/reports/${scanId}`,
};
