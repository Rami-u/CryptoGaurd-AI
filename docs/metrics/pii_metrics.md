# Experimental PII Detector Evaluation (`pii_metrics.md`)

> **Status:** Experimental evaluation only. Production `ai/models/detector_model.joblib` was **not** overwritten.

## Datasets
- **Public synthetic benchmark:** `gretelai/synthetic_pii_finance_multilingual` (Apache 2.0, English subset: `1,200` train docs / `300` test docs; extracted `17,261` deduplicated prose snippets: `11,011` train, `2,820` val, `3,430` test, split by `doc_id`).
- **Local synthetic templates:** `training/make_detector_data.py` (Faker `TRAIN_FAMILIES`: `2,400` examples; held-out `TEST_FAMILIES`: `600` examples).
- **Independent drafted review set:** `data/handwritten_detector_test.csv` (`60` examples, `20` per class).

## Model Selection (Validation Macro-F1 on Gretel Val n=2820)
| Candidate | Fit (s) | ML Macro-F1 | Fused Acc | Fused Macro-F1 |
| --- | ---: | ---: | ---: | ---: |
| Word TF-IDF + LogReg (balanced) | 0.29 | 0.7444 | 0.9277 | 0.7601 |
| Word+Char TF-IDF + LogReg (balanced, C=2) | 1.14 | 0.7626 | 0.9330 | 0.7989 |
| Word+Char TF-IDF + LogReg (unweighted, C=1) | 1.17 | 0.7691 | 0.9376 | 0.7850 |

- **Selected:** `Word+Char TF-IDF + LogReg (balanced, C=2)`
- **Refit size:** `6765` examples (`refit_time = 1.67s`)
- **Experimental artifact:** `data/processed/experiments/detector_model_exp.joblib` (`683,852` bytes / `0.65 MB`)

## Baseline vs. Experimental Held-Out Test Comparison
| Evaluation Set | System | Rules Acc / F1 | ML Acc / F1 | Fused Acc / F1 |
| --- | --- | --- | --- | --- |
| Gretel English Test (n=3430) | Baseline (prod) | 0.8828 / 0.4181 | 0.5499 / 0.3732 | 0.8125 / 0.4858 |
| Gretel English Test (n=3430) | **Experimental** | 0.8828 / 0.4181 | 0.9134 / 0.7568 | **0.9230 / 0.7635** |
| Faker Held-Out Templates (n=600) | Baseline (prod) | 0.5833 / 0.5607 | 0.9617 / 0.9615 | 0.9983 / 0.9983 |
| Faker Held-Out Templates (n=600) | **Experimental** | 0.5833 / 0.5607 | 0.9533 / 0.9532 | **0.9317 / 0.9316** |
| Drafted Review Set (60) (n=60) | Baseline (prod) | 0.5167 / 0.4707 | 0.7833 / 0.7835 | 0.7500 / 0.7519 |
| Drafted Review Set (60) (n=60) | **Experimental** | 0.5167 / 0.4707 | 0.8667 / 0.8657 | **0.8167 / 0.8084** |

### Gretel English Test — Experimental (Rules + ML Fused)

~~~text
              precision    recall  f1-score   support

         low     0.9574    0.9558    0.9566      2984
      medium     0.7066    0.7176    0.7121       386
        high     0.6271    0.6167    0.6218        60

    accuracy                         0.9230      3430
   macro avg     0.7637    0.7633    0.7635      3430
weighted avg     0.9234    0.9230    0.9232      3430
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 2852 | 111 | 21 |
| medium | 108 | 277 | 1 |
| high | 19 | 4 | 37 |

### Faker Held-Out Templates — Experimental (Rules + ML Fused)

~~~text
              precision    recall  f1-score   support

         low     0.9005    0.9950    0.9454       200
      medium     0.9945    0.9100    0.9504       200
        high     0.9082    0.8900    0.8990       200

    accuracy                         0.9317       600
   macro avg     0.9344    0.9317    0.9316       600
weighted avg     0.9344    0.9317    0.9316       600
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 199 | 1 | 0 |
| medium | 0 | 182 | 18 |
| high | 22 | 0 | 178 |

### Drafted Review Set (60) — Experimental (Rules + ML Fused)

~~~text
              precision    recall  f1-score   support

         low     0.6452    1.0000    0.7843        20
      medium     1.0000    0.9500    0.9744        20
        high     1.0000    0.5000    0.6667        20

    accuracy                         0.8167        60
   macro avg     0.8817    0.8167    0.8084        60
weighted avg     0.8817    0.8167    0.8084        60
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 20 | 0 | 0 |
| medium | 1 | 19 | 0 |
| high | 10 | 0 | 10 |

## Per-PII-Category Risk Detection Recall (Gretel English Test)

| PII Category | Support | Baseline Fused Recall | Experimental Fused Recall |
| --- | ---: | ---: | ---: |
| `no_pii` | 2984 | 0.8763 | 0.9558 |
| `name` | 206 | 0.1650 | 0.6214 |
| `street_address` | 133 | 0.5564 | 0.8271 |
| `email` | 43 | 1.0000 | 1.0000 |
| `date` | 33 | 0.3636 | 0.4848 |
| `company` | 32 | 0.2188 | 0.5312 |
| `phone_number` | 18 | 0.8889 | 1.0000 |
| `last_name` | 13 | 0.0000 | 0.2308 |
| `swift_bic_code` | 12 | 0.1667 | 0.6667 |
| `time` | 12 | 0.5000 | 0.8333 |
| `account_pin` | 10 | 0.1000 | 0.1000 |
| `credit_card_security_code` | 8 | 0.7500 | 1.0000 |
| `bban` | 6 | 0.5000 | 0.5000 |
| `password` | 6 | 0.8333 | 0.6667 |
| `ipv6` | 6 | 0.6667 | 0.6667 |
| `driver_license_number` | 5 | 0.0000 | 0.8000 |
| `local_latlng` | 5 | 0.0000 | 0.8000 |
| `employee_id` | 5 | 0.0000 | 0.0000 |
| `first_name` | 5 | 0.4000 | 0.6000 |
