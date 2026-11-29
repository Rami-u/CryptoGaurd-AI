# PROMPTS.md - CryptoGuard AI build prompts

Run these prompts in order, one after another. Two ways to run them:

- **Automatic (recommended):** `python run_prompts.py` - it feeds each unfinished prompt to Codex (`codex exec`), runs the
  tests, writes the memory log, commits, pushes to GitHub and ticks the box. It stops at the first problem.
- **Manual:** paste this into Codex: `Read AGENTS.md and PROJECT_MEMORY.md, then do the first unticked prompt in PROMPTS.md.`

Rules for this file: keep the heading format `### [ ] PROMPT NN - Title` exactly (the runner reads it). The runner ticks
`[ ]` -> `[x]` when a prompt is done. Prompts marked `[OPTIONAL]` run only when you ask for them.

Suggested plan for the week (deadline Saturday 2026-12-05): Sun 29/11: prompts 00-05. Mon: 06-09. Tue: 10-12 and run the
GUI yourself. Wed: 13-15 and fix problems. Thu: 16 and study. Fri: 17 only if ahead, then 18, rehearse the demo twice.
Saturday is your safety day.

## Phase 0 - Repository

### [x] PROMPT 00 - Repository setup (git + GitHub)

The runner does this step itself (no Codex call). In manual mode, do this yourself:

```
git init
git symbolic-ref HEAD refs/heads/main
# create .gitignore: .venv/ __pycache__/ *.pyc .env *.pem *.key .pytest_cache/ .idea/ .vscode/ dist/ build/ *.egg-info/
git add -A
git commit -m "Initial commit: agent rules, prompts, memory and spec"
gh repo create cryptoguard-ai --private --source=. --remote=origin --push
```

Done when: `git log` shows the first commit and `git remote -v` shows `origin` (if GitHub CLI is logged in).

### [x] PROMPT 01 - Project skeleton and frozen interfaces

Read spec sections 6 and 7.

1. Create the folder layout from spec section 6 (`crypto/`, `ai/`, `ai/models/`, `training/`, `services/`, `gui/`,
   `gui/tabs/`, `data/`, `tests/`, `docs/`), with `__init__.py` where Python needs it. Keep `docs/` as is.
2. Create `requirements.txt` with minimum versions only: cryptography, scikit-learn, numpy, joblib, customtkinter,
   faker, zxcvbn, pytest.
3. Create `pytest.ini` so `python -m pytest -q` works from the project root.
4. Create `crypto/errors.py` with `CryptoError`, `InvalidInputError`, `InvalidKeyError`, `DecryptionError` (spec section 7).
5. Create stub modules with the EXACT public signatures from spec section 7 (`classical`, `aes`, `rsa`, `hashing`,
   `detector`, `password_model`, `recommender`). Bodies raise `NotImplementedError`. Include the dataclasses
   (`Finding`, `RiskReport`, `StrengthResult`, `Recommendation`).
6. Create a placeholder `main.py` that prints a one-line message, and a `README.md` stub (what the project is, how to
   create a virtual environment, install requirements, run tests, run the app).
7. Create empty test files, one per module (`tests/test_classical.py`, ...).
8. If a `.gitignore` already exists keep it and only add missing lines.

Done when: importing every module works, `python -m pytest -q` runs without errors (zero tests is fine), and the file map
in `PROJECT_MEMORY.md` lists every file created.

## Phase 1 - Cryptographic core (spec section 4)

### [x] PROMPT 02 - Classical ciphers (Caesar, Vigenere)

Read spec section 4 (FR-1 to FR-4) and tests T01-T06 in section 10.

- Implement `crypto/classical.py` FROM SCRATCH (no library): Caesar encrypt/decrypt, `caesar_break` (all 25 shifts,
  ranked by English letter-frequency score, best first), Vigenere encrypt/decrypt.
- Case preserved, non-letters unchanged, and in Vigenere non-letters do not advance the key.
- Validation: shift must be an integer 1-25 (reject 0, 26, 3.5, "abc"), Vigenere key must be letters only and not empty.
  Raise `InvalidInputError` with a message that names the field and the rule.
- Tests T01-T06 in `tests/test_classical.py`, including both test vectors from FR-4.
- Add a short comment block explaining why both ciphers are insecure (25 keys; key-length guessing).

Done when: T01-T06 pass.

### [x] PROMPT 03 - SHA-256 and HMAC

Read spec section 4 (FR-12, FR-13) and tests T17-T19.

