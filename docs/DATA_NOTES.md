# Data notes

## Password strength

There is no labeled CSV in `data/raw/` in this workspace. The training script defaults to a reproducible synthetic dataset. It generates strings from character sets, word combinations, keyboard walks, repeats, sequences and the offline examples in [`data/common_passwords.txt`](../data/common_passwords.txt).

The list contains alphabetized public examples written from memory. Case folding, leetspeak substitutions and removal of trailing digits and symbols let obvious variants match. A match adds a model feature and directly rates the password Weak. Training evaluation applies the same override as the app.

zxcvbn gives the synthetic training examples their labels. Scores 0–1 are Weak, 2 is Medium and 3–4 are Strong. zxcvbn agreement measures how well the classifier learned labels from that estimator. It is not independent evidence of password safety.

The separate `data/handlabeled_passwords.csv` contains 30 invented examples with proposed labels. The student still needs to review these labels. The script excludes those examples from training and validation.

A compatible CSV in `data/raw/` can supply labeled data when available. The script records the local source path in its metrics. Only use public examples or synthetic data in this project.

### Prepared external dataset (PWLDS)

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

`python -m training.train_detector` generates the **synthetic** datasets with Faker in memory. The measured run used 2,400 training sentences across 24 template families and 600 held-out sentences across 12 different families. The classifier uses word unigrams and bigrams with TF-IDF and multinomial Logistic Regression.

Codex drafted the 60 separately styled evaluation sentences in [`data/handwritten_detector_test.csv`](../data/handwritten_detector_test.csv). The student should review the sentences and their labels by hand. They include benign numbers and 17 High examples with no structured rule match.

The ablation compares rules alone, the classifier's top prediction and their confidence-gated combination. The drafted-set macro-F1 was 0.4707 for rules, 0.7835 for ML and 0.7519 for fusion. Fusion preserves rule priorities. Its confidence gate left some context disclosures at lower risk. [Full detector evaluation](metrics/detector_metrics.md)

### Experimental public benchmark (Gretel synthetic PII)

- **Dataset:** `gretelai/synthetic_pii_finance_multilingual` (English subset, synthetic financial documents, zero real personal data)
- **Source:** https://huggingface.co/datasets/gretelai/synthetic_pii_finance_multilingual
- **License:** Apache License 2.0 (`apache-2.0`)
- **Local storage (git-ignored):** `data/raw/gretel_pii/` (`1,200` train docs, `300` test docs) and `data/processed/pii_gretel_splits.jsonl` (`17,261` deduplicated prose snippets after removing `1,438` duplicates/near-duplicates: `11,011` train, `2,820` val, `3,430` test, split by `doc_id`, `seed=17`).
- **Span-to-risk mapping:** Financial/credential spans (`credit_card_number`, `credit_card_security_code`, `account_pin`, `api_key`, `password`, `ssn`, `passport_number`, `driver_license_number`, `iban`, `bban`, `bank_routing_number`, `swift_bic_code`) → `high`; personal contact/identity spans (`email`, `phone_number`, `street_address`, `date_of_birth`, `name`, `first_name`, `last_name`, `customer_id`, `employee_id`, `user_name`, `ipv4`, `ipv6`, `local_latlng`) → `medium`; non-PII (`no_pii`, `company`, `date`, `time`, `date_time`) → `low`.
- **Experimental vs. production:** Experimental model (`data/processed/experiments/detector_model_exp.joblib`) is saved separately and documented in [pii_metrics.md](metrics/pii_metrics.md). Production `ai/models/detector_model.joblib` and [detector_metrics.md](metrics/detector_metrics.md) remain unchanged.
