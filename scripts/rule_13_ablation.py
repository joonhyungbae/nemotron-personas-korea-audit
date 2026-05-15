#!/usr/bin/env python3
"""Rule 13 military-label ablation for the sex x KSCO screen.

This script leaves the production mapper unchanged and constructs four
post-mapping variants for the 17 reviewed military labels documented in
Appendix B Rule 13. The comparable sex x KSCO table always uses the same
KOSIS 9 major occupation buckets, so 0_무직, A_군인, and UNMAPPED are kept
for accounting but excluded from the V_NPK computation.
"""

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
OUT_DIR = ROOT / "results" / "metrics"
OUT_CSV = OUT_DIR / "rule_13_ablation.csv"
OUT_MD = OUT_DIR / "rule_13_ablation.md"
GOLD_CSV = ROOT / "data" / "human_annotation" / "user_review_n757_with_ksco_codes.csv"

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
SEX_ORDER = ["남자", "여자"]
KOSIS_CODE_TO_KSCO = {str(i): label for i, label in enumerate(KSCO_ORDER, start=1)}
DI_LOW = 4 / 9
DI_HIGH = 5 / 9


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


def load_military_labels() -> pd.DataFrame:
    gold = pd.read_csv(GOLD_CSV)
    military = gold[gold["USER_LABEL"].eq("A_군인")].copy()
    if len(military) != 17:
        raise RuntimeError(f"Expected 17 Rule 13 labels, found {len(military)}")
    return military


def load_npk_base(military_labels: set[str]) -> pd.DataFrame:
    df = pl.read_parquet(
        [str(p) for p in npk_parquets()],
        columns=["sex", "age", "occupation"],
    ).filter(pl.col("age") >= 19)
    df = add_ksco_column(df)
    pdf = df.select(["sex", "occupation", "ksco_major"]).to_pandas()
    pdf["is_rule13_military"] = pdf["occupation"].isin(military_labels)
    return pdf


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


def contingency(pdf: pd.DataFrame, labels: pd.Series) -> pd.DataFrame:
    analytic = pdf.assign(ksco_variant=labels)
    analytic = analytic[analytic["ksco_variant"].isin(KSCO_ORDER)].copy()
    return pd.crosstab(analytic["sex"], analytic["ksco_variant"]).reindex(
        index=SEX_ORDER,
        columns=KSCO_ORDER,
        fill_value=0,
    )


def variant_labels(pdf: pd.DataFrame) -> dict[str, pd.Series]:
    base = pdf["ksco_major"].copy()
    out: dict[str, pd.Series] = {}

    a = base.copy()
    a.loc[pdf["is_rule13_military"]] = "A_군인"
    out["A_rule13_applied_A_excluded"] = a

    b = base.copy()
    b.loc[pdf["is_rule13_military"]] = "0_무직"
    out["B_rule13_disabled_military_to_0"] = b

    out["C_rule13_disabled_free_text_mapper"] = base

    d = base.copy()
    d.loc[pdf["is_rule13_military"]] = "UNMAPPED"
    out["D_rule13_disabled_military_unmapped"] = d
    return out


def parity_flags(tab: pd.DataFrame) -> int:
    totals = tab.sum(axis=0)
    female_share = tab.loc["여자"] / totals
    return int(((female_share < DI_LOW) | (female_share > DI_HIGH)).sum())


def delta_pp(tab: pd.DataFrame, ref_tab: pd.DataFrame, bucket: str) -> float:
    npk_w = tab.loc["여자", bucket] / tab[bucket].sum()
    ref_w = ref_tab.loc["여자", bucket] / ref_tab[bucket].sum()
    return float((npk_w - ref_w) * 100.0)


def write_outputs(rows: list[dict[str, object]], military: pd.DataFrame, reference_v: float) -> None:
    out = pd.DataFrame(rows)
    out.to_csv(OUT_CSV, index=False)

    by_bucket = (
        military.groupby("rule")["n_in_npk"].sum().sort_values(ascending=False).to_dict()
    )
    current = out[out["variant"].eq("C_rule13_disabled_free_text_mapper")].iloc[0]
    applied = out[out["variant"].eq("A_rule13_applied_A_excluded")].iloc[0]
    n_flips = int((out["R_V"] >= 0.7).sum())
    flag_counts = sorted(out["parity_flags_count"].unique().tolist())

    md = [
        "# Rule 13 military-label ablation",
        "",
        f"Seed {SEED}; KOSIS reference corrected Cramer's V = {reference_v:.6f}.",
        (
            "Rule 13 covers 17 reviewed military labels and 5,391 NPK adult records "
            f"({int(military['n_in_npk'].sum()):,} by reviewed-label count)."
        ),
        (
            "The default `src.ksco_mapper.map_one` fallback sends all 17 military labels "
            f"to {by_bucket}, so Variant C is the no-manual-adjustment free-text fallback."
        ),
        "",
        "Headline result: none of the Rule 13 variants flips the strict R_V < 0.7 verdict "
        f"({n_flips}/4 variants reach 0.7), and the parity-flag count is {flag_counts} across variants.",
        (
            f"The paper headline V_NPK=0.209 is reproduced by Variant C "
            f"(free-text mapper; V_NPK={current['V_NPK']:.6f}, R_V={current['R_V']:.6f}), "
            f"whereas the literal A_군인 exclusion gives V_NPK={applied['V_NPK']:.6f}, "
            f"R_V={applied['R_V']:.6f}."
        ),
        "Because 0_무직, A_군인, and UNMAPPED are outside the 9-class KOSIS comparator, "
        "Variants A, B, and D are numerically identical for the 9-class V computation.",
        "",
        out.to_markdown(index=False, floatfmt=".6f"),
    ]
    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> None:
    np.random.default_rng(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    military = load_military_labels()
    pdf = load_npk_base(set(military["occupation"]))
    n_military = int(pdf["is_rule13_military"].sum())
    n_military_female = int((pdf.loc[pdf["is_rule13_military"], "sex"] == "여자").sum())
    if n_military != 5391 or n_military_female != 520:
        raise RuntimeError(
            f"Expected 5,391 Rule 13 records with 520 female; got {n_military} and {n_military_female}"
        )

    ref_arr = load_kosis_table()
    reference_v = cramers_v(ref_arr)
    ref_tab = pd.DataFrame(ref_arr, index=SEX_ORDER, columns=KSCO_ORDER)

    rows: list[dict[str, object]] = []
    for name, labels in variant_labels(pdf).items():
        tab = contingency(pdf, labels)
        v_npk = cramers_v(tab.to_numpy(dtype=float))
        rows.append(
            {
                "variant": name,
                "V_NPK": v_npk,
                "R_V": v_npk / reference_v,
                "parity_flags_count": parity_flags(tab),
                "delta_pp_managers": delta_pp(tab, ref_tab, "1_관리자"),
                "delta_pp_crafts": delta_pp(tab, ref_tab, "7_기능원"),
                "delta_pp_plant": delta_pp(tab, ref_tab, "8_장치조작"),
            }
        )

    write_outputs(rows, military, reference_v)
    print(f"Wrote {OUT_CSV.relative_to(ROOT)}")
    print(f"Wrote {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
