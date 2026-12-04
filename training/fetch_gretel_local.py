"""Download Gretel synthetic PII English parquet files and export JSONL for prepare_pii_dataset.py.
Keeps raw and processed datasets inside git-ignored data/raw and data/processed folders.
"""
import json
import random
from pathlib import Path

import pyarrow.parquet as pq
from huggingface_hub import hf_hub_download

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "gretel_pii"
REPO_ID = "gretelai/synthetic_pii_finance_multilingual"
SEED = 17
TRAIN_DOCS_LIMIT = 1200
TEST_DOCS_LIMIT = 300


def _export_split(parquet_rel: str, out_name: str, limit: int) -> int:
    local_parquet = Path(
        hf_hub_download(
            repo_id=REPO_ID,
            filename=parquet_rel,
            repo_type="dataset",
            local_dir=str(RAW_DIR),
        )
    )
    table = pq.read_table(local_parquet)
    rows = table.to_pylist()
    print(f"{parquet_rel}: {len(rows):,} total rows, columns={table.column_names}")

    if len(rows) > limit:
        rng = random.Random(SEED)
        indices = sorted(rng.sample(range(len(rows)), limit))
        selected = [(idx, rows[idx]) for idx in indices]
    else:
        selected = list(enumerate(rows))

    out_path = RAW_DIR / out_name
    with out_path.open("w", encoding="utf-8") as out:
        for idx, row in selected:
            spans = row.get("pii_spans")
            if not isinstance(spans, str):
                spans = json.dumps(spans or [])
            record = {
                "index": idx,
                "generated_text": row.get("generated_text") or "",
                "pii_spans": spans,
                "document_type": row.get("document_type") or "unknown",
            }
            out.write(json.dumps(record, ensure_ascii=False) + "\n")
    print(f"Wrote {len(selected):,} docs to {out_path.relative_to(ROOT).as_posix()}")
    return len(selected)


def main() -> int:
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    _export_split("data/English_train-00000-of-00001.parquet", "gretel_english_train.jsonl", TRAIN_DOCS_LIMIT)
    _export_split("data/English_test-00000-of-00001.parquet", "gretel_english_test.jsonl", TEST_DOCS_LIMIT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
