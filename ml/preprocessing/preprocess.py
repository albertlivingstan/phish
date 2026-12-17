"""Reproducible preprocessing, deduplication, and leakage-free splitting pipeline."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import numpy as np
import pandas as pd
import tldextract
from sklearn.model_selection import GroupShuffleSplit, StratifiedShuffleSplit

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("preprocess")

BASE_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = BASE_DIR / "datasets" / "raw"
PROC_DIR = BASE_DIR / "datasets" / "processed"
METRICS_DIR = BASE_DIR.parent / "research" / "metrics"


def canonicalize_url(url: str) -> str:
    """Normalize URL string while preserving structure."""
    if not isinstance(url, str):
        return ""
    u = url.strip()
    if not u:
        return ""
    if not u.startswith(("http://", "https://")):
        u = "http://" + u
    try:
        parsed = urlparse(u)
        scheme = parsed.scheme.lower()
        netloc = parsed.netloc.lower()
        path = parsed.path or "/"
        query = f"?{parsed.query}" if parsed.query else ""
        return f"{scheme}://{netloc}{path}{query}"
    except Exception:
        return u


_TLD_EXTRACT = tldextract.TLDExtract(suffix_list_urls=())


def extract_registered_domain(url: str) -> str:
    """Extract registered domain (eTLD+1) for domain-grouped splitting."""
    ext = _TLD_EXTRACT(url)
    if ext.domain and ext.suffix:
        return f"{ext.domain}.{ext.suffix}".lower()
    return urlparse(url).netloc.lower() or "unknown"


def load_raw_datasets() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Load UCI PhiUSIIL (main corpus) and OpenPhish (temporal holdout)."""
    uci_path = RAW_DIR / "uci_phiusiil.csv"
    if not uci_path.exists():
        raise FileNotFoundError(f"Missing {uci_path}. Run acquire_datasets.py first.")

    df_uci = pd.read_csv(uci_path)
    # In UCI PhiUSIIL: label == 1 is legitimate, label == 0 is phishing.
    # We standardize to: label == 1 -> Phishing, label == 0 -> Legitimate.
    if "URL" not in df_uci.columns or "label" not in df_uci.columns:
        raise ValueError(f"Unexpected UCI PhiUSIIL columns: {list(df_uci.columns[:10])}")

    df_main = pd.DataFrame({
        "url": df_uci["URL"].astype(str),
        "label": (1 - df_uci["label"].astype(int)),  # 1 = Phishing, 0 = Legitimate
        "source": "uci_phiusiil",
    })

    # Optional PhishTank merge if available
    pt_path = RAW_DIR / "phishtank_online.csv"
    if pt_path.exists():
        try:
            df_pt = pd.read_csv(pt_path, usecols=["url"])
            df_pt = pd.DataFrame({
                "url": df_pt["url"].astype(str),
                "label": 1,
                "source": "phishtank",
            })
            df_main = pd.concat([df_main, df_pt], ignore_index=True)
        except Exception as exc:
            logger.warning("Skipping PhishTank merge: %s", exc)

    # Temporal holdout from OpenPhish live feed (all phishing = 1)
    op_path = RAW_DIR / "openphish_feed.txt"
    df_temporal = pd.DataFrame(columns=["url", "label", "source"])
    if op_path.exists():
        urls = [ln.strip() for ln in op_path.read_text(encoding="utf-8").splitlines() if ln.strip()]
        if urls:
            df_temporal = pd.DataFrame({
                "url": urls,
                "label": 1,
                "source": "openphish_temporal",
            })

    return df_main, df_temporal


