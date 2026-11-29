# PROJECT_MEMORY.md - CryptoGuard AI

This file is the project's memory. The agent reads it FIRST in every task and updates it at the END of every task.
Rules: never rewrite old "Log" entries, never invent numbers, only tick a test that really ran and passed.

- Spec: `docs/CryptoGuard AI Project Specification.md`
- Task list: `PROMPTS.md` (the runner `run_prompts.py` executes it one prompt after another)
- Deadline: Saturday 2026-12-05 (solo build, with Codex)

## Current status (rewrite this block every time)

- Last finished prompt: PROMPT 18 - Final polish and handover
- Next prompt: Complete the manual T28 checklist and student review items in Handover. PROMPT 17 remains optional.
- Tests: 49 passed and 53 subtests passed with `python -m pytest -q -p no:cacheprovider`. T29 inputs were unchanged since the measured run.
- Blockers: T28 requires a desktop walkthrough.

## File map (update when files are added or change status)

| Path | Purpose | Status |
| --- | --- | --- |
| .gitignore | Exclude local environments, caches and key files | Ready |
| AGENTS.md | Solo-build instructions and coding rules | Provided |
| PROMPTS.md | Sequential build tasks | Tracking |
| PROJECT_MEMORY.md | Prompt checkpoints, evidence and handover | Updated |
| LEARNING_LOG.md | Arabic study notes | Tracking |
| run_prompts.py | Optional Codex CLI prompt runner using the provided spec filename | Dry-run and path checked |
| docs/CryptoGuard AI Project Specification.md | Project requirements and frozen interfaces | Provided |
| Sheet 3 Cryptography Assignment.docx | Course assignment reference | Provided |
| Project Instructions for Computer Security and Cryptography.pdf.pdf | Course project reference | Provided |
| NEEDS_HUMAN.md | Student setup, checks and Git commands | Ready |
| requirements.txt | Minimum package versions | Ready |
| pytest.ini | Root test discovery | Ready |
| main.py | CustomTkinter entry point with missing-dependency handling | Implemented |
| README.md | Fresh setup, test, benchmark and demo instructions | Updated |
| crypto/__init__.py | Package marker | Ready |
| ai/__init__.py | Package marker | Ready |
| training/__init__.py | Package marker | Ready |
| services/__init__.py | Package marker | Ready |
| gui/__init__.py | Package marker | Ready |
| gui/tabs/__init__.py | Package marker | Ready |
| ai/models/.gitkeep | Tracks the empty directory | Ready |
| data/.gitkeep | Tracks the empty directory | Ready |
| crypto/errors.py | User-facing exception classes | Ready |
| crypto/classical.py | Educational Caesar and Vigenere operations | Implemented |
| crypto/aes.py | AES package encryption and shared PBKDF2 derivation | Implemented |
| crypto/rsa.py | RSA-OAEP, hybrid encryption and RSA-PSS | Implemented |
| crypto/hashing.py | SHA-256, HMAC and streamed file verification | Implemented |
| ai/detector.py | Sensitive content rules and fusion helper | Implemented |
| ai/password_model.py | Password strength result and length rule | Verified with the trained model |
| ai/recommender.py | Risk and intent recommendation table | Implemented |
| tests/test_classical.py | Classical cipher cases T01–T06 | Passing |
| tests/test_aes.py | AES cases T07–T11 | Passing |
| tests/test_rsa.py | RSA cases T12–T16 | Passing |
| tests/test_hashing.py | Hashing and HMAC cases T17–T19 | Passing |
| tests/test_errors.py | Safe error messages and base type | Passing |
| tests/test_detector.py | Detector T20–T24, including repeated space separators | Passing |
| tests/test_password_model.py | T25 length override and Strong readiness check | Passing |
| tests/test_recommender.py | Each recommendation table row and invalid options (T26) | Passing |
| ai/model_loader.py | Verified model cache guarded during initial load | Implemented |
| ai/password_features.py | Shared password feature extraction | Implemented |
| ai/models/MANIFEST.json | SHA-256 checksums of trained artifacts | Verified against the model |
| ai/models/password_model.joblib | Trained Random Forest password model | Generated and verified |
| training/train_password.py | Synthetic data, model selection and evaluation | Trained successfully |
| docs/COMMON_PASSWORDS.txt | Common password examples for training and features | Ready |
| data/handlabeled_passwords.csv | Synthetic examples with proposed review labels | 30 examples, review pending |
| docs/DATA_NOTES.md | Password data provenance and caveats | Ready |
| docs/metrics/password_metrics.md | Password metrics output | Generated |
| tests/test_model_loader.py | Reject a tampered joblib before deserialization | Passing |
| services/controller.py | The GUI-facing crypto, AI, file and worker API | Implemented |
| services/background.py | Thread worker and result queue | Implemented |
| tests/test_controller.py | Errors, AI-disabled behavior and bounded file I/O | Passing |
| tests/test_background.py | Worker queue delivery from another thread | Passing |
| gui/app.py | Desktop routing for all five tabs | Implemented |
| gui/widgets.py | Reusable text, file and PEM controls | Implemented |
| gui/tabs/smart_scan.py | Scan, highlight, risk and Apply workflow | Implemented, desktop check pending |
| tests/test_gui.py | Import smoke test for the app and all tabs | Passing |
| gui/tabs/aes_tab.py | AES input modes and password controls | Implemented, desktop check pending |
| gui/tabs/classical.py | Caesar, Vigenere and ranked candidates | Implemented, desktop check pending |
| gui/tabs/rsa_tab.py | RSA form and educational worksheet display | Implemented, desktop check pending |
| gui/tabs/hash_sign.py | SHA-256, HMAC and RSA-PSS form | Implemented, desktop check pending |
| tests/test_integration.py | T27 fixed demo through controller | Passing |
| docs/GUI_CHECKLIST.md | Manual T28 checklist | Ready for desktop run |
| docs/DEMO_SCRIPT.md | Six-step presentation demo | Ready for rehearsal |
| benchmarks/__init__.py | Benchmark package | Ready |
| benchmarks/run_benchmarks.py | Reproducible crypto benchmark harness | Run successfully |
| docs/benchmarks.md | Measured median timing table with environment | Generated |
| docs/benchmarks.csv | Measured timing data for report charts | Generated |
| crypto/toy_rsa.py | Educational RSA step-by-step worksheet | Implemented |
| tests/test_toy_rsa.py | Textbook numbers and invalid prime/exponent tests | Passing |
| docs/REPORT_DRAFT.md | English report with test matrix and limitations | Draft with measured metrics, screenshots pending |
| docs/SLIDES_OUTLINE.md | Slide outline with speaker notes and live demo | Draft |
| docs/QA_PREP.md | Arabic discussion preparation | Draft |
| docs/benchmark_chart.png | Matplotlib chart from measured CSV | Generated and inspected |

