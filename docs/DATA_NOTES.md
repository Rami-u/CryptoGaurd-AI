# Data notes

## Password strength

There is no labeled CSV in `data/raw/` in this workspace. The training script defaults to a reproducible synthetic dataset. It generates strings from character sets, word combinations, keyboard walks, repeats, sequences and the offline examples in [`data/common_passwords.txt`](../data/common_passwords.txt).

The list contains alphabetized public examples written from memory. Case folding, leetspeak substitutions and removal of trailing digits and symbols let obvious variants match. A match adds a model feature and directly rates the password Weak. Training evaluation applies the same override as the app.

zxcvbn gives the synthetic training examples their labels. Scores 0–1 are Weak, 2 is Medium and 3–4 are Strong. zxcvbn agreement measures how well the classifier learned labels from that estimator. It is not independent evidence of password safety.

The separate `data/handlabeled_passwords.csv` contains 30 invented examples with proposed labels. The student still needs to review these labels. The script excludes those examples from training and validation.

A compatible CSV in `data/raw/` can supply labeled data when available. The script records the local source path in its metrics. Only use public examples or synthetic data in this project.
