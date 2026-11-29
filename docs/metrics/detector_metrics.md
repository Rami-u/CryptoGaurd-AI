# Sensitive-data detector evaluation

Training data and the held-out template set are **synthetic**, generated locally with Faker. The evaluation uses template families excluded from training.

- Training examples 2400 from 24 families
- Held-out examples 600 from 12 families
- Drafted evaluation examples 60

The drafted sentences were written by the agent in different styles from the templates. They need student review. These results describe the two local sets and depend on their vocabulary and labels.

## Held-out synthetic template families

### ML only

- Accuracy 0.9617
- Macro-F1 0.9615

~~~text
              precision    recall  f1-score   support

         low     1.0000    0.8850    0.9390       200
      medium     0.8969    1.0000    0.9456       200
        high     1.0000    1.0000    1.0000       200

    accuracy                         0.9617       600
   macro avg     0.9656    0.9617    0.9615       600
weighted avg     0.9656    0.9617    0.9615       600
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 177 | 23 | 0 |
| medium | 0 | 200 | 0 |
| high | 0 | 0 | 200 |

### Rules and ML fused

- Accuracy 0.9983
- Macro-F1 0.9983

~~~text
              precision    recall  f1-score   support

         low     0.9950    1.0000    0.9975       200
      medium     1.0000    0.9950    0.9975       200
        high     1.0000    1.0000    1.0000       200

    accuracy                         0.9983       600
   macro avg     0.9983    0.9983    0.9983       600
weighted avg     0.9983    0.9983    0.9983       600
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 200 | 0 | 0 |
| medium | 1 | 199 | 0 |
| high | 0 | 0 | 200 |

## Drafted review set

### ML only

- Accuracy 0.7833
- Macro-F1 0.7835

~~~text
              precision    recall  f1-score   support

         low     0.7619    0.8000    0.7805        20
      medium     0.7619    0.8000    0.7805        20
        high     0.8333    0.7500    0.7895        20

    accuracy                         0.7833        60
   macro avg     0.7857    0.7833    0.7835        60
weighted avg     0.7857    0.7833    0.7835        60
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 16 | 2 | 2 |
| medium | 3 | 16 | 1 |
| high | 2 | 3 | 15 |

### Rules and ML fused

- Accuracy 0.7500
- Macro-F1 0.7519

~~~text
              precision    recall  f1-score   support

         low     0.6296    0.8500    0.7234        20
      medium     0.8333    0.7500    0.7895        20
        high     0.8667    0.6500    0.7429        20

    accuracy                         0.7500        60
   macro avg     0.7765    0.7500    0.7519        60
weighted avg     0.7765    0.7500    0.7519        60
~~~

| Actual / Predicted | Low | Medium | High |
| --- | ---: | ---: | ---: |
| low | 17 | 1 | 2 |
| medium | 5 | 15 | 0 |
| high | 5 | 2 | 13 |

## Ablation on the drafted review set

ML only uses the most probable class. The fused system uses the ML result at confidence 0.60 or higher and keeps the rule's minimum risk level.

| System | Accuracy | Macro-F1 |
| --- | ---: | ---: |
| Rules only | 0.5167 | 0.4707 |
| ML only | 0.7833 | 0.7835 |
| Fused | 0.7500 | 0.7519 |

Rules found no structured pattern in 17 High examples. ML only rated 12 of these High, and fusion rated 10 High.
