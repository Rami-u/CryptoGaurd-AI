"""Isolated V2 PII Detector Experiments (PII-EXP-1 & PII-EXP-2).
Adds contextual/structural features, compares LogReg, Calibrated LinearSVC, and SGDClassifier,
and calibrates fusion threshold strictly on Gretel validation data (FPR <= 0.05).
"""
import json
import random
import re
import time
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from pathlib import Path

import joblib
from faker import Faker
from sklearn.calibration import CalibratedClassifierCV
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, SGDClassifier
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import FeatureUnion, Pipeline, make_pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.svm import LinearSVC

from ai.detector import RISK_LEVELS, analyze_rules
from training.v2_features import contextual_features
from training.make_detector_data import SEED, TEST_FAMILIES, TRAIN_FAMILIES, _make_set
from training.train_detector import read_review_set

GRETEL_PATH = Path("data/processed/pii_gretel_splits.jsonl")
EVAL80_XLSX = Path("data/processed/experiments/pii_ai_generated_evaluation_80.xlsx")
V2_DIR = Path("data/processed/experiments/v2")


def _build_candidates() -> dict[str, Pipeline]:
    def make_union() -> FeatureUnion:
        return FeatureUnion([
            ("word", TfidfVectorizer(ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
            ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=3, max_features=12000, sublinear_tf=True)),
            ("ctx", make_pipeline(FunctionTransformer(contextual_features, validate=False), StandardScaler(with_mean=False))),
        ])

    return {
        "LogReg (balanced, C=2)": make_pipeline(
            make_union(), LogisticRegression(solver="lbfgs", C=2.0, max_iter=1000, class_weight="balanced", random_state=SEED),
        ),
        "Calibrated LinearSVC (balanced)": make_pipeline(
            make_union(), CalibratedClassifierCV(LinearSVC(C=1.0, class_weight="balanced", random_state=SEED, max_iter=3000), cv=3),
        ),
        "SGDClassifier (log_loss, balanced)": make_pipeline(
            make_union(), SGDClassifier(loss="log_loss", alpha=1e-4, max_iter=1000, class_weight="balanced", random_state=SEED),
        ),
    }


def _fuse_with_threshold(rule: str, probs: dict[str, float], threshold: float) -> str:
    ranks = {lbl: idx for idx, lbl in enumerate(RISK_LEVELS)}
    ml_lbl = max(probs, key=probs.__getitem__)
    if probs[ml_lbl] < threshold:
        return rule
    return max(rule, ml_lbl, key=ranks.__getitem__)


def _eval_with_threshold(model: Pipeline, texts: list[str], labels: list[str], threshold: float) -> dict:
    rules = [analyze_rules(t).level for t in texts]
    probs_all = model.predict_proba(texts)
    ml_preds, fused_preds = [], []
    for r, sc in zip(rules, probs_all):
        probs = {str(lbl): float(s) for lbl, s in zip(model.classes_, sc)}
        ml_preds.append(max(probs, key=probs.__getitem__))
        fused_preds.append(_fuse_with_threshold(r, probs, threshold))
    cm = confusion_matrix(labels, fused_preds, labels=RISK_LEVELS)
    no_pii_total = int(sum(cm[0, :]))
    no_pii_fp = int(cm[0, 1] + cm[0, 2]) if no_pii_total else 0
    return {
        "ml_f1": round(f1_score(labels, ml_preds, labels=RISK_LEVELS, average="macro", zero_division=0), 4),
        "fused_acc": round(accuracy_score(labels, fused_preds), 4),
        "fused_f1": round(f1_score(labels, fused_preds, labels=RISK_LEVELS, average="macro", zero_division=0), 4),
        "no_pii_fpr": round(no_pii_fp / no_pii_total, 4) if no_pii_total else 0.0,
        "cm": cm.tolist(),
        "fused_preds": fused_preds,
    }