## Decisions (append only: choice, reason in one line)

- Use manual prompt checkpoints because the local spec filename contains spaces and the runner currently expects underscores.
- Keep Git checkpoints local because the GitHub CLI is unavailable.
- Use a local Python 3.13 venv with system site packages to reuse the already-installed cryptography and ML dependencies.
- Write standard-library unittest tests that pytest can also collect, so test logic can run in this workspace.
- Shift ASCII A–Z and a–z only. This defines an alphabet for the English cipher and leaves other scripts intact.
- Rank Caesar candidates by inverse chi-square distance to English letter frequencies.
- Validate expected digests as 64 hexadecimal characters before comparison.
- Use a temporary file rather than a private temporary directory for T17 because the Windows sandbox cannot enter directories created with owner-only ACLs.
- Count the 50 MB limit on plaintext and allow format overhead on decryption so a maximum-size file can round trip.
- Use the hybrid version and wrapped AES key as AAD so edits to either header field fail authentication.
- Enforce 2048 bits and exponent 65537 for imported RSA keys to match the fixed package fields.
- Accept domestic Egyptian mobile numbers and international +20 numbers that omit the domestic trunk zero.
- Return each distinct reason once and order findings by their original text spans.
- Verify a byte buffer and deserialize that same buffer to avoid a check-then-open gap.
- Keep common examples in docs and omit review examples from training and validation.
- Use NumPy's fixed-seed generator for synthetic training data only.
- Map low-risk Store to optional AES with its tab available. Low-risk Send uses `none`.
- The frozen recommendation signature has no password, so the high-risk card gives general guidance and the AES workflow will show the Medium warning when it knows the strength.
- Stage saves in the destination directory and replace only after the whole file has been written.
- Add streamed file verification without changing any frozen signature.
- Allow the encryption envelope or Base64 overhead when loading or saving an encrypted package.
- Discard scan results that refer to text edited during the worker run.
- Use a shared indeterminate progress bar for background work and a second Apply button for the spec's send-by-AES alternative.
- Show password-model unavailability while keeping encryption usable. The minimum-length Weak rule still applies.
- Discard in-flight output if Clear or Apply replaces that tab's content.
- Keep hybrid RSA the default and label direct RSA as the 190-byte demo.
- Give public and private PEM exports separate actions so users choose which key to save.
- Split the model-dependent Strong demo check from the controller crypto checks so the rest of T27 runs without the model.
- Use powers of 1024 for benchmark sizes and include RSA PEM parsing in normal round-trip calls.
- Time the shared PBKDF2 helper directly, with salts prepared before timing.
- Keep the textbook arithmetic as a fixed worksheet action. Modern RSA operations continue to use the cryptography library.
- Record T24 as a fusion-helper pass with supplied probabilities. The optional trained detector is still deferred.
- Draw the measured performance chart with authoring tools already installed on the host. No app dependency is added.
- Point the runner at the existing spec with spaces in its name rather than moving it.
- Skip the Strong tests only when there is no model artifact. A present, invalid artifact fails verification.
- Leave prompts 00, 01, 07, 13 and 18 unticked because at least one required check remains for each.
- Use the configured `origin` and include the newly trained password model in the first project snapshot.

