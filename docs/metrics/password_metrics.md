# Password strength evaluation

Synthetic examples labeled by zxcvbn.

- Logistic Regression validation macro-F1 0.8865
- Random Forest validation macro-F1 0.8924
- Selected Random Forest
- Test accuracy (515 examples) 0.9573
- Test macro-F1 0.9069
- Proposed hand-label accuracy (30 examples) 0.7000
- zxcvbn agreement (515 eligible test examples) 0.9573

## Held-out per-class scores

```text
              precision    recall  f1-score   support

        weak     0.9410    1.0000    0.9696       319
      medium     0.9333    0.6667    0.7778        42
      strong     1.0000    0.9481    0.9733       154

    accuracy                         0.9573       515
   macro avg     0.9581    0.8716    0.9069       515
weighted avg     0.9580    0.9573    0.9551       515
```

## Confusion matrix

| Actual / Predicted | Weak | Medium | Strong |
| --- | ---: | ---: | ---: |
| weak | 319 | 0 | 0 |
| medium | 14 | 28 | 0 |
| strong | 6 | 2 | 146 |

When the source is synthetic, zxcvbn provides the training labels. Agreement measures how closely the classifier matches those labels. The proposed hand labels still require review.

---

## Experimental PWLDS evaluation (not deployed to production)

Prepared dataset `data/processed/pwlds_sample_100k.csv` (`100,000` rows from PWLDS v1.2, Infinitode Pty Ltd, 2024, CC BY 4.0; `20,000` per original class `0–4`, mapped `0,1 → weak`, `2 → medium`, `3,4 → strong`, split 60/20/20 via `StratifiedGroupKFold` grouped by case-folded leetspeak-normalized form).

- Logistic Regression validation macro-F1 `0.9624` (`fit_time = 5.13s`, `val_acc = 0.9676`)
- Random Forest validation macro-F1 `0.9758` (`fit_time = 11.13s`, `val_acc = 0.9792`, `fit_macro_f1 = 1.0000`)
- Selected Random Forest (`refit_time = 17.82s` on `79,998` examples; experimental artifact `21,427,768` bytes / `20.44 MB`, below 50 MB limit)
- Test accuracy (`20,002` examples) `0.9806`
- Test macro-F1 `0.9773`
- Batch inference (`20,002` rows): `1.045s` (`0.0522 ms/row`); single-password median latency `17.29 ms`
- `zxcvbn` agreement (`20,002` eligible test examples): `0.5998` *(agreement with a heuristic estimator, not independent ground truth)*
- Proposed hand-label accuracy (`30` unreviewed examples): `0.6667` (`macro-F1 = 0.5556`)

### Held-out per-class scores (PWLDS test set)

```text
              precision    recall  f1-score   support

        weak     0.9979    0.9926    0.9952      7968
      medium     0.9498    0.9722    0.9608      3987
      strong     0.9791    0.9728    0.9759      8047

    accuracy                         0.9806     20002
   macro avg     0.9756    0.9792    0.9773     20002
weighted avg     0.9807    0.9806    0.9806     20002
```

### Confusion matrix (PWLDS test set)

| Actual / Predicted | Weak | Medium | Strong |
| --- | ---: | ---: | ---: |
| weak | 7909 | 1 | 58 |
| medium | 2 | 3876 | 109 |
| strong | 15 | 204 | 7828 |

### Limitations & observations

- **Synthetic generator artifacts:** Random Forest achieved `1.0000` on training (`fit`) and `1.0000` on test classes `0` (`4013/4013`) and `4` (`3986/3986`), indicating sharp synthetic rules/`secrets` boundaries in PWLDS.
- **Out-of-distribution `medium → strong` shift:** On the 30 unreviewed examples in `data/handlabeled_passwords.csv`, all `10/10` `medium` passwords were predicted as `strong` (`0%` `medium` recall). Production `ai/models/password_model.joblib` remains unchanged pending review.
