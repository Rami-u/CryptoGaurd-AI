"""Test password dataset parsing, 5-to-3 class mapping, and leakage prevention.
Uses small synthetic fixtures and the prepared sample if present.
"""
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

import joblib

from crypto.hashing import MAX_FILE_BYTES
from training.train_password import (
    DATA_DIR,
    LABELS,
    PasswordRecord,
    _exclude_review,
    _normalized_group,
    _read_examples,
    _read_records,
    _split_records,
)


class PasswordTrainingTests(TestCase):
    def test_five_class_mapping_and_malformed_rows(self) -> None:
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "pwlds.csv"
            path.write_text(
                "\n".join([
                    "Password,Strength_Level",
                    "alpha,0",
                    "bravo,1",
                    "charlie,2",
                    "delta,3",
                    "echo,4",
                    "foxtrot,5",
                    ",0",
                    "   ,1",
                    "extra,col,2",
                    "ALPHA,0",
                    "Bravo,1",
                    "golf,notanint",
                ]),
                encoding="utf-8",
            )
            records = _read_records(path)
            self.assertEqual(
                [(r.password, r.label, r.original_level) for r in records],
                [
                    ("alpha", "weak", 0),
                    ("bravo", "weak", 1),
                    ("charlie", "medium", 2),
                    ("delta", "strong", 3),
                    ("echo", "strong", 4),
                ],
            )

    def test_split_keeps_normalized_duplicates_together_and_excludes_review(self) -> None:
        records = []
        for idx in range(15):
            records.append(PasswordRecord(f"weakword{idx}", "weak", 0))
            records.append(PasswordRecord(f"MedPass!{idx}", "medium", 2))
            records.append(PasswordRecord(f"StrongPhrase-{idx}!", "strong", 4))
        # Normalized leetspeak variants of the same group must never cross splits.
        records.append(PasswordRecord("P@ssw0rd!", "weak", 1))
        records.append(PasswordRecord("Passw0rd!", "weak", 1))
        records.append(PasswordRecord("Password!", "weak", 1))

        filtered = _exclude_review(records, {"Password!": "weak", "StrongPhrase-0!": "strong"})
        self.assertFalse(any(r.password.startswith("P") for r in filtered))
        self.assertFalse(any(r.password == "StrongPhrase-0!" for r in filtered))

        fit, val, test = _split_records(records)
        fit_groups = {_normalized_group(r.password) for r in fit}
        val_groups = {_normalized_group(r.password) for r in val}
        test_groups = {_normalized_group(r.password) for r in test}
        self.assertTrue(fit_groups.isdisjoint(val_groups))
        self.assertTrue(fit_groups.isdisjoint(test_groups))
        self.assertTrue(val_groups.isdisjoint(test_groups))

    @skipUnless(
        (DATA_DIR / "processed" / "pwlds_sample_100k.csv").is_file(),
        "Prepared PWLDS 100k sample is required",
    )
    def test_prepared_pwlds_sample_loads_and_splits_cleanly(self) -> None:
        records = _read_records(DATA_DIR / "processed" / "pwlds_sample_100k.csv")
        self.assertEqual(len(records), 100_000)
        self.assertEqual(
            Counter(r.original_level for r in records),
            {0: 20_000, 1: 20_000, 2: 20_000, 3: 20_000, 4: 20_000},
        )
        self.assertEqual(
            Counter(r.label for r in records),
            {"weak": 40_000, "medium": 20_000, "strong": 40_000},
        )
        review = _read_examples(DATA_DIR / "handlabeled_passwords.csv")
        filtered = _exclude_review(records, review)
        self.assertEqual(len(filtered), len(records))
        fit, val, test = _split_records(filtered)
        fit_g = {_normalized_group(r.password) for r in fit}
        val_g = {_normalized_group(r.password) for r in val}
        test_g = {_normalized_group(r.password) for r in test}
        self.assertTrue(fit_g.isdisjoint(val_g))
        self.assertTrue(fit_g.isdisjoint(test_g))
        self.assertTrue(val_g.isdisjoint(test_g))

    @skipUnless(
        (DATA_DIR / "processed" / "experiments" / "password_model_pwlds.joblib").is_file(),
        "Experimental PWLDS model artifact is required",
    )
    def test_experimental_model_loads_within_size_limit(self) -> None:
        artifact = DATA_DIR / "processed" / "experiments" / "password_model_pwlds.joblib"
        self.assertLess(artifact.stat().st_size, MAX_FILE_BYTES)
        model = joblib.load(artifact)
        self.assertTrue(callable(getattr(model, "predict_proba", None)))
        self.assertEqual(set(model.classes_), set(LABELS))
        probs = model.predict_proba(["Nile-Coffee-Train-92!"])[0]
        self.assertAlmostEqual(float(sum(probs)), 1.0, places=5)