## Test status (spec section 10)

Mark: `[ ]` not written, `[~]` written but not passing, `[x]` passing. Add a short note when useful.

| ID | What | Status | Note |
| --- | --- | --- | --- |
| T01 | Caesar HELLO shift 3 | [x] | unittest |
| T02 | Caesar invalid shift | [x] | unittest |
| T03 | Caesar keeps case and non-letters | [x] | unittest |
| T04 | Caesar break-it ranks correct shift first | [x] | unittest |
| T05 | Vigenere ATTACKATDAWN / LEMON | [x] | unittest |
| T06 | Vigenere invalid key | [x] | unittest |
| T07 | AES round trip (ASCII, Arabic, emoji), empty rejected | [x] | unittest, real PBKDF2 count |
| T08 | AES wrong password | [x] | unittest |
| T09 | AES flipped byte (salt, nonce, ciphertext, tag, version) | [x] | unittest |
| T10 | AES same text twice gives different output | [x] | unittest |
| T11 | AES truncated / non-Base64 input | [x] | unittest |
| T12 | RSA hybrid round trip 1 KB and 10 MB | [x] | unittest |
| T13 | RSA wrong private key | [x] | unittest |
| T14 | RSA direct mode 190 vs 191 bytes | [x] | unittest |
| T15 | RSA garbage PEM | [x] | unittest |
| T16 | RSA-PSS valid / changed message, signature, key | [x] | unittest |
| T17 | SHA-256 abc, empty, file | [x] | unittest |
| T18 | Hash vs HMAC against an attacker who edits the message | [x] | unittest |
| T19 | HMAC wrong key / changed message | [x] | unittest |
| T20 | Detector card number + changed last digit | [x] | unittest |
| T21 | Detector 16-digit order ID fails Luhn | [x] | unittest |
| T22 | Detector 14-digit number with month 13 | [x] | unittest |
| T23 | Detector password disclosure High / meeting text Low | [x] | unittest |
| T24 | Detector fusion: rule High + ML Low = High | [x] | unittest fusion helper with a supplied Low probability result |
| T25 | Password model 123456 / strong passphrase / under 8 chars | [x] | pytest, including the trained model |
| T26 | Recommender every row of the table | [x] | unittest |
| T27 | Integration: the demo script, flipped byte fails | [x] | pytest, including the Strong passphrase step |
| T28 | GUI manual checklist (human) | [ ] | |
| T29 | Performance benchmark | [x] | 10 samples per measurement; table and CSV generated |

