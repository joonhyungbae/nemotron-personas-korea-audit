"""Download NVIDIA's Nemotron-Personas-Korea dataset to data/raw/.

Inputs:
    None (hits Hugging Face Hub).

Outputs:
    - data/raw/<parquet shards from the dataset>
    - data/raw/SHA256SUMS — checksums for every downloaded file
    - data/raw/DOWNLOAD_MANIFEST.json — dataset row count, column list, timestamp

Runtime estimate:
    Wall time depends on bandwidth; 1M rows ≈ a few hundred MB compressed.
    Cached re-runs return immediately (HF Hub revalidates ETag).

Usage:
    uv run python scripts/download_npk.py
"""

from __future__ import annotations

import hashlib
import json
import logging
import sys
from datetime import datetime, timezone
from pathlib import Path

from huggingface_hub import snapshot_download

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from src import setup_logging  # noqa: E402

REPO_ROOT_RAW = REPO_ROOT / "data" / "raw"

# Plan v2: cross-lingual instantiation across NVIDIA's sovereign-AI persona family.
LOCALE_REPOS = {
    "korea": ("nvidia/Nemotron-Personas-Korea", 1_000_000, 26),
    "usa":   ("nvidia/Nemotron-Personas-USA",   1_000_000, 27),
    "japan": ("nvidia/Nemotron-Personas-Japan", 1_000_000, 22),
}
# Backwards-compatible defaults (Korea-only legacy callers).
REPO_ID = LOCALE_REPOS["korea"][0]
RAW_DIR = REPO_ROOT_RAW / "korea"
EXPECTED_ROWS = LOCALE_REPOS["korea"][1]
EXPECTED_NUM_COLUMNS = LOCALE_REPOS["korea"][2]


def sha256_of(path: Path, chunk: int = 1 << 20) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            buf = f.read(chunk)
            if not buf:
                break
            h.update(buf)
    return h.hexdigest()


def main() -> int:
    log = setup_logging("download")
    log.info("Downloading dataset %s into %s", REPO_ID, RAW_DIR)

    local_dir = snapshot_download(
        repo_id=REPO_ID,
        repo_type="dataset",
        local_dir=str(RAW_DIR),
        allow_patterns=["*.parquet", "README.md", "*.json", "*.md"],
    )
    local_dir = Path(local_dir)
    log.info("snapshot_download returned %s", local_dir)

    parquet_files = sorted(local_dir.rglob("*.parquet"))
    if not parquet_files:
        log.error("No parquet files found under %s after download.", local_dir)
        return 1

    log.info("Computing SHA256 for %d parquet file(s)...", len(parquet_files))
    sums_path = RAW_DIR / "SHA256SUMS"
    with sums_path.open("w", encoding="utf-8") as out:
        for p in parquet_files:
            digest = sha256_of(p)
            rel = p.relative_to(RAW_DIR)
            out.write(f"{digest}  {rel}\n")
            log.info("  %s  %s", digest[:12], rel)

    log.info("Verifying row count and column count via polars...")
    import polars as pl

    lf = pl.scan_parquet([str(p) for p in parquet_files])
    schema = lf.collect_schema()
    n_cols = len(schema)
    n_rows = lf.select(pl.len()).collect().item()

    log.info("rows = %d (expected %d)", n_rows, EXPECTED_ROWS)
    log.info("cols = %d (expected %d)", n_cols, EXPECTED_NUM_COLUMNS)

    manifest = {
        "repo_id": REPO_ID,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(),
        "n_rows": n_rows,
        "expected_rows": EXPECTED_ROWS,
        "n_cols": n_cols,
        "expected_cols": EXPECTED_NUM_COLUMNS,
        "row_count_matches": (n_rows == EXPECTED_ROWS),
        "col_count_matches": (n_cols == EXPECTED_NUM_COLUMNS),
        "columns": [(name, str(dtype)) for name, dtype in schema.items()],
        "files": [str(p.relative_to(RAW_DIR)) for p in parquet_files],
    }
    with (RAW_DIR / "DOWNLOAD_MANIFEST.json").open("w", encoding="utf-8") as f:
        json.dump(manifest, f, ensure_ascii=False, indent=2)

    if n_rows != EXPECTED_ROWS:
        log.warning("Row count mismatch — investigate before proceeding.")
    if n_cols != EXPECTED_NUM_COLUMNS:
        log.warning("Column count mismatch — schema may have changed.")

    log.info("Done. Manifest at %s", RAW_DIR / "DOWNLOAD_MANIFEST.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
