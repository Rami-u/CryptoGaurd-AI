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