## AI metrics (copy numbers from script output only; say where they came from)

- Password model: Random Forest selected by validation macro-F1 of 0.8749. Held-out accuracy 0.9611 and macro-F1 0.9282 on 437 synthetic examples. zxcvbn agreement 0.9611. Accuracy on 30 proposed hand labels 0.6667. See `docs/metrics/password_metrics.md`.
- Detector ML layer: optional prompt, not run.

## Known issues / TODO

- T28 needs a desktop walkthrough. CustomTkinter imports passed.
- The proposed labels and draft screenshots need student review.

## Handover

### Verified here

- Caesar and Vigenere, AES-GCM, RSA-OAEP, RSA-PSS, SHA-256 and HMAC passed their tests. The controller also round-tripped files through AES and RSA and verified file integrity in all three modes.
- Smart Scan rules, Arabic digit spans, intent recommendations and the fusion helper passed. The rule scan works without the optional detector classifier.
- The fixed demo's scan, encryption, tamper rejection and signature checks passed. T29 ran with 10 samples per measurement and generated its table, CSV and report chart.
- The desktop smoke test passed. The password loader rejected altered bytes, and the generated model's SHA-256 matched its manifest.
- The dependency imports match `requirements.txt`. The staged project snapshot targets `origin/main` on `Rami-u/CryptoGaurd-AI`.

### Pending checks

- Review the 30 proposed labels in `data/handlabeled_passwords.csv` by hand.
- Complete T28 using `docs/GUI_CHECKLIST.md`. Capture the report screenshots, finalize the report wording and slides, and rehearse `docs/DEMO_SCRIPT.md` twice.
- PROMPT 17 is optional and was deferred.

## Log (append only, newest at the bottom)

Entry template:

```
### PROMPT NN - title (YYYY-MM-DD)
- Did: ...
- Files: ...
- Tests: X passed / Y failed (command used)
- Decisions: ...
- Next: ...
```

(first entry goes here)

### PROMPT 00 - Repository setup (git + GitHub) (2026-11-29)
- Did: Initialized Git on `main` and added ignore rules for credentials and local Python files.
- Files: .gitignore, AGENTS.md, PROMPTS.md, PROJECT_MEMORY.md, LEARNING_LOG.md, run_prompts.py, docs/CryptoGuard AI Project Specification.md, Sheet 3 Cryptography Assignment.docx, Project Instructions for Computer Security and Cryptography.pdf.pdf, NEEDS_HUMAN.md
- Tests: `python -m pytest -q` unavailable because the default Python has no pytest. No suite exists yet.
- Decisions: Use manual prompt checkpoints because the local spec filename contains spaces and the runner currently expects underscores. Keep Git checkpoints local because the GitHub CLI is unavailable.
- Next: PROMPT 01 - Project skeleton and frozen interfaces

### PROMPT 01 - Project skeleton and frozen interfaces (2026-11-29)
- Did: Created the package layout, requirements, public interfaces and test placeholders.
- Files: requirements.txt, pytest.ini, main.py, README.md, crypto/__init__.py, ai/__init__.py, training/__init__.py, services/__init__.py, gui/__init__.py, gui/tabs/__init__.py, ai/models/.gitkeep, data/.gitkeep, crypto/errors.py, crypto/classical.py, crypto/aes.py, crypto/rsa.py, crypto/hashing.py, ai/detector.py, ai/password_model.py, ai/recommender.py, tests/test_classical.py, tests/test_aes.py, tests/test_rsa.py, tests/test_hashing.py, tests/test_errors.py, tests/test_detector.py, tests/test_password_model.py, tests/test_recommender.py
- Tests: All scaffold imports and the placeholder entry point succeeded. `unittest` collected 0 tests. `pytest` could not run because it is unavailable.
- Decisions: Use a local Python 3.13 venv with system site packages to reuse the already-installed cryptography and ML dependencies. Write standard-library unittest tests that pytest can also collect, so test logic can run in this workspace.
- Next: PROMPT 02 - Classical ciphers (Caesar, Vigenere)

