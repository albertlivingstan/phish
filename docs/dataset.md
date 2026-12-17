# PhishGuard AI — Dataset & Preprocessing Documentation

## Datasets Used
1. **UCI PhiUSIIL Phishing URL Dataset**: Peer-reviewed phishing & legitimate URL dataset with rich URL structure.
2. **OpenPhish Community Feed**: Verified active phishing URLs (subject to OpenPhish community feed usage terms).
3. **PhishTank Verified Phishing URLs**: Community-verified phishing URLs (when accessible; graceful fallback if rate-limited/unavailable).
4. **Legitimate Reference Corpus**: Verified benign domains/URLs from UCI PhiUSIIL legitimate class and Tranco/public top-domain benign URLs.

## Preprocessing Pipeline (`ml/preprocessing/`)
- URL canonicalization & whitespace/control-character stripping.
- Exact & normalized duplicate URL removal to prevent train/test leakage.
- Domain-grouped and stratified splitting (`70%` train, `15%` validation, `15%` test) + **unseen-domain** and **temporal** evaluation splits.
- Missing-value analysis & class distribution logging.
- Class imbalance handling via class-weighted loss / `scale_pos_weight` (applied strictly inside training folds).
