"""Hybrid ML + Deep Learning inference & XAI wrapper for FastAPI."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd
import torch

from ml.explainability.explainer import PhishingExplainer
from ml.feature_extraction.lexical import LEXICAL_FEATURE_NAMES, extract_lexical_features
from ml.training.char_cnn import CharCNNBiLSTM, encode_urls
from ml.training.train_dl_and_fusion import build_fusion_features

logger = logging.getLogger("hybrid_predictor")


class HybridPredictorService:
    """Loads trained ML, CharCNN-BiLSTM, Fusion meta-model, and SHAP/LIME explainer."""

    def __init__(self, models_dir: Path) -> None:
        self.models_dir = models_dir
        self.loaded = False
        self.best_ml_name: str = ""
        self.ml_model: Any = None
        self.dl_model: Optional[CharCNNBiLSTM] = None
        self.fusion_model: Any = None
        self.explainer: Optional[PhishingExplainer] = None

    def load(self) -> None:
        meta_path = self.models_dir / "best_classical_meta.json"
        dl_path = self.models_dir / "char_cnn_bilstm.pt"
        fusion_path = self.models_dir / "hybrid_fusion.joblib"
        bg_path = self.models_dir / "shap_background.parquet"

        if not (meta_path.exists() and dl_path.exists() and fusion_path.exists()):
            logger.warning("Trained model artifacts not found in %s. Run training pipeline first.", self.models_dir)
            self.loaded = False
            return

        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        self.best_ml_name = meta["best_model"]
        self.ml_model = joblib.load(self.models_dir / f"{self.best_ml_name}.joblib")

        dl = CharCNNBiLSTM()
        dl.load_state_dict(torch.load(dl_path, map_location=torch.device("cpu"), weights_only=True))
        dl.eval()
        self.dl_model = dl

        self.fusion_model = joblib.load(fusion_path)

        if bg_path.exists():
            bg_df = pd.read_parquet(bg_path)
            self.explainer = PhishingExplainer(self.ml_model, bg_df, self.best_ml_name)

        self.loaded = True
        logger.info("HybridPredictorService loaded (classical=%s + CharCNN-BiLSTM + Fusion)", self.best_ml_name)

    def predict(self, url: str, include_explanations: bool = True) -> dict[str, Any]:
        if not self.loaded:
            raise RuntimeError("ML models are not loaded. Run training scripts first.")

        lex_dict = extract_lexical_features(url)
        x_lex = pd.DataFrame([lex_dict], columns=LEXICAL_FEATURE_NAMES, dtype=np.float32)

        ml_prob = float(self.ml_model.predict_proba(x_lex)[0, 1])

        tokens = encode_urls([url])
        with torch.no_grad():
            dl_prob = float(torch.sigmoid(self.dl_model(tokens))[0].item())

        fusion_in = build_fusion_features(np.array([ml_prob]), np.array([dl_prob]))
        hybrid_prob = float(self.fusion_model.predict_proba(fusion_in)[0, 1])

        explanations = None
        if include_explanations and self.explainer is not None:
            explanations = self.explainer.explain(lex_dict, hybrid_prob)

        return {
            "lexical_features": lex_dict,
            "ml_probability": round(ml_prob, 4),
            "dl_probability": round(dl_prob, 4),
            "hybrid_probability": round(hybrid_prob, 4),
            "classical_model_name": self.best_ml_name,
            "explanations": explanations,
        }
