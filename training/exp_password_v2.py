"""Isolated V2 Password Strength Experiments (PW-EXP-1 & PW-EXP-2).
Compares balanced 1:1:1 vs original 2:1:2 splits, extended structural features,
and 4 model families without touching V1 or production artifacts.
"""
import json
import random
import re
import time
from collections import Counter
from pathlib import Path

import joblib
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.pipeline import Pipeline, make_pipeline, make_union
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.svm import LinearSVC
from zxcvbn import zxcvbn

from training.v2_features import extended_characteristics
from ai.password_model import weak_password_hint
from training.train_password import (
    DATA_DIR,
    LABELS,
    SEED,
    _BASELINE_LABELS,
    _dataset,
    _exclude_review,
    _predictions,
    _read_examples,
    _split_records,
)

V2_DIR = Path("data/processed/experiments/v2")


def _balance_1to1(records: list, seed: int = SEED) -> list:
    rng = random.Random(seed)
    by_lbl = {lbl: [r for r in records if r.label == lbl] for lbl in LABELS}
    target = min(len(v) for v in by_lbl.values())
    sampled = []
    for lbl in LABELS:
        sampled.extend(rng.sample(by_lbl[lbl], target))
    rng.shuffle(sampled)
    return sampled


def _struct_pipeline(clf) -> Pipeline:
    return make_pipeline(FunctionTransformer(extended_characteristics, validate=False), StandardScaler(), clf)


def _hybrid_pipeline(clf) -> Pipeline:
    num = make_pipeline(FunctionTransformer(extended_characteristics, validate=False), StandardScaler())
    ngrams = TfidfVectorizer(analyzer="char", ngram_range=(1, 3), lowercase=False, max_features=500, min_df=5)
    return make_pipeline(make_union(num, ngrams), clf)


def _build_candidates() -> dict[str, Pipeline]:
    return {
        "Struct + LogReg": _struct_pipeline(LogisticRegression(max_iter=1000, class_weight="balanced", random_state=SEED)),
        "Struct + Calibrated LinearSVC": _struct_pipeline(
            CalibratedClassifierCV(LinearSVC(class_weight="balanced", random_state=SEED, max_iter=3000), cv=3),
        ),
        "Struct + Reg RandomForest": _struct_pipeline(
            RandomForestClassifier(n_estimators=100, max_depth=18, min_samples_leaf=5, class_weight="balanced", random_state=SEED, n_jobs=-1),
        ),
        "Struct + HistGB": _struct_pipeline(
            HistGradientBoostingClassifier(max_iter=200, max_depth=8, min_samples_leaf=20, class_weight="balanced", random_state=SEED),
        ),
        "Struct+Ngram500 + LogReg": _hybrid_pipeline(
            LogisticRegression(max_iter=1000, class_weight="balanced", random_state=SEED),
        ),
        "Struct+Ngram500 + Calibrated LinearSVC": _hybrid_pipeline(
            CalibratedClassifierCV(LinearSVC(class_weight="balanced", random_state=SEED, max_iter=3000), cv=3),
        ),
        "Struct+Ngram500 + Reg RandomForest": _hybrid_pipeline(
            RandomForestClassifier(n_estimators=100, max_depth=18, min_samples_leaf=5, class_weight="balanced", random_state=SEED, n_jobs=-1),
        ),
    }