- Implement `crypto/hashing.py`: `sha256_hex`, `sha256_file` (64 KB chunks), `verify_sha256`, `hmac_sha256_hex`,
  `hmac_verify`. Use `hashlib`, `hmac`, and `hmac.compare_digest` for every comparison.
- Normalise the expected hash before comparing (strip spaces, lower-case).
- Tests T17-T19, including T18: an attacker edits the message and recomputes plain SHA-256 (plain check passes), but the
  HMAC check fails without the secret.

Done when: T17-T19 pass.

### [x] PROMPT 04 - AES-256-GCM with PBKDF2

Read spec section 4 (AES table, FR-5 to FR-7), section 7 (aes signatures) and tests T07-T11.

- Implement `crypto/aes.py` with the `cryptography` library: key = PBKDF2-HMAC-SHA256, 600,000 iterations, random
  16-byte salt; random 12-byte nonce; 16-byte tag. Package = version byte (1) + salt + nonce + ciphertext+tag.
  `encrypt_text` returns Base64 of that package; `encrypt_bytes` returns the raw package.
- Bind the header (version byte + salt) as AES-GCM associated data (AAD), so changing the version or salt also fails
  authentication. Explain this in a comment.
- Empty input and input over 50 MB raise `InvalidInputError`. Wrong password, any modified byte, truncated data and
  non-Base64 text all raise `DecryptionError` with the same message: "Decryption failed: wrong key or the data was modified".
- Put the iteration count in one constant `PBKDF2_ITERATIONS`. Most tests may monkeypatch it to a small value for speed;
  at least one test uses the real value.
- Tests T07-T11 in `tests/test_aes.py`. T09 must flip one byte in each part: version, salt, nonce, ciphertext, tag.
  T07 must include Arabic text and emoji.

Done when: T07-T11 pass.

### [x] PROMPT 05 - RSA (OAEP hybrid, direct mode, PSS signatures)

Read spec section 4 (RSA, FR-8 to FR-11), section 7 (rsa signatures) and tests T12-T16.

- Implement `crypto/rsa.py` with the `cryptography` library: 2048-bit keys, e = 65537, PEM export (private key PKCS8
  with an optional passphrase, public key SubjectPublicKeyInfo).
- `hybrid_encrypt` / `hybrid_decrypt`: random 256-bit AES key encrypts the data with AES-GCM, RSA-OAEP (SHA-256, MGF1
  SHA-256) wraps only that key. Package = version (1 byte) + wrapped key (256 bytes) + nonce (12 bytes) + ciphertext+tag.
- `rsa_encrypt_direct` / `rsa_decrypt_direct`: only to show the size limit; max 190 bytes, longer raises `InvalidInputError`.
- `sign` / `verify`: RSA-PSS, SHA-256, MGF1 SHA-256, salt length 32. `verify` returns `False` for a changed message, a
  changed signature or the wrong key (never raises for those cases).
- Errors: unparsable PEM, wrong passphrase, or a private key used where a public key is needed -> `InvalidKeyError`
  with message "Invalid key". Wrong private key on decrypt or modified package -> `DecryptionError`.
- Tests T12-T16 in `tests/test_rsa.py` (10 MB hybrid round trip included; generate one key pair per test module to keep
  tests fast).

Done when: T12-T16 pass.

## Phase 2 - AI components (spec section 5)

### [x] PROMPT 06 - Sensitive-Data Detector, rule layer

Read spec section 5.1 (Layer 1 and Fusion rule), section 7 (detector) and tests T20-T23.

- Implement the rule layer in `ai/detector.py`: credit card (13-19 digits, spaces or dashes, Luhn), Egyptian national
  ID (14 digits, century digit 2 or 3, valid YYMMDD date, valid governorate code), password disclosure, private key / API
  key (PEM header, AWS access key id), email, Egyptian mobile (010/011/012/015 + 8 digits, optional +20).
- Valid governorate codes: 01 02 03 04 11 12 13 14 15 16 17 18 19 21 22 23 24 25 26 27 28 29 31 32 33 34 35 88.
- Arabic digit support: before matching, convert Arabic-Indic digits (U+0660-0669) and Eastern Arabic-Indic digits
  (U+06F0-06F9) to ASCII digits with a 1-to-1 character mapping, so `Finding.start/end` still point at the ORIGINAL text.
  Comment why this matters (Egyptian users often type numbers with Arabic digits).
- `analyze(text)` returns `RiskReport`. For now `ml_level` is `None` and `ml_probabilities` is empty. Write the fusion
  helper already (final level = higher of rule level and ML level; ML counts only if top probability >= 0.6; ML can raise
  a level but never lower one set by a rule) so the optional ML prompt only has to plug in.
