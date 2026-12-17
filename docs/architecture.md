# PhishGuard AI — System Architecture

## 1. High-Level Architecture

PhishGuard AI is an explainable, hybrid cybersecurity platform combining lexical URL analysis, passive/opt-in network & domain intelligence, classical ML + character-level Deep Learning fusion, SHAP/LIME explainability, and external threat intelligence.

```mermaid
flowchart TB
    User["SOC Analyst / User (React + Vite + TypeScript)"] -->|HTTPS / JWT| API["FastAPI REST API + Rate Limiter"]
    API --> Auth["JWT Auth & RBAC Service"]
    API --> Scanner["Scan Orchestrator"]

    subgraph AI["Hybrid Intelligence Engine"]
        Lex["Lexical Feature Extractor (20+ features)"]
        Dom["Domain & Network Analyzer (DNS, SSL, WHOIS)"]
        ML["Best Classical ML (XGBoost / LightGBM / RF / LR / SVM)"]
        DL["Char-Level DL (CharCNN / BiLSTM in PyTorch)"]
        Fusion["Calibrated Hybrid Fusion Meta-Model"]
        XAI["Explainability Engine (SHAP + LIME)"]
    end

    subgraph Sec["Cybersecurity & Threat Intel"]
        Fetcher["SSRF-Hardened Static HTML Fetcher (Opt-In)"]
        TI["Threat Intel Service (GSB, VirusTotal, OpenPhish)"]
        Risk["Evidence-Aware Risk Scoring Engine (0-100)"]
    end

    Scanner --> Lex
    Scanner --> Dom
    Scanner --> Fetcher
    Scanner --> TI
    Lex --> ML
    Dom --> ML
    Lex --> DL
    ML --> Fusion
    DL --> Fusion
    Dom --> Fusion
    Fusion --> XAI
    Fusion --> Risk
    TI --> Risk
    Fetcher --> Risk
    API --> DB[("MongoDB: users, scan_history, threat_intelligence, model_metadata, audit_logs")]
    API --> PDF["PDF Report Generator (ReportLab)"]
```

## 2. Hybrid Detection Pipeline

1. **Input Validation & Normalization**: URL syntax validation, scheme enforcement (`http`/`https`), Punycode/IDN decoding, and canonicalization.
2. **Lexical Feature Extraction**: Extracts deterministic URL, domain, subdomain, path, query, entropy, and keyword features.
3. **Domain & Network Intelligence**: Performs DNS resolution, TLS certificate inspection, and WHOIS lookup (with graceful `unavailable` handling — missing data is never treated as malicious).
4. **Opt-In Safe Content Inspection**: When explicitly enabled by the user, performs SSRF-protected static HTML fetching (blocks RFC1918/loopback/link-local/cloud metadata IPs, disables redirects to private IPs, enforces 5s timeout and 512KB cap, never executes JS or submits forms).
5. **Dual-Branch Inference & Calibrated Fusion**:
   - Branch A: Classical ML model on tabular lexical + domain features.
   - Branch B: PyTorch Character-Level CNN/BiLSTM on raw URL character sequences.
   - Fusion: Validation-tuned logistic meta-learner with probability calibration.
6. **Explainability (SHAP + LIME)**: Computes per-prediction feature attributions, human-readable risk/legitimacy factors, confidence bounds, and explicit limitations.
7. **Evidence-Aware Risk Scoring (0–100)**: Separates ML probability, Threat Intelligence matches, and Rule-based/HTML indicators, outputting one of four verdicts:
   - `Legitimate`
   - `Suspicious`
   - `Phishing`
   - `Unknown / Insufficient Evidence`

## 3. Security Controls

- **SSRF & DNS Rebinding Protection**: Hostnames are resolved prior to connection; all resolved IPv4/IPv6 addresses are validated against `ipaddress` private, loopback, link-local, multicast, and reserved ranges before opening any socket.
- **No Code Execution**: HTML is parsed statically via `BeautifulSoup` (`lxml`); JavaScript is never executed.
- **Secrets Hygiene**: Threat intelligence API keys and JWT secrets are loaded strictly from environment variables and never exposed to the frontend or stored in scan logs.
