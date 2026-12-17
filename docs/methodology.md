# PhishGuard AI — Research Methodology

## Research Contributions Evaluated
1. **Hybrid URL Intelligence**: Combining lexical URL features, domain/network signals, and character-level deep representations.
2. **Validation-Tuned Probability Fusion**: Calibrated meta-learning combining the top classical ML model and the PyTorch Char-DL model.
3. **Explainable Phishing Detection**: Dual SHAP (Tree/Linear/Kernel) and LIME local explanations with human-readable risk/legitimacy attribution and explicit uncertainty/limitations.
4. **Evidence-Aware Risk Scoring**: Decoupling statistical model probability from external Threat Intelligence matches and static HTML rule indicators, including an `Unknown / Insufficient Evidence` state.
5. **Robustness Evaluation**: Testing generalization on previously unseen domains and temporally separated data.

## Experimental Protocol
- All models are evaluated on identical held-out test splits after validation-set hyperparameter/calibration tuning.
- Metrics: Accuracy, Precision, Recall (prioritized for phishing detection), F1-score, ROC-AUC, PR-AUC, False Positive Rate (FPR), False Negative Rate (FNR), and per-sample inference latency (ms).
- Ablation study compares: Lexical-only ML, Char-DL-only, Lexical+Domain ML, and Hybrid Fusion.
