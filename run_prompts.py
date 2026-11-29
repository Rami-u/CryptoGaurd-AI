#!/usr/bin/env python3
"""
run_prompts.py - runs the prompts in PROMPTS.md one after another with Codex CLI.

Run it from the project folder with your virtual environment activated:

    python run_prompts.py --dry-run             list the prompts and their status
    python run_prompts.py                       run every unfinished, non-optional prompt in order
    python run_prompts.py --only 4              run one prompt
    python run_prompts.py --from 4 --until 6    run a range
    python run_prompts.py --only 17             run an [OPTIONAL] prompt
    python run_prompts.py --only 18 --force     run a prompt again even if it is ticked

For every prompt the runner does:
    install requirements -> codex exec -> run tests (with a short fix loop)
    -> write one line in PROJECT_MEMORY.md -> tick the box in PROMPTS.md -> git commit + push

It stops at the first problem, so nothing runs wild. Git, GitHub and pip are done by this script (outside the Codex
sandbox, which may block the network). Codex only edits files and runs the tests.
"""
from __future__ import annotations

import argparse
import datetime as dt
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROMPTS = ROOT / "PROMPTS.md"
MEMORY = ROOT / "PROJECT_MEMORY.md"
NEEDS_HUMAN = ROOT / "NEEDS_HUMAN.md"
SPEC = ROOT / "docs" / "CryptoGuard AI Project Specification.md"

HEAD_RE = re.compile(r"^### \[( |x)\] PROMPT (\d+) - (.+?)\s*$")

GITIGNORE = """\
# Python
.venv/
venv/
__pycache__/
*.pyc
.pytest_cache/
*.egg-info/
dist/
build/
# Secrets - never commit these
.env
*.pem
*.key
# Editors
.idea/
.vscode/
"""

WRAPPER = """\
You are working inside the CryptoGuard AI repository (the current directory).
FIRST read AGENTS.md (your rules) and PROJECT_MEMORY.md (what has been done so far).
Then do ONLY the task below, following AGENTS.md exactly.
The runner script handles git and pip: do NOT run git commit, git push or pip install yourself.
If you add a package, put it in requirements.txt and say so in PROJECT_MEMORY.md.
When the task is finished: run `python -m pytest -q`, then update PROJECT_MEMORY.md and LEARNING_LOG.md as AGENTS.md describes.

=== TASK: PROMPT {num} - {title} ===
{body}
"""

FIX_WRAPPER = """\
You are working inside the CryptoGuard AI repository (the current directory). Read AGENTS.md first.
The tests failed after you finished PROMPT {num} - {title}. Here is the end of the pytest output:

{tail}

Fix the code so the tests pass. Change a test only if the test itself is wrong according to the spec
(and write the reason in PROJECT_MEMORY.md under Decisions). Do not run git or pip. Run `python -m pytest -q` again,
and update PROJECT_MEMORY.md if you changed anything important.
"""


def say(message: str = "") -> None:
    print(message, flush=True)


def run(cmd, *, capture: bool = False, input_text: str | None = None, timeout: int | None = None):
    """Run a command in the project folder with UTF-8 text handling."""
    return subprocess.run(
        cmd,
        cwd=ROOT,
        text=True,
        encoding="utf-8",
        errors="replace",
        capture_output=capture,
        input=input_text,
        timeout=timeout,
    )


def git(*args: str):
    return run(["git", *args], capture=True)


# ----------------------------------------------------------------------------- PROMPTS.md parsing

def parse_prompts() -> list[dict]:
    """Read PROMPTS.md. A prompt starts at '### [ ] PROMPT NN - Title' and ends at the next heading.
    Lines inside ``` fences are never treated as headings."""
    prompts: list[dict] = []
    current: dict | None = None
    in_fence = False
    for line in PROMPTS.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            in_fence = not in_fence
        if not in_fence:
            match = HEAD_RE.match(line)
            if match:
                current = {
                    "num": int(match.group(2)),
                    "num_str": match.group(2),
                    "title": match.group(3),
                    "done": match.group(1) == "x",
                    "body": [],
                }
                prompts.append(current)
                continue
            if line.startswith("# ") or line.startswith("## "):
                current = None
                continue
        if current is not None:
            current["body"].append(line)
    for prompt in prompts:
        prompt["body"] = "\n".join(prompt["body"]).strip()
    return prompts


