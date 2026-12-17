# PhishGuard AI

**An Explainable Hybrid Intelligence Framework for Real-Time Phishing Website Detection and Cyber Threat Analysis**

PhishGuard AI is a research-oriented, production-grade cybersecurity platform that combines classical machine learning, character-level deep learning, SHAP/LIME explainability, SSRF-hardened website inspection, and threat intelligence feeds into a SOC-style web application.

## Key Capabilities

- **Hybrid AI Detection**: Combines lexical & domain features (XGBoost, LightGBM, Random Forest, Logistic Regression, SVM) with a PyTorch Character-Level CNN/BiLSTM via validation-tuned calibrated fusion.
- **Explainable AI (XAI)**: Per-prediction SHAP and LIME explanations detailing positive/negative risk contributors, confidence, and model limitations.
- **Evidence-Aware Risk Scoring (0–100)**: Distinguishes ML probability, Threat Intelligence matches, and rule-based indicators, with explicit support for `Unknown / Insufficient Evidence`.
- **SSRF-Hardened Website Inspection (Opt-In)**: Static HTML/form/iframe/JS-pattern inspection blocking private IPs, localhost, cloud metadata endpoints, and DNS rebinding, without ever executing JavaScript.
- **Threat Intelligence**: Modular interface supporting Google Safe Browsing, VirusTotal, and OpenPhish feeds with graceful fallback when API keys are absent.
- **SOC Dashboard & PDF Reports**: React + TypeScript + Tailwind + Recharts dashboard with scan history, analytics, model comparison, user management (JWT + RBAC), and downloadable PDF reports.

## Project Structure

```text
phish/
├── frontend/                  # React + Vite + TypeScript + Tailwind SOC Dashboard
├── backend/                   # FastAPI REST API, Auth, Security, MongoDB
│   ├── app/
│   │   ├── api/               # Route handlers
│   │   ├── core/              # Config, logging, rate limiting
│   │   ├── database/          # MongoDB connection & repositories
│   │   ├── models/            # Domain & ML inference wrappers
│   │   ├── schemas/           # Pydantic request/response schemas
│   │   ├── security/          # JWT, RBAC, SSRF guard
│   │   └── services/          # Scanner, Threat Intel, Reports
│   └── tests/                 # Unit, security, and integration tests
├── ml/                        # Reproducible ML/DL pipeline
│   ├── datasets/              # Raw & processed datasets
│   ├── preprocessing/         # Cleaning, deduplication, splitting
│   ├── feature_extraction/    # Lexical & domain feature extractors
│   ├── training/              # Classical ML, Char-DL, and Hybrid fusion
│   ├── evaluation/            # Metrics, ablation, temporal/unseen domain eval
│   ├── explainability/        # SHAP & LIME explainers
│   └── saved_models/          # Trained model artifacts & metadata
├── research/                  # Experiments, metrics JSONs, plots, methodology
├── docker/                    # Dockerfiles & Nginx config
├── docs/                      # Architecture, API, and Dataset documentation
├── .env.example               # Environment variable template
└── docker-compose.yml         # Full-stack containerized deployment
```

## Quick Start (Local Development)

1. Copy `.env.example` to `.env` and configure values.
2. Create Python 3.11 virtual environment and install dependencies:
   ```bash
   python3.11 -m venv .venv
   source .venv/bin/activate
   pip install -r backend/requirements.txt
   ```
3. Run dataset acquisition, training, and evaluation (Phases 2–5).
4. Start MongoDB, FastAPI backend, and React frontend (Phases 6–7) or run `docker-compose up --build`.

## Development Phases Status

- [x] **Phase 1**: Project analysis, architecture, directory structure, and environment setup
- [x] **Phase 2**: Dataset acquisition (UCI PhiUSIIL, OpenPhish, PhishTank) and leakage-free preprocessing
- [x] **Phase 3**: Lexical & domain feature engineering + 5 classical ML models trained & compared
- [ ] **Phase 4**: Deep learning (`CharCNN-BiLSTM`) and calibrated hybrid fusion (training script `ml/training/train_dl_and_fusion.py`)
- [x] **Phase 5**: SHAP and LIME explainability (`ml/explainability/explainer.py`)
- [x] **Phase 6**: FastAPI backend, JWT/RBAC, PDF reports, and MongoDB integration
- [x] **Phase 7**: React + Vite + TypeScript + Tailwind + Recharts SOC Dashboard
- [x] **Phase 8**: Threat intelligence integration (OpenPhish, Google Safe Browsing, VirusTotal)
- [x] **Phase 9**: Security (SSRF, DNS rebinding, risk engine) and integration test suite (`20 passed`)
- [x] **Phase 10**: Dockerfiles, Nginx, `docker-compose.yml`, and research/API documentation
