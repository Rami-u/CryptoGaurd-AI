# Password strength evaluation

Prepared published dataset `data/processed/pwlds_sample_100k.csv` (PWLDS v1.2, Infinitode Pty Ltd, CC BY 4.0, synthetic passwords).

- Model: `Struct (16 features) + HistGradientBoostingClassifier` (`max_iter=200, max_depth=8, min_samples_leaf=20, class_weight='balanced'`)
- Runtime libraries: `scikit-learn 1.7.2`, `numpy 2.3.5`, `joblib 1.5.2`
- Artifact size: `451,732` bytes (`0.43 MB`)
- Single-password median latency (50 samples): `5.93 ms`
- Validation split (`20,005` examples): accuracy `0.9900`, macro-F1 `0.9881` (fit macro-F1 `0.9889`, train-val gap `+0.0009`)
- Refit train+validation examples: `79,997`
- Held-out test accuracy (`20,003` examples): `0.9894`
- Held-out test macro-F1: `0.9876`
- Proposed hand-label accuracy (`30` unreviewed examples): `0.6667` (macro-F1 `0.5473`)
- Original 5-class counts (0: 20000, 1: 20000, 2: 20000, 3: 20000, 4: 20000)
- zxcvbn agreement (20,003 eligible test examples, heuristic only): `0.5946`

## Held-out per-class scores

```text
              precision    recall  f1-score   support

        weak     0.9970    0.9979    0.9974      7989
      medium     0.9639    0.9930    0.9782      3983
      strong     0.9949    0.9792    0.9870      8031

    accuracy                         0.9894     20003
   macro avg     0.9853    0.9900    0.9876     20003
weighted avg     0.9896    0.9894    0.9894     20003
```

## Confusion matrix

| Actual / Predicted | Weak | Medium | Strong |
| --- | ---: | ---: | ---: |
| weak | 7972 | 0 | 17 |
| medium | 5 | 3955 | 23 |
| strong | 19 | 148 | 7864 |

PWLDS v1.2 (Infinitode Pty Ltd, 2024, CC BY 4.0) is synthetically generated and contains no real user passwords. The proposed hand labels in `data/handlabeled_passwords.csv` still require student review.
