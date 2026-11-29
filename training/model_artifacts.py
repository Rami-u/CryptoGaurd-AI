"""Publish trained models with the SHA-256 manifest used by the app.
Share the save path so either trainer preserves the other model's entry.
"""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import joblib

from ai.model_loader import MANIFEST_NAME, MODEL_DIR
from crypto.hashing import sha256_file


def _publish(staged_model: Path, filename: str, digest: str) -> None:
    manifest_path = MODEL_DIR / MANIFEST_NAME
    lock = manifest_path.with_suffix(".lock")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise RuntimeError("A model save is already in progress. Run the trainers one at a time.") from None

    staged_manifest = None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
        manifest[filename] = digest
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=MODEL_DIR, delete=False) as file:
            staged_manifest = Path(file.name)
            json.dump(manifest, file, indent=2, sort_keys=True)
            file.write("\n")
        # A loader rejects the artifact during any brief checksum mismatch.
        staged_model.replace(MODEL_DIR / filename)
        staged_manifest.replace(manifest_path)
    finally:
        if staged_manifest is not None:
            staged_manifest.unlink(missing_ok=True)
        lock.unlink(missing_ok=True)


def save_model(model: Any, filename: str) -> None:
    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=MODEL_DIR, suffix=".tmp", delete=False) as file:
        staged_model = Path(file.name)
    try:
        joblib.dump(model, staged_model, compress=3)
        _publish(staged_model, filename, sha256_file(str(staged_model)))
    finally:
        staged_model.unlink(missing_ok=True)
