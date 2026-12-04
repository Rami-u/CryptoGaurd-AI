# Sensitive-data detector evaluation

Training data combines the English subset of `gretelai/synthetic_pii_finance_multilingual` (Apache 2.0, synthetic financial prose) with local Faker synthetic template families (`TRAIN_FAMILIES`).

- Model: `Word TF-IDF (1,2) + Char-wb TF-IDF (3,5) + 9 contextual features + SGDClassifier(log_loss, balanced)`
- Fusion confidence threshold: `0.60`
- Runtime libraries: `scikit-learn 1.7.2`, `numpy 2.3.5`, `joblib 1.5.2`
- Artifact size: `668,389` bytes (`0.64 MB`)
- Single-snippet median latency (50 samples): `1.80 ms`
- Gretel validation (`2,957` snippets, fused): accuracy `0.9280`, macro-F1 `0.7230`, `no_pii` FPR `0.0509`
- Refit training pool (balanced Gretel train+val + Faker train): `6,511` snippets
- Gretel held-out test: `3,522` snippets
- Faker held-out families: `600` sentences
- Drafted review set (unreviewed): `60` sentences
- External `eval80.xlsx`: not present on this machine (skipped).

## Gretel held-out test set

### ML only

- Accuracy `0.9267`
- Macro-F1 `0.7289`
- `no_pii` (low) false-positive rate `0.0547`

~~~text
              precision    recall  f1-score   support

         low     0.9744    0.9453    0.9596      3144
      medium     0.6526    0.7874    0.7137       334
        high     0.4203    0.6591    0.5133        44

    accuracy                         0.9267      3522
   macro avg     0.6824    0.7973    0.7289      3522
weighted avg     0.9370    0.9267    0.9307      3522
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 2972 | 132 | 40 |
| medium | 71 | 263 | 0 |
| high | 7 | 8 | 29 |

### Rules and ML fused

- Accuracy `0.9350`
- Macro-F1 `0.7490`
- `no_pii` (low) false-positive rate `0.0410`

~~~text
              precision    recall  f1-score   support

         low     0.9698    0.9590    0.9643      3144
      medium     0.7054    0.7455    0.7249       334
        high     0.4833    0.6591    0.5577        44

    accuracy                         0.9350      3522
   macro avg     0.7195    0.7879    0.7490      3522
weighted avg     0.9386    0.9350    0.9365      3522
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 3015 | 98 | 31 |
| medium | 85 | 249 | 0 |
| high | 9 | 6 | 29 |

## Held-out synthetic Faker template families

### ML only

- Accuracy `0.9167`
- Macro-F1 `0.9166`
- `no_pii` (low) false-positive rate `0.0050`

~~~text
              precision    recall  f1-score   support

         low     0.8884    0.9950    0.9387       200
      medium     1.0000    0.8800    0.9362       200
        high     0.8750    0.8750    0.8750       200

    accuracy                         0.9167       600
   macro avg     0.9211    0.9167    0.9166       600
weighted avg     0.9211    0.9167    0.9166       600
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 199 | 0 | 1 |
| medium | 0 | 176 | 24 |
| high | 25 | 0 | 175 |

### Rules and ML fused

- Accuracy `0.9183`
- Macro-F1 `0.9183`
- `no_pii` (low) false-positive rate `0.0050`

~~~text
              precision    recall  f1-score   support

         low     0.8884    0.9950    0.9387       200
      medium     1.0000    0.8850    0.9390       200
        high     0.8794    0.8750    0.8772       200

    accuracy                         0.9183       600
   macro avg     0.9226    0.9183    0.9183       600
weighted avg     0.9226    0.9183    0.9183       600
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 199 | 0 | 1 |
| medium | 0 | 177 | 23 |
| high | 25 | 0 | 175 |

## Drafted review set

### ML only

- Accuracy `0.7833`
- Macro-F1 `0.7813`
- `no_pii` (low) false-positive rate `0.0000`

~~~text
              precision    recall  f1-score   support

         low     0.6250    1.0000    0.7692        20
      medium     0.9412    0.8000    0.8649        20
        high     1.0000    0.5500    0.7097        20

    accuracy                         0.7833        60
   macro avg     0.8554    0.7833    0.7813        60
weighted avg     0.8554    0.7833    0.7813        60
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 20 | 0 | 0 |
| medium | 4 | 16 | 0 |
| high | 8 | 1 | 11 |

### Rules and ML fused

- Accuracy `0.7667`
- Macro-F1 `0.7654`
- `no_pii` (low) false-positive rate `0.0000`

~~~text
              precision    recall  f1-score   support

         low     0.5882    1.0000    0.7407        20
      medium     1.0000    0.8000    0.8889        20
        high     1.0000    0.5000    0.6667        20

    accuracy                         0.7667        60
   macro avg     0.8627    0.7667    0.7654        60
weighted avg     0.8627    0.7667    0.7654        60
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 20 | 0 | 0 |
| medium | 4 | 16 | 0 |
| high | 10 | 0 | 10 |

## Ablation on the drafted review set

ML only uses the most probable class. The fused system uses the ML result at confidence 0.60 or higher and keeps the rule's minimum risk level.

| System | Accuracy | Macro-F1 |
| --- | ---: | ---: |
| Rules only | 0.5167 | 0.4707 |
| ML only | 0.7833 | 0.7813 |
| Fused | 0.7667 | 0.7654 |

Rules found no structured pattern in 17 High examples. ML only rated 9 of these High, and fusion rated 7 High.