def main() -> None:
    V2_DIR.mkdir(parents=True, exist_ok=True)
    baseline_fn = lambda pw: _BASELINE_LABELS[zxcvbn(pw)["score"]]
    records, source = _dataset(baseline_fn)
    review = _read_examples(DATA_DIR / "handlabeled_passwords.csv")
    records = _exclude_review(records, review)
    fit_r, val_r, test_r = _split_records(records)

    val_x, val_y = [r.password for r in val_r], [r.label for r in val_r]
    test_x, test_y = [r.password for r in test_r], [r.label for r in test_r]
    fit_bal_r = _balance_1to1(fit_r)

    regimes = [
        ("Original (2:1:2)", fit_r, fit_r + val_r),
        ("Balanced (1:1:1)", fit_bal_r, _balance_1to1(fit_r + val_r)),
    ]

    results_log = []
    best_key = None
    best_val_f1 = -1.0
    best_regime_train = None

    for regime_name, f_split, full_split in regimes:
        fx, fy = [r.password for r in f_split], [r.label for r in f_split]
        print(f"\n=== {regime_name} (fit={len(fx)}, dist={dict(Counter(fy))}) ===")
        for cand_name, pipe in _build_candidates().items():
            t0 = time.perf_counter()
            pipe.fit(fx, fy)
            fit_s = time.perf_counter() - t0
            fit_f1 = f1_score(fy, _predictions(pipe, fx), labels=LABELS, average="macro")
            val_pred = _predictions(pipe, val_x)
            val_f1 = f1_score(val_y, val_pred, labels=LABELS, average="macro")
            val_acc = accuracy_score(val_y, val_pred)
            gap = fit_f1 - val_f1
            row = {
                "regime": regime_name,
                "model": cand_name,
                "fit_time_s": round(fit_s, 2),
                "fit_f1": round(fit_f1, 4),
                "val_acc": round(val_acc, 4),
                "val_f1": round(val_f1, 4),
                "gap": round(gap, 4),
            }
            results_log.append(row)
            print(f"  {cand_name:38s} | fit={fit_s:5.2f}s | fit_f1={fit_f1:.4f} | val_acc={val_acc:.4f} | val_f1={val_f1:.4f} | gap={gap:+.4f}")
            if val_f1 > best_val_f1:
                best_val_f1 = val_f1
                best_key = (regime_name, cand_name)
                best_regime_train = full_split

    print(f"\nSelected V2 Password Winner (Val Macro-F1={best_val_f1:.4f}): {best_key}")
    winner = _build_candidates()[best_key[1]]
    tx, ty = [r.password for r in best_regime_train], [r.label for r in best_regime_train]
    t0 = time.perf_counter()
    winner.fit(tx, ty)
    refit_s = time.perf_counter() - t0

    artifact = V2_DIR / "password_model_v2.joblib"
    joblib.dump(winner, artifact, compress=3)
    size_bytes = artifact.stat().st_size

    t0 = time.perf_counter()
    test_pred = _predictions(winner, test_x)
    infer_s = time.perf_counter() - t0

    single_times = []
    for pw in test_x[:50]:
        ts = time.perf_counter()
        _predictions(winner, [pw])
        single_times.append((time.perf_counter() - ts) * 1000)

    test_acc = accuracy_score(test_y, test_pred)
    test_f1 = f1_score(test_y, test_pred, labels=LABELS, average="macro")
    cm = confusion_matrix(test_y, test_pred, labels=LABELS)
    rep_str = classification_report(test_y, test_pred, labels=LABELS, digits=4, zero_division=0)

    z_match = sum(_predictions(winner, [pw])[0] == baseline_fn(pw) for pw in test_x) / len(test_x)
    rev_x, rev_y = list(review), list(review.values())
    rev_pred = _predictions(winner, rev_x)
    rev_acc = accuracy_score(rev_y, rev_pred)
    rev_f1 = f1_score(rev_y, rev_pred, labels=LABELS, average="macro")
    rev_cm = confusion_matrix(rev_y, rev_pred, labels=LABELS)

    summary = {
        "source": source,
        "splits": {"fit": len(fit_r), "val": len(val_r), "test": len(test_r)},
        "candidates": results_log,
        "winner": {"regime": best_key[0], "model": best_key[1], "refit_s": round(refit_s, 2), "refit_n": len(tx)},
        "artifact_bytes": size_bytes,
        "batch_infer_s": round(infer_s, 3),
        "single_median_ms": round(sorted(single_times)[25], 2),
        "test_acc": round(test_acc, 4),
        "test_f1": round(test_f1, 4),
        "test_cm": cm.tolist(),
        "test_report": rep_str,
        "zxcvbn_agreement": round(z_match, 4),
        "handlabeled_acc": round(rev_acc, 4),
        "handlabeled_f1": round(rev_f1, 4),
        "handlabeled_cm": rev_cm.tolist(),
    }
    (V2_DIR / "password_v2_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Artifact: {artifact} ({size_bytes:,} bytes) | Test Acc={test_acc:.4f} | Test F1={test_f1:.4f}")
    print(f"Hand-labeled Acc={rev_acc:.4f} F1={rev_f1:.4f} CM={rev_cm.tolist()}")


if __name__ == "__main__":
    main()
