# Data notes

## Password strength

There is no labeled CSV in `data/raw/` in this workspace. The training script defaults to a reproducible synthetic dataset. It generates strings from character sets, word combinations, keyboard walks, repeats, sequences and common examples from `COMMON_PASSWORDS.txt`.

zxcvbn gives the synthetic training examples their labels. Scores 0–1 are Weak, 2 is Medium and 3–4 are Strong. zxcvbn agreement measures how well the classifier learned labels from that estimator. It is not independent evidence of password safety.

The separate `data/handlabeled_passwords.csv` contains 30 invented examples with proposed labels. The student still needs to review these labels. The script excludes those examples from training and validation.

A compatible CSV in `data/raw/` can supply labeled data when available. The script records the local source path in its metrics. Only use public examples or synthetic data in this project.
