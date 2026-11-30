# CryptoGuard AI

CryptoGuard AI is an offline desktop app for learning cryptography and protecting local text and files. Smart Scan combines structured rules and a text classifier, then recommends an operation based on what you want to do.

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
