"""Verify human evaluation templates and isolated V1 vs V2 comparison scripts."""
import csv
import tempfile
from pathlib import Path
from unittest import TestCase, skipUnless

from training.eval_password_human import (
    DEFAULT_CSV as PW_CSV,
    V1_MODEL as PW_V1,
    V2_MODEL as PW_V2,
    evaluate_password_models,
    load_reviewed_passwords,
    main as pw_main,
)
from training.eval_pii_human import (
    DEFAULT_CSV as PII_CSV,
    V1_MODEL as PII_V1,
    V2_MODEL as PII_V2,
    evaluate_pii_models,
    load_reviewed_pii,
    main as pii_main,
    parse_spans,
)


class HumanEvalPrepTests(TestCase):
    def test_password_100_template_has_no_auto_labels_and_blocks_eval(self) -> None:
        with PW_CSV.open(encoding="utf-8-sig", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 100)
        self.assertTrue(all(r["human_label"] == "" for r in rows))
        self.assertTrue(all(r["annotator_id"] == "" for r in rows))
        self.assertTrue(all(r["second_reviewer_label"] == "" for r in rows))
        self.assertTrue(all(r["review_status"] == "NOT_HUMAN_REVIEWED" for r in rows))
        self.assertTrue(all("NOT HUMAN REVIEWED" in r["notes"] for r in rows))
        with self.assertRaises(ValueError):
            load_reviewed_passwords(PW_CSV)
        self.assertEqual(pw_main(PW_CSV), 1)

    def test_pii_150_template_fields_spans_and_blocks_eval(self) -> None:
        expected_fields = [
            "example_id",
            "text",
            "expected_pii_category",
            "expected_entity_span",
            "binary_pii_label",
            "annotator_id",
            "reviewer_agreement",
            "annotation_status",
            "notes",
        ]
        with PII_CSV.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            self.assertEqual(reader.fieldnames, expected_fields)
            rows = list(reader)
        self.assertEqual(len(rows), 150)
        self.assertTrue(all(r["binary_pii_label"] == "" for r in rows))
        self.assertTrue(all(r["annotator_id"] == "" for r in rows))
        self.assertTrue(all(r["reviewer_agreement"] == "" for r in rows))
        self.assertTrue(all(r["annotation_status"] == "AI_GENERATED_NOT_HUMAN_REVIEWED" for r in rows))
        self.assertTrue(all("NOT HUMAN REVIEWED" in r["notes"] for r in rows))
        for r in rows:
            for s, e in parse_spans(r["expected_entity_span"]):
                self.assertTrue(0 <= s < e <= len(r["text"]), r["example_id"])
        with self.assertRaises(ValueError):
            load_reviewed_pii(PII_CSV)
        self.assertEqual(pii_main(PII_CSV), 1)

    def test_partial_annotations_are_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            pw_partial = Path(tmp) / "pw.csv"
            pw_partial.write_text(
                "example_id,password,pattern_type,human_label,annotator_id,second_reviewer_label,review_status,notes\n"
                "PW-001,123456,short,weak,STU-A,weak,AGREED,ok\n"
                "PW-002,Cedar-Bridge42,word,,STU-A,,NOT_HUMAN_REVIEWED,missing\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_reviewed_passwords(pw_partial)
            self.assertEqual(pw_main(pw_partial), 1)

            pii_partial = Path(tmp) / "pii.csv"
            pii_partial.write_text(
                "example_id,text,expected_pii_category,expected_entity_span,binary_pii_label,annotator_id,reviewer_agreement,annotation_status,notes\n"
                "PII-001,Email a@b.co,email,6:12,pii,STU-A,AGREE,AGREED,ok\n"
                "PII-002,Hello world,no_pii,none,,,,AI_GENERATED_NOT_HUMAN_REVIEWED,pending\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                load_reviewed_pii(pii_partial)
            self.assertEqual(pii_main(pii_partial), 1)

    @skipUnless(PW_V1.is_file() and PW_V2.is_file(), "Password V1 and V2 models required")
    def test_eval_password_models_runs_on_synthetic_fixture(self) -> None:
        res = evaluate_password_models(
            ["123456", "Cedar-Bridge42", "Nile-Coffee-Train-92!"],
            ["weak", "medium", "strong"],
            example_ids=["PW-T1", "PW-T2", "PW-T3"],
        )
        self.assertEqual(set(res), {"V1", "V2"})
        self.assertIn("confusion_matrix", res["V2"])
        self.assertIn("misclassified", res["V2"])

    @skipUnless(PII_V1.is_file() and PII_V2.is_file(), "PII V1 and V2 models required")
    def test_eval_pii_models_runs_on_synthetic_fixture(self) -> None:
        rows = [
            {
                "example_id": "PII-T1",
                "text": "Email test@example.org today.",
                "expected_pii_category": "email",
                "expected_entity_span": "6:22",
                "binary_pii_label": "pii",
            },
            {
                "example_id": "PII-T2",
                "text": "Meeting tomorrow at noon.",
                "expected_pii_category": "no_pii",
                "expected_entity_span": "none",
                "binary_pii_label": "no_pii",
            },
        ]
        res = evaluate_pii_models(rows)
        sm = res["span_metrics"]
        self.assertEqual((sm["tp"], sm["fp"], sm["fn"]), (1, 0, 0))
        self.assertEqual((sm["precision"], sm["recall"], sm["f1"]), (1.0, 1.0, 1.0))
        self.assertEqual(set(res["systems"]), {"Rules-only", "V1", "V2"})
        self.assertIn("false_positives", res["systems"]["V2"])
        self.assertIn("false_negatives", res["systems"]["V2"])
        self.assertIn("by_category", res["systems"]["V2"])
