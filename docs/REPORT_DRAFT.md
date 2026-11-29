# CryptoGuard AI

University project report draft · Rami

## Overview

CryptoGuard AI is an offline desktop application for learning cryptography and protecting text and files. A user can start by scanning text or open an algorithm tab directly. The scan gives reasons for its risk rating, suggests an action and opens the corresponding form with the text filled in.

The course brief asks students to explain the algorithms they use, demonstrate working AI inside the app, test successful and unsuccessful cases, and provide a usable GUI. [Course project instructions](<../Project Instructions for Computer Security and Cryptography.pdf.pdf>)

## Cryptographic algorithms

| Operation | Parameters and behavior | Design reason |
| --- | --- | --- |
| Caesar | Shifts ASCII letters by 1–25. The educational Break it view ranks all shifts by English letter frequencies. | Wraparound is a simple example of modular arithmetic. The tiny key space makes all shifts easy to test. |
| Vigenere | Repeats an ASCII letter key and advances it only for letters. | Changing each letter's shift illustrates polyalphabetic substitution. A repeating key leaves patterns that can reveal its length. |
| AES-256-GCM | PBKDF2-HMAC-SHA256 runs for 600,000 iterations with a fresh 16-byte salt. Encryption uses a fresh 12-byte nonce and returns a 16-byte tag. | PBKDF2 makes each password guess more expensive. GCM authenticates ciphertext before it releases plaintext. The random salt separates password-derived keys and the nonce separates encryption runs. |
| RSA-OAEP | 2048-bit RSA, exponent 65537, SHA-256 and MGF1-SHA-256. OAEP wraps a fresh 32-byte AES key in hybrid mode. | The recipient can share a public key. AES-GCM processes the payload. Direct OAEP has a 190-byte capacity with these parameters. |
| RSA-PSS | SHA-256, MGF1-SHA-256 and a 32-byte salt. The signing key stays private. | A public key can verify origin and integrity. The random salt adds randomness to the signature. |
| SHA-256 | Produces a 64-character hex digest and hashes files in 64 KiB chunks. | Streaming holds memory use down. A trusted expected digest can reveal accidental damage. |
| HMAC-SHA256 | Computes a tag using a shared secret. Digest and tag comparisons use `hmac.compare_digest`. | The tag checks integrity when both sides share the key. Constant-time digest comparison avoids early-exit comparisons. |

AES text output is Base64. Both text and file packages contain a version, salt, nonce, ciphertext and tag. GCM authenticates the version and salt as associated data. RSA hybrid packages carry a version, a 256-byte wrapped key, a nonce, ciphertext and tag. A wrong decryption key or modified package produces one generic failure and no plaintext. The app uses established libraries for AES, RSA, hashing and HMAC. The tiny RSA worksheet is labeled insecure and shows only the textbook arithmetic. [Project specification](<CryptoGuard AI Project Specification.md>)

## Detection and recommendations

Smart Scan validates candidate card numbers with Luhn, checks dates and governorates in Egyptian IDs, and recognizes common credential and contact patterns. Arabic-Indic digits map to ASCII one character at a time, preserving the positions needed for highlights. The risk report stores spans and generic reasons.

The recommender follows a table. Storage uses password-based AES. Sensitive sending uses RSA hybrid and offers AES when a password can be shared through a separate channel. Verification suggests SHA-256 for accidental changes, HMAC for shared-secret integrity and RSA-PSS for signatures.

The rule layer is active. The fusion helper can keep a rule at High even if a classifier supplies Low, and accepts a model result only at or above 0.6 confidence. Detector training is optional and remains deferred.

[TODO: screenshot] Smart Scan with the High badge, highlights and AES recommendation.

## Password strength

The training run used **synthetic** examples. A fixed seed creates random strings, word combinations, keyboard walks and repeated or sequential patterns. zxcvbn assigns the labels and supplies the baseline. Agreement therefore measures how well the classifier learned that estimator. The separate 30 synthetic review examples have proposed labels that Rami still needs to check.

Logistic Regression and Random Forest use character counts, entropy, 1–3-grams, common examples and pattern indicators. Validation macro-F1 selects the model. Inference runs locally through a SHA-256-verified joblib artifact. The rule for passwords shorter than 8 characters works independently and always returns Weak.

| Evaluation | Recorded result |
| --- | --- |
| Validation macro-F1 | Logistic Regression 0.8733, Random Forest 0.8749. Random Forest selected. |
| Held-out synthetic examples | Accuracy 0.9611 and macro-F1 0.9282 across 437 examples |
| Agreement with zxcvbn | 0.9611 on 437 eligible held-out examples |
| Accuracy on proposed hand labels | 0.6667 across 30 examples. Labels still need review. |

