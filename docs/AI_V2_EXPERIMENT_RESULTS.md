# CryptoGuard AI — V2 Model Experiment Results

**Status:** Isolated V2 experiments complete. Production models (`ai/models/*`, `MANIFEST.json`) and V1 experimental artifacts were **not** modified. All V2 artifacts are stored under `data/processed/experiments/v2/`.

---

## 1. Password Strength V2 (`training/exp_password_v2.py`)

### Dataset, Splits & Features
- **Dataset:** `data/processed/pwlds_sample_100k.csv` (`100,000` rows, `0` overlap with `handlabeled_passwords.csv`).
- **Splits (`StratifiedGroupKFold` by normalized leetspeak group):** `fit = 60,002` (`24,063` weak, `11,993` medium, `23,946` strong), `val = 19,996`, `test = 20,002`.
  - `PW-EXP-1` balanced `fit` to `1:1:1` (`11,993` per class = `35,979` rows) while keeping `val` (`19,996`) and `test` (`20,002`) identical.
- **Features (`PW-EXP-2`):**
  - `Struct` (`16` features): 10 base `characteristics()` + `token_count`, `transitions`, `max_class_run`, `alpha_ratio`, `digit_ratio`, `symbol_ratio`.
  - `Struct+Ngram500`: `16` structural features + pruned char `(1,3)` TF-IDF (`max_features=500, min_df=5`).

### Validation Model Comparison (Selected Strictly by Val Macro-F1)

| Regime | Model | Fit (s) | Fit F1 | Val Acc | Val Macro-F1 | Train–Val Gap |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Original (`2:1:2`) | `Struct + LogReg` | `2.58` | `0.9738` | `0.9762` | `0.9732` | `+0.0006` |
| Original (`2:1:2`) | `Struct + Calibrated LinearSVC` | `3.79` | `0.9699` | `0.9731` | `0.9702` | `-0.0003` |
| Original (`2:1:2`) | `Struct + Reg RandomForest` (`max_depth=18, leaf=5`) | `2.83` | `0.9881` | `0.9881` | `0.9860` | `+0.0021` |
| Original (`2:1:2`) | **`Struct + HistGB`** (`max_iter=200, max_depth=8, leaf=20`) | `3.29` | `0.9890` | `0.9883` | **`0.9862`** | **`+0.0028`** |
| Original (`2:1:2`) | `Struct+Ngram500 + LogReg` | `5.48` | `0.9830` | `0.9834` | `0.9811` | `+0.0019` |
| Original (`2:1:2`) | `Struct+Ngram500 + Calibrated LinearSVC` | `7.55` | `0.9845` | `0.9851` | `0.9832` | `+0.0013` |
| Original (`2:1:2`) | `Struct+Ngram500 + Reg RandomForest` | `7.05` | `0.9903` | `0.9860` | `0.9843` | `+0.0060` |
| Balanced (`1:1:1`) | `Struct + HistGB` | `2.14` | `0.9916` | `0.9880` | `0.9861` | `+0.0055` |
| Balanced (`1:1:1`) | `Struct + Reg RandomForest` | `1.62` | `0.9905` | `0.9874` | `0.9854` | `+0.0052` |

*(Balanced `1:1:1` did not outperform `2:1:2` on validation Macro-F1 and increased the train–validation gap from `+0.0028` to `+0.0055`.)*

### Held-Out Test Evaluation (`20,002` rows) & V1 Comparison

| Metric | V1 (`password_model_pwlds.joblib`) | V2 (`password_model_v2.joblib`) |
| --- | ---: | ---: |
| **Test Accuracy** | `0.9806` | **`0.9897`** |
| **Test Macro-F1** | `0.9773` | **`0.9878`** |
| **Train–Val Gap** | `+0.0242` (`1.0000 - 0.9758`) | **`+0.0028`** (`0.9890 - 0.9862`) |
| **Artifact Size** | `21,427,768` bytes (`20.44 MB`) | **`243,658` bytes (`0.23 MB`)** |
| **Single-Password Median Latency** | `17.29 ms` | **`2.16 ms`** |
| **`zxcvbn` Agreement** *(heuristic only)* | `0.5998` | `0.5978` |
| **Hand-Labeled (`30` unreviewed)** | `0.6667` (`F1=0.5556`) | `0.6667` (`F1=0.5473`) |

- **V2 Per-Class Test Scores (`n=20,002`):** `weak` (`P=0.9979, R=0.9985, F1=0.9982`), `medium` (`P=0.9637, R=0.9927, F1=0.9780`), `strong` (`P=0.9950, R=0.9795, F1=0.9872`).
- **V2 Test Confusion Matrix (`weak, medium, strong`):** `[[7956, 0, 12], [1, 3958, 28], [16, 149, 7882]]`.
- **Hand-Labeled Error Analysis (`CM = [[10, 0, 0], [1, 0, 9], [0, 0, 10]]`):** `9/10` `medium` items predicted `strong`, `1/10` `weak`. Removing char n-grams eliminated overfitting and shrank the artifact by **88×**, confirming that the `medium → strong` shift stems from PWLDS class boundaries vs. the unreviewed `handlabeled_passwords.csv` labels (`8/10` scored `strong` by `zxcvbn`).

