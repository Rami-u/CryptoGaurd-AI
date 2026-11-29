"""Check that the evaluation sets measure the intended behavior.
Keep all synthetic template families separate and include rule misses.
"""
from collections import Counter
from unittest import TestCase

from ai.detector import analyze_rules
from training.make_detector_data import TEST_PER_CLASS, TRAIN_PER_CLASS, make_splits
from training.train_detector import read_review_set


class DetectorTrainingTests(TestCase):
    def test_synthetic_families_do_not_overlap(self) -> None:
        train, held_out = make_splits()
        self.assertTrue({row.family for row in train}.isdisjoint(row.family for row in held_out))
        self.assertTrue({row.text for row in train}.isdisjoint(row.text for row in held_out))
        self.assertEqual(Counter(row.label for row in train), dict.fromkeys(("low", "medium", "high"), TRAIN_PER_CLASS))
        self.assertEqual(Counter(row.label for row in held_out), dict.fromkeys(("low", "medium", "high"), TEST_PER_CLASS))

    def test_drafted_set_contains_high_risk_context_and_benign_numbers(self) -> None:
        rows = read_review_set()
        misses = [row for row in rows if row.label == "high" and analyze_rules(row.text).level == "low"]
        self.assertGreaterEqual(len(misses), 15)
        self.assertTrue(any(row.label == "low" and any(char.isdigit() for char in row.text) for row in rows))
