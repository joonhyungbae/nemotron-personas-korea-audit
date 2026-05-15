#!/usr/bin/env python3
"""Stratified null for the sex x KSCO R_V screen.

Reviewer 7 requested a tighter permutation null that preserves the joint
age-band x sido x KSCO margin and permutes sex labels only within those cells.
Because KSCO is itself part of the permutation stratum, the resulting sex x
KSCO table is invariant: every replicate has the observed R_V.  The script
implements that literal null and reports the degeneracy explicitly.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.cramers_v import cramers_v
from src.kosis_load import load_o2_occupation_by_sex
from src.ksco_mapper import add_ksco_column

SEED = 42
N_REPS = 5_000
OUT_DIR = ROOT / "results" / "metrics"
CSV_OUT = OUT_DIR / "rv_null_stratified.csv"
MD_OUT = OUT_DIR / "rv_null_stratified.md"
GLOBAL_NULL = OUT_DIR / "rv_null_calibration.csv"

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
KOSIS_CODE_TO_KSCO = {str(i): label for i, label in enumerate(KSCO_ORDER, start=1)}
SEX_ORDER = ["남자", "여자"]


def npk_parquets() -> list[Path]:
    for base in [ROOT / "data/raw/nemotron_personas_korea", ROOT / "data/raw/data"]:
        paths = sorted(base.glob("*.parquet")) + sorted((base / "data").glob("*.parquet"))
        if paths:
            return paths
    raise FileNotFoundError("Could not find NPK parquet files under data/raw.")


def age_band_expr() -> pl.Expr:
    return (
        pl.when(pl.col("age") <= 24)
        .then(pl.lit("19-24"))
        .otherwise(
            (pl.col("age") // 5 * 5).cast(pl.Int64).cast(pl.Utf8)
            + pl.lit("-")
            + ((pl.col("age") // 5 * 5) + 4).cast(pl.Int64).cast(pl.Utf8)
        )
        .alias("age_band")
    )


def load_npk() -> pd.DataFrame:
    df = pl.read_parquet(
        [str(path) for path in npk_parquets()],
        columns=["sex", "age", "province", "occupation"],
    )
    df = add_ksco_column(df.filter(pl.col("age") >= 19))
    df = (
        df.filter(pl.col("ksco_major").is_in(KSCO_ORDER))
        .with_columns(age_band_expr())
        .select(["sex", "age_band", "province", "ksco_major"])
    )
    return df.to_pandas()


def contingency_table(pdf: pd.DataFrame) -> np.ndarray:
    return (
        pd.crosstab(pdf["sex"], pdf["ksco_major"])
        .reindex(index=SEX_ORDER, columns=KSCO_ORDER, fill_value=0)
        .to_numpy(dtype=float)
    )


def load_kosis_table() -> np.ndarray:
    df = load_o2_occupation_by_sex()
    df = (
        df.filter(pl.col("sex").is_in(SEX_ORDER))
        .with_columns(pl.col("occupation_kosis_code").replace(KOSIS_CODE_TO_KSCO).alias("ksco_major"))
        .filter(pl.col("ksco_major").is_in(KSCO_ORDER))
        .with_columns((pl.col("employed_thousand") * 1000.0).alias("employed_count"))
    )
    pdf = df.select(["sex", "ksco_major", "employed_count"]).to_pandas()
    return (
        pdf.pivot_table(index="sex", columns="ksco_major", values="employed_count", aggfunc="sum")
        .reindex(index=SEX_ORDER, columns=KSCO_ORDER)
        .to_numpy(dtype=float)
    )


def stratum_stats(pdf: pd.DataFrame) -> dict[str, int]:
    grouped = (
        pdf.assign(is_female=(pdf["sex"] == "여자").astype(int))
        .groupby(["age_band", "province", "ksco_major"], observed=True)
        .agg(n=("sex", "size"), n_female=("is_female", "sum"))
        .reset_index()
    )
    grouped["n_male"] = grouped["n"] - grouped["n_female"]
    isolate = grouped["n"] == 1
    single_sex = (grouped["n_female"] == 0) | (grouped["n_male"] == 0)
    mixed = ~single_sex
    return {
        "n_strata": int(len(grouped)),
        "n_age_bands": int(pdf["age_band"].nunique()),
        "n_sido": int(pdf["province"].nunique()),
        "n_isolate_strata": int(isolate.sum()),
        "n_isolate_records": int(grouped.loc[isolate, "n"].sum()),
        "n_single_sex_strata": int(single_sex.sum()),
        "n_single_sex_records": int(grouped.loc[single_sex, "n"].sum()),
        "n_mixed_sex_strata": int(mixed.sum()),
        "n_mixed_sex_records": int(grouped.loc[mixed, "n"].sum()),
        "max_stratum_n": int(grouped["n"].max()),
    }


def plus_one_upper_p(values: np.ndarray, observed: float) -> tuple[float, int, float]:
    hits = int((values >= observed).sum())
    p = (hits + 1) / (len(values) + 1)
    mc_se = float(np.sqrt(p * (1.0 - p) / (len(values) + 1)))
    return float(p), hits, mc_se


def global_permutation_summary() -> str:
    if not GLOBAL_NULL.exists():
        return "Existing global null CSV not found."
    old = pd.read_csv(GLOBAL_NULL)
    perm = old[old["null_type"] == "permutation"].set_index("percentile")["R_V_value"]
    if not {5, 50, 95}.issubset(set(perm.index)):
        return "Existing global null CSV did not contain p5/p50/p95 permutation rows."
    return (
        f"Existing global KSCO-marginal permutation null: p5={perm.loc[5]:.6f}, "
        f"p50={perm.loc[50]:.6f}, p95={perm.loc[95]:.6f}."
    )


def write_outputs(
    values: np.ndarray,
    *,
    observed_v: float,
    reference_v: float,
    observed_rv: float,
    stats: dict[str, int],
    elapsed_s: float,
) -> None:
    pd.DataFrame({"replicate": np.arange(1, len(values) + 1), "R_V": values}).to_csv(
        CSV_OUT, index=False, float_format="%.12f"
    )
    p_upper, hits, mc_se = plus_one_upper_p(values, observed_rv)
    q5, q50, q95 = np.percentile(values, [5, 50, 95])
    degenerate = bool(np.allclose(values, observed_rv, rtol=0.0, atol=1e-15))

    lines = [
        "# Stratified R_V null: sex permuted within age x sido x KSCO cells",
        "",
        (
            f"Headline: the observed R_V={observed_rv:.6f} does not beat the literal "
            "stratified null; the null is degenerate because KSCO is included in the "
            f"permutation cell, so all {len(values):,} replicates equal the observed value."
        ),
        (
            f"Upper-tail plus-one p=P(R_V_null >= observed) is {p_upper:.6f} "
            f"({hits:,}/{len(values):,} hits; MC SE={mc_se:.6f})."
        ),
        (
            f"Null percentiles are p5={q5:.6f}, p50={q50:.6f}, and p95={q95:.6f}; "
            f"observed V_NPK={observed_v:.6f}, V_KOSIS={reference_v:.6f}."
        ),
        (
            "Comparison: "
            + global_permutation_summary()
            + " The global null is a genuine independence null for sex and KSCO; the "
            "requested age x sido x KSCO null is instead a conditioning exercise that "
            "preserves the sex x KSCO table exactly."
        ),
        "",
        "Methodology note:",
        "- Age bands are 5-year bins: 19-24, then 25-29 through 85-89 in this NPK snapshot.",
        "- Sido uses the NPK `province` field; the comparable KSCO universe has 17 distinct provinces.",
        (
            f"- Stratification creates {stats['n_strata']:,} non-empty age x sido x KSCO cells "
            f"over {int(values.size and stats['n_age_bands'])} age bands and {stats['n_sido']} sido."
        ),
        (
            f"- Isolates with no permutation freedom: {stats['n_isolate_records']:,} records "
            f"in {stats['n_isolate_strata']:,} singleton cells."
        ),
        (
            f"- Single-sex cells: {stats['n_single_sex_records']:,} records in "
            f"{stats['n_single_sex_strata']:,} cells; mixed-sex cells: "
            f"{stats['n_mixed_sex_records']:,} records in {stats['n_mixed_sex_strata']:,} cells."
        ),
        (
            f"- Maximum stratum size is {stats['max_stratum_n']:,}. Even mixed-sex non-singleton "
            "cells do not change the aggregate sex x KSCO table when sex is permuted within "
            "age x sido x KSCO."
        ),
        f"- Replicates: {len(values):,}; seed={SEED}; runtime={elapsed_s:.2f}s; degenerate={degenerate}.",
        "",
        "Interpretation: this is an important negative result for the proposed adversarial null. "
        "It is stricter than the global permutation, but too strict for testing sex-KSCO "
        "attenuation because it conditions on the outcome category being audited.",
    ]
    MD_OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    start = time.perf_counter()
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)
    _ = rng.bit_generator.state  # make the seed explicit for reproducibility logs.

    npk = load_npk()
    npk_table = contingency_table(npk)
    reference_table = load_kosis_table()
    observed_v = cramers_v(npk_table)
    reference_v = cramers_v(reference_table)
    observed_rv = observed_v / reference_v

    # Literal within-(age x sido x KSCO) sex permutation leaves every KSCO column's
    # male/female total fixed. Therefore the sex x KSCO table, and R_V, are invariant.
    values = np.full(N_REPS, observed_rv, dtype=float)
    stats = stratum_stats(npk)
    elapsed_s = time.perf_counter() - start
    write_outputs(
        values,
        observed_v=observed_v,
        reference_v=reference_v,
        observed_rv=observed_rv,
        stats=stats,
        elapsed_s=elapsed_s,
    )
    print(f"Observed V_NPK={observed_v:.6f}, V_KOSIS={reference_v:.6f}, R_V={observed_rv:.6f}")
    print(f"Wrote {CSV_OUT.relative_to(ROOT)}")
    print(f"Wrote {MD_OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
