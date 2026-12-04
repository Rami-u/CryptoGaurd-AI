"""Download, verify, deduplicate, and sample PWLDS v1.2 into a 100k training CSV.
Verifies each raw CSV against its documented SHA-256 and excludes hand-labeled review passwords.
"""
import csv
import hashlib
import random
from pathlib import Path

import requests

from ai.password_features import _LEET
from crypto.hashing import sha256_file

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "pwlds"
OUT_PATH = ROOT / "data" / "processed" / "pwlds_sample_100k.csv"
REVIEW_PATH = ROOT / "data" / "handlabeled_passwords.csv"

SEED = 42
PER_CLASS = 20_000
BASE_URL = "https://raw.githubusercontent.com/Infinitode/PWLDS/main/"

# Checksums recorded in docs/DATA_NOTES.md for PWLDS v1.2 (CC BY 4.0).
PWLDS_FILES = (
    ("pwlds_very_weak.csv", 0, "weak", "bde9dd405158d2f60dc37cdfef9b97c6ded7ac447e485bc4de2ab7e0ade76271"),
    ("pwlds_weak.csv", 1, "weak", "86751b951447fc2ce6fd069966039ea2354085bf2728a8363d241042904ae492"),
    ("pwlds_average.csv", 2, "medium", "527414b3911a31dc8e6b44887f93561e32ee5324031d337165ae293d4a592f02"),
    ("pwlds_strong.csv", 3, "strong", "d6a10470c739bde1b309cd6b211e625282b35e55354683da821a070032b3f4da"),
    ("pwlds_very_strong.csv", 4, "strong", "00fdd154f33d4829e78e3f02393812144731c41ffac014c945f0a13d8650a1ba"),
)


def _sha256_large_file(path: Path) -> str:
    # pwlds_very_strong.csv is ~84 MB (> app's 50 MB UI limit), so hash in chunks directly.
    digest = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(64 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def _download_if_missing(filename: str, expected_sha256: str) -> Path:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / filename
    if target.is_file() and _sha256_large_file(target) == expected_sha256:
        print(f"Verified cached {filename} ({target.stat().st_size:,} bytes, SHA-256 OK)", flush=True)
        return target
    part = target.with_suffix(target.suffix + ".part")
    url = BASE_URL + filename
    print(f"Downloading {filename} ...", flush=True)
    with requests.get(url, headers={"User-Agent": "CryptoGuardAI-trainer"}, stream=True, timeout=(30, 60)) as resp:
        resp.raise_for_status()
        written = 0
        with part.open("wb") as out:
            for chunk in resp.iter_content(chunk_size=1024 * 1024):
                if chunk:
                    out.write(chunk)
                    written += len(chunk)
        print(f"  downloaded {filename} ({written:,} bytes)", flush=True)
    actual = _sha256_large_file(part)
    if actual != expected_sha256:
        part.unlink(missing_ok=True)
        raise RuntimeError(f"SHA-256 mismatch for {filename}: expected {expected_sha256}, got {actual}")
    part.replace(target)
    print(f"Verified {filename} ({target.stat().st_size:,} bytes, SHA-256 OK)", flush=True)
    return target


def _load_review_exclusions() -> tuple[set[str], set[str]]:
    folded: set[str] = set()
    norm: set[str] = set()
    if not REVIEW_PATH.is_file():
        return folded, norm
    with REVIEW_PATH.open(encoding="utf-8-sig", newline="") as file:
        for row in csv.DictReader(file):
            pw = row.get("password") or ""
            if pw:
                cf = pw.casefold()
                folded.add(cf)
                norm.add(cf.translate(_LEET))
    return folded, norm


def main() -> int:
    review_folded, review_norm = _load_review_exclusions()
    seen_folded: set[str] = set()
    rng = random.Random(SEED)
    sampled_rows: list[tuple[str, str, int]] = []

    raw_total = 0
    dups_removed = 0
    review_removed = 0

    for filename, orig_level, mapped_label, expected_sha in PWLDS_FILES:
        path = _download_if_missing(filename, expected_sha)
        # Reservoir sample PER_CLASS clean rows per class without keeping millions of rows in RAM.
        reservoir: list[str] = []
        clean_in_class = 0
        with path.open(encoding="utf-8-sig", newline="", errors="replace") as file:
            reader = csv.reader(file)
            header = next(reader, None)
            pw_idx = 0
            if header:
                lowered = [c.strip().lower() for c in header]
                if "password" in lowered:
                    pw_idx = lowered.index("password")
            for row in reader:
                if len(row) <= pw_idx:
                    continue
                pw = row[pw_idx]
                if not pw or not pw.strip():
                    continue
                raw_total += 1
                cf = pw.casefold()
                if cf in review_folded or cf.translate(_LEET) in review_norm:
                    review_removed += 1
                    continue
                if cf in seen_folded:
                    dups_removed += 1
                    continue
                seen_folded.add(cf)
                clean_in_class += 1
                if len(reservoir) < PER_CLASS:
                    reservoir.append(pw)
                else:
                    pick = rng.randrange(clean_in_class)
                    if pick < PER_CLASS:
                        reservoir[pick] = pw
        if len(reservoir) < PER_CLASS:
            raise RuntimeError(f"Only {len(reservoir)} clean rows found in {filename}; expected at least {PER_CLASS}")
        sampled_rows.extend((pw, mapped_label, orig_level) for pw in reservoir)
        print(f"  class {orig_level} ({mapped_label:6s}): {clean_in_class:,} clean -> sampled {len(reservoir):,}")

    rng.shuffle(sampled_rows)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["password", "strength", "original_strength_level"])
        writer.writerows(sampled_rows)

    print(
        f"Saved {len(sampled_rows):,} rows to {OUT_PATH.relative_to(ROOT).as_posix()} "
        f"(raw={raw_total:,}, dups_removed={dups_removed:,}, review_removed={review_removed}, "
        f"sha256={sha256_file(str(OUT_PATH))[:12]}...)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
