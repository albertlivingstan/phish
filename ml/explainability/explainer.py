"""SHAP and LIME explainability engine for PhishGuard AI."""

from __future__ import annotations

import logging
from typing import Any

import numpy as np
import pandas as pd
import shap
from lime.lime_tabular import LimeTabularExplainer

from ml.feature_extraction.lexical import LEXICAL_FEATURE_NAMES

logger = logging.getLogger("explainer")

FEATURE_DESCRIPTIONS: dict[str, str] = {
    "url_length": "Total URL character length",
    "domain_length": "Hostname character length",
    "num_subdomains": "Number of subdomain levels",
    "num_dots": "Total dot separators in URL",
    "num_hyphens": "Hyphen count in URL",
    "num_special_chars": "Special characters (@, ?, =, &, %, _, etc.)",
    "has_ip_address": "Raw IP address used instead of domain name",
    "suspicious_keyword_count": "Phishing-associated keywords (login, verify, bank, etc.)",
    "url_entropy": "Character randomness (Shannon entropy) of URL",
    "domain_entropy": "Character randomness (Shannon entropy) of domain",
    "path_length": "URL path length",
    "query_param_count": "Number of query string parameters",
    "is_https": "HTTPS transport scheme indicator",
    "is_punycode": "Internationalized punycode (xn--) domain indicator",
    "digit_ratio": "Proportion of numeric digits in URL",
    "letter_ratio": "Proportion of alphabetic characters in URL",
    "has_at_symbol": "Presence of '@' symbol in URL",
    "has_double_slash_in_path": "Unexpected '//' redirect pattern in URL path",
    "tld_length": "Top-level domain (TLD) length",
    "is_suspicious_tld": "Abuse-prone TLD indicator",
}


class PhishingExplainer:
    """Computes SHAP and LIME local explanations for a single URL prediction."""

    def __init__(self, ml_model: Any, background_df: pd.DataFrame, model_name: str) -> None:
        self.ml_model = ml_model
        self.model_name = model_name
        self.background_df = background_df[LEXICAL_FEATURE_NAMES].copy()

        # Initialize SHAP explainer appropriate for model family
        if model_name in ("xgboost", "lightgbm", "random_forest"):
            self.shap_explainer = shap.TreeExplainer(self.ml_model)
            self._shap_kind = "tree"
        else:
            bg_med = self.background_df.median().to_numpy().reshape(1, -1)
            self.shap_explainer = shap.KernelExplainer(
                lambda x: self.ml_model.predict_proba(pd.DataFrame(x, columns=LEXICAL_FEATURE_NAMES))[:, 1],
                bg_med,
            )
            self._shap_kind = "kernel"

        # Initialize LIME Tabular Explainer
        self.lime_explainer = LimeTabularExplainer(
            training_data=self.background_df.to_numpy(dtype=np.float64),
            feature_names=LEXICAL_FEATURE_NAMES,
            class_names=["Legitimate", "Phishing"],
            mode="classification",
            random_state=42,
        )

    def explain(self, feature_row: dict[str, float], hybrid_prob: float) -> dict[str, Any]:
        """Generate SHAP + LIME explanations and human-readable reasoning."""
        x_df = pd.DataFrame([feature_row], columns=LEXICAL_FEATURE_NAMES, dtype=np.float32)

        # 1. SHAP values
        shap_vals_raw = self.shap_explainer.shap_values(x_df)
        if isinstance(shap_vals_raw, list):
            # Binary classifiers may return [neg_class_shap, pos_class_shap]
            sv = np.asarray(shap_vals_raw[1] if len(shap_vals_raw) > 1 else shap_vals_raw[0]).reshape(-1)
        else:
            sv = np.asarray(shap_vals_raw)
            if sv.ndim == 3:
                sv = sv[0, :, 1]
            else:
                sv = sv.reshape(-1)

        expected_val = getattr(self.shap_explainer, "expected_value", 0.5)
        if isinstance(expected_val, (list, np.ndarray)):
            expected_val = float(expected_val[-1])
        else:
            expected_val = float(expected_val)

        shap_items = []
        for idx, fname in enumerate(LEXICAL_FEATURE_NAMES):
            val = float(feature_row[fname])
            impact = float(sv[idx])
            shap_items.append({
                "feature": fname,
                "description": FEATURE_DESCRIPTIONS.get(fname, fname),
                "value": round(val, 4),
                "shap_value": round(impact, 5),
                "direction": "phishing_risk" if impact > 0 else "legitimate_signal",
            })

        shap_sorted = sorted(shap_items, key=lambda d: abs(d["shap_value"]), reverse=True)

        # 2. LIME explanation
        def _predict_fn(arr: np.ndarray) -> np.ndarray:
            df_in = pd.DataFrame(arr, columns=LEXICAL_FEATURE_NAMES)
            return self.ml_model.predict_proba(df_in)

        lime_exp = self.lime_explainer.explain_instance(
            data_row=x_df.to_numpy(dtype=np.float64)[0],
            predict_fn=_predict_fn,
            num_features=8,
            num_samples=300,
        )
        lime_items = [
            {
                "rule": rule,
                "weight": round(float(weight), 5),
                "direction": "phishing_risk" if weight > 0 else "legitimate_signal",
            }
            for rule, weight in lime_exp.as_list()
        ]

        # 3. Human-readable summaries
        why_phishing = [
            f"{item['description']} (value={item['value']}, SHAP=+{item['shap_value']:.3f})"
            for item in shap_sorted
            if item["shap_value"] > 0.005
        ][:5]

        why_legitimate = [
            f"{item['description']} (value={item['value']}, SHAP={item['shap_value']:.3f})"
            for item in shap_sorted
            if item["shap_value"] < -0.005
        ][:5]

        # 4. Confidence & Limitations
        margin = abs(hybrid_prob - 0.5) * 2.0  # 0..1
        if margin >= 0.7:
            conf_label = "High"
        elif margin >= 0.35:
            conf_label = "Moderate"
        else:
            conf_label = "Low"

        limitations = [
            "Model confidence reflects statistical similarity to training distributions, not a deterministic guarantee.",
            "Compromised legitimate domains or newly registered clean URLs can exhibit benign lexical patterns.",
            "Missing WHOIS/DNS/SSL records are never treated as proof of malicious intent.",
        ]

        return {
            "shap": {
                "base_value": round(expected_val, 5),
                "top_features": shap_sorted[:10],
                "all_features": shap_sorted,
            },
            "lime": {
                "top_rules": lime_items,
            },
            "why_phishing": why_phishing,
            "why_legitimate": why_legitimate,
            "confidence": {
                "score": round(float(margin), 4),
                "level": conf_label,
            },
            "limitations": limitations,
        }