### PROMPT 02 - Classical ciphers (Caesar, Vigenere) (2026-11-29)
- Did: Implemented Caesar and Vigenere, input checks and Caesar candidate ranking.
- Files: crypto/classical.py, tests/test_classical.py
- Tests: 7 passed with `python -m unittest discover -s tests -q`. pytest unavailable.
- Decisions: Shift ASCII A–Z and a–z only. This defines an alphabet for the English cipher and leaves other scripts intact. Rank Caesar candidates by inverse chi-square distance to English letter frequencies.
- Next: PROMPT 03 - SHA-256 and HMAC

### PROMPT 03 - SHA-256 and HMAC (2026-11-29)
- Did: Implemented streaming SHA-256 and HMAC with normalized, constant-time digest checking.
- Files: crypto/hashing.py, tests/test_hashing.py
- Tests: 11 passed with `python -m unittest discover -s tests -q`. pytest unavailable.
- Decisions: Validate expected digests as 64 hexadecimal characters before comparison. Use a temporary file rather than a private temporary directory for T17 because the Windows sandbox cannot enter directories created with owner-only ACLs.
- Next: PROMPT 04 - AES-256-GCM with PBKDF2

### PROMPT 04 - AES-256-GCM with PBKDF2 (2026-11-29)
- Did: Implemented AES package encryption and decryption with a fresh salt and nonce, authenticated header, UTF-8 and Base64.
- Files: crypto/aes.py, tests/test_aes.py, tests/test_errors.py
- Tests: 18 passed with `python -m unittest discover -s tests -q`, including T07 at 600,000 PBKDF2 rounds. pytest unavailable.
- Decisions: Count the 50 MB limit on plaintext and allow format overhead on decryption so a maximum-size file can round trip.
- Next: PROMPT 05 - RSA (OAEP hybrid, direct mode, PSS signatures)

### PROMPT 05 - RSA (OAEP hybrid, direct mode, PSS signatures) (2026-11-29)
- Did: Implemented 2048-bit PEM keypairs, OAEP hybrid and direct encryption, and PSS signing and verification.
- Files: crypto/rsa.py, tests/test_rsa.py
- Tests: 23 passed with `python -m unittest discover -s tests -q`, including the 10 MB hybrid round trip. pytest unavailable.
- Decisions: Use the hybrid version and wrapped AES key as AAD so edits to either header field fail authentication. Enforce 2048 bits and exponent 65537 for imported RSA keys to match the fixed package fields.
- Next: PROMPT 06 - Sensitive-Data Detector, rule layer

### PROMPT 06 - Sensitive-Data Detector, rule layer (2026-11-29)
- Did: Implemented the structured data rules, Arabic digit normalization, risk reasons and confidence-gated fusion.
- Files: ai/detector.py, tests/test_detector.py
- Tests: 31 passed with `python -m unittest discover -s tests -q`. pytest unavailable.
- Decisions: Accept domestic Egyptian mobile numbers and international +20 numbers that omit the domestic trunk zero. Return each distinct reason once and order findings by their original text spans.
- Next: PROMPT 07 - Password Strength Model, data, evaluation and model integrity check

### PROMPT 07 - Password Strength Model, data, evaluation and model integrity check (2026-11-29)
- Did: Added deterministic synthetic generation, password features, two-model training, evaluation reporting, the proposed labels and a verified joblib loader. `python -m training.train_password` needs zxcvbn.
- Files: ai/model_loader.py, ai/password_features.py, ai/password_model.py, ai/models/MANIFEST.json, training/train_password.py, docs/COMMON_PASSWORDS.txt, data/handlabeled_passwords.csv, docs/DATA_NOTES.md, docs/metrics/password_metrics.md, tests/test_password_model.py, tests/test_model_loader.py
- Tests: 34 passed and 1 skipped with `python -m unittest discover -s tests -q`. The T25 long-passphrase case needs a trained model. pytest unavailable.
- Decisions: Verify a byte buffer and deserialize that same buffer to avoid a check-then-open gap. Keep common examples in docs and omit review examples from training and validation. Use NumPy's fixed-seed generator for synthetic training data only.
- Next: PROMPT 08 - Smart Crypto Recommender

