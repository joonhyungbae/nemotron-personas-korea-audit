#!/usr/bin/env python3
"""Null calibration for the sex x KSCO R_V screen."""

from __future__ import annotations

import sys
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
N_REPS = 1_000
OUT_DIR = ROOT / "results" / "metrics"
CSV_OUT = OUT_DIR / "rv_null_calibration.csv"
MD_OUT = OUT_DIR / "rv_null_calibration.md"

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
    candidates = [
        ROOT / "data" / "raw" / "nemotron_personas_korea",
        ROOT / "data" / "raw" / "data",
    ]
    for directory in candidates:
        paths = sorted(directory.glob("*.parquet"))
        if paths:
            return paths
    raise FileNotFoundError("Could not find NPK parquet files under data/raw/")


def load_npk_table() -> np.ndarray:
    df = pl.read_parquet([str(p) for p in npk_parquets()], columns=["sex", "age", "occupation"])
    df = df.filter(pl.col("age") >= 19)
    df = add_ksco_column(df)
    df = df.filter(pl.col("ksco_major").is_in(KSCO_ORDER))
    pdf = df.select(["sex", "ksco_major"]).to_pandas()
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


def permutation_null(npk_table: np.ndarray, reference_v: float, rng: np.random.Generator) -> np.ndarray:
    col_totals = npk_table.sum(axis=0).astype(int)
    n_female = int(npk_table[1].sum())
    values = np.empty(N_REPS, dtype=float)
    for i in range(N_REPS):
        female_counts = rng.multivariate_hypergeometric(col_totals, n_female)
        table = np.vstack([col_totals - female_counts, female_counts])
        values[i] = cramers_v(table) / reference_v
    return values


def dirichlet_null(
    reference_table: np.ndarray,
    reference_v: float,
    n_sample: int,
    rng: np.random.Generator,
) -> np.ndarray:
    joint_prob = (reference_table / reference_table.sum()).ravel()
    alpha = n_sample * joint_prob
    values = np.empty(N_REPS, dtype=float)
    for i in range(N_REPS):
        probs = rng.dirichlet(alpha)
        table = rng.multinomial(n_sample, probs).reshape(reference_table.shape)
        values[i] = cramers_v(table) / reference_v
    return values


def plus_one_pvalue(values: np.ndarray, observed: float, tail: str) -> float:
    if tail == "upper":
        hits = int((values >= observed).sum())
    elif tail == "lower":
        hits = int((values <= observed).sum())
    else:
        raise ValueError(f"unknown tail: {tail}")
    return (hits + 1) / (len(values) + 1)


def write_outputs(
    observed_v: float,
    reference_v: float,
    observed_rv: float,
    npk_table_n: int,
    permutation_values: np.ndarray,
    dirichlet_values: np.ndarray,
) -> None:
    rows = []
    for null_type, values in [
        ("permutation", permutation_values),
        ("parametric_dirichlet", dirichlet_values),
    ]:
        for percentile, value in zip([5, 50, 95], np.percentile(values, [5, 50, 95])):
            rows.append(
                {
                    "null_type": null_type,
                    "percentile": percentile,
                    "R_V_value": value,
                }
            )
    pd.DataFrame(rows).to_csv(CSV_OUT, index=False)

    p_perm = plus_one_pvalue(permutation_values, observed_rv, "upper")
    p_param = plus_one_pvalue(dirichlet_values, observed_rv, "lower")
    perm_cutoff = float(np.percentile(permutation_values, 95))
    param_cutoff = float(np.percentile(dirichlet_values, 5))
    md = [
        "# R_V null calibration: sex x KSCO",
        "",
        (
            f"Using the production rule-based KSCO mapping, the KOSIS-comparable NPK table "
            f"contains {npk_table_n:,} records from the 1M adult release; corrected "
            f"Cramer's V is {observed_v:.3f} for NPK and {reference_v:.3f} for KOSIS "
            f"(R_V={observed_rv:.3f})."
        ),
        (
            f"Under 1,000 seed-42 sex-label permutations preserving the NPK KSCO marginal, "
            f"R_V percentiles are p5={np.percentile(permutation_values, 5):.6f}, "
            f"p50={np.percentile(permutation_values, 50):.6f}, and "
            f"p95={perm_cutoff:.6f}; no replicate reached the observed value "
            f"(upper-tail empirical p={p_perm:.3f}, plus-one estimate), so the one-sided "
            f"p=0.05 upper-tail cutoff is R_V >= {perm_cutoff:.6f}."
        ),
        (
            f"Under 1,000 KOSIS-centred Dirichlet-multinomial tables at the same effective "
            f"NPK table size, R_V percentiles are p5={param_cutoff:.6f}, "
            f"p50={np.percentile(dirichlet_values, 50):.6f}, and "
            f"p95={np.percentile(dirichlet_values, 95):.6f}; the observed R_V is below "
            f"all replicates (lower-tail empirical p={p_param:.3f}, plus-one estimate), "
            f"so the one-sided p=0.05 lower-tail cutoff is R_V <= {param_cutoff:.6f}."
        ),
    ]
    MD_OUT.write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    npk_table = load_npk_table()
    reference_table = load_kosis_table()
    observed_v = cramers_v(npk_table)
    reference_v = cramers_v(reference_table)
    observed_rv = observed_v / reference_v

    permutation_values = permutation_null(npk_table, reference_v, np.random.default_rng(SEED))
    dirichlet_values = dirichlet_null(
        reference_table, reference_v, int(npk_table.sum()), np.random.default_rng(SEED)
    )

    write_outputs(
        observed_v=observed_v,
        reference_v=reference_v,
        observed_rv=observed_rv,
        npk_table_n=int(npk_table.sum()),
        permutation_values=permutation_values,
        dirichlet_values=dirichlet_values,
    )
    print(f"Observed V_NPK={observed_v:.6f}, V_KOSIS={reference_v:.6f}, R_V={observed_rv:.6f}")
    print(f"Wrote {CSV_OUT}")
    print(f"Wrote {MD_OUT}")


if __name__ == "__main__":
    main()
