# Data notes

## Password strength

The production password classifier (`ai/models/password_model.joblib`) is trained on a prepared 100,000-row stratified sample of the published **PWLDS v1.2** synthetic dataset (`training/prepare_pwlds.py` → `data/processed/pwlds_sample_100k.csv`, git-ignored). It uses 16 structural features (`ai/password_features.py:extended_characteristics`) with `HistGradientBoostingClassifier`.

The offline list in [`data/common_passwords.txt`](../data/common_passwords.txt) contains alphabetized public examples written from memory. Case folding, leetspeak substitutions and removal of trailing digits and symbols let obvious variants match. A match adds a model feature and directly rates the password Weak before invoking the model. Training evaluation applies the same override as the app.

`zxcvbn` agreement on the held-out PWLDS split is reported as a heuristic comparison only, not independent ground truth.

The separate `data/handlabeled_passwords.csv` contains 30 invented examples with proposed labels. The student still needs to review these labels. Both preparation and training exclude those examples (including normalized variants) from training and validation.

### Published training dataset (PWLDS v1.2 — promoted to production)

- **Dataset Title:** Password Weakness and Level Dataset (PWLDS), v1.2
- **Author / Publisher:** Infinitode Pty Ltd (2024)
- **Source:** https://github.com/Infinitode/PWLDS (5 per-class CSV files; `pwlds_full.csv` excluded to avoid duplication)
- **License:** Creative Commons Attribution 4.0 International (CC BY 4.0) — https://creativecommons.org/licenses/by/4.0/
- **Attribution:** *Dataset Title: Password Weakness and Level Dataset (PWLDS), Author: Infinitode Pty Ltd, Date: 2024, Source: https://github.com/Infinitode/PWLDS, License: CC BY 4.0.*
- **Local storage (git-ignored):** `data/raw/pwlds/` (raw CSVs) and `data/processed/pwlds_sample_100k.csv` (100,000-row stratified sample, seed `42`, `20,000` per original class `0–4`).
- **Five-to-three-class mapping:** `0` (`very_weak`) and `1` (`weak`) → `weak` (40,000 rows); `2` (`average`) → `medium` (20,000 rows); `3` (`strong`) and `4` (`very_strong`) → `strong` (40,000 rows). Both `strength` and `original_strength_level` are preserved.
- **Cleaning & leakage prevention:** From `15,001,121` raw rows, `3,020,486` exact duplicates, `1,451,277` case-folded duplicates, and `3` overlaps with `data/handlabeled_passwords.csv` were removed (`0` malformed/missing/invalid rows), leaving `10,529,355` clean records before sampling. `training/train_password.py` splits with `StratifiedGroupKFold` (60/20/20) grouped by case-folded leetspeak-normalized form so variants cannot cross splits.
- **Synthetic data limitations:** PWLDS is synthetically generated (no real user passwords). Class `4` uses Python's `secrets` module, while classes `0–3` use unpublished predefined rules with heavy English-word bias in `0–1`. Because generator rules are unpublished, exact boundary criteria are unverified and classifiers can learn synthetic generator artifacts.
- **Verified raw file sizes and SHA-256 checksums:**
  - `pwlds_very_weak.csv` (class `0`): `22,306,380` bytes · `bde9dd405158d2f60dc37cdfef9b97c6ded7ac447e485bc4de2ab7e0ade76271`
  - `pwlds_weak.csv` (class `1`): `42,186,847` bytes · `86751b951447fc2ce6fd069966039ea2354085bf2728a8363d241042904ae492`
  - `pwlds_average.csv` (class `2`): `42,298,633` bytes · `527414b3911a31dc8e6b44887f93561e32ee5324031d337165ae293d4a592f02`
  - `pwlds_strong.csv` (class `3`): `42,667,144` bytes · `d6a10470c739bde1b309cd6b211e625282b35e55354683da821a070032b3f4da`
  - `pwlds_very_strong.csv` (class `4`): `84,167,188` bytes · `00fdd154f33d4829e78e3f02393812144731c41ffac014c945f0a13d8650a1ba`

## Sensitive-data detector

`python -m training.train_detector` trains the production detector (`ai/models/detector_model.joblib`) on a combined **synthetic** training pool: balanced English snippets from **Gretel synthetic PII finance** (`training/fetch_gretel_local.py` + `training/prepare_pii_dataset.py` → `data/processed/pii_gretel_splits.jsonl`, git-ignored) plus 2,400 local Faker sentences across 24 template families (`TRAIN_FAMILIES`). The classifier combines word `(1,2)` TF-IDF, character `char_wb (3,5)` TF-IDF, and 9 contextual features (`ai/detector_features.py:contextual_features`) with `SGDClassifier(loss="log_loss", class_weight="balanced")`.

Codex drafted the 60 separately styled evaluation sentences in [`data/handwritten_detector_test.csv`](../data/handwritten_detector_test.csv). The student should review the sentences and their labels by hand. They include benign numbers and 17 High examples with no structured rule match.

The ablation compares rules alone, the classifier's top prediction and their confidence-gated combination (threshold `0.60`). Fusion preserves rule priorities. See [Full detector evaluation](metrics/detector_metrics.md).

### Published training dataset (Gretel synthetic PII — promoted to production)

- **Dataset:** `gretelai/synthetic_pii_finance_multilingual` (English subset, synthetic financial documents, zero real personal data)
- **Source:** https://huggingface.co/datasets/gretelai/synthetic_pii_finance_multilingual
- **License:** Apache License 2.0 (`apache-2.0`)
- **Local storage (git-ignored):** `data/raw/gretel_pii/` (`1,200` train docs, `300` test docs sampled with `seed=17`) and `data/processed/pii_gretel_splits.jsonl` (deduplicated prose snippets split by `doc_id`, `seed=17`: `11,355` train, `2,957` val, `3,522` test after removing `1,411` duplicates/near-duplicates).
- **Span-to-risk mapping:** Financial/credential spans (`credit_card_number`, `credit_card_security_code`, `account_pin`, `api_key`, `password`, `ssn`, `passport_number`, `driver_license_number`, `iban`, `bban`, `bank_routing_number`, `swift_bic_code`) → `high`; personal contact/identity spans (`email`, `phone_number`, `street_address`, `date_of_birth`, `name`, `first_name`, `last_name`, `customer_id`, `employee_id`, `user_name`, `ipv4`, `ipv6`, `local_latlng`) → `medium`; non-PII (`no_pii`, `company`, `date`, `time`, `date_time`) → `low`.
- **Production status:** Promoted into `ai/models/detector_model.joblib` with verified SHA-256 in `ai/models/MANIFEST.json` and training library versions in `ai/models/TRAINING_INFO.json`; full measurements are recorded in [detector_metrics.md](metrics/detector_metrics.md).
