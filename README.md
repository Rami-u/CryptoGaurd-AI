# CryptoGuard AI

CryptoGuard AI is an offline desktop application for learning cryptography and protecting local text and files. Smart Scan combines structured sensitivity rules with a local text classifier and recommends a cryptographic operation based on your goal. The CustomTkinter interface also includes File Scan.

## Modern desktop on Windows

Use Python 3.10 or newer, Node.js 22.12 or newer, and the Microsoft Edge WebView2 Runtime. PyWebView uses the Windows .NET Framework or Desktop Runtime. [WebView2 Runtime](https://developer.microsoft.com/en-us/microsoft-edge/webview2/#download-section), [PyWebView prerequisites](https://pywebview.flowrl.com/guide/installation.html)

### Install and run the production build

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe desktop.py --check-build
.\.venv\Scripts\python.exe desktop.py
```

`desktop.py` opens a native PyWebView window. The build embeds all frontend code and styles in `frontend/dist/index.html`. PyWebView loads that document directly, so the production launcher runs offline. Node.js is used during development and building.

### Develop with hot reload

Run these commands in separate terminals from the project folder. Keep the Vite terminal open while editing the frontend.

```powershell
npm.cmd --prefix frontend run dev
```

```powershell
.\.venv\Scripts\python.exe desktop.py --dev
```

Vite serves the development UI at `127.0.0.1:5173`. The PyWebView bridge handles Python operations in both modes. Restart the desktop process after changes to Python.

### Build a one-file Windows executable

Build on Windows using the above Node.js and Python environment.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-desktop-build.txt
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run build
.\.venv\Scripts\python.exe -m PyInstaller --noconfirm CryptoGuard.spec
.\dist\CryptoGuardAI.exe
```

`CryptoGuard.spec` bundles the Python code and dependencies, embedded UI, verified model files and manifest, common-password examples, and T29 data. The Windows executable is designed to run with the system WebView2 and .NET runtimes. It bundles Python and the compiled frontend.

### Follow the desktop code

- `desktop.py` starts the window and opens native file dialogs.
- `frontend/src/` contains the React workspaces, shared controls, themes and playback. `frontend/scripts/embed.mjs` prepares the single HTML production build and checks the WebView2 document size.
- `services/desktop_bridge.py` routes named actions to `services/controller.py`. File selections and binary results stay in Python until the user chooses where to save them.
- Python supplies the actual Caesar and Vigenere steps and AES and RSA package sizes. Crypto and AI calls run in the background, and model loading still verifies the SHA-256 manifest.

Run `python -m pytest -q` for the Python tests and `npm.cmd --prefix frontend run typecheck` for the TypeScript check. The desktop checklist covers the window, native dialogs and release build. [T28 checklist](docs/GUI_CHECKLIST.md)

## Run the CustomTkinter interface on a fresh machine

Use a regular desktop installation of Python 3.10 or newer with Tkinter. `main.py` opens this interface. On Windows these steps select Python 3.13 if it is installed.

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

### CustomTkinter screens and navigation

The CustomTkinter interface uses a persistent sidebar with eight views and a Dark/Light theme switch.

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