### PROMPT 08 - Smart Crypto Recommender (2026-11-29)
- Did: Implemented the Store, Send and Verify recommendations, with the high-risk password guidance.
- Files: ai/recommender.py, tests/test_recommender.py
- Tests: 36 passed and 1 skipped with `python -m unittest discover -s tests -q`. pytest unavailable.
- Decisions: Map low-risk Store to optional AES with its tab available. Low-risk Send uses `none`. The frozen recommendation signature has no password, so the high-risk card gives general guidance and the AES workflow will show the Medium warning when it knows the strength.
- Next: PROMPT 09 - Controller and background work

### PROMPT 09 - Controller and background work (2026-11-29)
- Did: Implemented safe result mapping, bounded file I/O, model startup status, and worker queue delivery for every app operation.
- Files: services/controller.py, services/background.py, tests/test_controller.py, tests/test_background.py, crypto/hashing.py, ai/model_loader.py
- Tests: 42 passed and 1 skipped with `python -m unittest discover -s tests -q`. pytest unavailable.
- Decisions: Stage saves in the destination directory and replace only after the whole file has been written. Add streamed file verification without changing any frozen signature. Allow the encryption envelope or Base64 overhead when loading or saving an encrypted package.
- Next: PROMPT 10 - GUI shell and Smart Scan tab

### PROMPT 10 - GUI shell and Smart Scan tab (2026-11-29)
- Did: Built the single window, shared result and file controls, and the Smart Scan workflow with recommendation routing.
- Files: main.py, gui/app.py, gui/widgets.py, gui/tabs/smart_scan.py, tests/test_gui.py
- Tests: 42 passed and 2 skipped with `python -m unittest discover -s tests -q`. GUI files compiled, and `python main.py` reported missing CustomTkinter without a traceback.
- Decisions: Discard scan results that refer to text edited during the worker run. Use a shared indeterminate progress bar for background work and a second Apply button for the spec's send-by-AES alternative.
- Next: PROMPT 11 - AES tab and Classical tab

### PROMPT 11 - AES tab and Classical tab (2026-11-29)
- Did: Wired AES text and file workflows, password confirmation and debounced assessment. Added the educational Classical tab and ranked Caesar results.
- Files: gui/tabs/aes_tab.py, gui/tabs/classical.py, gui/widgets.py, gui/app.py
- Tests: 42 passed and 2 skipped with `python -m unittest discover -s tests -q`. All GUI files compiled. Desktop verification pending.
- Decisions: Show password-model unavailability while keeping encryption usable. The minimum-length Weak rule still applies. Discard in-flight output if Clear or Apply replaces that tab's content.
- Next: PROMPT 12 - RSA tab and Hash / Sign tab

### PROMPT 12 - RSA tab and Hash / Sign tab (2026-11-29)
- Did: Wired RSA encrypted text/files and PEM handling, plus SHA-256, HMAC and RSA-PSS input and result workflows.
- Files: gui/tabs/rsa_tab.py, gui/tabs/hash_sign.py, gui/widgets.py, gui/app.py, tests/test_gui.py
- Tests: 42 passed and 2 skipped with `python -m unittest discover -s tests -q`. All five GUI tabs compiled. Desktop verification pending.
- Decisions: Keep hybrid RSA the default and label direct RSA as the 190-byte demo. Give public and private PEM exports separate actions so users choose which key to save.
- Next: PROMPT 13 - Integration test, demo script and GUI checklist

### PROMPT 13 - Integration test, demo script and GUI checklist (2026-11-29)
- Did: Automated the fixed demo controller path and added the six-step demo, manual GUI checklist and fresh-machine commands.
- Files: tests/test_integration.py, docs/GUI_CHECKLIST.md, docs/DEMO_SCRIPT.md, README.md
- Tests: 44 passed and 3 skipped with `python -m unittest discover -s tests -q`. T27 scan, encryption, tamper rejection and signature cases passed. Strong-assessment steps and the GUI import were skipped.
- Decisions: Split the model-dependent Strong demo check from the controller crypto checks so the rest of T27 runs without the model.
- Next: PROMPT 14 - Performance benchmark (T29)

