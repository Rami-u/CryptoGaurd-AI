"""Publish trained models with the SHA-256 manifest used by the app.
Share the save path so either trainer preserves the other model's entry.
"""
import json
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Any

import joblib
import numpy
import sklearn

from ai.model_loader import MANIFEST_NAME, MODEL_DIR, TRAINING_INFO_NAME
from crypto.hashing import sha256_file


def _write_json_staged(directory: Path, payload: dict[str, Any]) -> Path:
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory, delete=False) as file:
        staged = Path(file.name)
        json.dump(payload, file, indent=2, sort_keys=True)
        file.write("\n")
    return staged


def _publish(staged_model: Path, filename: str, digest: str) -> None:
    manifest_path = MODEL_DIR / MANIFEST_NAME
    info_path = MODEL_DIR / TRAINING_INFO_NAME
    lock = manifest_path.with_suffix(".lock")
    try:
        lock.touch(exist_ok=False)
    except FileExistsError:
        raise RuntimeError("A model save is already in progress. Run the trainers one at a time.") from None

    staged_manifest = None
    staged_info = None
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8")) if manifest_path.is_file() else {}
        manifest[filename] = digest
        staged_manifest = _write_json_staged(MODEL_DIR, manifest)

        info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.is_file() else {}
        info[filename] = {
            "scikit_learn": sklearn.__version__,
            "numpy": numpy.__version__,
            "joblib": joblib.__version__,
        }
        staged_info = _write_json_staged(MODEL_DIR, info)

        # A loader rejects the artifact during any brief checksum mismatch.
        staged_model.replace(MODEL_DIR / filename)
        staged_manifest.replace(manifest_path)
        staged_info.replace(info_path)
    finally:
        if staged_manifest is not None:
            staged_manifest.unlink(missing_ok=True)
        if staged_info is not None:
            staged_info.unlink(missing_ok=True)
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