- Reasons list: plain-words messages such as "Valid credit card number".
- Tests T20-T23 in `tests/test_detector.py`, plus one test with Arabic-Indic digits and one for the fusion helper alone.

Done when: T20-T23 pass.

### [x] PROMPT 07 - Password Strength Model, data, evaluation and model integrity check

Read spec section 5.2 and test T25.

- Data: if any CSV exists in `data/raw/` with a password column and a strength label, use it (cite its source in
  `docs/DATA_NOTES.md`). Otherwise build a reproducible SYNTHETIC dataset (fixed random seed) in
  `training/train_password.py`: random strings of different lengths and character classes, dictionary words with digits
  and years, keyboard walks, repeated or sequential patterns, and a small built-in list of very common passwords.
  Label with `zxcvbn` (scores 0-1 Weak, 2 Medium, 3-4 Strong). In `docs/DATA_NOTES.md` say plainly: the data is
  synthetic, labels come from zxcvbn, so agreement with zxcvbn is high by construction and is NOT independent evidence.
- Features (spec 5.2): length, counts of lower/upper/digits/symbols, number of classes, Shannon entropy, character
  1-3-gram signal, membership in the common-password list, repeated/sequential patterns. Do NOT use zxcvbn as a feature.
- Train Logistic Regression and Random Forest, pick the better by validation macro-F1, save with joblib to
  `ai/models/password_model.joblib`.
- Write `ai/models/MANIFEST.json` with the SHA-256 of each model file, and `ai/model_loader.py` that verifies the hash
  (using `crypto/hashing.py`) before `joblib.load`. Missing or mismatching file -> AI feature disabled with a clear message.
- `ai/password_model.py`: `assess(password)` with the rule override (shorter than 8 characters is always Weak), a
  `hints` list, and models loaded once (cached).
- Evaluation: the training script prints and saves to `docs/metrics/password_metrics.md`: accuracy, per-class
  precision/recall/F1, confusion matrix, agreement with the zxcvbn baseline, accuracy on `data/handlabeled_passwords.csv`.
  Numbers come from the script output only.
- Create `data/handlabeled_passwords.csv` with 30 varied passwords and your proposed labels, and add a normal
  (non-BLOCKER) line to `NEEDS_HUMAN.md`: "Review the 30 labels in data/handlabeled_passwords.csv by hand".
- Tests T25 in `tests/test_password_model.py` (`123456` Weak, `Nile-Coffee-Train-92!` Strong, anything under 8 Weak) and a
  test that a tampered model file is rejected.

Done when: T25 and the tamper test pass, and the trained model plus MANIFEST are in the repo.

### [x] PROMPT 08 - Smart Crypto Recommender

Read spec section 5.3 and test T26.

- Implement `ai/recommender.py` exactly as the table in spec 5.3: intent (store/send/verify), risk level, optional verify
  goal (accidental/tampering/author). Return algorithm, tab to open, plain-language rationale and warnings.
- High risk with a Medium password adds a warning (spec 5.3). Caesar and Vigenere are never recommended.
- Invalid intent or goal raises `InvalidInputError`.
- Test T26: parametrised over EVERY row of the table, plus the invalid-input cases.

Done when: T26 passes.

## Phase 3 - Controller and GUI (spec sections 6, 8, 9)

### [x] PROMPT 09 - Controller and background work

Read spec sections 6 and 7 (Errors) and section 9 (workflows).

- Implement `services/controller.py`: the only module the GUI calls. Each operation (classical, AES text/file, RSA
  generate/encrypt/decrypt, hash, HMAC, sign, verify, analyze, recommend, assess password) returns a result object
  `(status, message, data)` where status is `ok`, `warning` or `error`. It catches `CryptoError` and turns it into the
  messages in spec section 7; no exception ever escapes.
- File helpers: read/write files with the 50 MB limit; saving and loading encrypted packages.
- `services/background.py`: a small worker-thread helper. Work runs in a thread and the result goes into a
  `queue.Queue`; the GUI will poll it with `after()`. Explain in a comment why Tkinter must not be touched from threads.
- Models load once at startup. If a model is missing or fails the integrity check, the controller reports "AI features
  disabled" and everything else still works.
- Tests in `tests/test_controller.py`: error mapping, no traceback leaks, AI-disabled path, file limit.

Done when: controller tests pass and all earlier tests still pass.

