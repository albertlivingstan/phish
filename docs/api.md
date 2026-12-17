# PhishGuard AI — REST API Specification

Base URL: `/api`
Authentication: Bearer JWT (`Authorization: Bearer <token>`)

## Authentication
- `POST /api/auth/register` — Register a new user (`email`, `username`, `password`, optional `full_name`). Returns user profile + JWT.
- `POST /api/auth/login` — Authenticate with `username`/`email` + `password`. Returns access token, token type, and user profile.
- `GET /api/auth/me` — Get current authenticated user profile.

## URL Scanning & Explainability
- `POST /api/scan` — Analyze a URL (`url`, `enable_active_fetch: bool = false`, `include_explanations: bool = true`, `include_threat_intel: bool = true`).
  - Returns: `scan_id`, `verdict` (`Legitimate` | `Suspicious` | `Phishing` | `Unknown / Insufficient Evidence`), `risk_score` (0–100), `risk_level`, `ml_probability`, `dl_probability`, `hybrid_probability`, `confidence`, `evidence_breakdown`, `lexical_features`, `domain_intelligence`, `content_analysis`, `threat_intelligence`, `shap_explanation`, `lime_explanation`, `limitations`, `model_version`, `created_at`.
- `GET /api/scan/history` — Paginated, searchable, filterable scan history (`search`, `verdict`, `risk_level`, `start_date`, `end_date`, `page`, `page_size`).
- `GET /api/scan/{scan_id}` — Retrieve full details of a single scan.

## Analytics & Models
- `GET /api/analytics/overview` — Aggregated SOC metrics (total scans, phishing count, legitimate count, suspicious/unknown counts, high-risk count, daily detection trends, recent scans).
- `GET /api/models/performance` — Experimental evaluation metrics (Accuracy, Precision, Recall, F1, ROC-AUC, PR-AUC, FPR, FNR, inference latency, confusion matrices, ROC/PR curves, ablation results) loaded from `research/metrics/`.

## Threat Intelligence
- `POST /api/threat-intelligence/lookup` — Lookup a URL/domain across configured providers (Google Safe Browsing, VirusTotal, OpenPhish) with caching and source attribution.

## Reports
- `GET /api/reports/{scan_id}` — Generate and stream a structured PDF security report for a scan.
