# Data notes

## Password strength

There is no labeled CSV in `data/raw/` in this workspace. The training script defaults to a reproducible synthetic dataset. It generates strings from character sets, word combinations, keyboard walks, repeats, sequences and the offline examples in [`data/common_passwords.txt`](../data/common_passwords.txt).

The list contains alphabetized public examples written from memory. Case folding, leetspeak substitutions and removal of trailing digits and symbols let obvious variants match. A match adds a model feature and directly rates the password Weak. Training evaluation applies the same override as the app.

zxcvbn gives the synthetic training examples their labels. Scores 0–1 are Weak, 2 is Medium and 3–4 are Strong. zxcvbn agreement measures how well the classifier learned labels from that estimator. It is not independent evidence of password safety.

The separate `data/handlabeled_passwords.csv` contains 30 invented examples with proposed labels. The student still needs to review these labels. The script excludes those examples from training and validation.

A compatible CSV in `data/raw/` can supply labeled data when available. The script records the local source path in its metrics. Only use public examples or synthetic data in this project.

## Sensitive-data detector

`python -m training.train_detector` generates the **synthetic** datasets with Faker in memory. The measured run used 2,400 training sentences across 24 template families and 600 held-out sentences across 12 different families. The classifier uses word unigrams and bigrams with TF-IDF and multinomial Logistic Regression.

Codex drafted the 60 separately styled evaluation sentences in [`data/handwritten_detector_test.csv`](../data/handwritten_detector_test.csv). The student should review the sentences and their labels by hand. They include benign numbers and 17 High examples with no structured rule match.

The ablation compares rules alone, the classifier's top prediction and their confidence-gated combination. The drafted-set macro-F1 was 0.4707 for rules, 0.7835 for ML and 0.7519 for fusion. Fusion preserves rule priorities. Its confidence gate left some context disclosures at lower risk. [Full detector evaluation](metrics/detector_metrics.md)
