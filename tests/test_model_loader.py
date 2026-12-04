"""Check that local model files are verified before they can be loaded.
The tamper case never passes modified bytes to joblib.
"""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from ai import model_loader
from crypto.hashing import sha256_hex


class ModelLoaderTests(TestCase):
    def test_rejects_tampered_model_before_deserialization(self) -> None:
        directory = Path("model-test-" + uuid4().hex)
        directory.mkdir()
        self.addCleanup(directory.rmdir)
        self.addCleanup(model_loader._verified_model.cache_clear)
        model = directory / "test.joblib"
        manifest = directory / model_loader.MANIFEST_NAME
        self.addCleanup(model.unlink, missing_ok=True)
        self.addCleanup(manifest.unlink, missing_ok=True)
        model.write_bytes(b"altered model bytes")
        manifest.write_text(json.dumps({model.name: sha256_hex(b"original bytes")}), encoding="utf-8")
        with patch.object(model_loader, "MODEL_DIR", directory), patch("joblib.load") as deserialize:
            with self.assertRaisesRegex(model_loader.ModelUnavailableError, "Model unavailable"):
                model_loader.load_model(model.name)
            deserialize.assert_not_called()

    def test_rejects_incompatible_sklearn_minor_version(self) -> None:
        directory = Path("model-ver-" + uuid4().hex)
        directory.mkdir()
        self.addCleanup(directory.rmdir)
        self.addCleanup(model_loader._verified_model.cache_clear)
        model = directory / "test.joblib"
        manifest = directory / model_loader.MANIFEST_NAME
        info = directory / model_loader.TRAINING_INFO_NAME
        self.addCleanup(model.unlink, missing_ok=True)
        self.addCleanup(manifest.unlink, missing_ok=True)
        self.addCleanup(info.unlink, missing_ok=True)
        payload = b"dummy verified bytes"
        model.write_bytes(payload)
        manifest.write_text(json.dumps({model.name: sha256_hex(payload)}), encoding="utf-8")
        info.write_text(json.dumps({model.name: {"scikit_learn": "0.99.0"}}), encoding="utf-8")
        with patch.object(model_loader, "MODEL_DIR", directory), patch("joblib.load") as deserialize:
            with self.assertRaisesRegex(model_loader.ModelUnavailableError, "Model unavailable"):
                model_loader.load_model(model.name)
            deserialize.assert_not_called()