### [x] PROMPT 10 - GUI shell and Smart Scan tab

Read spec section 8 (Global behavior, Smart Scan details) and section 9 (smart path).

- `main.py` opens `gui/app.py`: CustomTkinter window, minimum size 1000x700, five tabs (only Smart Scan filled in this
  prompt, the others are placeholders), one result bar at the bottom (green/red/amber with icon AND text), spinner and
  disabled button while work runs, shared Copy / Save / Load / Clear buttons wherever output appears.
- Smart Scan tab: text box or load .txt, intent selector (Store/Send/Verify), Analyze, highlighted sensitive spans by
  severity, findings list, risk badge with reasons, recommendation card, Apply (opens the target tab with text and
  algorithm filled in).
- The GUI only calls `services/controller.py` and polls the background queue with `after()`.
- You cannot open a window here: keep the GUI thin and add an import smoke test (skipped when `customtkinter` or a display
  is missing). Add a note in `NEEDS_HUMAN.md`: "Run `python main.py` and look at the Smart Scan tab".

Done when: smoke test passes or is skipped for a valid reason, and nothing else broke.

### [x] PROMPT 11 - AES tab and Classical tab

Read spec section 8 (AES tab details, Classical row), section 9.

- AES tab: text or file input, password with show/hide, confirm-password field, strength bar that scores 200 ms after
  the last keystroke (Weak -> amber warning and an "Use this password anyway" checkbox; Encrypt stays disabled until
  ticked; Medium -> note; Strong -> nothing), Encrypt/Decrypt, Base64 output or recovered text, next-steps line, and
  Clear empties the original text after encrypting.
- Classical tab: text, Caesar or Vigenere, key, Encrypt/Decrypt, "Break it" (Caesar only) showing the ranked list of
  all 25 shifts, and the label "Educational only, not secure".
- Every error shows in the result bar with the exact messages from spec section 9; never a traceback.
- Keep tabs thin (all logic through the controller). Add or extend import smoke tests.

Done when: tests pass. Add to `NEEDS_HUMAN.md`: "Run the AES and Classical tabs by hand".

### [x] PROMPT 12 - RSA tab and Hash / Sign tab

Read spec section 8 (RSA and Hash/Sign rows), section 9 (RSA and integrity workflows).

- RSA tab: text or file, paste or load PEM, optional passphrase, Generate key pair, Export keys, Encrypt, Decrypt, and the
  note explaining why RSA wraps an AES key. Wrong private key -> red result.
- Hash / Sign tab: text or file, mode selector (SHA-256, HMAC, Signature), key or secret, expected hash or signature,
  Compute / Verify / Sign, clear match (green) or mismatch (red), and the explanation that a plain hash only detects
  accidental change.
- Tabs stay thin. Extend the smoke tests.

Done when: tests pass. Add to `NEEDS_HUMAN.md`: "Run the RSA and Hash/Sign tabs by hand".

## Phase 4 - Integration, performance, extras

### [x] PROMPT 13 - Integration test, demo script and GUI checklist

Read spec section 9 (Fixed demo script) and section 10 (T27, T28).

- T27 in `tests/test_integration.py` at controller level, using the exact demo text: analyze (valid card + password
  disclosure -> High), recommend for Store (AES-256-GCM), assess `123456` (Weak) and `Nile-Coffee-Train-92!` (Strong),
  encrypt, decrypt (original text back), flip one character in the middle of the Base64 text, decrypt again ->
  `DecryptionError`.
