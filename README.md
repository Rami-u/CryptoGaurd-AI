# CryptoGuard AI

CryptoGuard AI is an offline desktop app for learning cryptography and protecting local text and files. Smart Scan detects structured sensitive data and recommends an operation based on what you want to do.

## Run on a fresh machine

Use a regular desktop installation of Python 3.10 or newer with Tkinter. On Windows these steps select Python 3.13 if it is installed.

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m training.train_password
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe main.py
```

On macOS or Linux, create the environment with `python3 -m venv .venv`, and use `.venv/bin/python` for the remaining commands. If you already have a suitable active environment, use `python`.

Password training is an offline setup step after dependencies are installed. It uses zxcvbn to label synthetic examples and compare the trained classifier. The app still opens with crypto and rule-based scanning if the verified model is missing.

## Use the app

- **Smart Scan** analyzes text and routes it to the suggested tab.
- **Classical** demonstrates Caesar and Vigenere and ranks Caesar shifts.
- **AES** encrypts text or files using a password and authenticates the result.
- **RSA** generates local keys and encrypts for a recipient's public key.
- **Hash / Sign** computes or verifies hashes, HMAC tags and RSA-PSS signatures.

For the demo, scan the provided text, choose Store and apply the AES recommendation. Show the Weak and Strong assessments, then encrypt, decrypt and edit the Base64 package to show rejection. Finish by verifying a signature before and after changing the message. [Fixed demo](docs/DEMO_SCRIPT.md), [desktop checklist](docs/GUI_CHECKLIST.md)

See [the data notes](docs/DATA_NOTES.md) for training inputs and evaluation limits.

## Reproduce the benchmark

Run `python -m benchmarks.run_benchmarks` in the project environment. It writes the time table and CSV to `docs/`. The checked-in [chart](docs/benchmark_chart.png) shows the report's recorded run.