def mark_done(num_str: str) -> None:
    text = PROMPTS.read_text(encoding="utf-8")
    pattern = rf"^### \[ \] (PROMPT {re.escape(num_str)} - )"
    PROMPTS.write_text(re.sub(pattern, r"### [x] \1", text, count=1, flags=re.M), encoding="utf-8")


def select(prompts: list[dict], args) -> list[dict]:
    chosen = []
    for prompt in prompts:
        n = prompt["num"]
        if args.only is not None and n != args.only:
            continue
        if args.start is not None and n < args.start:
            continue
        if args.until is not None and n > args.until:
            continue
        if prompt["done"] and not args.force:
            continue
        if "[OPTIONAL]" in prompt["title"] and args.only != n and not args.optional:
            continue
        chosen.append(prompt)
    return chosen


# ----------------------------------------------------------------------------- git and GitHub

def ensure_gitignore() -> None:
    path = ROOT / ".gitignore"
    if not path.exists():
        path.write_text(GITIGNORE, encoding="utf-8")
        return
    existing = path.read_text(encoding="utf-8")
    missing = [l for l in GITIGNORE.splitlines() if l and not l.startswith("#") and l not in existing]
    if missing:
        path.write_text(existing.rstrip() + "\n" + "\n".join(missing) + "\n", encoding="utf-8")


def has_origin() -> bool:
    return "origin" in git("remote").stdout.split()


def setup_repo(args) -> bool:
    """PROMPT 00: git init, first commit, and (if GitHub CLI is ready) a private GitHub repo with push."""
    if shutil.which("git") is None:
        say("git is not installed. Install Git first, then run again.")
        return False
    if not (ROOT / ".git").exists():
        git("init")
        git("symbolic-ref", "HEAD", "refs/heads/main")
        say("Created a new git repository (branch main).")
    ensure_gitignore()

    if not git("config", "user.name").stdout.strip() or not git("config", "user.email").stdout.strip():
        say("Git does not know who you are. Run these two commands once, then run again:")
        say('  git config --global user.name "Your Name"')
        say('  git config --global user.email "you@example.com"')
        return False

    git("add", "-A")
    if git("diff", "--cached", "--quiet").returncode != 0:
        result = git("commit", "-m", "Initial commit: agent rules, prompts, memory and spec")
        if result.returncode != 0:
            say("The first commit failed:\n" + (result.stderr or result.stdout))
            return False
        say("First commit done.")

    if args.no_github:
        say("Skipping GitHub (--no-github). The project stays local.")
        return True
    if has_origin():
        say("GitHub remote 'origin' already exists.")
        return True

    gh = shutil.which("gh")
    if gh is None:
        say("GitHub CLI (gh) was not found. The project stays local for now.")
        say("To create the repo later: install gh, run `gh auth login`, then `python run_prompts.py --only 0 --force`.")
        return True
    if run([gh, "auth", "status"], capture=True).returncode != 0:
        say("GitHub CLI is not logged in. Run `gh auth login`, then `python run_prompts.py --only 0 --force`.")
        say("Continuing locally for now.")
        return True

    visibility = "--public" if args.public else "--private"
    say(f"Creating GitHub repository '{args.repo_name}' ({visibility[2:]}) and pushing ...")
    result = run([gh, "repo", "create", args.repo_name, visibility, "--source=.", "--remote=origin", "--push"])
    if result.returncode != 0:
        say("Creating the GitHub repo failed (see the message above). Continuing locally; fix it later with --only 0 --force.")
    return True