- Create `docs/GUI_CHECKLIST.md` (T28): a ticked-by-hand checklist (empty fields, invalid inputs, all three result-bar
  states, window resize, every tab's main action, the demo script).
- Create `docs/DEMO_SCRIPT.md`: the six demo steps with exact text to paste and what the audience should see.
- Run the whole test suite, fix any problems, and update the test table (T01-T27 should be `[x]`).
- Update `README.md`: fresh-machine steps (create venv, install, run tests, run app).

Done when: T01-T27 pass.

### [x] PROMPT 14 - Performance benchmark (T29)

Read spec section 10 (Performance benchmark).

- Create `benchmarks/run_benchmarks.py`. Each operation runs 10 times per size and the median is reported. Cover AES-GCM
  encrypt+decrypt with PBKDF2 included (1 KB, 1 MB, 10 MB), PBKDF2 alone, hybrid RSA (1 KB, 1 MB, 10 MB), and direct RSA
  at 190 bytes ("not possible" above). Record CPU and Python version.
- Write results to `docs/benchmarks.md` (a table) and `docs/benchmarks.csv`. Numbers come from the real run only.
- In `docs/benchmarks.md` add a short plain-words explanation of why hybrid encryption exists.

Done when: the script runs and the files are generated from its output.

### [x] PROMPT 15 - Toy RSA demo for understanding the math

Read spec section 2 (Could items).

- Implement `crypto/toy_rsa.py`, clearly labelled "educational, insecure", with the textbook example: p = 61, q = 53,
  n = 3233, phi = 3120, e = 17, d = 2753; encrypting 65 gives 2790 and decrypting 2790 gives 65. Show each step
  (n, phi, e, d, modular exponentiation) in a returned list of strings.
- Add it to the RSA tab as a small "Learn RSA math" section or button that displays the steps. Keep GUI logic thin.
- Tests in `tests/test_toy_rsa.py` for the example numbers above and for validation (non-prime, e not coprime to phi).

Done when: tests pass.

## Phase 5 - Report, slides and study material

### [x] PROMPT 16 - Report, slides and Q&A drafts

Read the assessment rubric in spec section 12 and the "Important notes" in the project instructions.

Create drafts in `docs/` (all numbers copied from real files: `docs/metrics/`, `docs/benchmarks.md`, pytest output):

1. `docs/REPORT_DRAFT.md` (English): overview; each algorithm in simple words with its parameters and WHY they were chosen;
   AI features (data is synthetic - say so, model, metrics, limits); GUI design; testing results (matrix with real
   results); security considerations (spec section 11); conclusion and future work. Put `[TODO: screenshot]` where a
   screenshot is needed.
2. `docs/SLIDES_OUTLINE.md`: 10-12 slides with 3-5 short bullets and speaker notes each, ending with the live demo.
3. `docs/QA_PREP.md` (simple Arabic with English technical terms): about 30 likely instructor questions grouped by
   Caesar/Vigenere, AES, RSA, hashing/HMAC/signatures, AI features, GUI, testing. Short, correct answers. Include one
   question about how AI tools were used while building and how the code was verified, with a draft answer containing
   `[TODO: fill with your own words]`.

Done when: the three files exist and every number in them can be traced to a real output.

## Phase 6 - Optional ML layer and final polish

### [ ] PROMPT 17 - [OPTIONAL] Detector ML layer and ablation

Run this only if the required prompts are done. Read spec section 5.1 (Layer 2, Training data, Evaluation) and test T24.

- Build `training/make_detector_data.py`: synthetic labelled sentences from template FAMILIES (Faker), about 1,000 per
  class (Low/Medium/High). Split train/test by template family so no test sentence shares a template with training.
- `training/train_detector.py`: TF-IDF (word 1-2-grams) + multinomial Logistic Regression, save to
  `ai/models/detector_model.joblib`, update `ai/models/MANIFEST.json`, load through `ai/model_loader.py`.
- Write `data/handwritten_detector_test.csv` with at least 60 sentences (20 per class) in different styles from the
  templates. Add a normal line to `NEEDS_HUMAN.md`: these were drafted by the agent, review and edit them by hand, and
  say so honestly in the report.
- Plug the ML layer into `analyze()` using the fusion helper from PROMPT 06 (threshold 0.6, configurable).
- Evaluation script prints and saves to `docs/metrics/detector_metrics.md`: accuracy, per-class precision/recall/F1,
  confusion matrices on both sets, and an ablation table on the hand-written set: rules only vs ML only vs fused.
- Test T24: rule says High and ML says Low gives final High. Update `README.md` and the metrics section of
  `PROJECT_MEMORY.md`.

Done when: T24 passes and the metrics files come from the script output.

### [x] PROMPT 18 - Final polish and handover

- Run the full test suite and the benchmark if its inputs changed. Fix anything broken.
- Check that every third-party import appears in `requirements.txt`, that `.gitignore` covers secrets, and that no key,
  password or token is in the repository (search the history of the working tree).
- Refresh the numbers in `docs/REPORT_DRAFT.md`, `docs/SLIDES_OUTLINE.md` and `docs/QA_PREP.md` from the latest outputs
  (if the optional ML layer exists, include its metrics and ablation).
- Finalise `README.md` (setup from a fresh virtual environment, run, test, demo steps).
- In `PROJECT_MEMORY.md` add a "Handover" section: what works, what is missing, and the list of things only the human
  can do (GUI checklist T28, reviewing hand-labeled data, screenshots, final report wording, rehearsing the demo twice).

Done when: all tests pass and the Handover section is written.
