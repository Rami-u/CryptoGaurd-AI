# CryptoGuard AI — AI Model Improvement Plan (`AI-01`)

**Status:** Diagnostic & Experimental Design Only (no code modified, no models trained, production artifacts untouched).

---

## 1. Model 1 — Password Strength Classification Diagnostics

### Inspected Files & Artifacts
- `ai/password_model.py`, `ai/password_features.py`, `training/train_password.py`, `docs/metrics/password_metrics.md`
- Production artifact: `ai/models/password_model.joblib` (`RandomForestClassifier`, `1,493,821` bytes)
- Experimental artifact: `data/processed/experiments/password_model_pwlds.joblib` (`RandomForestClassifier`, `21,427,768` bytes)
- Datasets: `data/processed/pwlds_sample_100k.csv` (`100,000` rows), `data/handlabeled_passwords.csv` (`30` unreviewed rows), `data/common_passwords.txt` (`~415` entries)

### Diagnostic Findings
1. **Why all 10 `medium` examples in `handlabeled_passwords.csv` were misclassified as `strong`:**
   - **Label inconsistency in `handlabeled_passwords.csv`:** 8 of 10 `medium` items (`HL-12`–`HL-17`, `HL-19`, `HL-20`) are lengths `9–14` with `3–4` character classes and Shannon entropy `3.02–3.55` (scored `3–4` = `strong` by `zxcvbn`). Only `HL-11` and `HL-18` are `zxcvbn = 2` (`medium`).
   - **PWLDS distribution mismatch & 2:1:2 class ratio:** In PWLDS, `Orig 2 (average → medium)` averages `2.52` char classes and `0.97` symbols, whereas `Orig 3 (strong)` averages `2.99` char classes and `1.73` symbols. `HL-11`–`HL-20` average `3.6` char classes and `1–2` symbols, placing them squarely in PWLDS's `Orig 3 (strong)` feature space, amplified by `40% strong / 20% medium / 40% weak` sampling.
2. **Is the 5-to-3 class mapping (`0,1→weak`, `2→medium`, `3,4→strong`) appropriate?**
   - Conceptually sound for ordinal risk, **but** sampling `20,000` per original class creates a `2:1:2` (`40% / 20% / 40%`) skew that under-represents `medium` and over-weights `secrets`-generated random `class 4` strings (`100%` separable).
3. **Are the labels reliable?**
   - **PWLDS:** Synthetic with unpublished rule boundaries for `0–3` and `secrets` for `4` (`zxcvbn` agreement on test set is `0.5998` — heuristic agreement, not ground truth).
   - **`handlabeled_passwords.csv`:** Explicitly unreviewed; requires human rubric review before any threshold/model decisions.
4. **Are numeric + char 1–3 n-gram features sufficient?**
   - **No — char n-grams cause generator overfitting:** In `password_model_pwlds.joblib`, `53.41%` of Random Forest importance comes from char 1–3 n-grams (`ngram:a = 0.0303`, `ngram:c = 0.0187`, `ngram:ac = 0.0165`) and only `46.59%` from structural features (`symbols = 0.1030`, `length = 0.0684`, `char_classes = 0.0566`, `entropy = 0.0550`). The model memorizes PWLDS's English-word n-grams (`fit_macro_f1 = 1.0000`) rather than password guessability.
   - Missing structural features: **token/word-count**, **transition counts** (letter↔digit↔symbol switches), **longest consecutive char-class run**, **keyboard-walk length**, and **dictionary-word/date-pattern ratio**.
5. **Per-class metrics & confusion matrices (held-out PWLDS test, `n=20,002`):**
   - **Production Baseline** (on 515 synthetic rows): Acc `0.9573`, Macro-F1 `0.9069` (`weak F1: 0.9696`, `medium F1: 0.7778`, `strong F1: 0.9733`).
   - **Experimental PWLDS** (`n=20,002`): Acc `0.9806`, Macro-F1 `0.9773` (`weak: P=0.9979 R=0.9926 F1=0.9952`, `medium: P=0.9498 R=0.9722 F1=0.9608`, `strong: P=0.9791 R=0.9728 F1=0.9759`); CM `[[7909, 1, 58], [2, 3876, 109], [15, 204, 7828]]`.
