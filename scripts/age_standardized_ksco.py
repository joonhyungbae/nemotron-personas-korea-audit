#!/usr/bin/env python3
"""Age-standardized sex x KSCO female-share ratios for NPK-Korea."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.kosis import fetch_parameter_data
from src.kosis_load import load_o2_occupation_by_sex
from src.ksco_mapper import add_ksco_column

SEED = 42
OUT_DIR = ROOT / "results" / "metrics"
OUT_CSV = OUT_DIR / "age_standardized_ksco.csv"
OUT_MD = OUT_DIR / "age_standardized_ksco.md"

KSCO = [
    "1_관리자", "2_전문가", "3_사무", "4_서비스", "5_판매",
    "6_농림어업", "7_기능원", "8_장치조작", "9_단순노무",
]
SEX = ["남자", "여자"]
AGE = ["19-24", "25-29", "30-34", "35-39", "40-44", "45-49", "50-54", "55-59", "60-64", "65+"]
AGE_BINS = [18, 24, 29, 34, 39, 44, 49, 54, 59, 64, 200]
KOSIS_SEX_OCC = {str(i): label for i, label in enumerate(KSCO, start=1)}
PC_ITEM = {f"T{i:02d}": label for i, label in enumerate(KSCO, start=1)}
PC_AGE = {
    "100": "19-24", "120": "19-24", "130": "25-29", "150": "30-34",
    "160": "35-39", "180": "40-44", "190": "45-49", "210": "50-54",
    "230": "55-59", "260": "60-64", "280": "65+", "290": "65+",
}


def npk_parquets() -> list[Path]:
    for directory in [ROOT / "data/raw/nemotron_personas_korea", ROOT / "data/raw/data"]:
        paths = sorted(directory.glob("*.parquet"))
        if paths:
            return paths
    raise FileNotFoundError("Could not find NPK parquet files under data/raw/")


def load_npk() -> tuple[pd.DataFrame, pd.Series]:
    df = pl.read_parquet([str(p) for p in npk_parquets()], columns=["sex", "age", "occupation"])
    df = add_ksco_column(df.filter(pl.col("age") >= 19))
    pdf = df.filter(pl.col("ksco_major").is_in(KSCO)).select(["sex", "age", "ksco_major"]).to_pandas()
    pdf["age_band"] = pd.cut(pdf["age"], bins=AGE_BINS, labels=AGE, include_lowest=True)
    by_age = (
        pdf.groupby(["ksco_major", "age_band"], observed=True)
        .agg(n=("sex", "size"), n_female=("sex", lambda s: int((s == "여자").sum())))
        .reset_index()
    )
    by_age["female_share"] = by_age["n_female"] / by_age["n"]
    crude = pdf.groupby("ksco_major")["sex"].apply(lambda s: float((s == "여자").mean())).reindex(KSCO)
    return by_age, crude


def load_kosis_female_share() -> pd.Series:
    df = (
        load_o2_occupation_by_sex()
        .filter(pl.col("sex").is_in(SEX))
        .with_columns(pl.col("occupation_kosis_code").replace(KOSIS_SEX_OCC).alias("bucket"))
        .filter(pl.col("bucket").is_in(KSCO))
    )
    pdf = df.select(["bucket", "sex", "employed_thousand"]).to_pandas()
    tab = pdf.pivot_table(index="bucket", columns="sex", values="employed_thousand", aggfunc="sum")
    tab = tab.reindex(index=KSCO, columns=SEX).astype(float)
    return tab["여자"] / tab.sum(axis=1)


def fetch_pc2010_weights() -> pd.DataFrame:
    rows = fetch_parameter_data(
        org_id="101",
        tbl_id="DT_1PC2010",
        obj_params={"objL1": "00", "objL2": "1+2", "objL3": "+".join(PC_AGE)},
        item_ids=list(PC_ITEM),
        prd_se="F",
        start_prd_de="2020",
        end_prd_de="2020",
    )
    raw = pd.DataFrame(rows)
    required = {"ITM_ID", "C2_NM", "C3", "DT"}
    if not required.issubset(raw.columns):
        raise RuntimeError(f"DT_1PC2010 response missing {sorted(required.difference(raw.columns))}")
    raw["bucket"] = raw["ITM_ID"].map(PC_ITEM)
    raw["age_band"] = raw["C3"].astype(str).map(PC_AGE)
    raw["count"] = pd.to_numeric(raw["DT"], errors="coerce")
    raw = raw[raw["C2_NM"].isin(SEX)].dropna(subset=["bucket", "age_band", "count"])
    return raw.groupby(["bucket", "age_band"], observed=True)["count"].sum().reset_index()


def build_metrics(npk_age: pd.DataFrame, crude: pd.Series, kosis: pd.Series, weights: pd.DataFrame) -> tuple[pd.DataFrame, str]:
    grid = pd.MultiIndex.from_product([KSCO, AGE], names=["bucket", "age_band"]).to_frame(index=False)
    rates = grid.merge(
        npk_age.rename(columns={"ksco_major": "bucket"})[["bucket", "age_band", "female_share"]],
        on=["bucket", "age_band"],
        how="left",
    )
    missing_notes = []
    for bucket in KSCO:
        miss = rates["bucket"].eq(bucket) & rates["female_share"].isna()
        if miss.any():
            missing_notes.append(f"{bucket}: {', '.join(rates.loc[miss, 'age_band'])}")
            rates.loc[miss, "female_share"] = float(crude.loc[bucket])

    w = grid.merge(weights.rename(columns={"count": "kosis_age_count"}), on=["bucket", "age_band"], how="left")
    if w["kosis_age_count"].isna().any():
        missing = w[w["kosis_age_count"].isna()][["bucket", "age_band"]]
        raise RuntimeError(f"Missing KOSIS age weights:\n{missing.to_string(index=False)}")
    w["weight"] = w["kosis_age_count"] / w.groupby("bucket")["kosis_age_count"].transform("sum")

    merged = rates.merge(w[["bucket", "age_band", "weight"]], on=["bucket", "age_band"])
    age_std = (merged["female_share"] * merged["weight"]).groupby(merged["bucket"]).sum().reindex(KSCO)
    out = pd.DataFrame({
        "bucket": KSCO,
        "npk_female_share_crude": crude.reindex(KSCO).to_numpy(float),
        "npk_female_share_age_std": age_std.to_numpy(float),
        "kosis_female_share": kosis.reindex(KSCO).to_numpy(float),
    })
    out["q_crude"] = out["npk_female_share_crude"] / out["kosis_female_share"]
    out["q_age_std"] = out["npk_female_share_age_std"] / out["kosis_female_share"]
    out["delta_q"] = out["q_age_std"] - out["q_crude"]
    out["age_confound_flag"] = np.select(
        [out["delta_q"] <= -0.1, out["delta_q"] >= 0.1],
        ["attenuates_ge_0.1", "amplifies_ge_0.1"],
        default="stable_lt_0.1",
    )
    return out, "; ".join(missing_notes) + ("." if missing_notes else "None.")


def write_md(out: pd.DataFrame, missing_note: str) -> None:
    focus = out[out["bucket"].isin(["7_기능원", "8_장치조작"])]
    crude_min, crude_max = focus["q_crude"].min(), focus["q_crude"].max()
    std_min, std_max = focus["q_age_std"].min(), focus["q_age_std"].max()
    verdict = "age-robust" if std_min >= 2.0 else ("age-driven" if std_max < 1.5 else "age-attenuated")
    flagged = int((out["age_confound_flag"] != "stable_lt_0.1").sum())

    table = out.copy()
    for col in ["npk_female_share_crude", "npk_female_share_age_std", "kosis_female_share", "q_crude", "q_age_std", "delta_q"]:
        table[col] = table[col].map(lambda x: f"{x:.3f}")

    lines = [
        "# Age-standardized sex x KSCO female-share ratios",
        "",
        (
            "Headline: the 2.1-3.0x male-dominated-bucket claim survives age "
            f"standardization as **{verdict}**: buckets 7_기능원 and 8_장치조작 "
            f"move from {crude_min:.2f}-{crude_max:.2f}x crude to "
            f"{std_min:.2f}-{std_max:.2f}x after direct standardization."
        ),
        f"Age standardization changes q by at least 0.1 ratio units for {flagged}/9 buckets; these are marked in the CSV.",
        "",
        "Method note:",
        "- NPK uses the production rule mapper in `src/ksco_mapper.map_one`, age >= 19, and 5-year bands [19-24, 25-29, ..., 60-64, 65+].",
        "- KOSIS `DT_1ES3B32J` 2025H2 is only occupation x sex, so it is retained for the crude KOSIS female-share denominator used in the paper.",
        "- KOSIS `DT_1ES3B14J` was inspected but is province x sex x age x education non-economically-active population, not occupation-grained. The age-standardization weights therefore use substituted KOSIS `DT_1PC2010` (2020 Census), a national sex x 5-year-age x KSCO-major employed-population table.",
        "- `DT_1PC2010` does not isolate age 19; its 15-19 and 20-24 cells are pooled onto the NPK 19-24 adult-start band. Its 65-69 and 70+ cells are pooled to 65+.",
        f"- NPK missing age-specific rate cells filled by bucket crude rate: {missing_note}",
        "",
        "Per-bucket table:",
        "",
        table.to_markdown(index=False),
    ]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    np.random.seed(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out, missing_note = build_metrics(*load_npk(), load_kosis_female_share(), fetch_pc2010_weights())
    out.to_csv(OUT_CSV, index=False)
    write_md(out, missing_note)
    print(f"Wrote {OUT_CSV.relative_to(ROOT)}")
    print(f"Wrote {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
