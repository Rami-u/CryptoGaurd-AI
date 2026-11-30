# CryptoGuard AI

CryptoGuard AI is an offline desktop application for learning cryptography and protecting local text and files. Smart Scan and File Scan combine structured sensitivity rules with a local text classifier, then recommend a cryptographic operation based on your goal.

## Run on a fresh machine

Use a regular desktop installation of Python 3.10 or newer with Tkinter. On Windows these steps select Python 3.13 if installed:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

On macOS or Linux, create the environment with `python3 -m venv .venv`, and use `.venv/bin/python` for the remaining commands. If you already have a suitable active environment, use `python`.

To retrain the production baseline models offline:

```powershell
.\.venv\Scripts\python.exe -m training.train_password
.\.venv\Scripts\python.exe -m training.train_detector
```

If a verified model in `ai/models/` is unavailable or fails its `MANIFEST.json` SHA-256 check, the app reports which AI feature is disabled and keeps rule-based scanning and all cryptography modules available.

## Screens & Navigation

The desktop interface uses a persistent sidebar with eight views and a Dark/Light theme switch:

- **Dashboard** shows live AI model status, session scan counts, risk summary, recent scan activity, and quick actions.
- **Smart Scan** analyzes pasted or loaded text, highlights findings, and recommends a matching algorithm.
- **File Scan** previews and scans local UTF-8 text files (up to 50 MB) and routes them to the recommended operation.
- **AES-256-GCM** encrypts/decrypts text or files using PBKDF2-HMAC-SHA256 (600,000 iterations) with a live password strength bar.
- **RSA-2048** generates local key pairs (with private key PEM masked by default), encrypts/decrypts via RSA-OAEP hybrid or 190-byte direct demo mode, and includes a textbook RSA math walkthrough.
- **Hash & HMAC** computes or verifies SHA-256 digests and HMAC-SHA256 tags on text or files.
- **Signatures** signs and verifies text or files using RSA-PSS (opening `Hash / Sign` in signature mode).
- **Classical** demonstrates Caesar and Vigenère ciphers and ranks Caesar shifts (educational only, not secure).

## Production vs. Experimental AI Models

- **Production models (`ai/models/`):** `password_model.joblib` and `detector_model.joblib` are SHA-256 verified against `ai/models/MANIFEST.json`. Smart Scan applies the classifier at confidence `0.60` or higher and preserves the rule layer's minimum risk level.
- **Experimental models (`data/processed/experiments/`, git-ignored):** Experimental PWLDS password and Gretel PII models (`training/prepare_pii_dataset.py`, `training/train_detector_exp.py`) are kept separate from production and are **not** deployed.
- **Evaluation status:** Human evaluation of `data/handlabeled_passwords.csv` (30 rows) and `data/templates/pii_human_evaluation_template.csv` (80 rows) has **not** yet been completed; see [DATA_NOTES.md](docs/DATA_NOTES.md), [password_metrics.md](docs/metrics/password_metrics.md), [detector_metrics.md](docs/metrics/detector_metrics.md), and [pii_metrics.md](docs/metrics/pii_metrics.md).

## Supported Scope & Limitations

- Runs 100% offline with no network calls, accounts, or plaintext/password logging.
- Maximum file size is 50 MB (`File Scan` supports UTF-8 text files; PDF/Word parsing is not supported).
- Contextual ML detection is English-only; Arabic-digit patterns (`٠–٩`, `۰–۹`) are supported in structured rules (e.g., credit cards and Egyptian mobile numbers).

## Demo & Benchmark

For the demo walkthrough, see [DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) and [GUI_CHECKLIST.md](docs/GUI_CHECKLIST.md). To reproduce the T29 benchmark (`docs/benchmarks.md`, `docs/benchmarks.csv`), run:

```powershell
python -m benchmarks.run_benchmarks
```
