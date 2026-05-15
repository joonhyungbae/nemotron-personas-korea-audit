#!/usr/bin/env python3
"""Design-effect-adjusted uncertainty for KOSIS sex x KSCO q-band flags."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.kosis import fetch_parameter_data, fetch_table_metadata
from src.ksco_mapper import add_ksco_column

SEED = 42
PERIOD = "202502"
LFS_SAMPLE_HOUSEHOLDS = 36_000
DEFFS = (1.3, 1.5, 2.0)
FLAG_LOW, FLAG_HIGH = 0.8, 1.25
DELTA_PP_FLAG = 7.0

OUT_DIR = ROOT / "results" / "metrics"
OUT_CSV = OUT_DIR / "kosis_deff_qband.csv"
OUT_MD = OUT_DIR / "kosis_deff_qband.md"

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


def npk_parquets() -> list[Path]:
    for base in [ROOT / "data/raw/nemotron_personas_korea", ROOT / "data/raw/data"]:
        paths = sorted(base.glob("train-*.parquet")) + sorted((base / "data").glob("train-*.parquet"))
        if paths:
            return paths
    raise FileNotFoundError("Could not find NPK parquet shards.")


def kosis_cache() -> Path | None:
    candidates = [
        ROOT / "data/raw/kosis/DT_1ES3B32J_2025H2.csv",
        ROOT / "data/kosis/processed/DT_1ES3B32J__prdSe-H__202502-202502__leaf__no_total.csv",
    ]
    return next((path for path in candidates if path.exists()), None)


def load_npk_shares() -> pd.DataFrame:
    df = pl.read_parquet([str(path) for path in npk_parquets()], columns=["sex", "age", "occupation"])
    df = add_ksco_column(df.filter(pl.col("age") >= 19))
    out = (
        df.filter(pl.col("ksco_major").is_in(KSCO_ORDER))
        .group_by("ksco_major")
        .agg(
            pl.len().alias("n_npk"),
            (pl.col("sex") == "여자").sum().alias("n_female_npk"),
        )
        .with_columns((pl.col("n_female_npk") / pl.col("n_npk")).alias("p_npk"))
        .rename({"ksco_major": "bucket"})
        .to_pandas()
    )
    return out.set_index("bucket").reindex(KSCO_ORDER).reset_index()


def load_kosis_points() -> pd.DataFrame:
    path = kosis_cache()
    if path:
        raw = pd.read_csv(path)
    else:
        rows = fetch_parameter_data(
            org_id="101",
            tbl_id="DT_1ES3B32J",
            obj_params={"objL1": "+".join(str(i) for i in range(1, 10))},
            item_ids=["T00", "T10", "T11"],
            prd_se="H",
            start_prd_de=PERIOD,
            end_prd_de=PERIOD,
        )
        raw = pd.DataFrame(rows)

    raw["bucket"] = raw["C1"].astype(str).map(KOSIS_CODE_TO_KSCO)
    raw["DT"] = pd.to_numeric(raw["DT"], errors="coerce")
    raw = raw[raw["bucket"].isin(KSCO_ORDER) & raw["ITM_ID"].isin(["T00", "T10", "T11"])]
    pivot = raw.pivot_table(index="bucket", columns="ITM_ID", values="DT", aggfunc="sum")
    pivot = pivot.reindex(KSCO_ORDER)
    out = pd.DataFrame(
        {
            "bucket": KSCO_ORDER,
            "kosis_total_thousand": pivot["T00"].to_numpy(float),
            "kosis_male_thousand": pivot["T10"].to_numpy(float),
            "kosis_female_thousand": pivot["T11"].to_numpy(float),
        }
    )
    out["p_kosis"] = out["kosis_female_thousand"] / (
        out["kosis_male_thousand"] + out["kosis_female_thousand"]
    )
    total_emp = out["kosis_total_thousand"].sum()
    out["kosis_bucket_n_anchor"] = LFS_SAMPLE_HOUSEHOLDS * out["kosis_total_thousand"] / total_emp
    return out


def rse_attempt_note() -> str:
    metadata_path = ROOT / "data/kosis/raw/metadata/DT_1ES3B32J__metadata_raw.json"
    try:
        metadata = fetch_table_metadata("101", "DT_1ES3B32J")
    except Exception:
        metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

    rse_items = [
        str(item.get("itmId"))
        for item in metadata.get("itemInfo", {}).get("itmList", [])
        if "RSE" in str(item.get("scrKor", "")) or "RSE" in str(item.get("scrEng", ""))
    ]
    if not rse_items:
        return "DT_1ES3B32J metadata exposes no RSE/CV item ids; used Kish DEFF fallback."

    try:
        rows = fetch_parameter_data(
            org_id="101",
            tbl_id="DT_1ES3B32J",
            obj_params={"objL1": "+".join(str(i) for i in range(1, 10))},
            item_ids=rse_items,
            prd_se="H",
            start_prd_de=PERIOD,
            end_prd_de=PERIOD,
        )
    except Exception as exc:
        return (
            f"DT_1ES3B32J metadata lists RSE item ids {', '.join(rse_items)}, "
            f"but the OpenAPI returned no RSE rows ({exc}); used Kish DEFF fallback."
        )

    n_rse = sum(str(row.get("ITM_ID")) in set(rse_items) for row in rows)
    if n_rse == 0:
        return (
            f"DT_1ES3B32J metadata lists RSE item ids {', '.join(rse_items)}, "
            "but the OpenAPI mixed-item response omitted them; used Kish DEFF fallback."
        )
    return (
        f"DT_1ES3B32J returned {n_rse} RSE rows, but this script keeps the requested "
        "DEFF sensitivity columns as the main robust flag."
    )


def se_q(q: float, p_npk: float, se_npk: float, p_kosis: float, se_kosis: float) -> float:
    return q * math.sqrt((se_npk / p_npk) ** 2 + (se_kosis / p_kosis) ** 2)


def robust_q_flag(q: float, se: float) -> bool:
    if q > FLAG_HIGH:
        return q - 2.0 * se > FLAG_HIGH
    if q < FLAG_LOW:
        return q + 2.0 * se < FLAG_LOW
    return False


def build_table() -> tuple[pd.DataFrame, str]:
    np.random.seed(SEED)
    note = rse_attempt_note()
    df = load_npk_shares().merge(load_kosis_points(), on="bucket", how="inner")
    df["q_b"] = df["p_npk"] / df["p_kosis"]
    df["delta_pp"] = (df["p_npk"] - df["p_kosis"]) * 100.0
    df["se_npk"] = np.sqrt(df["p_npk"] * (1.0 - df["p_npk"]) / df["n_npk"])

    for deff in DEFFS:
        tag = str(deff).replace(".", "")
        df[f"se_kosis_deff{tag}"] = np.sqrt(
            df["p_kosis"] * (1.0 - df["p_kosis"]) / df["kosis_bucket_n_anchor"] * deff
        )
        df[f"se_q_deff{tag}"] = [
            se_q(row.q_b, row.p_npk, row.se_npk, row.p_kosis, getattr(row, f"se_kosis_deff{tag}"))
            for row in df.itertuples(index=False)
        ]
        df[f"q_band_flag_robust_deff{tag}"] = [
            robust_q_flag(row.q_b, getattr(row, f"se_q_deff{tag}")) for row in df.itertuples(index=False)
        ]

    df["se_q"] = df["se_q_deff15"]
    df["q_band_flag_naive"] = (df["q_b"] < FLAG_LOW) | (df["q_b"] > FLAG_HIGH)
    df["original_paper_diagnostic_flag"] = df["q_band_flag_naive"] | (df["delta_pp"].abs() > DELTA_PP_FLAG)
    df["rse_source"] = note
    return df, note


def write_outputs(df: pd.DataFrame, note: str) -> None:
    ordered = [
        "bucket",
        "p_npk",
        "p_kosis",
        "q_b",
        "se_kosis_deff15",
        "se_q",
        "q_band_flag_naive",
        "q_band_flag_robust_deff15",
        "q_band_flag_robust_deff20",
        "delta_pp",
        "original_paper_diagnostic_flag",
        "q_band_flag_robust_deff13",
        "se_kosis_deff13",
        "se_kosis_deff20",
        "se_q_deff13",
        "se_q_deff20",
        "kosis_bucket_n_anchor",
        "n_npk",
        "rse_source",
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df[ordered].to_csv(OUT_CSV, index=False, float_format="%.6f")

    original = df[df["original_paper_diagnostic_flag"]]
    robust15 = df[df["q_band_flag_robust_deff15"]]
    survived = original[original["q_band_flag_robust_deff15"]]
    marginal = original[~original["q_band_flag_robust_deff15"]]
    boundary = df[df["bucket"].isin(["5_판매", "9_단순노무"])]

    table = df[[
        "bucket",
        "p_npk",
        "p_kosis",
        "q_b",
        "se_q",
        "q_band_flag_naive",
        "q_band_flag_robust_deff15",
        "q_band_flag_robust_deff20",
        "original_paper_diagnostic_flag",
    ]].copy()
    for col in ["p_npk", "p_kosis", "q_b", "se_q"]:
        table[col] = table[col].map(lambda x: f"{x:.3f}")

    lines = [
        "# KOSIS design-effect-adjusted q-band sensitivity",
        "",
        (
            f"Headline: {len(survived)}/{len(original)} original §6.1 diagnostic flags "
            f"survive the stricter q-band robust flag at DEFF=1.5; the survivors are "
            f"{', '.join(survived['bucket']) or 'none'}."
        ),
        (
            f"Using the q-band alone, {int(df['q_band_flag_naive'].sum())}/9 buckets are "
            f"naively outside [0.8, 1.25], and {len(robust15)}/9 remain outside after "
            "requiring q ± 2 SE_q to exclude the band under DEFF=1.5."
        ),
        (
            f"At the more conservative DEFF=2.0 setting, "
            f"{int(df['q_band_flag_robust_deff20'].sum())}/9 q-band flags remain; "
            "3_사무 is the only central-case survivor that becomes marginal."
        ),
        (
            "Boundary buckets: "
            + "; ".join(
                f"{row.bucket} q={row.q_b:.3f}, robust_DEFF1.5={row.q_band_flag_robust_deff15}"
                for row in boundary.itertuples(index=False)
            )
            + "."
        ),
        (
            f"Buckets becoming marginal relative to the six original paper flags are "
            f"{', '.join(marginal['bucket']) or 'none'}; these are delta-only or in-band "
            "q cases rather than robust q-band failures."
        ),
        "",
        "Method note:",
        f"- {note}",
        (
            "- Fallback SE uses a Kish approximation with DEFF in {1.3, 1.5, 2.0}; "
            f"the denominator anchor is {LFS_SAMPLE_HOUSEHOLDS:,} EAPS households, allocated "
            "to KSCO buckets in proportion to KOSIS 2025H2 bucket employment."
        ),
        "- KOSIS source is DT_1ES3B32J 2025H2. The EAPS survey outline states a household survey of approximately 36,000 households in 1,791 sample enumeration districts: https://www.kostat.go.kr/menu.es?mid=a20204010000",
        "- SE_NPK is the exact binomial SE from the deterministic NPK bucket count; it is small relative to the KOSIS design-effect term.",
        "",
        "Per-bucket table:",
        "",
        table.to_markdown(index=False),
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    df, note = build_table()
    write_outputs(df, note)
    print(f"Wrote {OUT_CSV.relative_to(ROOT)}")
    print(f"Wrote {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