def _read_eval80_xlsx() -> list[dict[str, str]]:
    ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
    with zipfile.ZipFile(EVAL80_XLSX) as zf:
        shared = []
        if "xl/sharedStrings.xml" in zf.namelist():
            root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
            for si in root.findall("m:si", ns):
                shared.append("".join(t.text or "" for t in si.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t")))
        sheet = ET.fromstring(zf.read("xl/worksheets/sheet1.xml"))
        table = []
        for row_el in sheet.findall(".//m:sheetData/m:row", ns):
            vals = {}
            for c in row_el.findall("m:c", ns):
                col = "".join(ch for ch in c.attrib.get("r", "") if ch.isalpha())
                t = c.attrib.get("t")
                v_el = c.find("m:v", ns)
                is_el = c.find("m:is", ns)
                if t == "s" and v_el is not None:
                    val = shared[int(v_el.text)]
                elif t == "inlineStr" and is_el is not None:
                    val = "".join(x.text or "" for x in is_el.iter("{http://schemas.openxmlformats.org/spreadsheetml/2006/main}t"))
                elif v_el is not None and v_el.text is not None:
                    val = v_el.text
                else:
                    val = ""
                vals[col] = val
            if vals:
                table.append([vals.get(ch, "") for ch in "ABCDEFG"])
    headers = table[0]
    return [dict(zip(headers, r)) for r in table[1:]]


def _balance_gretel(rows: list[dict], max_low: int) -> list[dict]:
    rng = random.Random(SEED)
    lows = [r for r in rows if r["label"] == "low"]
    others = [r for r in rows if r["label"] != "low"]
    if len(lows) > max_low:
        lows = rng.sample(lows, max_low)
    combined = lows + others
    rng.shuffle(combined)
    return combined


def main() -> None:
    V2_DIR.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in GRETEL_PATH.read_text(encoding="utf-8").splitlines() if l]
    g_train = [r for r in rows if r["split"] == "train"]
    g_val = [r for r in rows if r["split"] == "val"]
    g_test = [r for r in rows if r["split"] == "test"]

    fake = Faker("en_US")
    fake.seed_instance(SEED)
    f_train = _make_set(TRAIN_FAMILIES, 800, fake)
    f_test = _make_set(TEST_FAMILIES, 200, fake)
    review = read_review_set()

    g_tr_bal = _balance_gretel(g_train, max_low=2000)
    tr_x = [r["text"] for r in g_tr_bal] + [r.text for r in f_train]
    tr_y = [r["label"] for r in g_tr_bal] + [r.label for r in f_train]
    val_x, val_y = [r["text"] for r in g_val], [r["label"] for r in g_val]

    cand_logs = []
    best_name = None
    best_val_f1 = -1.0
    fitted = {}
    for name, pipe in _build_candidates().items():
        t0 = time.perf_counter()
        pipe.fit(tr_x, tr_y)
        fit_s = time.perf_counter() - t0
        tr_ev = _eval_with_threshold(pipe, tr_x, tr_y, 0.60)
        val_ev = _eval_with_threshold(pipe, val_x, val_y, 0.60)
        gap = round(tr_ev["fused_f1"] - val_ev["fused_f1"], 4)
        cand_logs.append({
            "model": name,
            "fit_s": round(fit_s, 2),
            "train_f1": tr_ev["fused_f1"],
            "val_acc": val_ev["fused_acc"],
            "val_f1": val_ev["fused_f1"],
            "val_no_pii_fpr": val_ev["no_pii_fpr"],
            "gap": gap,
        })
        fitted[name] = pipe
        print(f"VAL {name:34s} | fit={fit_s:4.2f}s | tr_f1={tr_ev['fused_f1']:.4f} | val_f1={val_ev['fused_f1']:.4f} | fpr={val_ev['no_pii_fpr']:.4f} | gap={gap:+.4f}")
        if val_ev["fused_f1"] > best_val_f1:
            best_val_f1 = val_ev["fused_f1"]
            best_name = name

    print(f"Selected V2 PII Winner: {best_name}")

    # Threshold sweep strictly on g_val using the selected validation model
    thresh_logs = []
    for th in (0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65):
        ev = _eval_with_threshold(fitted[best_name], val_x, val_y, th)
        thresh_logs.append({"threshold": th, "val_acc": ev["fused_acc"], "val_f1": ev["fused_f1"], "no_pii_fpr": ev["no_pii_fpr"]})
        print(f"  Val threshold={th:.2f} -> val_acc={ev['fused_acc']:.4f} | val_f1={ev['fused_f1']:.4f} | no_pii_fpr={ev['no_pii_fpr']:.4f}")

    eligible = [t for t in thresh_logs if t["no_pii_fpr"] <= 0.05]
    chosen_th = max(eligible, key=lambda t: t["val_f1"])["threshold"] if eligible else 0.60
    print(f"Calibrated threshold (FPR <= 0.05): {chosen_th:.2f}")

    # Refit winner on train + val
    g_full_bal = _balance_gretel(g_train + g_val, max_low=2500)
    full_x = [r["text"] for r in g_full_bal] + [r.text for r in f_train]
    full_y = [r["label"] for r in g_full_bal] + [r.label for r in f_train]
    winner = _build_candidates()[best_name]
    t0 = time.perf_counter()
    winner.fit(full_x, full_y)
    refit_s = time.perf_counter() - t0

    artifact = V2_DIR / "detector_model_v2.joblib"
    joblib.dump(winner, artifact, compress=3)
    size_bytes = artifact.stat().st_size

    # Single-sample latency
    sample_texts = [r["text"] for r in g_test[:50]]
    lat = []
    for t in sample_texts:
        ts = time.perf_counter()
        winner.predict_proba([t])
        lat.append((time.perf_counter() - ts) * 1000)

    # Evaluate once on held-out test sets at both 0.60 (standard) and chosen_th
    test_results = {}
    for title, txts, lbls in [
        ("Gretel Test", [r["text"] for r in g_test], [r["label"] for r in g_test]),
        ("Faker Held-Out", [r.text for r in f_test], [r.label for r in f_test]),
        ("Drafted Review", [r.text for r in review], [r.label for r in review]),
    ]:
        ev_60 = _eval_with_threshold(winner, txts, lbls, 0.60)
        ev_cal = _eval_with_threshold(winner, txts, lbls, chosen_th)
        test_results[title] = {"at_0.60": {k: v for k, v in ev_60.items() if k != "fused_preds"},
                               "at_calibrated": {k: v for k, v in ev_cal.items() if k != "fused_preds"}}
        print(f"TEST {title:15s} | @0.60: acc={ev_60['fused_acc']:.4f} f1={ev_60['fused_f1']:.4f} | @{chosen_th:.2f}: acc={ev_cal['fused_acc']:.4f} f1={ev_cal['fused_f1']:.4f}")

    # Evaluate once on eval80.xlsx (binary PII vs no_pii)
    e80_rows = _read_eval80_xlsx()
    e80_x = [r["text"] for r in e80_rows]
    e80_y = ["no_pii" if r["expected_pii_category"] == "no_pii" else "pii" for r in e80_rows]
    e80_summary = {}
    for th_lbl, th_val in [("0.60", 0.60), (f"{chosen_th:.2f}", chosen_th)]:
        ev = _eval_with_threshold(winner, e80_x, ["low"] * len(e80_x), th_val)
        p_bin = ["no_pii" if p == "low" else "pii" for p in ev["fused_preds"]]
        cm_bin = confusion_matrix(e80_y, p_bin, labels=["no_pii", "pii"])
        cat_caught = Counter()
        cat_total = Counter()
        for row, pb in zip(e80_rows, p_bin):
            c = row["expected_pii_category"]
            cat_total[c] += 1
            if (c == "no_pii" and pb == "no_pii") or (c != "no_pii" and pb == "pii"):
                cat_caught[c] += 1
        e80_summary[th_lbl] = {
            "acc": round(accuracy_score(e80_y, p_bin), 4),
            "macro_f1": round(f1_score(e80_y, p_bin, labels=["no_pii", "pii"], average="macro"), 4),
            "pii_caught": int(cm_bin[1][1]),
            "fp": int(cm_bin[0][1]),
            "fn": int(cm_bin[1][0]),
            "by_category": {c: f"{cat_caught[c]}/{cat_total[c]}" for c in cat_total},
        }
        print(f"EVAL80 @{th_lbl}: acc={e80_summary[th_lbl]['acc']:.4f} f1={e80_summary[th_lbl]['macro_f1']:.4f} caught={e80_summary[th_lbl]['pii_caught']}/72 fp={e80_summary[th_lbl]['fp']}/8")

    summary = {
        "candidates": cand_logs,
        "winner": best_name,
        "threshold_sweep_val": thresh_logs,
        "chosen_threshold": chosen_th,
        "refit_n": len(full_x),
        "refit_s": round(refit_s, 2),
        "artifact_bytes": size_bytes,
        "single_median_ms": round(sorted(lat)[25], 2),
        "test_results": test_results,
        "eval80": e80_summary,
    }
    (V2_DIR / "detector_v2_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
