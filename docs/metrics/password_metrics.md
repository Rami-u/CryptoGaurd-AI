# Password strength evaluation

Synthetic examples labeled by zxcvbn.

- Logistic Regression validation macro-F1 0.8733
- Random Forest validation macro-F1 0.8749
- Selected Random Forest
- Test accuracy (437 examples) 0.9611
- Test macro-F1 0.9282
- Proposed hand-label accuracy (30 examples) 0.6667
- zxcvbn agreement (437 eligible test examples) 0.9611

## Held-out per-class scores

```text
              precision    recall  f1-score   support

        weak     0.9451    0.9959    0.9698       242
      medium     0.9394    0.7561    0.8378        41
      strong     0.9933    0.9610    0.9769       154

    accuracy                         0.9611       437
   macro avg     0.9593    0.9043    0.9282       437
weighted avg     0.9615    0.9611    0.9599       437
```

## Confusion matrix

| Actual / Predicted | Weak | Medium | Strong |
| --- | ---: | ---: | ---: |
| weak | 241 | 1 | 0 |
| medium | 9 | 31 | 1 |
| strong | 5 | 1 | 148 |

When the source is synthetic, zxcvbn provides the training labels. Agreement measures how closely the classifier matches those labels. The proposed hand labels still require review.
