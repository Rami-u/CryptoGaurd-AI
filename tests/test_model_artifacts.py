"""Check that saving a detector preserves the password model checksum.
Use a temporary workspace directory and a small dummy estimator.
"""
import json
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from sklearn.dummy import DummyClassifier

from ai.model_loader import MANIFEST_NAME, TRAINING_INFO_NAME
from crypto.hashing import sha256_file
from training import model_artifacts


class ModelArtifactTests(TestCase):
    def test_save_preserves_existing_manifest_entry(self) -> None:
        directory = Path("model-save-test-" + uuid4().hex)
        directory.mkdir()
        self.addCleanup(directory.rmdir)
        manifest = directory / MANIFEST_NAME
        training_info = directory / TRAINING_INFO_NAME
        artifact = directory / "test.joblib"
        self.addCleanup(manifest.unlink, missing_ok=True)
        self.addCleanup(training_info.unlink, missing_ok=True)
        self.addCleanup(artifact.unlink, missing_ok=True)
        existing = {"password_model.joblib": "0" * 64}
        manifest.write_text(json.dumps(existing), encoding="utf-8")
        model = DummyClassifier().fit(["a", "b"], ["low", "high"])
        with patch.object(model_artifacts, "MODEL_DIR", directory):
            model_artifacts.save_model(model, artifact.name)
        expected = {**existing, artifact.name: sha256_file(str(artifact))}
        self.assertEqual(json.loads(manifest.read_text(encoding="utf-8")), expected)
        info = json.loads(training_info.read_text(encoding="utf-8"))
        self.assertIn("scikit_learn", info[artifact.name])
