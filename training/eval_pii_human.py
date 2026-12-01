"""Isolated comparison of Rules-only, PII V1, and PII V2 on human-reviewed rows.
Refuses to run if human annotations are missing or incomplete.
Evaluates binary PII detection, per-category metrics, FP/FN lists, and exact entity-span Precision/Recall/F1.
Does not tune thresholds, retrain models, or modify any artifacts.
"""
import csv
import re
from collections import defaultdict
from pathlib import Path
from unittest.mock import patch

import joblib
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from ai import detector

DEFAULT_CSV = Path("data/templates/pii_human_evaluation_150.csv")
V1_MODEL = Path("data/processed/experiments/detector_model_exp.joblib")
V2_MODEL = Path("data/processed/experiments/v2/detector_model_v2.joblib")
REVIEWED_STATES = frozenset({"AGREED", "RESOLVED"})
BINARY_LABELS = ("no_pii", "pii")
_SPAN_RE = re.compile(r"(\d+):(\d+)")


def parse_spans(span_str: str) -> set[tuple[int, int]]:
    cleaned = (span_str or "").strip()
    if not cleaned or cleaned.lower() == "none":
        return set()
    spans = set()
    for part in cleaned.split(";"):
        m = _SPAN_RE.fullmatch(part.strip())
        if m:
            spans.add((int(m.group(1)), int(m.group(2))))
    return spans


def load_reviewed_pii(path: Path = DEFAULT_CSV) -> list[dict]:
    """Load and validate human-reviewed PII rows; raise ValueError if incomplete."""
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        raise ValueError(f"Refusing to run: {path} contains no rows.")

    reviewed: list[dict] = []
    incomplete: list[str] = []
    for idx, row in enumerate(rows, start=1):
        ex_id = (row.get("example_id") or f"row-{idx}").strip()
        status = (row.get("annotation_status") or "").strip().upper()
        binary = (row.get("binary_pii_label") or "").strip().lower()
        annotator = (row.get("annotator_id") or "").strip()
        agreement = (row.get("reviewer_agreement") or "").strip()
        text = row.get("text") or ""
        if (
            status not in REVIEWED_STATES
            or binary not in BINARY_LABELS
            or not annotator
            or not agreement
            or not text.strip()
        ):
            incomplete.append(ex_id)
            continue
        reviewed.append(row)

    if incomplete:
        sample = ", ".join(incomplete[:5])
        raise ValueError(
            f"Refusing to run: {len(incomplete)}/{len(rows)} rows lack complete human "
            f"annotations or AGREED/RESOLVED status (e.g., {sample})."
        )
    return reviewed


def _span_prf(tp: int, fp: int, fn: int) -> dict[str, float | int]:
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": precision, "recall": recall, "f1": f1}


def evaluate_pii_models(rows: list[dict], v1_path: Path = V1_MODEL, v2_path: Path = V2_MODEL) -> dict:
    """Evaluate Rules-only, V1, and V2 separately on reviewed PII rows."""
    texts = [r["text"] for r in rows]
    y_true = [r["binary_pii_label"].strip().lower() for r in rows]
    cats = [r.get("expected_pii_category", "unknown") for r in rows]
    ids = [r.get("example_id", f"PII-{i + 1:03d}") for i, r in enumerate(rows)]

    span_tp = span_fp = span_fn = 0
    rule_preds = []
    for r in rows:
        rr = detector.analyze_rules(r["text"])
        rule_preds.append("no_pii" if rr.level == "low" else "pii")
        exp_spans = parse_spans(r.get("expected_entity_span", ""))
        found_spans = {(f.start, f.end) for f in rr.findings}
        span_tp += len(exp_spans & found_spans)
        span_fp += len(found_spans - exp_spans)
        span_fn += len(exp_spans - found_spans)

    systems: dict[str, list[str]] = {"Rules-only": rule_preds}
    for name, path in (("V1", v1_path), ("V2", v2_path)):
        model = joblib.load(path)
        with patch("ai.detector.load_model", return_value=model):
            systems[name] = ["no_pii" if detector.analyze(t).level == "low" else "pii" for t in texts]

    out: dict = {"span_metrics": _span_prf(span_tp, span_fp, span_fn), "systems": {}}
    for name, preds in systems.items():
        cm = confusion_matrix(y_true, preds, labels=BINARY_LABELS)
        cat_stats: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "correct": 0, "fp": 0, "fn": 0})
        false_positives: list[str] = []
        false_negatives: list[str] = []
        for ex_id, c, yt, yp in zip(ids, cats, y_true, preds):
            cat_stats[c]["total"] += 1
            if yt == yp:
                cat_stats[c]["correct"] += 1
            elif yt == "no_pii" and yp == "pii":
                cat_stats[c]["fp"] += 1
                false_positives.append(ex_id)
            elif yt == "pii" and yp == "no_pii":
                cat_stats[c]["fn"] += 1
                false_negatives.append(ex_id)

        out["systems"][name] = {
            "accuracy": accuracy_score(y_true, preds),
            "macro_f1": f1_score(y_true, preds, labels=BINARY_LABELS, average="macro", zero_division=0),
            "fp": int(cm[0][1]),
            "fn": int(cm[1][0]),
            "false_positives": false_positives,
            "false_negatives": false_negatives,
            "confusion_matrix": cm.tolist(),
            "report": classification_report(y_true, preds, labels=BINARY_LABELS, digits=4, zero_division=0),
            "by_category": {
                c: {**st, "accuracy": st["correct"] / st["total"] if st["total"] else 0.0}
                for c, st in cat_stats.items()
            },
        }
    return out


def main(csv_path: Path = DEFAULT_CSV) -> int:
    try:
        rows = load_reviewed_pii(csv_path)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    res = evaluate_pii_models(rows)
    sm = res["span_metrics"]
    print(
        f"Exact Entity-Span (Rule Engine): Precision={sm['precision']:.4f} | "
        f"Recall={sm['recall']:.4f} | F1={sm['f1']:.4f} (TP={sm['tp']}, FP={sm['fp']}, FN={sm['fn']})"
    )
    for name, s in res["systems"].items():
        print(f"=== PII {name} (n={len(rows)}) ===")
        print(f"Accuracy={s['accuracy']:.4f} | Macro-F1={s['macro_f1']:.4f} | FP={s['fp']} | FN={s['fn']}")
        print(s["report"])
        print("Confusion matrix (no_pii, pii):", s["confusion_matrix"])
        print("False positives:", s["false_positives"])
        print("False negatives:", s["false_negatives"])
        print("Per-category:", s["by_category"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