def preprocess_and_split(max_samples: int = 40000, seed: int = 42) -> dict[str, Any]:
    """Clean, deduplicate, and create train/val/test + unseen-domain + temporal splits."""
    PROC_DIR.mkdir(parents=True, exist_ok=True)
    METRICS_DIR.mkdir(parents=True, exist_ok=True)

    df_raw, df_temporal_raw = load_raw_datasets()
    initial_count = len(df_raw)
    missing_urls = int(df_raw["url"].isna().sum())

    df_raw["url"] = df_raw["url"].map(canonicalize_url)
    df_raw = df_raw[df_raw["url"].str.len() >= 10].copy()
    after_valid = len(df_raw)

    # Remove exact duplicate URLs to prevent train/test leakage
    df_raw = df_raw.drop_duplicates(subset=["url"]).reset_index(drop=True)
    after_dedup = len(df_raw)

    # Stratified subsample for reproducible training speed while preserving class ratio
    if max_samples and len(df_raw) > max_samples:
        sss = StratifiedShuffleSplit(n_splits=1, train_size=max_samples, random_state=seed)
        idx, _ = next(sss.split(df_raw, df_raw["label"]))
        df = df_raw.iloc[idx].reset_index(drop=True)
    else:
        df = df_raw

    df["reg_domain"] = df["url"].map(extract_registered_domain)

    # Domain-grouped split (70% train, 15% val, 15% test) so no domain appears in both train & test
    gss1 = GroupShuffleSplit(n_splits=1, test_size=0.30, random_state=seed)
    train_idx, temp_idx = next(gss1.split(df, df["label"], groups=df["reg_domain"]))
    df_train = df.iloc[train_idx].reset_index(drop=True)
    df_temp = df.iloc[temp_idx].reset_index(drop=True)

    gss2 = GroupShuffleSplit(n_splits=1, test_size=0.50, random_state=seed)
    val_idx, test_idx = next(gss2.split(df_temp, df_temp["label"], groups=df_temp["reg_domain"]))
    df_val = df_temp.iloc[val_idx].reset_index(drop=True)
    df_test = df_temp.iloc[test_idx].reset_index(drop=True)

    # Verify zero domain overlap between train and test
    train_domains = set(df_train["reg_domain"])
    test_domains = set(df_test["reg_domain"])
    overlap = len(train_domains & test_domains)
    assert overlap == 0, f"Domain leakage detected: {overlap} overlapping domains!"

    # Prepare temporal holdout (OpenPhish phishing + unseen legitimate sample from test)
    if not df_temporal_raw.empty:
        df_temporal_raw["url"] = df_temporal_raw["url"].map(canonicalize_url)
        df_temporal_raw = df_temporal_raw[~df_temporal_raw["url"].isin(set(df_train["url"]))].drop_duplicates("url")
        df_temporal_raw["reg_domain"] = df_temporal_raw["url"].map(extract_registered_domain)
        legit_sample = df_test[df_test["label"] == 0].sample(
            n=min(len(df_temporal_raw), len(df_test[df_test["label"] == 0])),
            random_state=seed,
        )
        df_temporal = pd.concat([df_temporal_raw, legit_sample], ignore_index=True)
    else:
        df_temporal = df_test.copy()

    df_train.to_parquet(PROC_DIR / "train.parquet", index=False)
    df_val.to_parquet(PROC_DIR / "val.parquet", index=False)
    df_test.to_parquet(PROC_DIR / "test.parquet", index=False)
    df_temporal.to_parquet(PROC_DIR / "temporal_test.parquet", index=False)

    stats = {
        "initial_raw_rows": initial_count,
        "missing_urls": missing_urls,
        "valid_url_rows": after_valid,
        "deduplicated_rows": after_dedup,
        "duplicates_removed": after_valid - after_dedup,
        "sampled_dataset_rows": len(df),
        "unique_registered_domains": int(df["reg_domain"].nunique()),
        "train_test_domain_overlap": overlap,
        "splits": {
            "train": {
                "total": len(df_train),
                "phishing": int((df_train["label"] == 1).sum()),
                "legitimate": int((df_train["label"] == 0).sum()),
            },
            "val": {
                "total": len(df_val),
                "phishing": int((df_val["label"] == 1).sum()),
                "legitimate": int((df_val["label"] == 0).sum()),
            },
            "test_unseen_domains": {
                "total": len(df_test),
                "phishing": int((df_test["label"] == 1).sum()),
                "legitimate": int((df_test["label"] == 0).sum()),
            },
            "temporal_holdout": {
                "total": len(df_temporal),
                "phishing": int((df_temporal["label"] == 1).sum()),
                "legitimate": int((df_temporal["label"] == 0).sum()),
            },
        },
    }
    (METRICS_DIR / "dataset_stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    logger.info("Preprocessing complete. Stats:\n%s", json.dumps(stats, indent=2))
    return stats


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-samples", type=int, default=40000)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    preprocess_and_split(max_samples=args.max_samples, seed=args.seed)
