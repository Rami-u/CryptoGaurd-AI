# CryptoGuard AI

CryptoGuard AI is an offline desktop app for learning cryptography and protecting local text and files. Smart Scan combines structured rules and a text classifier, then recommends an operation based on what you want to do.

## Run on a fresh machine

Use a regular desktop installation of Python 3.10 or newer with Tkinter. On Windows these steps select Python 3.13 if it is installed.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m training.train_password
.\.venv\Scripts\python.exe -m training.train_detector
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

On macOS or Linux, create the environment with `python3 -m venv .venv`, and use `.venv/bin/python` for the remaining commands. If you already have a suitable active environment, use `python`.

Both training commands work offline after dependencies are installed. Password training labels synthetic examples with zxcvbn. The detector trains on synthetic Faker examples and evaluates separate template families and drafted sentences. Smart Scan counts the classifier's prediction at confidence 0.60 or higher and keeps the rule level as its minimum. If a verified model is unavailable, the app reports which feature is disabled and keeps rule-based scanning and crypto available.

## Use the app

- **Smart Scan** analyzes text and routes it to the suggested tab.
- **Classical** demonstrates Caesar and Vigenere and ranks Caesar shifts.
- **AES** encrypts text or files using a password and authenticates the result.
- **RSA** generates local keys and encrypts for a recipient's public key.
- **Hash / Sign** computes or verifies hashes, HMAC tags and RSA-PSS signatures.

For the demo, scan the provided text, choose Store and apply the AES recommendation. Show the Weak and Strong assessments, then encrypt, decrypt and edit the Base64 package to show rejection. Finish by verifying a signature before and after changing the message. [Fixed demo](docs/DEMO_SCRIPT.md), [desktop checklist](docs/GUI_CHECKLIST.md)

Training inputs, the evaluation limits and the measured comparison are recorded in the project docs. [Data notes](docs/DATA_NOTES.md), [password metrics](docs/metrics/password_metrics.md), [detector ablation](docs/metrics/detector_metrics.md)

## Reproduce the benchmark

Run `python -m benchmarks.run_benchmarks` in the project environment. It writes the time table and CSV to `docs/`. The checked-in [chart](docs/benchmark_chart.png) shows the report's recorded run.
