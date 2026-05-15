"""Expand the existing N=199 stratified sample to N=1000 while
preserving the 597 already-cached LLM responses (199 labels × 3 models).

Strategy:
  - Read existing sample (results/metrics/three_llm_ksco_sample.csv).
  - For each KSCO bucket, sample ADDITIONAL labels from the NPK
    occupation pool, weighted by frequency, excluding already-sampled
    labels, until each bucket reaches the new per-class target.
  - Append to existing sample, write back to same path.

Re-running script 70 then queries the LLMs only for the new labels
(cache hits cover the existing 199).
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "data"
SAMPLE_PATH = ROOT / "results" / "metrics" / "three_llm_ksco_sample.csv"

# Mirror constants from scripts/70
from src.ksco_mapper import map_one

KSCO_CLASSES = [
    "1_관리자", "2_전문가", "3_사무", "4_서비스", "5_판매",
    "6_농림어업", "7_기능원", "8_장치조작", "9_단순노무",
]

NEW_PER_CLASS = 110  # target per class — gives ~990 + 2 (out-of-labour-force) ≈ 1000
SEED = 42


def label_hash(label: str) -> str:
    return hashlib.sha1(label.encode("utf-8")).hexdigest()[:16]


def main() -> None:
    existing = pd.read_csv(SAMPLE_PATH)
    print(f"Existing sample: {len(existing)} rows")
    already = set(existing["occupation"].astype(str))

    # Recompute population
    files = sorted(str(p) for p in RAW_DIR.glob("train-*.parquet"))
    df = pl.read_parquet(files, columns=["occupation"])
    df = df.filter(pl.col("occupation").is_not_null() & (pl.col("occupation") != ""))
    counts = (
        df.group_by("occupation")
        .len()
        .sort("len", descending=True)
        .to_pandas()
    )
    counts["rule_bucket"] = counts["occupation"].map(map_one)

    rng = np.random.default_rng(SEED + 1)  # different seed to avoid collision
    additions = []

    for cls in KSCO_CLASSES:
        pool = counts[(counts["rule_bucket"] == cls) &
                      (~counts["occupation"].isin(already))].copy()
        # how many we need to reach NEW_PER_CLASS
        n_existing = (existing["rule_bucket"] == cls).sum()
        n_needed = max(NEW_PER_CLASS - n_existing, 0)
        n_take = min(n_needed, len(pool))
        if n_take == 0:
            print(f"  {cls}: existing={n_existing}, pool exhausted (have {len(pool)} new)")
            continue
        weights = pool["len"].values.astype(float)
        weights = weights / weights.sum()
        idx = rng.choice(len(pool), size=n_take, replace=False, p=weights)
        sub = pool.iloc[idx].copy()
        additions.append(sub)
        print(f"  {cls}: existing={n_existing}, adding {n_take} (target {NEW_PER_CLASS})")

    # Add a few more out-of-labour-force rows if existing has few
    pool_unemp = counts[(counts["rule_bucket"] == "0_무직") &
                        (~counts["occupation"].isin(already))].copy()
    n_existing_unemp = (existing["rule_bucket"] == "0_무직").sum()
    n_needed_unemp = max(15 - n_existing_unemp, 0)
    if n_needed_unemp > 0 and not pool_unemp.empty:
        n_take = min(n_needed_unemp, len(pool_unemp))
        idx = rng.choice(len(pool_unemp), size=n_take, replace=False)
        additions.append(pool_unemp.iloc[idx].copy())
        print(f"  0_무직: existing={n_existing_unemp}, adding {n_take}")

    new_rows = pd.concat(additions, ignore_index=True)
    new_rows["label_hash"] = new_rows["occupation"].map(label_hash)

    # Combine
    combined = pd.concat([existing, new_rows], ignore_index=True)
    combined = combined.drop_duplicates(subset=["occupation"]).reset_index(drop=True)
    print(f"\nCombined: {len(combined)} rows ({len(combined) - len(existing)} new)")
    print(f"By rule_bucket:")
    print(combined["rule_bucket"].value_counts().sort_index().to_string())

    combined.to_csv(SAMPLE_PATH, index=False)
    print(f"\nWrote {SAMPLE_PATH}")


if __name__ == "__main__":
    main()
