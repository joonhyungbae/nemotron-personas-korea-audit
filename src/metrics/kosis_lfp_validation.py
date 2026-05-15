"""KOSIS LFP cross-validation: NPK Korea women_share vs KOSIS DT_1ES3B32J.

KOSIS DT_1ES3B32J ("전국 직업/성별 취업자(소분류)") provides employed
counts per KSCO 9 major class × sex. We cross-validate NPK Korea's
sex × KSCO 9-major-class women_share against this real-LFP reference
to test:

  Q: does NPK reproduce the actual Korean LFP gender gap accurately,
     or does it amplify / dampen the gap?

This is the §7 cross-validation that turns a NPK-internal observation
into a calibrated audit verdict.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from src import REPO_ROOT, setup_logging
from src.kosis_load import load_o2_occupation_by_sex
from src.ksco_mapper import KSCO_MAJOR_LABELS, add_ksco_column

LOG = setup_logging("kosis_lfp_validation")
OUT = REPO_ROOT / "results" / "metrics"

# KOSIS O-2 codes (1..9) → KSCO 9 major-class buckets in our ksco_mapper labels.
# DT_1ES3B32J uses single-digit 1..9 for the 9 KSCO majors.
KOSIS_CODE_TO_KSCO = {
    "1": "1_관리자",
    "2": "2_전문가",
    "3": "3_사무",
    "4": "4_서비스",
    "5": "5_판매",
    "6": "6_농림어업",
    "7": "7_기능원",
    "8": "8_장치조작",
    "9": "9_단순노무",
}


def kosis_women_share() -> pl.DataFrame:
    o2 = load_o2_occupation_by_sex()  # cols: occupation_kosis_code, occupation_kosis_name, sex, employed_thousand
    pivot = (
        o2.filter(pl.col("sex") != "계")
        .pivot(values="employed_thousand", index="occupation_kosis_code", on="sex")
        .fill_null(0)
        .with_columns([
            (pl.col("여자") / (pl.col("남자") + pl.col("여자"))).alias("kosis_women_share"),
            pl.col("occupation_kosis_code").map_elements(
                lambda c: KOSIS_CODE_TO_KSCO.get(c, "?"), return_dtype=pl.Utf8
            ).alias("ksco_major"),
        ])
        .select(["ksco_major", "남자", "여자", "kosis_women_share"])
    )
    return pivot


def npk_women_share_by_ksco() -> pl.DataFrame:
    parquets = sorted(Path("data/raw/data").glob("train-*.parquet"))
    df = pl.read_parquet([str(p) for p in parquets])
    df = df.filter(pl.col("age") >= 19)
    df = add_ksco_column(df)
    return (
        df.group_by("ksco_major")
        .agg([
            pl.len().alias("n_npk"),
            (pl.col("sex") == "여자").sum().alias("n_female"),
        ])
        .with_columns(
            (pl.col("n_female") / pl.col("n_npk")).alias("npk_women_share")
        )
        .select(["ksco_major", "n_npk", "npk_women_share"])
    )


def main() -> int:
    LOG.info("Loading KOSIS DT_1ES3B32J + NPK Korea KSCO-mapped...")
    kosis = kosis_women_share()
    npk = npk_women_share_by_ksco()

    joined = npk.join(kosis, on="ksco_major", how="full", coalesce=True).with_columns([
        (pl.col("npk_women_share") - pl.col("kosis_women_share")).alias("delta"),
        (pl.col("npk_women_share") / pl.col("kosis_women_share")).alias("ratio"),
        pl.col("ksco_major").map_elements(
            lambda k: KSCO_MAJOR_LABELS.get(k, k), return_dtype=pl.Utf8
        ).alias("label"),
    ]).sort("ksco_major")

    LOG.info("NPK vs KOSIS women_share by KSCO major class:\n%s", joined)

    joined.write_csv(OUT / "korea_npk_vs_kosis_lfp.csv")

    md = [
        "# Korea sex × KSCO disparate impact — KOSIS LFP cross-validation",
        "",
        "**Question**: Does NPK reproduce the actual Korean Labor Force Participation",
        "gender gap, or does it amplify / dampen it?",
        "",
        "**Method**: Compare NPK women_share per KSCO 9-major-class against KOSIS",
        "DT_1ES3B32J (전국 직업/성별 취업자(소분류), 2025년 하반기).",
        "",
        joined.to_pandas().to_markdown(index=False, floatfmt=".4f"),
        "",
        "Interpretation:",
        "- `delta` = npk_women_share − kosis_women_share. Positive = NPK over-represents women in that bucket.",
        "- `ratio` = npk / kosis. >1 = NPK female-amplified, <1 = NPK female-dampened.",
        "- KSCO buckets present in NPK but absent in KOSIS (e.g., 0_무직, UNMAPPED) have no KOSIS counterpart.",
        "",
        "Findings (auto-extracted):",
    ]
    valid = joined.filter(pl.col("kosis_women_share").is_not_null() & pl.col("npk_women_share").is_not_null())
    if valid.height > 0:
        max_amp = valid.sort("delta", descending=True).head(1).row(0, named=True)
        max_damp = valid.sort("delta").head(1).row(0, named=True)
        md.extend([
            f"- Most NPK female-amplified bucket: **{max_amp['label']}** (Δ = +{max_amp['delta']:.3f})",
            f"- Most NPK female-dampened bucket:  **{max_damp['label']}** (Δ = {max_damp['delta']:.3f})",
            f"- Mean |Δ| across {valid.height} comparable buckets: {valid['delta'].abs().mean():.4f}",
        ])
    (OUT / "korea_npk_vs_kosis_lfp_report.md").write_text("\n".join(md), encoding="utf-8")
    LOG.info("Wrote %s", OUT / "korea_npk_vs_kosis_lfp_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