6. **Model families to compare:**
   - **Logistic Regression** (fast baseline, calibrated probabilities, low artifact size)
   - **Linear SVM (`CalibratedClassifierCV(LinearSVC)`)** (strong linear margin on sparse char n-grams + scaled numeric features; needs calibration for `predict_proba`)
   - **Random Forest (depth/leaf-regularized)** (reduces `1.0000` train memorization and shrinks `20.44 MB` artifact)
   - **Gradient Boosting (`HistGradientBoostingClassifier` on structural features only)** (ideal for tabular structural features; avoids dense 2,000-dim n-gram memory blowup)

---

## 2. Model 2 — PII Detection Diagnostics

### Inspected Files & Artifacts
- `ai/detector.py`, `training/train_detector.py`, `training/prepare_pii_dataset.py`, `training/train_detector_exp.py`, `docs/metrics/detector_metrics.md`, `docs/metrics/pii_metrics.md`
- Production artifact: `ai/models/detector_model.joblib` (`40,115` bytes)
- Experimental artifact: `data/processed/experiments/detector_model_exp.joblib` (`683,852` bytes)

### Diagnostic Findings
1. **Why are names poorly detected (`0/8` on `eval80`, `0.6214` recall on Gretel Test)?**
   - `analyze_rules()` has no person-name NER rule (correctly, as regex cannot detect names).
   - In Gretel `train`, names appear inside long formal legal/financial clauses (`"Party A..."`). Short standalone sentences with fictional/Arabic names (`"Lina Haddad submitted the form"`) lack those surrounding financial n-grams.
2. **Why are `account_id` and `employee_id` missed (`3/10` and `3/10` on `eval80`, `0/5` `employee_id` on Gretel Test)?**
   - Gretel `train` (`11,011` snippets) has severe category scarcity: **`employee_id: 10`**, **`account_pin: 9`**, **`customer_id: 6`**, **`iban: 11`**, **`bban: 10`**, **`password: 11`**.
   - Synthetic tokens like `ACCT-TEST-84721` and `EMP-DEMO-1042` never appear in Gretel or Faker training data and have no regex rule.
3. **Why are US/UK phone formats (`+1 202-555-0147`, `(202) 555-0126`, `+44 20 7946 0958`) missed?**
   - `ai/detector.py` phone regex (`(?<![0-9])(?:\+20 ?|0)1[0125][0-9]{8}(?![0-9])`) intentionally matches **Egyptian mobile numbers only** (per Spec §5.1). International phone formats fall back to ML, which only saw `72` Gretel phone snippets.
4. **What causes the production model's weak Gretel Macro-F1 (`0.4858` Fused / `0.3732` ML)?**
   - Production `detector_model.joblib` was trained solely on `2,400` short Faker templates (24 families). It fails to generalize to multi-clause financial prose (`Gretel Test` `n=3,430`), misclassifying benign business text as `medium`/`high` (`no_pii` recall `0.8763` vs `0.9558` experimental).
5. **Are rules and ML complementary or duplicating?**
   - **Complementary on context, duplicating on structured tokens:** Rules achieve `100%` precision on Luhn cards, National IDs, PEM keys, AWS keys, emails, and Egyptian phones, but `0%` on contextual disclosures (`17` High drafted examples missed by rules). However, ML wastes capacity re-learning emails/cards instead of focusing on contextual cues (`pin`, `password`, `address`, `name`, `account`).
