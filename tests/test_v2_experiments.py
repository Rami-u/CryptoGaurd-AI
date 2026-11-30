"""Verify V2 isolated ML experiment feature extractors and saved artifacts."""
from collections import Counter
from pathlib import Path
from unittest import TestCase, skipUnless

import joblib

from ai.detector import RISK_LEVELS
from crypto.hashing import MAX_FILE_BYTES
from training.exp_password_v2 import _balance_1to1
from training.train_password import LABELS, PasswordRecord
from training.v2_features import contextual_features, extended_characteristics

V2_DIR = Path("data/processed/experiments/v2")


class V2ExperimentTests(TestCase):
    def test_extended_characteristics_shape_and_values(self) -> None:
        rows = extended_characteristics(["Nile-Coffee-Train-92!", "abc123"])
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[0]), 16)
        self.assertEqual(len(rows[1]), 16)
        self.assertGreater(rows[0][10], rows[1][10])  # token_count

    def test_balance_1to1_preserves_equal_counts(self) -> None:
        records = (
            [PasswordRecord(f"w{i}", "weak", 0) for i in range(6)]
            + [PasswordRecord(f"m{i}", "medium", 2) for i in range(3)]
            + [PasswordRecord(f"s{i}", "strong", 4) for i in range(5)]
        )
        balanced = _balance_1to1(records)
        self.assertEqual(Counter(r.label for r in balanced), {"weak": 3, "medium": 3, "strong": 3})

    def test_contextual_features_shape_and_signals(self) -> None:
        feats = contextual_features([
            "Employee EMP-DEMO-1042 lives at 42 Example Street with PIN 4826",
            "Meeting tomorrow at noon.",
        ])
        self.assertEqual(len(feats), 2)
        self.assertEqual(len(feats[0]), 9)
        self.assertGreater(feats[0][3], 0)  # upper_id_tokens
        self.assertGreater(feats[0][5], 0)  # address_cue
        self.assertGreater(feats[0][6], 0)  # credential_cue
        self.assertEqual(feats[1][3], 0)

    @skipUnless((V2_DIR / "password_model_v2.joblib").is_file(), "V2 password artifact required")
    def test_v2_password_artifact_loads_within_limit(self) -> None:
        art = V2_DIR / "password_model_v2.joblib"
        self.assertLess(art.stat().st_size, MAX_FILE_BYTES)
        model = joblib.load(art)
        self.assertEqual(set(model.classes_), set(LABELS))
        probs = model.predict_proba(["Nile-Coffee-Train-92!"])[0]
        self.assertAlmostEqual(float(sum(probs)), 1.0, places=5)

    @skipUnless((V2_DIR / "detector_model_v2.joblib").is_file(), "V2 detector artifact required")
    def test_v2_detector_artifact_loads_within_limit(self) -> None:
        art = V2_DIR / "detector_model_v2.joblib"
        self.assertLess(art.stat().st_size, MAX_FILE_BYTES)
        model = joblib.load(art)
        self.assertEqual(set(model.classes_), set(RISK_LEVELS))
        probs = model.predict_proba(["The portal password is secret."])[0]
        self.assertAlmostEqual(float(sum(probs)), 1.0, places=5)
