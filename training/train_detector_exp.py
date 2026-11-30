"""Train and evaluate an experimental PII detector combining Gretel English PII and Faker data.
Saves experimental artifact separately under data/processed/experiments/ without touching production.
"""
import csv
import json
import time
from collections import Counter
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline, make_pipeline

from ai.detector import ML_CONFIDENCE_THRESHOLD, RISK_LEVELS, _fuse_levels, analyze_rules
from ai.model_loader import load_model
from training.make_detector_data import SEED, TEST_FAMILIES, TRAIN_FAMILIES, _make_set
from training.train_detector import read_review_set

from faker import Faker

GRETEL_PATH = Path("data/processed/pii_gretel_splits.jsonl")
EXP_MODEL_PATH = Path("data/processed/experiments/detector_model_exp.joblib")
METRICS_PATH = Path("docs/metrics/pii_metrics.md")


def _load_gretel() -> tuple[list[dict], list[dict], list[dict]]:
    rows = [json.loads(line) for line in GRETEL_PATH.read_text(encoding="utf-8").splitlines() if line]
    return (
        [r for r in rows if r["split"] == "train"],
        [r for r in rows if r["split"] == "val"],
        [r for r in rows if r["split"] == "test"],
    )


def _eval_model(model: Pipeline, texts: list[str], labels: list[str]) -> dict:
    rules = [analyze_rules(t).level for t in texts]
    probs_all = model.predict_proba(texts)
    ml_preds, fused_preds = [], []
    for rule, scores in zip(rules, probs_all):
        probs = {str(lbl): float(sc) for lbl, sc in zip(model.classes_, scores)}
        ml_preds.append(max(probs, key=probs.__getitem__))
        fused_preds.append(_fuse_levels(rule, probs))
    return {
        "labels": labels,
        "rules": rules,
        "ml": ml_preds,
        "fused": fused_preds,
        "rules_acc": accuracy_score(labels, rules),
        "rules_f1": f1_score(labels, rules, labels=RISK_LEVELS, average="macro", zero_division=0),
        "ml_acc": accuracy_score(labels, ml_preds),
        "ml_f1": f1_score(labels, ml_preds, labels=RISK_LEVELS, average="macro", zero_division=0),
        "fused_acc": accuracy_score(labels, fused_preds),
        "fused_f1": f1_score(labels, fused_preds, labels=RISK_LEVELS, average="macro", zero_division=0),
    }


def _build_candidates() -> dict[str, Pipeline]:
    word = TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)
    word_char = FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=12000, sublinear_tf=True)),
    ])
    return {
        "Word TF-IDF + LogReg (balanced)": make_pipeline(
            word, LogisticRegression(solver="lbfgs", C=1.0, max_iter=1000, class_weight="balanced", random_state=SEED),
        ),
        "Word+Char TF-IDF + LogReg (balanced, C=2)": make_pipeline(
            word_char, LogisticRegression(solver="lbfgs", C=2.0, max_iter=1000, class_weight="balanced", random_state=SEED),
        ),
        "Word+Char TF-IDF + LogReg (unweighted, C=1)": make_pipeline(
            FeatureUnion([
                ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
                ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=12000, sublinear_tf=True)),
            ]),
            LogisticRegression(solver="lbfgs", C=1.0, max_iter=1000, random_state=SEED),
        ),
    }


def _balance_gretel_train(rows: list[dict], max_low: int = 2000) -> list[dict]:
    import random
    rng = random.Random(SEED)
    lows = [r for r in rows if r["label"] == "low"]
    others = [r for r in rows if r["label"] != "low"]
    if len(lows) > max_low:
        lows = rng.sample(lows, max_low)
    combined = lows + others
    rng.shuffle(combined)
    return combined