The measured recall for Medium was 0.7561, and accuracy on the proposed hand labels was lower than on the synthetic holdout. Review the proposed labels and treat the strength result as guidance. The trained model is included and its manifest hash was verified. [Data notes](DATA_NOTES.md), [per-class scores and confusion matrix](metrics/password_metrics.md)

## Desktop workflow

The CustomTkinter window has Smart Scan, Classical, AES, RSA and Hash / Sign tabs. A shared result bar uses color, an icon and text. Slow operations run in a worker, while Tkinter polls a queue to update the widgets on its main thread. Users can load input and copy, save or clear output. The limit is 50 MB for plaintext files. Ciphertext packages can include their format overhead.

[TODO: screenshot] AES showing the confirmation field, password strength and encrypted output.

[TODO: screenshot] The red result bar after changing a Base64 character.

## Tests and performance

The final pytest run passed 49 tests and 53 subtests, including the Strong passphrase cases and the GUI import. T28 still requires a desktop walkthrough. The `T` entries below are requirement IDs and can cover multiple test methods. [Project test log](../PROJECT_MEMORY.md)

| ID | Case | Observed result |
| --- | --- | --- |
| T01 | Caesar textbook round trip | Passed |
| T02 | Reject invalid Caesar shifts | Passed |
| T03 | Preserve case and punctuation | Passed |
| T04 | Rank the correct Caesar shift first | Passed |
| T05 | Vigenere textbook round trip | Passed |
| T06 | Reject invalid Vigenere keys | Passed |
| T07 | AES Unicode round trip at 600,000 PBKDF2 rounds and empty input | Passed |
| T08 | Reject an incorrect AES password | Passed |
| T09 | Reject flips in version, salt, nonce, ciphertext and tag | Passed |
| T10 | Fresh salt and nonce change AES output | Passed |
| T11 | Reject invalid Base64 and truncated data | Passed |
| T12 | Hybrid RSA round trips at 1 KB and 10 MB | Passed |
| T13 | Reject a wrong private key and modified RSA package | Passed |
| T14 | Direct RSA accepts 190 bytes and rejects 191 bytes | Passed |
| T15 | Reject invalid PEM and incorrect PEM passphrase | Passed |
| T16 | Verify RSA-PSS and reject changed data, signature or key | Passed |
| T17 | Hash known vectors and a streamed file | Passed |
| T18 | Compare plain-checksum and keyed-integrity behavior after edits | Passed |
| T19 | HMAC rejects different data or key | Passed |
| T20 | Luhn accepts the card example and rejects a changed digit | Passed |
| T21 | A non-Luhn order number stays unflagged | Passed |
| T22 | Reject impossible dates and invalid governorate codes | Passed |
| T23 | Password disclosure is High and general meeting text is Low | Passed |
| T24 | A High rule keeps the final risk High with a Low ML probability result | Passed at the fusion helper |
| T25 | Weak override and Strong passphrase | Passed |
| T26 | Every recommendation row and invalid choices | Passed |
| T27 | Fixed demo from scan to encryption, tamper rejection and signature verification | Passed, including Strong assessment |
| T28 | Desktop checklist for every tab and error state | Pending manual run |
| T29 | Medians for benchmark round trips and derivation | Measured and recorded |

The benchmark uses the median of 10 runs per measurement, with the CPU identifier and Python version recorded. For 1 MB, the AES-GCM round trip took 500.709 ms and hybrid RSA took 32.387 ms. The AES case includes a password derivation on each side. Hybrid RSA uses a random session key and the timing includes PEM parsing. [Benchmark table](benchmarks.md), [CSV](benchmarks.csv)

![Median AES-GCM and hybrid RSA round-trip times by input size](benchmark_chart.png)

## Security and limits

- Run locally and keep credentials out of logs and reports. Save output and export keys only at the user's request. PKCS8 private keys can be protected with a passphrase.
- A compromised machine can read data in use. Python can leave key material in memory after a field is cleared.
- A password's guessability limits password-based encryption. GCM authenticates the package and cannot recover a forgotten password.
- A Luhn match identifies a plausible card number. A Low risk rating means the current rules found no matching patterns.
- Protect the repository and the local model manifest. The digest check depends on the expected digest coming from a trusted source.

## Conclusion and future work

The crypto core, password model and automated demo passed their tests. The desktop walkthrough and review of the proposed password labels remain. Later work can evaluate the optional context detector with held-out template families and independent, hand-reviewed examples.
