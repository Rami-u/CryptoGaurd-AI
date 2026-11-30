"""Prepare Gretel synthetic PII English snippets for CryptoGuard AI detector experiments.
Splits by source document ID and removes exact/case-folded duplicates to prevent leakage.
"""
import json
import re
from collections import Counter
from pathlib import Path

from sklearn.model_selection import GroupShuffleSplit

SEED = 17
RAW_DIR = Path("data/raw/gretel_pii")
OUT_PATH = Path("data/processed/pii_gretel_splits.jsonl")

HIGH_PII = frozenset({
    "credit_card_number", "credit_card_security_code", "account_pin", "api_key",
    "password", "ssn", "passport_number", "driver_license_number", "iban", "bban",
    "bank_routing_number", "swift_bic_code",
})
MEDIUM_PII = frozenset({
    "email", "phone_number", "street_address", "date_of_birth", "name",
    "first_name", "last_name", "customer_id", "employee_id", "user_name",
    "ipv4", "ipv6", "local_latlng",
})

_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|\n+")


def _is_prose(snippet: str) -> bool:
    stripped = snippet.strip()
    if len(stripped) < 25 or len(stripped) > 400:
        return False
    if stripped.startswith(("<", "{", "}", "[", "]", "<?", "---", "```")):
        return False
    alpha = sum(c.isalpha() for c in stripped)
    return alpha >= 15


def _extract_snippets(doc: dict, split_tag: str) -> list[dict]:
    text = doc.get("generated_text") or ""
    try:
        spans = json.loads(doc.get("pii_spans") or "[]")
    except json.JSONDecodeError:
        return []
    doc_id = f"{split_tag}_{doc.get('index')}"
    doc_type = doc.get("document_type") or "unknown"

    snippets = []
    pos = 0
    for match in _SENTENCE_SPLIT.finditer(text):
        end = match.start()
        _collect(text, pos, end, spans, doc_id, doc_type, snippets)
        pos = match.end()
    _collect(text, pos, len(text), spans, doc_id, doc_type, snippets)
    return snippets


def _collect(
    text: str, start: int, end: int, spans: list[dict],
    doc_id: str, doc_type: str, out: list[dict],
) -> None:
    raw = text[start:end]
    lead = len(raw) - len(raw.lstrip())
    trail = len(raw) - len(raw.rstrip())
    s_idx = start + lead
    e_idx = end - trail
    if e_idx <= s_idx:
        return
    snippet = text[s_idx:e_idx]
    if not _is_prose(snippet):
        return

    # Only use spans cleanly contained within this snippet.
    contained = []
    for sp in spans:
        sp_s, sp_e, lbl = sp.get("start", -1), sp.get("end", -1), sp.get("label", "")
        if sp_s >= s_idx and sp_e <= e_idx:
            contained.append(lbl)
        elif not (sp_e <= s_idx or sp_s >= e_idx):
            # Partial boundary overlap: skip snippet to avoid mislabeling.
            return

    cats = sorted(set(contained))
    if any(c in HIGH_PII for c in cats):
        label = "high"
    elif any(c in MEDIUM_PII for c in cats):
        label = "medium"
    else:
        label = "low"
        cats = ["no_pii"]

    out.append({
        "text": snippet,
        "label": label,
        "categories": cats,
        "doc_id": doc_id,
        "doc_type": doc_type,
    })


def main() -> None:
    train_docs = [json.loads(line) for line in (RAW_DIR / "gretel_english_train.jsonl").read_text(encoding="utf-8").splitlines() if line]
    test_docs = [json.loads(line) for line in (RAW_DIR / "gretel_english_test.jsonl").read_text(encoding="utf-8").splitlines() if line]

    pool_raw = []
    for doc in train_docs:
        pool_raw.extend(_extract_snippets(doc, "tr"))
    test_raw = []
    for doc in test_docs:
        test_raw.extend(_extract_snippets(doc, "te"))

    seen_folded: set[str] = set()
    pool_dedup = []
    exact_or_folded_dups = 0
    for row in pool_raw:
        key = " ".join(row["text"].casefold().split())
        if key in seen_folded:
            exact_or_folded_dups += 1
            continue
        seen_folded.add(key)
        pool_dedup.append(row)

    test_dedup = []
    for row in test_raw:
        key = " ".join(row["text"].casefold().split())
        if key in seen_folded:
            exact_or_folded_dups += 1
            continue
        seen_folded.add(key)
        test_dedup.append(row)

    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=SEED)
    tr_idx, val_idx = next(splitter.split(pool_dedup, [r["label"] for r in pool_dedup], [r["doc_id"] for r in pool_dedup]))

    final_rows = []
    for i in tr_idx:
        final_rows.append({**pool_dedup[i], "split": "train"})
    for i in val_idx:
        final_rows.append({**pool_dedup[i], "split": "val"})
    for r in test_dedup:
        final_rows.append({**r, "split": "test"})

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text("\n".join(json.dumps(r) for r in final_rows) + "\n", encoding="utf-8")

    print(f"Duplicates/near-duplicates removed: {exact_or_folded_dups}")
    for sp in ("train", "val", "test"):
        sub = [r for r in final_rows if r["split"] == sp]
        print(f"{sp:5s}: n={len(sub)} | labels={dict(Counter(r['label'] for r in sub))}")
    cat_counts = Counter(c for r in final_rows for c in r["categories"])
    print("Top categories:", dict(cat_counts.most_common(15)))


if __name__ == "__main__":
    main()
