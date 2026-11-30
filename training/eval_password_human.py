"""Isolated comparison of Password V1 vs V2 on human-reviewed evaluation rows.
Refuses to run if human annotations are missing or incomplete.
Does not tune thresholds, retrain models, or modify any artifacts.
"""
import csv
from pathlib import Path

import joblib
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score

from ai.password_model import weak_password_hint
from training.train_password import LABELS

DEFAULT_CSV = Path("data/templates/password_human_evaluation_100.csv")
V1_MODEL = Path("data/processed/experiments/password_model_pwlds.joblib")
V2_MODEL = Path("data/processed/experiments/v2/password_model_v2.joblib")
REVIEWED_STATES = frozenset({"AGREED", "RESOLVED"})


def load_reviewed_passwords(path: Path = DEFAULT_CSV) -> tuple[list[str], list[str], list[str]]:
    """Load and validate human-reviewed password rows; raise ValueError if incomplete."""
    example_ids: list[str] = []
    passwords: list[str] = []
    labels: list[str] = []
    incomplete: list[str] = []

    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    if not rows:
        raise ValueError(f"Refusing to run: {path} contains no rows.")

    for idx, row in enumerate(rows, start=1):
        ex_id = (row.get("example_id") or f"row-{idx}").strip()
        status = (row.get("review_status") or "").strip().upper()
        label = (row.get("human_label") or "").strip().lower()
        annotator = (row.get("annotator_id") or "").strip()
        pw = row.get("password") or ""
        if status not in REVIEWED_STATES or label not in LABELS or not annotator or not pw:
            incomplete.append(ex_id)
            continue
        example_ids.append(ex_id)
        passwords.append(pw)
        labels.append(label)

    if incomplete:
        sample = ", ".join(incomplete[:5])
        raise ValueError(
            f"Refusing to run: {len(incomplete)}/{len(rows)} rows lack complete human "
            f"annotations or AGREED/RESOLVED status (e.g., {sample})."
        )
    return example_ids, passwords, labels


def evaluate_password_models(
    passwords: list[str],
    labels: list[str],
    v1_path: Path = V1_MODEL,
    v2_path: Path = V2_MODEL,
    example_ids: list[str] | None = None,
) -> dict:
    """Evaluate V1 and V2 separately on reviewed passwords and collect misclassifications."""
    ids = example_ids or [f"PW-{i + 1:03d}" for i in range(len(passwords))]
    results = {}
    for name, path in (("V1", v1_path), ("V2", v2_path)):
        model = joblib.load(path)
        raw_preds = model.predict(passwords)
        preds = [
            "weak" if weak_password_hint(pw) is not None else str(lbl)
            for pw, lbl in zip(passwords, raw_preds)
        ]
        cm = confusion_matrix(labels, preds, labels=LABELS)
        misclassified = [
            {"example_id": ex_id, "password": pw, "true_label": yt, "predicted_label": yp}
            for ex_id, pw, yt, yp in zip(ids, passwords, labels, preds)
            if yt != yp
        ]
        results[name] = {
            "accuracy": accuracy_score(labels, preds),
            "macro_f1": f1_score(labels, preds, labels=LABELS, average="macro", zero_division=0),
            "report": classification_report(labels, preds, labels=LABELS, digits=4, zero_division=0),
            "confusion_matrix": cm.tolist(),
            "medium_to_strong": int(cm[1][2]),
            "misclassified": misclassified,
        }
    return results


def main(csv_path: Path = DEFAULT_CSV) -> int:
    try:
        example_ids, passwords, labels = load_reviewed_passwords(csv_path)
    except ValueError as exc:
        print(f"ERROR: {exc}")
        return 1

    results = evaluate_password_models(passwords, labels, example_ids=example_ids)
    for name, res in results.items():
        print(f"=== Password {name} (n={len(passwords)}) ===")
        print(f"Accuracy={res['accuracy']:.4f} | Macro-F1={res['macro_f1']:.4f} | Medium->Strong={res['medium_to_strong']}")
        print(res["report"])
        print("Confusion matrix (weak, medium, strong):", res["confusion_matrix"])
        print(f"Misclassified ({len(res['misclassified'])}):")
        for item in res["misclassified"]:
            print(f"  {item['example_id']}: true={item['true_label']} pred={item['predicted_label']} pw={item['password']!r}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