### PROMPT 14 - Performance benchmark (T29) (2026-11-29)
- Did: Timed the required operations with 10 samples per measurement and generated the table and CSV from the same run.
- Files: benchmarks/__init__.py, benchmarks/run_benchmarks.py, docs/benchmarks.md, docs/benchmarks.csv, crypto/aes.py
- Tests: 44 passed and 3 skipped with `python -m unittest discover -s tests -q`. T29 completed and its CSV was checked.
- Decisions: Use powers of 1024 for benchmark sizes and include RSA PEM parsing in normal round-trip calls. Time the shared PBKDF2 helper directly, with salts prepared before timing.
- Next: PROMPT 15 - Toy RSA demo for understanding the math

### PROMPT 15 - Toy RSA demo for understanding the math (2026-11-29)
- Did: Added the tiny-integer RSA worksheet, parameter validation and a Learn RSA math button.
- Files: crypto/toy_rsa.py, tests/test_toy_rsa.py, gui/tabs/rsa_tab.py
- Tests: 46 passed and 3 skipped with `python -m unittest discover -s tests -q`. Both textbook example tests passed.
- Decisions: Keep the textbook arithmetic as a fixed worksheet action. Modern RSA operations continue to use the cryptography library.
- Next: PROMPT 16 - Report, slides and Q&A drafts

### PROMPT 16 - Report, slides and Q&A drafts (2026-11-29)
- Did: Drafted the English report, live-demo slide outline and Arabic discussion answers from the specification and local evidence.
- Files: docs/REPORT_DRAFT.md, docs/SLIDES_OUTLINE.md, docs/QA_PREP.md, docs/benchmark_chart.png, tests/test_detector.py
- Tests: 46 passed and 3 skipped with `python -m unittest discover -s tests -q`. Verified the 29-row matrix, 11-slide outline, 30 Q&A entries and benchmark PNG.
- Decisions: Record T24 as a fusion-helper pass with supplied probabilities. The optional trained detector is still deferred. Draw the measured performance chart with authoring tools already installed on the host. No app dependency is added.
- Next: PROMPT 18 - Final polish and handover (PROMPT 17 is optional)

### PROMPT 18 - Final polish and handover (2026-11-29)
- Did: Verified Python 3.10 syntax, imports, secret patterns, file workflows, safe model loading with a test fixture, and the generated drafts. Prepared the handover and fixed the runner's spec path.
- Files: run_prompts.py, README.md, ai/detector.py, tests/test_detector.py, tests/test_password_model.py, tests/test_integration.py, NEEDS_HUMAN.md, PROJECT_MEMORY.md
- Tests: 46 passed and 3 skipped with `python -m unittest discover -s tests -q`. `python -m pytest -q` could not start. T29 inputs were unchanged since the measured run.
- Decisions: Point the runner at the existing spec with spaces in its name rather than moving it. Skip the Strong tests only when there is no model artifact. A present, invalid artifact fails verification. Leave prompts 00, 01, 07, 13 and 18 unticked because at least one required check remains for each.
- Next: Finish the blocked checks for PROMPT 00, 01, 07, 13 and 18 using Handover. PROMPT 17 remains optional.

### PROMPT 00 - Initial project publish (2026-11-29)
- Did: Verified the configured GitHub remote was empty, trained the password model and prepared the first project commit on `main`.
- Files: ai/models/password_model.joblib, ai/models/MANIFEST.json, docs/metrics/password_metrics.md, docs/REPORT_DRAFT.md, docs/SLIDES_OUTLINE.md, docs/QA_PREP.md, .gitignore, PROMPTS.md, NEEDS_HUMAN.md, PROJECT_MEMORY.md, LEARNING_LOG.md
- Tests: 49 passed and 53 subtests passed (`python -m pytest -q -p no:cacheprovider`).
- Decisions: Include the verified trained model and its real evaluation. Ignore temporary pytest cache directories.
- Next: Run the desktop checklist and review the proposed hand labels.

## Auto log (written by run_prompts.py after every prompt - do not edit by hand)
