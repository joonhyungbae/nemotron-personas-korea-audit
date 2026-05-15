#!/usr/bin/env python3
"""Multiplicity adjustment for Pillar 1 KSCO reference-ratio bootstrap bands."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ksco_mapper import map_one
from src.kosis_load import load_o2_occupation_by_sex


RAW_DIR = ROOT / "data" / "raw" / "data"
OUT_DIR = ROOT / "results" / "metrics"
EXISTING_BOOT = OUT_DIR / "pillar1_bootstrap_cis.csv"
CSV_OUT = OUT_DIR / "bootstrap_multiplicity.csv"
MD_OUT = OUT_DIR / "bootstrap_multiplicity.md"

KSCO_ORDER = [
    "1_관리자",
    "2_전문가",
    "3_사무",
    "4_서비스",
    "5_판매",
    "6_농림어업",
    "7_기능원",
    "8_장치조작",
    "9_단순노무",
]

N_BOOT = 1_000
SEED = 42
REFERENCE_LOW = 0.8
REFERENCE_HIGH = 1.25
ALPHA_FAMILY = 0.05
KOSIS_CODE_TO_KSCO = {str(i): label for i, label in enumerate(KSCO_ORDER, start=1)}


def format_band(lo: float, hi: float) -> str:
    return f"[{lo:.3f}, {hi:.3f}]"


def excludes_reference_band(lo: float, hi: float) -> bool:
    return bool((hi < REFERENCE_LOW) or (lo > REFERENCE_HIGH))


def bootstrap_ratio_draws() -> tuple[pd.DataFrame, dict[str, np.ndarray]]:
    existing = pd.read_csv(EXISTING_BOOT)
    kosis = (
        load_o2_occupation_by_sex()
        .filter(pl.col("sex").is_in(["남자", "여자"]))
        .with_columns(pl.col("occupation_kosis_code").replace(KOSIS_CODE_TO_KSCO).alias("ksco"))
        .filter(pl.col("ksco").is_in(KSCO_ORDER))
        .to_pandas()
    )
    kosis_pivot = (
        kosis.pivot_table(index="sex", columns="ksco", values="employed_thousand", aggfunc="sum")
        .reindex(index=["남자", "여자"], columns=KSCO_ORDER)
    )
    kosis_ws = (kosis_pivot.loc["여자"] / kosis_pivot.sum(axis=0)).to_dict()

    files = sorted(str(p) for p in RAW_DIR.glob("train-*.parquet"))
    npk = pl.read_parquet(files, columns=["sex", "age", "occupation"]).to_pandas()
    adults = npk[(npk["age"] >= 19) & npk["occupation"].notna() & (npk["occupation"] != "")].copy()
    adults["ksco"] = adults["occupation"].map(map_one)
    adults["is_female"] = (adults["sex"] == "여자").astype(int)

    rng = np.random.default_rng(SEED)
    draws: dict[str, np.ndarray] = {}
    for bucket in KSCO_ORDER:
        row = existing.loc[existing["ksco"] == bucket].iloc[0]
        female_arr = adults.loc[adults["ksco"] == bucket, "is_female"].to_numpy()
        if len(female_arr) != int(row["n"]):
            raise ValueError(f"NPK count mismatch for {bucket}: {len(female_arr)} != {row['n']}")
        ws_boot = np.empty(N_BOOT, dtype=float)
        for i in range(N_BOOT):
            idx = rng.integers(0, len(female_arr), size=len(female_arr))
            ws_boot[i] = female_arr[idx].mean()
        draws[bucket] = ws_boot / float(kosis_ws[bucket])
        existing.loc[existing["ksco"] == bucket, "q_b_point_exact"] = (
            float(female_arr.mean()) / float(kosis_ws[bucket])
        )
    return existing, draws


def bh_adjust(p_values: list[float]) -> list[float]:
    p = np.asarray(p_values, dtype=float)
    order = np.argsort(p)
    ranked = p[order]
    m = len(p)
    adjusted = np.empty(m, dtype=float)
    running = 1.0
    for i in range(m - 1, -1, -1):
        rank = i + 1
        running = min(running, ranked[i] * m / rank)
        adjusted[order[i]] = running
    return adjusted.tolist()


def bootstrap_boundary_pvalue(point: float, draws: np.ndarray) -> float:
    """Plus-one bootstrap analogue for the two-sided outside-band claim."""
    if point > REFERENCE_HIGH:
        hits = int((draws <= REFERENCE_HIGH).sum())
    elif point < REFERENCE_LOW:
        hits = int((draws >= REFERENCE_LOW).sum())
    else:
        return 1.0
    return min(1.0, 2.0 * (hits + 1) / (len(draws) + 1))


def main() -> None:
    existing, draws = bootstrap_ratio_draws()
    bonf_alpha = ALPHA_FAMILY / len(KSCO_ORDER)
    bonf_percentiles = [100 * bonf_alpha / 2, 100 * (1 - bonf_alpha / 2)]

    rows = []
    p_values = []
    for bucket in KSCO_ORDER:
        row = existing.loc[existing["ksco"] == bucket].iloc[0]
        ratio_draws = draws[bucket]
        point = float(row["q_b_point_exact"])
        per_lo, per_hi = np.percentile(ratio_draws, [2.5, 97.5])
        bonf_lo, bonf_hi = np.percentile(ratio_draws, bonf_percentiles)
        p_value = bootstrap_boundary_pvalue(point, ratio_draws)
        p_values.append(p_value)
        rows.append(
            {
                "bucket": bucket,
                "q_b_point": point,
                "band_per_bucket": format_band(per_lo, per_hi),
                "band_bonferroni": format_band(bonf_lo, bonf_hi),
                "p_bh": p_value,
                "q_bh": np.nan,
                "in_band_per_bucket": not excludes_reference_band(per_lo, per_hi),
                "in_band_bonferroni": not excludes_reference_band(bonf_lo, bonf_hi),
            }
        )

    q_values = bh_adjust(p_values)
    for row, q_value in zip(rows, q_values):
        row["q_bh"] = q_value

    out = pd.DataFrame(rows)
    out.to_csv(CSV_OUT, index=False)

    per_survivors = out.loc[~out["in_band_per_bucket"], "bucket"].tolist()
    bonf_survivors = out.loc[~out["in_band_bonferroni"], "bucket"].tolist()
    bh_survivors = out.loc[out["q_bh"] <= ALPHA_FAMILY, "bucket"].tolist()
    md = [
        f"Per-bucket 95% bootstrap bands exclude [0.8, 1.25] for {len(per_survivors)}/9 buckets: {', '.join(per_survivors)}.",
        f"Bonferroni 9-family bands ({bonf_percentiles[0]:.2f}/{bonf_percentiles[1]:.2f} percentiles) exclude [0.8, 1.25] for {len(bonf_survivors)}/9 buckets: {', '.join(bonf_survivors)}.",
        f"BH at q<=0.05 retains {len(bh_survivors)}/9 buckets: {', '.join(bh_survivors)}.",
    ]
    MD_OUT.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"Wrote {CSV_OUT}")
    print(f"Wrote {MD_OUT}")


if __name__ == "__main__":
    main()
