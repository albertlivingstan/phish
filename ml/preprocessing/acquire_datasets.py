"""Dataset acquisition script for PhishGuard AI.

Downloads real publicly available phishing and legitimate URL datasets:
1. UCI PhiUSIIL Phishing URL Dataset (UCI ML Repository ID 967)
2. OpenPhish Community Feed (subject to usage terms)
3. PhishTank Verified Phishing URLs (with graceful fallback if rate-limited)
"""

from __future__ import annotations

import gzip
import io
import json
import logging
import zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("acquire_datasets")

RAW_DIR = Path(__file__).resolve().parents[1] / "datasets" / "raw"
UCI_PHI_URL = "https://archive.ics.uci.edu/static/public/967/phiusiil+phishing+url+dataset.zip"
OPENPHISH_URL = "https://openphish.com/feed.txt"
PHISHTANK_URL = "http://data.phishtank.com/data/online-valid.csv.gz"


def download_uci_phiusiil(out_dir: Path) -> dict[str, Any]:
    """Download and extract UCI PhiUSIIL Phishing URL Dataset."""
    target_csv = out_dir / "uci_phiusiil.csv"
    if target_csv.exists() and target_csv.stat().st_size > 1_000_000:
        logger.info("UCI PhiUSIIL already cached at %s", target_csv)
        return {"source": "UCI PhiUSIIL", "status": "cached", "path": str(target_csv)}

    logger.info("Downloading UCI PhiUSIIL Phishing URL Dataset from %s ...", UCI_PHI_URL)
    with httpx.Client(timeout=120.0, follow_redirects=True) as client:
        resp = client.get(UCI_PHI_URL)
        resp.raise_for_status()

    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        csv_names = [n for n in zf.namelist() if n.lower().endswith(".csv")]
        if not csv_names:
            raise RuntimeError("No CSV file found inside UCI PhiUSIIL archive.")
        with zf.open(csv_names[0]) as src, open(target_csv, "wb") as dst:
            dst.write(src.read())

    logger.info("Saved UCI PhiUSIIL to %s (%.2f MB)", target_csv, target_csv.stat().st_size / 1e6)
    return {"source": "UCI PhiUSIIL", "status": "downloaded", "path": str(target_csv)}


def download_openphish(out_dir: Path) -> dict[str, Any]:
    """Download OpenPhish community feed (active phishing URLs)."""
    target_txt = out_dir / "openphish_feed.txt"
    try:
        logger.info("Downloading OpenPhish community feed from %s ...", OPENPHISH_URL)
        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            resp = client.get(OPENPHISH_URL, headers={"User-Agent": "PhishGuardAI-Research/1.0"})
            resp.raise_for_status()
        lines = [ln.strip() for ln in resp.text.splitlines() if ln.strip().startswith(("http://", "https://"))]
        target_txt.write_text("\n".join(lines) + "\n", encoding="utf-8")
        logger.info("Saved %d OpenPhish URLs to %s", len(lines), target_txt)
        return {"source": "OpenPhish", "status": "downloaded", "count": len(lines), "path": str(target_txt)}
    except Exception as exc:
        logger.warning("OpenPhish download failed (%s). Falling back gracefully.", exc)
        return {"source": "OpenPhish", "status": "unavailable", "error": str(exc)}


def download_phishtank(out_dir: Path) -> dict[str, Any]:
    """Attempt PhishTank community CSV download with graceful fallback on rate-limit."""
    target_csv = out_dir / "phishtank_online.csv"
    try:
        logger.info("Attempting PhishTank verified feed from %s ...", PHISHTANK_URL)
        with httpx.Client(timeout=45.0, follow_redirects=True) as client:
            resp = client.get(PHISHTANK_URL, headers={"User-Agent": "phishtank/phishguard-research"})
            resp.raise_for_status()
        raw_bytes = gzip.decompress(resp.content) if resp.content[:2] == b"\x1f\x8b" else resp.content
        target_csv.write_bytes(raw_bytes)
        df = pd.read_csv(target_csv, usecols=["url"], nrows=50000)
        logger.info("Saved PhishTank feed (%d+ rows) to %s", len(df), target_csv)
        return {"source": "PhishTank", "status": "downloaded", "path": str(target_csv)}
    except Exception as exc:
        logger.warning("PhishTank feed unavailable/rate-limited (%s). Proceeding with UCI + OpenPhish.", exc)
        return {"source": "PhishTank", "status": "unavailable", "error": str(exc)}


def main() -> None:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    manifest = {
        "acquired_at": datetime.now(timezone.utc).isoformat(),
        "sources": [
            download_uci_phiusiil(RAW_DIR),
            download_openphish(RAW_DIR),
            download_phishtank(RAW_DIR),
        ],
    }
    manifest_path = RAW_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    logger.info("Acquisition manifest written to %s", manifest_path)


if __name__ == "__main__":
    main()