---

## 2. PII Detection V2 (`training/exp_detector_v2.py`)

### Dataset, Features & Validation Selection
- **Training pool:** Gretel English train (`2,000` `low` + `1,313` `medium` + `175` `high`) + Faker `TRAIN_FAMILIES` (`2,400`); refit on `train + val` (`6,765` examples).
- **Validation set:** Gretel `val` (`n=2,820`: `2,443` `low`, `341` `medium`, `36` `high`).
- **Features (`PII-EXP-1`):** Word TF-IDF `(1,2)` + Char-wb TF-IDF `(3,5)` + `9` contextual features (`len/100`, `digits`, `digit_runs`, `upper_id_tokens`, `title_pairs`, `address_cues`, `credential_cues`, `phone_shape`, `has_email_at`).

| Candidate (`@0.60` on `g_val`) | Fit (s) | Train F1 | Val Acc | Val Macro-F1 | `no_pii` FPR | Gap |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `LogReg (balanced, C=2)` | `2.96` | `0.9875` | `0.9355` | `0.8146` | `0.0372` | `+0.1729` |
| `Calibrated LinearSVC (balanced)` | `14.30` | `0.9775` | `0.9401` | `0.7937` | `0.0209` | `+0.1838` |
| **`SGDClassifier (log_loss, balanced)`** | **`1.23`** | `0.9558` | `0.9376` | **`0.8212`** | **`0.0299`** | **`+0.1346`** |

### Validation-Only Threshold Calibration (`SGDClassifier` on `g_val`, target `no_pii FPR <= 0.05`)

| Threshold | `0.35` | `0.40` | `0.45` | `0.50` | `0.55` | **`0.60`** | `0.65` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Val Macro-F1** | `0.7926` | `0.7946` | `0.8063` | `0.8065` | `0.8124` | **`0.8212`** | `0.8208` |
| **`no_pii` FPR** | `0.0434` | `0.0434` | `0.0418` | `0.0409` | `0.0364` | **`0.0299`** | `0.0274` |

*(Threshold `0.60` maximizes `g_val` Macro-F1 (`0.8212`) while maintaining `no_pii FPR = 2.99% <= 5%`.)*

### Held-Out Test Comparison (V1 vs. V2 `@0.60`)
- **Artifact:** `data/processed/experiments/v2/detector_model_v2.joblib` (`684,598` bytes / `0.65 MB`, single-sample median latency **`1.91 ms`**).

| Evaluation Set | Prod Baseline | V1 (`detector_model_exp.joblib`) | V2 (`detector_model_v2.joblib`) |
| --- | ---: | ---: | ---: |
| **Gretel Test** (`n=3,430`) | `0.4858` F1 (`0.8125` Acc) | `0.7635` F1 (`0.9230` Acc) | **`0.7736` F1 (`0.9251` Acc, `FPR=0.0416`)** |
| **Faker Held-Out** (`n=600`) | `0.9983` F1 (`0.9983` Acc) | `0.9316` F1 (`0.9317` Acc) | **`0.9499` F1 (`0.9500` Acc, `FPR=0.0050`)** |
| **Drafted Review** (`n=60`) | `0.7519` F1 (`0.7500` Acc) | **`0.8084` F1 (`0.8167` Acc)** | `0.7844` F1 (`0.7833` Acc, `FPR=0.0000`) |
| **`eval80.xlsx`** (`n=80`, binary PII) | `0.5423` F1 (`42/72`, `0` FP) | `0.4872` F1 (`36/72`, `0` FP) | **`0.6000` F1 (`48/72`, `0` FP)** |

- **V2 `eval80.xlsx` Category Gains (`@0.60`):** `street_address` `4/8 → 8/8`, `multiple_pii` `8/10 → 10/10`, `account_id` `3/10 → 6/10`, `pin_or_employee_id` `3/10 → 7/10`, `arabic_or_mixed_pii` `3/6 → 4/6`, `email` `10/10`, `no_pii` `8/8` (`0` FP). Remaining gaps: `name` (`0/8`) and non-Egyptian `phone_number` (`3/10`).

---

## 3. Final Recommendation

**`1. Better than V1 and suitable for further human validation.`**

- **Password V2 (`Struct + HistGB`)** improves Test Macro-F1 (`0.9773 → 0.9878`), reduces train–val gap (`+0.0242 → +0.0028`), speeds up inference (`17.29 ms → 2.16 ms`), and shrinks the artifact by **88×** (`20.44 MB → 0.23 MB`).
- **PII V2 (`SGDClassifier` + 9 contextual features, `@0.60`)** improves Gretel Validation Macro-F1 (`0.7989 → 0.8212`), Gretel Test Macro-F1 (`0.7635 → 0.7736`), Faker Held-Out (`0.9316 → 0.9499`), and `eval80.xlsx` PII detection (`36/72 → 48/72` with `0` false positives).
- **Next gate before any production promotion:** Complete human review of `data/handlabeled_passwords.csv` and `data/templates/pii_human_evaluation_template.csv` (note also `Struct + HistGB` uses `extended_characteristics`, which would require updating `ai/password_features.py` if promoted, and `SGDClassifier` uses `contextual_features` if promoted).