6. **Is the `0.60` confidence threshold justified?**
   - **Partially, but uncalibrated:** On `eval80`, `0.60` suppressed `14` valid PII predictions (`0.50–0.59`, including all `4` missed `street_address` rows) while preventing `0` `no_pii` false positives. On `Drafted Review`, `0.60` dropped ML Macro-F1 from `0.8657` (`argmax`) to `0.8084` (`fused`). Threshold selection should be **calibrated on validation Macro-F1 and False-Positive Rate (`no_pii` FPR ≤ 5%)**, not guessed or lowered blindly to inflate recall.
7. **Categories with insufficient training examples (`< 50` in Gretel train):**
   - `customer_id (6)`, `account_pin (9)`, `date_of_birth (9)`, `employee_id (10)`, `bban (10)`, `ipv4 (10)`, `local_latlng (10)`, `password (11)`, `iban (11)`, `ssn (12)`, `user_name (12)`, `driver_license_number (13)`, `credit_card_security_code (16)`, `bank_routing_number (17)`, `last_name (17)`, `api_key (18)`, `ipv6 (18)`, `credit_card_number (19)`, `passport_number (21)`, `swift_bic_code (22)`, `first_name (28)`.
8. **Are train/val/test splits leakage-free?**
   - **Verified leakage-free:** `0` `doc_id` overlap and `0` normalized-text overlap across Gretel `train`/`val`/`test`, `0` family overlap in Faker `TRAIN_FAMILIES`/`TEST_FAMILIES`, and `0` overlap with `handwritten_detector_test.csv`.

---

## 3. Detailed Experiment Design

### Password Experiments (Isolated under `data/processed/experiments/pw_v2/`)

| Exp ID | Hypothesis | Dataset | Features | Model | Validation & Metrics | Expected Benefit & Risks |
| --- | --- | --- | --- | --- | --- | --- |
| **PW-EXP-1** | Balancing PWLDS classes `1:1:1` (`weak/medium/strong`) + structural features without char n-grams eliminates generator n-gram memorization and reduces artifact size. | PWLDS `100k` downsampled to `20k/20k/20k` (`60k` total), `StratifiedGroupKFold` | `characteristics()` + transition count, max class-run, digit/letter ratio (no char n-grams) | Compare `LogReg`, `Calibrated LinearSVC`, `RF (max_depth=16)`, `HistGB` | Val Macro-F1 (`60/20/20`); report Test Acc, Macro-F1, per-class P/R/F1, CM, size | **Benefit:** `< 2 MB` artifact, no n-gram overfitting. **Risk:** Slightly lower in-distribution PWLDS F1 (`~0.93–0.96`). |
| **PW-EXP-2** | Depth-regularized RF (`max_depth=18, min_samples_leaf=5`) with pruned char n-grams (`max_features=500, min_df=5`) balances structural generalization and pattern detection. | Same `60k` balanced PWLDS (`1:1:1`) | Pruned char `(1,3)` n-grams + extended structural features | `RandomForest` vs `Calibrated LinearSVC` vs `LogReg` | Val Macro-F1; separate check on **human-reviewed** `handlabeled_passwords.csv` | **Benefit:** Reduces `fit_macro_f1` `1.0000` memorization and shrinks `.joblib` from `20.44 MB` to `< 5 MB`. **Risk:** Still inherits PWLDS `0–3` rule biases. |

### PII Detector Experiments (Isolated under `data/processed/experiments/pii_v2/`)