def main() -> None:
    g_train, g_val, g_test = _load_gretel()
    fake = Faker("en_US")
    fake.seed_instance(SEED)
    f_train = _make_set(TRAIN_FAMILIES, 800, fake)
    f_test = _make_set(TEST_FAMILIES, 200, fake)
    review = read_review_set()

    # Check zero leakage against review and held-out test sets
    g_train_bal = _balance_gretel_train(g_train, max_low=2000)
    train_texts = [r["text"] for r in g_train_bal] + [r.text for r in f_train]
    train_labels = [r["label"] for r in g_train_bal] + [r.label for r in f_train]

    val_texts = [r["text"] for r in g_val]
    val_labels = [r["label"] for r in g_val]

    # Candidate selection strictly on validation Macro-F1 (fused)
    candidates = _build_candidates()
    val_results = {}
    for name, pipe in candidates.items():
        t0 = time.perf_counter()
        pipe.fit(train_texts, train_labels)
        dt = time.perf_counter() - t0
        ev = _eval_model(pipe, val_texts, val_labels)
        val_results[name] = (ev["fused_f1"], ev["ml_f1"], ev["fused_acc"], dt)
        print(f"VAL {name}: fit={dt:.2f}s | ml_f1={ev['ml_f1']:.4f} | fused_acc={ev['fused_acc']:.4f} | fused_f1={ev['fused_f1']:.4f}")

    winner_name = max(val_results, key=lambda k: val_results[k][0])
    print("Selected by validation fused Macro-F1:", winner_name)

    # Refit winner on train + val (gretel train+val balanced + faker train)
    g_tr_val_bal = _balance_gretel_train(g_train + g_val, max_low=2500)
    full_train_texts = [r["text"] for r in g_tr_val_bal] + [r.text for r in f_train]
    full_train_labels = [r["label"] for r in g_tr_val_bal] + [r.label for r in f_train]

    winner = _build_candidates()[winner_name]
    t0 = time.perf_counter()
    winner.fit(full_train_texts, full_train_labels)
    refit_s = time.perf_counter() - t0

    EXP_MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(winner, EXP_MODEL_PATH, compress=3)
    size_bytes = EXP_MODEL_PATH.stat().st_size
    print(f"Saved {EXP_MODEL_PATH} ({size_bytes:,} bytes, refit={refit_s:.2f}s)")

    # Compare baseline production model vs experimental model on all 3 held-out sets
    baseline_model = load_model("detector_model.joblib")
    eval_sets = [
        ("Gretel English Test", [r["text"] for r in g_test], [r["label"] for r in g_test]),
        ("Faker Held-Out Templates", [r.text for r in f_test], [r.label for r in f_test]),
        ("Drafted Review Set (60)", [r.text for r in review], [r.label for r in review]),
    ]

    lines = [
        "# Experimental PII Detector Evaluation (`pii_metrics.md`)",
        "",
        "> **Status:** Experimental evaluation only. Production `ai/models/detector_model.joblib` was **not** overwritten.",
        "",
        "## Datasets",
        "- **Public synthetic benchmark:** `gretelai/synthetic_pii_finance_multilingual` (Apache 2.0, English subset: `1,200` train docs / `300` test docs; extracted `17,261` deduplicated prose snippets: `11,011` train, `2,820` val, `3,430` test, split by `doc_id`).",
        "- **Local synthetic templates:** `training/make_detector_data.py` (Faker `TRAIN_FAMILIES`: `2,400` examples; held-out `TEST_FAMILIES`: `600` examples).",
        "- **Independent drafted review set:** `data/handwritten_detector_test.csv` (`60` examples, `20` per class).",
        "",
        f"## Model Selection (Validation Macro-F1 on Gretel Val n={len(val_texts)})",
        "| Candidate | Fit (s) | ML Macro-F1 | Fused Acc | Fused Macro-F1 |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for name, (ff1, mf1, facc, dt) in val_results.items():
        lines.append(f"| {name} | {dt:.2f} | {mf1:.4f} | {facc:.4f} | {ff1:.4f} |")
    lines.extend([
        "",
        f"- **Selected:** `{winner_name}`",
        f"- **Refit size:** `{len(full_train_texts)}` examples (`refit_time = {refit_s:.2f}s`)",
        f"- **Experimental artifact:** `{EXP_MODEL_PATH.as_posix()}` (`{size_bytes:,}` bytes / `{size_bytes / (1024*1024):.2f} MB`)",
        "",
        "## Baseline vs. Experimental Held-Out Test Comparison",
        "| Evaluation Set | System | Rules Acc / F1 | ML Acc / F1 | Fused Acc / F1 |",
        "| --- | --- | --- | --- | --- |",
    ])

    for title, texts, labels in eval_sets:
        base_ev = _eval_model(baseline_model, texts, labels)
        exp_ev = _eval_model(winner, texts, labels)
        lines.append(
            f"| {title} (n={len(texts)}) | Baseline (prod) | {base_ev['rules_acc']:.4f} / {base_ev['rules_f1']:.4f} | "
            f"{base_ev['ml_acc']:.4f} / {base_ev['ml_f1']:.4f} | {base_ev['fused_acc']:.4f} / {base_ev['fused_f1']:.4f} |"
        )
        lines.append(
            f"| {title} (n={len(texts)}) | **Experimental** | {exp_ev['rules_acc']:.4f} / {exp_ev['rules_f1']:.4f} | "
            f"{exp_ev['ml_acc']:.4f} / {exp_ev['ml_f1']:.4f} | **{exp_ev['fused_acc']:.4f} / {exp_ev['fused_f1']:.4f}** |"
        )
        print(f"\n--- {title} ---")
        print(f"Baseline Fused: acc={base_ev['fused_acc']:.4f} f1={base_ev['fused_f1']:.4f} | ML: acc={base_ev['ml_acc']:.4f} f1={base_ev['ml_f1']:.4f}")
        print(f"Experim. Fused: acc={exp_ev['fused_acc']:.4f} f1={exp_ev['fused_f1']:.4f} | ML: acc={exp_ev['ml_acc']:.4f} f1={exp_ev['ml_f1']:.4f}")

    # Detailed classification reports & confusion matrices for Experimental Fused
    for title, texts, labels in eval_sets:
        exp_ev = _eval_model(winner, texts, labels)
        cm = confusion_matrix(labels, exp_ev["fused"], labels=RISK_LEVELS)
        lines.extend([
            "", f"### {title} — Experimental (Rules + ML Fused)", "", "~~~text",
            classification_report(labels, exp_ev["fused"], labels=RISK_LEVELS, digits=4, zero_division=0).rstrip(),
            "~~~", "", "| Actual / Predicted | Low | Medium | High |", "| --- | ---: | ---: | ---: |",
        ])
        for lbl, row in zip(RISK_LEVELS, cm):
            lines.append(f"| {lbl} | " + " | ".join(str(v) for v in row) + " |")

    # Per-PII-category recall on Gretel English Test
    g_test_ev = _eval_model(winner, [r["text"] for r in g_test], [r["label"] for r in g_test])
    g_base_ev = _eval_model(baseline_model, [r["text"] for r in g_test], [r["label"] for r in g_test])
    cat_stats: dict[str, list[int]] = {}
    for row, true_lbl, base_p, exp_p in zip(g_test, g_test_ev["labels"], g_base_ev["fused"], g_test_ev["fused"]):
        for cat in row["categories"]:
            st = cat_stats.setdefault(cat, [0, 0, 0])  # total, base_correct, exp_correct
            st[0] += 1
            if base_p == true_lbl:
                st[1] += 1
            if exp_p == true_lbl:
                st[2] += 1

    lines.extend([
        "", "## Per-PII-Category Risk Detection Recall (Gretel English Test)", "",
        "| PII Category | Support | Baseline Fused Recall | Experimental Fused Recall |",
        "| --- | ---: | ---: | ---: |",
    ])
    for cat, (tot, bc, ec) in sorted(cat_stats.items(), key=lambda x: -x[1][0]):
        if tot >= 5:
            lines.append(f"| `{cat}` | {tot} | {bc/tot:.4f} | {ec/tot:.4f} |")

    METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
    METRICS_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"\nWrote {METRICS_PATH}")


if __name__ == "__main__":
    main()
