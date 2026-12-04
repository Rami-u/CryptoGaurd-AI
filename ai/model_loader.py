"""Load local joblib models only after verifying their SHA-256.
Cache the result so a missing or invalid model is disabled for this session.
"""
import io
import json
from functools import lru_cache
from pathlib import Path
from threading import Lock
from typing import Any

from crypto.errors import CryptoError
from crypto.hashing import MAX_FILE_BYTES, verify_sha256

MODEL_DIR = Path(__file__).resolve().parent / "models"
MANIFEST_NAME = "MANIFEST.json"
TRAINING_INFO_NAME = "TRAINING_INFO.json"
_LOAD_LOCK = Lock()


class ModelUnavailableError(CryptoError):
    """A verified model could not be loaded."""


def _minor_version(version: str) -> tuple[str, str] | None:
    parts = version.split(".")
    return (parts[0], parts[1]) if len(parts) >= 2 else None


def _sklearn_compatible(filename: str) -> bool:
    info_path = MODEL_DIR / TRAINING_INFO_NAME
    if not info_path.is_file():
        return True
    info = json.loads(info_path.read_text(encoding="utf-8"))
    recorded = info.get(filename, {}).get("scikit_learn")
    if not isinstance(recorded, str):
        return True
    import sklearn

    expected = _minor_version(recorded)
    installed = _minor_version(sklearn.__version__)
    return expected is not None and expected == installed


@lru_cache(maxsize=None)
def _verified_model(filename: str) -> Any | None:
    try:
        manifest = json.loads((MODEL_DIR / MANIFEST_NAME).read_text(encoding="utf-8"))
        with (MODEL_DIR / filename).open("rb") as file:
            content = file.read(MAX_FILE_BYTES + 1)
        if len(content) > MAX_FILE_BYTES or not verify_sha256(content, manifest[filename]):
            return None
        if not _sklearn_compatible(filename):
            return None
        # Deserialize the same bytes that passed verification.
        import joblib

        model = joblib.load(io.BytesIO(content))
        if callable(getattr(model, "predict_proba", None)) and hasattr(model, "classes_"):
            return model
    except Exception:
        # A corrupt, missing or incompatible optional model must not stop the app.
        return None
    return None


def load_model(filename: str) -> Any:
    if Path(filename).name != filename or not filename.endswith(".joblib"):
        raise ModelUnavailableError("A verified model file is required")
    with _LOAD_LOCK:
        model = _verified_model(filename)
    if model is None:
        raise ModelUnavailableError("Model unavailable. Train a verified model and restart the app.")
    return model