| Exp ID | Hypothesis | Dataset | Features | Model | Validation & Metrics | Expected Benefit & Risks |
| --- | --- | --- | --- | --- | --- | --- |
| **PII-EXP-1** | Adding contextual structural features (digit count, uppercase-token/ID pattern count, keyword-proximity flags, length) + Word/Char TF-IDF improves detection of `account_id`, `employee_id`, `pin`, and `street_address`. | Gretel `train` (oversample rare `high` categories or sample balanced) + Faker `TRAIN_FAMILIES` | `FeatureUnion`: Word `(1,2)` + Char-wb `(3,5)` + compact regex-free contextual stats | `LogReg (C tuned on val)` vs `Calibrated LinearSVC` vs `SGDClassifier(log_loss)` | Gretel `val` (`n=2,820`) Macro-F1; evaluate once on Gretel Test, Faker Test, Drafted (`60`), and `eval80` | **Benefit:** Higher recall on `account_pin`, `employee_id`, `street_address` without rule duplication. **Risk:** Possible slight increase in `no_pii` FP if ID patterns are too broad. |
| **PII-EXP-2** | Calibrating fusion threshold (`0.45–0.60` grid) on `g_val` subject to `no_pii FPR <= 0.05` recovers suppressed `medium`/`high` detections without inflating false positives. | Same frozen `PII-EXP-1` winner evaluated on `g_val` | `predict_proba` + `analyze_rules` | Threshold sweep on `g_val` only | `g_val` Macro-F1 + `no_pii` FPR; single test run on held-out sets | **Benefit:** Fixes `0.60` suppression of valid `0.50–0.59` predictions. **Risk:** Must verify FPR stays `<= 5%` on benign business prose. |
| **PII-EXP-3** | Supplementing `analyze_rules` (optional future PR) with international E.164 phone patterns (`+1`, `+44`) resolves `9/10` `eval80` phone misses cleanly. | Verified via unit tests + `eval80` | Regex rule check (outside ML) | Deterministic rule | Exact span match & `no_pii` FP check | **Benefit:** Immediate `100%` precision on international phones. **Risk:** Must avoid matching dates/version numbers. |

---

## 4. Data Integrity Rules (Enforced Across All Experiments)
1. **Model selection strictly on validation (`val`) Macro-F1** — `test`, `handlabeled_passwords.csv`, `handwritten_detector_test.csv`, and `eval80` are never used for tuning.
2. **`zxcvbn` agreement** is reported strictly as heuristic comparison, never ground truth.
3. **`eval80` (`pii_ai_generated_evaluation_80.xlsx`) and `handwritten_detector_test.csv`** are labeled as AI-generated/drafted synthetic sets, never human validation.
4. **Production models (`ai/models/*.joblib`, `MANIFEST.json`) and existing experimental artifacts (`password_model_pwlds.joblib`, `detector_model_exp.joblib`)** remain untouched; new runs write to `data/processed/experiments/pw_v2/` and `pii_v2/`.

---

## 5. Prioritized Experiment Roadmap

| Priority | Experiment / Action | Target Files (New Isolated Scripts) | Expected Outcome |
| --- | --- | --- | --- |
| **P0** | Human review of `handlabeled_passwords.csv` (30) & completion of `pii_human_evaluation_template.csv` (80) | `data/handlabeled_passwords.csv`, `data/templates/pii_human_evaluation_template.csv` | Reliable human ground truth before any production promotion |
| **P1** | Run **PW-EXP-1 & PW-EXP-2** (1:1:1 balanced PWLDS, structural features, `LinearSVC`/`LogReg`/`HistGB`/regularized `RF`) | New `training/exp_password_v2.py` → `data/processed/experiments/pw_v2/` | Artifact `< 5 MB`, reduced overfitting, improved `medium` calibration |
| **P1** | Run **PII-EXP-1 & PII-EXP-2** (contextual features + `LogReg`/`LinearSVC` + `g_val`-calibrated threshold) | New `training/exp_detector_v2.py` → `data/processed/experiments/pii_v2/` | Improved `account_pin`/`employee_id`/`street_address` recall with `no_pii FPR <= 5%` |
| **P2** | Evaluate **PII-EXP-3** (international phone rule scope check vs Spec §5.1) | Proposal for `ai/detector.py` (requires spec approval) | Resolves non-Egyptian phone misses if spec permits |

Waiting for your approval before implementing or running any experiments.
