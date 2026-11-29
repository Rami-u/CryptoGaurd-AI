# AGENTS.md - Rules for the coding agent (CryptoGuard AI)

You are helping ONE student (Rami) build a university project alone, in about one week.
He must be able to explain every file in the discussion, so **clear and simple beats clever**.

## 1. Sources of truth (read in this order)

1. `PROJECT_MEMORY.md` - what is already done. Read it FIRST, every time.
2. `docs/CryptoGuard_AI_Project_Specification.md` - the spec (parameters, interfaces, test IDs T01-T29).
   Read only the sections named in your task, not the whole file.
3. `PROMPTS.md` - the task list. Do ONLY the task you were given.

If this file and the spec disagree, section 2 below wins; for everything else the spec wins.

## 2. Solo-build overrides (the spec was written for a team of 5-8)

- Ignore team roles, role merging and week-based milestones (spec section 12). One person, deadline Saturday 2026-12-05.
- Priority: Must > Should > Could (spec section 2). Respect the Non-goals. Do not add features nobody asked for.
- The app GUI language is English. Code comments and docstrings: simple English.
- Public function signatures in spec section 7 are frozen. Do not change them. If you truly must, add a
  line under "Decisions" in `PROJECT_MEMORY.md` explaining why and keep the old behaviour working.

## 3. Workflow for every task

1. Read `PROJECT_MEMORY.md`, then the spec sections your task names.
2. Look at what already exists. A task can be re-run after a failure: continue the work, never duplicate files or code.
3. Implement. Write the tests in the same task (use the spec's test IDs in test names, e.g. `test_T08_wrong_password`).
4. Run `python -m pytest -q`. Fix failures. Never finish with failing tests.
5. Update `PROJECT_MEMORY.md` and `LEARNING_LOG.md` (section 9).
6. Final answer to the student: at most 10 lines - what you did, what passed, anything he must do by hand.

## 4. Cryptography rules (hard rules)

- Caesar and Vigenere are written from scratch (educational). **Everything else uses a library**: `cryptography`,
  `hashlib`, `hmac`, `secrets`, `os.urandom`. Never write your own AES, RSA, SHA, PBKDF2 or padding.
- Randomness for keys, salts, nonces: `os.urandom` or `secrets` only. Never `random`.
- AES-256-GCM with PBKDF2-HMAC-SHA256 (600,000 iterations), fresh 16-byte salt and fresh 12-byte nonce on every
  encryption. Never ECB or CBC. Never reuse a nonce. No MD5 or SHA-1 for any security purpose.
- Wrong password, wrong key and modified data all raise the SAME `DecryptionError` with the SAME message.
  Never return partial plaintext.
- Compare hashes, HMACs and tags with `hmac.compare_digest`.
- RSA: OAEP (SHA-256) for encryption, PSS (SHA-256, salt length 32) for signatures, never raw RSA. Hybrid for large data.
- Every constant that matters (iterations, key sizes, limits) lives in ONE named constant with a comment saying why.

## 5. Security and privacy rules for the code

- No network calls at runtime. No telemetry. The app works fully offline.
- Never log, print, or store passwords, keys or plaintext. No `print` of secrets, not even while debugging.
- No hard-coded secrets, keys or passwords anywhere except obvious test/demo strings inside `tests/` and `docs/`.
- Validate all input at the module boundary and raise the right `CryptoError` subclass (spec section 7).
  The GUI never shows a traceback.
- Never commit: `.env`, `*.pem`, `*.key`, virtual environments, `__pycache__`.
- Trained models are loaded with `joblib`. Before loading, verify the file's SHA-256 against `ai/models/MANIFEST.json`
  (use `crypto/hashing.py`). If a model file is missing or does not match, the AI feature is disabled with a clear
  message; the app still starts.

## 6. Code style

- Python 3.10+ compatible. Type hints on public functions. Short functions. Meaningful names.
- Every module starts with a 2-4 line docstring: what it does and WHY it is built this way.
- Comment the *reason* for each crypto choice in one line (the student will be asked "why?").
- `crypto/` never imports from `ai/`, `services/` or `gui/`. `ai/` never imports from `gui/`. `gui/` only calls
  `services/controller.py`. The GUI contains no cryptographic logic.
- Slow work (PBKDF2, key generation, big files, inference) runs in a worker thread. Tkinter widgets are touched
  ONLY from the main thread: workers put results in a `queue.Queue` and the GUI polls it with `after()`.
- Dependencies: only those in the spec (cryptography, scikit-learn, numpy, joblib, customtkinter, faker, zxcvbn,
  pytest). Anything else needs a reason written in `PROJECT_MEMORY.md` under "Decisions".
  Every third-party import must appear in `requirements.txt` (use `>=` minimum versions, no exact pins).

## 7. Tests

- Every module has its own `tests/test_*.py`. Both success and failure cases (wrong key, modified data, bad input).
- Tests must be fast: PBKDF2 at 600,000 iterations is slow, so most tests may monkeypatch the iteration constant
  to a small number, but at least one test must use the real value.
- You cannot open a GUI window in the sandbox. Keep the GUI thin, test the controller instead, and for `gui/` only
  add an import smoke test that is skipped when `customtkinter` or a display is missing.
- Update the test table in `PROJECT_MEMORY.md` (mark a test only when it really ran and passed).

## 8. Git and GitHub

- Branch `main`. Never rewrite history. Never force-push. Never delete the remote.
- If your task text says "the runner handles git": do NOT run `git commit` or `git push`.
- Otherwise (manual mode): at the end of the task run `git add -A`, then
  `git commit -m "PROMPT NN: <title>"`, then `git push` if a remote exists. If git or the network is blocked by the
  sandbox, do not fight it: write the exact commands in `NEEDS_HUMAN.md` and continue.
- Do not edit `PROMPTS.md` except to tick the box (`[ ]` -> `[x]`) of the prompt you finished in manual mode.
- Do not edit anything in `docs/CryptoGuard_AI_Project_Specification.md`.

## 9. Memory and learning log (the student reads these every day)

At the end of EVERY task:

1. `PROJECT_MEMORY.md`
   - Rewrite the block "Current status" (last finished prompt, what is next, blockers).
   - Update the file map and the test table.
   - Append one entry at the end of "Log" using the template in that file. Never rewrite old log entries.
   - Add to "Decisions" every choice that was not dictated by the spec, with the reason in one line.
2. `LEARNING_LOG.md` - append an entry in **simple Arabic** (keep English technical terms): what we built, why this
   design, the one core idea to understand, and one question the instructor might ask with a short answer.
   Maximum 12 lines per entry.

## 10. Honesty rules

- Never invent numbers. Accuracy, F1, timings and test counts must be copied from real script/test output.
- Never say a test passed unless you ran it. If you could not run something, say so in `PROJECT_MEMORY.md`.
- Synthetic data is always called synthetic, in code comments, docs and reports.
- Do not hide problems: unfinished or weak parts go under "Known issues".

## 11. When you are stuck

- Fix it yourself at most twice. After that stop and write in `NEEDS_HUMAN.md`.
- A line starting with `BLOCKER:` means "I cannot continue" and the runner will stop. Use it only when you cannot
  finish the task. Things the student should review later (for example hand-labeled data) are normal lines
  `- [ ] ...` without `BLOCKER:`.

## 12. Sandbox notes

- The network may be blocked. Do not try to bypass it and do not install system packages. Python packages are
  installed from `requirements.txt` by the runner (or by the student).
- If a library is missing, add it to `requirements.txt`, tell the student in `NEEDS_HUMAN.md`, and write code that fails
  with a clear message instead of crashing.