def commit_and_push(num_str: str, title: str) -> None:
    git("add", "-A")
    if git("diff", "--cached", "--quiet").returncode == 0:
        say("Nothing new to commit.")
        return
    result = git("commit", "-m", f"PROMPT {num_str}: {title}")
    if result.returncode != 0:
        say("Commit failed:\n" + (result.stderr or result.stdout))
        return
    say(f"Committed: PROMPT {num_str}: {title}")
    if has_origin():
        push = git("push", "-u", "origin", "HEAD")
        if push.returncode != 0:
            say("Push failed (no internet or no access?). The commit is saved locally; the next push will include it.")
        else:
            say("Pushed to GitHub.")


# ----------------------------------------------------------------------------- tests, deps, memory

def install_requirements() -> None:
    req = ROOT / "requirements.txt"
    if not req.exists():
        return
    result = run([sys.executable, "-m", "pip", "install", "-q", "-r", str(req)], capture=True)
    if result.returncode != 0:
        say("Warning: pip could not install requirements.txt:")
        say("\n".join((result.stdout + result.stderr).strip().splitlines()[-8:]))


def run_tests() -> tuple[bool, str, str]:
    """Return (ok, tail_of_output, one_line_summary). 'No tests collected' (exit code 5) counts as ok."""
    if not (ROOT / "tests").exists():
        return True, "", "no tests folder yet"
    result = run([sys.executable, "-m", "pytest", "-q"], capture=True)
    lines = [l for l in (result.stdout + result.stderr).strip().splitlines() if l.strip()]
    tail = "\n".join(lines[-40:])
    summary = lines[-1] if lines else "no output"
    return result.returncode in (0, 5), tail, summary


def blockers() -> list[str]:
    if not NEEDS_HUMAN.exists():
        return []
    return [l.strip() for l in NEEDS_HUMAN.read_text(encoding="utf-8").splitlines() if l.strip().startswith("BLOCKER:")]


def append_auto_log(prompt: dict, summary: str) -> None:
    """One deterministic line in PROJECT_MEMORY.md, so something is recorded even if the agent forgets."""
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    changed = [l[3:] for l in git("status", "--porcelain").stdout.splitlines() if len(l) > 3]
    shown = ", ".join(changed[:12]) + (f" (+{len(changed) - 12} more)" if len(changed) > 12 else "")
    line = f"- {stamp} | PROMPT {prompt['num_str']} | tests: {summary} | files: {shown or 'none'}"
    text = MEMORY.read_text(encoding="utf-8") if MEMORY.exists() else ""
    MEMORY.write_text(text.rstrip() + "\n" + line + "\n", encoding="utf-8")


# ----------------------------------------------------------------------------- Codex

def codex_exec(prompt_text: str, args) -> bool:
    cmd = [args.codex, "exec", "--sandbox", "workspace-write", *shlex.split(args.codex_args), "-"]
    try:
        result = run(cmd, input_text=prompt_text, timeout=args.timeout * 60)
    except subprocess.TimeoutExpired:
        say(f"Codex took longer than {args.timeout} minutes and was stopped.")
        return False
    except OSError as error:
        say(f"Could not start Codex: {error}")
        return False
    if result.returncode != 0:
        say(f"Codex exited with code {result.returncode}.")
        return False
    return True


# ----------------------------------------------------------------------------- main

def parse_args():
    p = argparse.ArgumentParser(description="Run PROMPTS.md one prompt after another with Codex CLI.")
    p.add_argument("--dry-run", action="store_true", help="only list prompts and their status")
    p.add_argument("--only", type=int, help="run only this prompt number")
    p.add_argument("--from", dest="start", type=int, help="start at this prompt number")
    p.add_argument("--until", type=int, help="stop after this prompt number")
    p.add_argument("--force", action="store_true", help="run prompts even if they are already ticked")
    p.add_argument("--optional", action="store_true", help="include [OPTIONAL] prompts in a normal run")
    p.add_argument("--max-fixes", type=int, default=2, help="how many times Codex may try to fix failing tests (default 2)")
    p.add_argument("--timeout", type=int, default=45, help="minutes allowed for one Codex call (default 45)")
    p.add_argument("--codex", default="codex", help="Codex command (default: codex)")
    p.add_argument("--codex-args", default="", help='extra arguments for codex exec, e.g. "--model <name>"')
    p.add_argument("--repo-name", default="cryptoguard-ai", help="GitHub repository name")
    p.add_argument("--public", action="store_true", help="make the GitHub repo public (default: private)")
    p.add_argument("--no-github", action="store_true", help="do not create or push to GitHub")
    return p.parse_args()


