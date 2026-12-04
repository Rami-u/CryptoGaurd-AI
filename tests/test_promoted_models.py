"""Verify promoted V2 feature functions live in ai/ and published artifacts stay self-contained.
Ensures runtime models load through ai.model_loader without importing training/.
"""
import json
import sys
from unittest import TestCase

from ai.detector import MODEL_NAME as DETECTOR_MODEL, RISK_LEVELS
from ai.detector_features import contextual_features
from ai.model_loader import MANIFEST_NAME, MODEL_DIR, TRAINING_INFO_NAME, load_model
from ai.password_features import extended_characteristics
from ai.password_model import MODEL_NAME as PASSWORD_MODEL
from crypto.hashing import sha256_file


class PromotedModelTests(TestCase):
    def test_v2_features_live_in_ai_package(self) -> None:
        self.assertEqual(extended_characteristics.__module__, "ai.password_features")
        self.assertEqual(contextual_features.__module__, "ai.detector_features")
        pw_rows = extended_characteristics(["Nile-Coffee-Train-92!", "abc"])
        self.assertEqual([len(row) for row in pw_rows], [16, 16])
        ctx_rows = contextual_features(["Employee EMP-1042 at 12 Oak Street", "Hello world"])
        self.assertEqual([len(row) for row in ctx_rows], [9, 9])

    def test_published_models_match_manifest_and_load_cleanly(self) -> None:
        manifest = json.loads((MODEL_DIR / MANIFEST_NAME).read_text(encoding="utf-8"))
        info = json.loads((MODEL_DIR / TRAINING_INFO_NAME).read_text(encoding="utf-8"))
        for filename, expected_classes in (
            (PASSWORD_MODEL, {"weak", "medium", "strong"}),
            (DETECTOR_MODEL, set(RISK_LEVELS)),
        ):
            artifact = MODEL_DIR / filename
            self.assertTrue(artifact.is_file(), f"Missing {filename}")
            self.assertEqual(manifest[filename], sha256_file(str(artifact)))
            self.assertIn("scikit_learn", info[filename])
            model = load_model(filename)
            self.assertEqual(set(model.classes_), expected_classes)

    def test_ai_feature_modules_do_not_import_training(self) -> None:
        for mod_name in ("ai.password_features", "ai.detector_features", "ai.model_loader"):
            mod = sys.modules[mod_name]
            for attr in vars(mod).values():
                origin = getattr(attr, "__module__", "")
                self.assertFalse(origin.startswith("training."), f"{mod_name} references {origin}")