def main() -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass

    args = parse_args()
    if sys.version_info < (3, 10):
        say("Please use Python 3.10 or newer.")
        return 1
    if not PROMPTS.exists():
        say("PROMPTS.md was not found next to this script.")
        return 1
    if not args.dry_run and sys.prefix == sys.base_prefix:
        say("Warning: you are not inside a virtual environment, so pip installs would go to your system Python.")
        say("Recommended first: python -m venv .venv  then activate it (Windows: .venv\\Scripts\\activate) and run again.")
        say("Press Ctrl+C now to stop, or wait 5 seconds to continue anyway.")
        try:
            import time
            time.sleep(5)
        except KeyboardInterrupt:
            return 1

    prompts = parse_prompts()
    chosen = select(prompts, args)

    if args.dry_run:
        for p in prompts:
            flag = "x" if p["done"] else " "
            todo = "" if p in chosen else "   (not selected)"
            say(f"[{flag}] PROMPT {p['num_str']} - {p['title']}{todo}")
        say(f"\n{len(chosen)} prompt(s) would run.")
        return 0

    if not chosen:
        say("Nothing to run: every selected prompt is already ticked. Use --force to run one again.")
        return 0

    needs_codex = any(p["num"] != 0 for p in chosen)
    if not SPEC.exists():
        say(f"Missing spec file: {SPEC.relative_to(ROOT)}")
        say(f"Place {SPEC.name} in the docs folder, then run again.")
        return 1
    if not (ROOT / "AGENTS.md").exists():
        say("AGENTS.md is missing from the project folder.")
        return 1
    if needs_codex:
        resolved = shutil.which(args.codex)
        if resolved is None:
            say("Codex CLI was not found. Install it and log in (run `codex` once), then run again.")
            return 1
        args.codex = resolved

    for prompt in chosen:
        say("\n" + "=" * 70)
        say(f"PROMPT {prompt['num_str']} - {prompt['title']}")
        say("=" * 70)

        if prompt["num"] == 0:
            if not setup_repo(args):
                return 1
            mark_done(prompt["num_str"])
            continue

        install_requirements()
        text = WRAPPER.format(num=prompt["num_str"], title=prompt["title"], body=prompt["body"])
        if not codex_exec(text, args):
            say("Stopped. Fix the problem, then run the same command again (finished prompts are skipped).")
            return 1

        install_requirements()
        ok, tail, summary = run_tests()
        fixes = 0
        while not ok and fixes < args.max_fixes:
            fixes += 1
            say(f"\nTests failed. Asking Codex to fix them (attempt {fixes} of {args.max_fixes}) ...")
            fix_text = FIX_WRAPPER.format(num=prompt["num_str"], title=prompt["title"], tail=tail)
            if not codex_exec(fix_text, args):
                break
            install_requirements()
            ok, tail, summary = run_tests()

        if not ok:
            say("\nTests still fail. Last output:\n" + tail)
            say("\nStopped. Nothing was committed for this prompt. Look at the failure, then run the same command again.")
            return 1

        found = blockers()
        if found:
            say("\nCodex reported a blocker:")
            for line in found:
                say("  " + line)
            say("Open NEEDS_HUMAN.md, solve it (then delete the BLOCKER line), and run the command again.")
            return 2

        append_auto_log(prompt, summary)
        mark_done(prompt["num_str"])
        commit_and_push(prompt["num_str"], prompt["title"])
        say(f"PROMPT {prompt['num_str']} finished. Tests: {summary}")

    say("\nAll selected prompts finished.")
    if NEEDS_HUMAN.exists():
        say("Read NEEDS_HUMAN.md: it lists things only you can do.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
