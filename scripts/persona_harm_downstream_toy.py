"""Toy downstream silicon-sample harm exhibit.

Question:
  If a downstream analyst uses NPK as a demographic "silicon sample",
  how large can a public-opinion estimate move solely because the
  sex x occupation joint mix differs from a native survey?

Attitude:
  KGSS 2025 `congovt`: trust in central government ministries.
  Positive = "very trust" or "somewhat trust" (codes 1/2);
  negative = "hardly trust" (code 3). DK/refusal are excluded.

Outputs:
  - results/metrics/persona_harm_downstream_toy.csv
  - results/metrics/persona_harm_downstream_toy.md
"""

from __future__ import annotations

import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

from src.kosis_load import load_o2_occupation_by_sex
from src.ksco_mapper import add_ksco_column

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "results" / "metrics"
OUT_CSV = OUT_DIR / "persona_harm_downstream_toy.csv"
OUT_MD = OUT_DIR / "persona_harm_downstream_toy.md"

SEED = 42
KGSS_URL = (
    "https://kgss.skku.edu/_res/kgss/etc/"
    "2003-2025_KGSS_kor_public_v2_%28STATA%29.zip"
)
KGSS_DIR = ROOT / "data" / "raw" / "kgss"
KGSS_ZIP = KGSS_DIR / "kgss_2003_2025_kor_stata.zip"
KGSS_DTA = KGSS_DIR / "2003-2025_KGSS_kor_public_v2.dta"

ATTITUDE_VARIABLE = "KGSS 2025 congovt: trusts central government ministries"
KGSS_WAVE = 2025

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
KGSS_OCC_TO_KSCO = {i: label for i, label in enumerate(KSCO_ORDER, start=1)}
KOSIS_OCC_TO_KSCO = {str(i): label for i, label in enumerate(KSCO_ORDER, start=1)}
KGSS_SEX = {1: "남자", 2: "여자"}


def npk_parquets() -> list[Path]:
    candidates = [
        ROOT / "data" / "raw" / "nemotron_personas_korea",
        ROOT / "data" / "raw" / "data",
    ]
    for base in candidates:
        paths = sorted(base.glob("train-*.parquet")) + sorted((base / "data").glob("train-*.parquet"))
        if paths:
            return paths
    raise FileNotFoundError("Could not find NPK parquet shards under data/raw.")


def ensure_kgss() -> str:
    KGSS_DIR.mkdir(parents=True, exist_ok=True)
    status = "cached"
    if not KGSS_DTA.exists():
        if not KGSS_ZIP.exists():
            status = "downloaded"
            urllib.request.urlretrieve(KGSS_URL, KGSS_ZIP)
        with zipfile.ZipFile(KGSS_ZIP) as zf:
            dta_members = [name for name in zf.namelist() if name.lower().endswith(".dta")]
            if not dta_members:
                raise RuntimeError("KGSS zip did not contain a Stata .dta file.")
            zf.extract(dta_members[0], KGSS_DIR)
            extracted = KGSS_DIR / dta_members[0]
            if extracted != KGSS_DTA:
                extracted.rename(KGSS_DTA)
    return status


def complete_cells() -> pd.DataFrame:
    return pd.DataFrame([(sex, ksco) for sex in SEX_ORDER for ksco in KSCO_ORDER], columns=["sex", "ksco"])


def distribution(
    df: pd.DataFrame,
    *,
    sex_col: str = "sex",
    ksco_col: str = "ksco",
    weight_col: str | None = None,
) -> pd.DataFrame:
    cells = complete_cells()
    if weight_col is None:
        grouped = df.groupby([sex_col, ksco_col], dropna=False).size().reset_index(name="mass")
    else:
        grouped = df.groupby([sex_col, ksco_col], dropna=False)[weight_col].sum().reset_index(name="mass")
    grouped = grouped.rename(columns={sex_col: "sex", ksco_col: "ksco"})
    out = cells.merge(grouped, on=["sex", "ksco"], how="left").fillna({"mass": 0.0})
    total = float(out["mass"].sum())
    if total <= 0:
        raise ValueError("Distribution has zero total mass.")
    out["p"] = out["mass"] / total
    return out[["sex", "ksco", "mass", "p"]]


def load_npk_joint() -> tuple[pd.DataFrame, int]:
    df = pl.read_parquet(
        [str(path) for path in npk_parquets()],
        columns=["sex", "age", "occupation"],
    ).filter(pl.col("age") >= 19)
    df = add_ksco_column(df)
    pdf = (
        df.filter(pl.col("ksco_major").is_in(KSCO_ORDER))
        .select(["sex", "ksco_major"])
        .rename({"ksco_major": "ksco"})
        .to_pandas()
    )
    return distribution(pdf), len(pdf)


def load_kosis_marginal_only() -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = load_o2_occupation_by_sex().to_pandas()
    raw = raw[raw["sex"].isin(SEX_ORDER)].copy()
    raw["ksco"] = raw["occupation_kosis_code"].astype(str).map(KOSIS_OCC_TO_KSCO)
    raw = raw.dropna(subset=["ksco"])
    joint = distribution(raw, weight_col="employed_thousand")
    sex_marginal = joint.groupby("sex")["p"].sum()
    occ_marginal = joint.groupby("ksco")["p"].sum()
    independent = complete_cells()
    independent["p"] = independent.apply(
        lambda row: float(sex_marginal.loc[row["sex"]] * occ_marginal.loc[row["ksco"]]),
        axis=1,
    )
    independent["mass"] = independent["p"]
    return independent[["sex", "ksco", "mass", "p"]], joint


def load_kgss_attitude() -> tuple[pd.DataFrame, str]:
    status = ensure_kgss()
    cols = ["year", "finalwt", "sex", "age", "emply", "occ16a", "congovt"]
    raw = pd.read_stata(KGSS_DTA, columns=cols, convert_categoricals=False, preserve_dtypes=False)
    df = raw[
        (raw["year"] == KGSS_WAVE)
        & (raw["age"] >= 19)
        & (raw["sex"].isin([1, 2]))
        & (raw["emply"] == 1)
        & (raw["occ16a"].between(1, 9))
        & (raw["finalwt"] > 0)
        & (raw["congovt"].isin([1, 2, 3]))
    ].copy()
    if df.empty:
        raise RuntimeError("KGSS 2025 has no valid employed-adult congovt records.")
    df["sex"] = df["sex"].map(KGSS_SEX)
    df["ksco"] = df["occ16a"].astype(int).map(KGSS_OCC_TO_KSCO)
    df["trusts_central_government"] = df["congovt"].isin([1, 2]).astype(float)
    return df[["sex", "ksco", "finalwt", "trusts_central_government"]], status


def kgss_cell_rates(kgss: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    observed = float(np.average(kgss["trusts_central_government"], weights=kgss["finalwt"]))
    rows = []
    for sex in SEX_ORDER:
        for ksco in KSCO_ORDER:
            sub = kgss[(kgss["sex"] == sex) & (kgss["ksco"] == ksco)]
            weight = float(sub["finalwt"].sum())
            if weight > 0:
                rate = float(
                    np.average(sub["trusts_central_government"], weights=sub["finalwt"])
                )
            else:
                rate = observed
            rows.append(
                {
                    "sex": sex,
                    "ksco": ksco,
                    "kgss_unweighted_n": int(len(sub)),
                    "kgss_weighted_n": weight,
                    "opinion_rate": rate,
                }
            )
    return pd.DataFrame(rows), observed


def estimate(mix: pd.DataFrame, rates: pd.DataFrame) -> float:
    joined = mix.merge(rates[["sex", "ksco", "opinion_rate"]], on=["sex", "ksco"], how="left")
    return float((joined["p"] * joined["opinion_rate"]).sum())


def contribution_rows(
    npk_mix: pd.DataFrame,
    kosis_ind: pd.DataFrame,
    kgss_mix: pd.DataFrame,
    rates: pd.DataFrame,
    *,
    top_n: int = 4,
) -> pd.DataFrame:
    joined = (
        npk_mix[["sex", "ksco", "p"]]
        .rename(columns={"p": "p_npk"})
        .merge(kosis_ind[["sex", "ksco", "p"]].rename(columns={"p": "p_kosis_ind"}), on=["sex", "ksco"])
        .merge(kgss_mix[["sex", "ksco", "p"]].rename(columns={"p": "p_kgss"}), on=["sex", "ksco"])
        .merge(rates[["sex", "ksco", "opinion_rate"]], on=["sex", "ksco"])
    )
    joined["npk_estimate"] = joined["p_npk"] * joined["opinion_rate"]
    joined["kosis_marginal_only_estimate"] = joined["p_kosis_ind"] * joined["opinion_rate"]
    joined["kgss_observed"] = joined["p_kgss"] * joined["opinion_rate"]
    joined["bias_pp_npk_vs_kgss"] = (joined["npk_estimate"] - joined["kgss_observed"]) * 100.0
    joined["abs_bias"] = joined["bias_pp_npk_vs_kgss"].abs()
    out = joined.sort_values("abs_bias", ascending=False).head(top_n).copy()
    out["demographic_slice"] = "cell contribution: " + out["sex"] + " x " + out["ksco"]
    out["attitude_variable"] = ATTITUDE_VARIABLE
    return out[
        [
            "attitude_variable",
            "demographic_slice",
            "npk_estimate",
            "kosis_marginal_only_estimate",
            "kgss_observed",
            "bias_pp_npk_vs_kgss",
        ]
    ]


def write_markdown(
    out: pd.DataFrame,
    *,
    kgss_status: str,
    n_kgss: int,
    n_npk: int,
    npk_estimate: float,
    kosis_ind_estimate: float,
    kosis_joint_estimate: float,
    kgss_observed: float,
) -> None:
    overall_bias = (npk_estimate - kgss_observed) * 100.0
    marginal_bias = (kosis_ind_estimate - kgss_observed) * 100.0
    joint_effect = (npk_estimate - kosis_ind_estimate) * 100.0
    kosis_joint_bias = (kosis_joint_estimate - kgss_observed) * 100.0
    top_cells = out[out["demographic_slice"].str.startswith("cell contribution")].copy()
    display = out.copy()
    for col in ["npk_estimate", "kosis_marginal_only_estimate", "kgss_observed"]:
        display[col] = (display[col].astype(float) * 100.0).map(lambda x: f"{x:.2f}")
    display["bias_pp_npk_vs_kgss"] = display["bias_pp_npk_vs_kgss"].astype(float).map(lambda x: f"{x:+.2f}")

    harmed = []
    for row in top_cells.itertuples(index=False):
        harmed.append(f"{row.demographic_slice.replace('cell contribution: ', '')} ({row.bias_pp_npk_vs_kgss:+.2f} pp)")
    harmed_text = "; ".join(harmed)

    lines = [
        "# Persona Harm Downstream Toy",
        "",
        (
            f"Headline: using NPK as a silicon sample for KGSS 2025 trust in central-government "
            f"ministries estimates support at {npk_estimate * 100:.2f}%, versus the KGSS observed "
            f"{kgss_observed * 100:.2f}%: a {overall_bias:+.2f} pp bias."
        ),
        (
            f"The KOSIS marginal-only independence estimate is {kosis_ind_estimate * 100:.2f}% "
            f"({marginal_bias:+.2f} pp vs KGSS), so the additional movement from the NPK sex x KSCO "
            f"joint mix is {joint_effect:+.2f} pp relative to the card-style marginal-only baseline."
        ),
        (
            "Who is harmed: demographic-occupation cells underweighted by NPK have their views muted, "
            f"while overweighted cells are amplified. The largest contribution shifts are {harmed_text}."
        ),
        "",
        "## Interpretation",
        "",
        (
            "This is a toy public-opinion task, not a causal claim about model fine-tuning. The harm "
            "mechanism is representational: a downstream analyst who asks NPK personas to stand in for "
            "Korean employed adults would overstate institutional trust and would change which workers' "
            "voices count in the aggregate."
        ),
        (
            "This also answers the Appendix B/wiki-control concern. The wiki controls are a boundary "
            "check for fine-tuning transfer, but they do not protect a silicon-sampling use case: here, "
            "without training any model, the demographic joint itself moves an attitude estimate by "
            f"{overall_bias:+.2f} pp and shifts specific sex x occupation cells by several contribution "
            "points."
        ),
        "",
        "## Method",
        "",
        (
            f"- KGSS source: public cumulative Stata file 2003-2025 ({kgss_status}; {KGSS_URL}); "
            f"wave {KGSS_WAVE}, employed adults age >=19 with valid KSCO one-digit occupation and "
            f"`congovt` response (unweighted n={n_kgss:,})."
        ),
        (
            "- Attitude coding: `congovt` codes 1/2 (`매우 신뢰`/`다소 신뢰`) are treated as trusting "
            "central-government ministries; code 3 is non-trust; DK/refusal are excluded."
        ),
        (
            f"- NPK mix: adult records mapped to KSCO 1-9 under the production rule mapper "
            f"(n={n_npk:,}), using the sex x KSCO joint distribution."
        ),
        (
            "- KOSIS marginal-only mix: sex and KSCO occupation marginals from `DT_1ES3B32J` 2025H2, "
            "multiplied under independence. For context, the KOSIS observed sex x KSCO joint would "
            f"yield {kosis_joint_estimate * 100:.2f}% ({kosis_joint_bias:+.2f} pp vs KGSS)."
        ),
        "- Seed: 42; no random sampling is used.",
        "",
        "## Output Table",
        "",
        display.to_markdown(index=False),
        "",
        "Rows after `overall employed adults` are contribution rows: the three estimate columns are each cell's contribution to the national attitude percentage, not within-cell attitude rates.",
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    np.random.seed(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    kgss, kgss_status = load_kgss_attitude()
    rates, kgss_observed = kgss_cell_rates(kgss)
    kgss_mix = distribution(kgss, weight_col="finalwt")
    npk_mix, n_npk = load_npk_joint()
    kosis_ind, kosis_joint = load_kosis_marginal_only()

    npk_estimate = estimate(npk_mix, rates)
    kosis_ind_estimate = estimate(kosis_ind, rates)
    kosis_joint_estimate = estimate(kosis_joint, rates)

    rows = [
        {
            "attitude_variable": ATTITUDE_VARIABLE,
            "demographic_slice": "overall employed adults",
            "npk_estimate": npk_estimate,
            "kosis_marginal_only_estimate": kosis_ind_estimate,
            "kgss_observed": kgss_observed,
            "bias_pp_npk_vs_kgss": (npk_estimate - kgss_observed) * 100.0,
        }
    ]
    out = pd.concat(
        [
            pd.DataFrame(rows),
            contribution_rows(npk_mix, kosis_ind, kgss_mix, rates, top_n=4),
        ],
        ignore_index=True,
    )
    out.to_csv(OUT_CSV, index=False, float_format="%.6f")
    write_markdown(
        out,
        kgss_status=kgss_status,
        n_kgss=len(kgss),
        n_npk=n_npk,
        npk_estimate=npk_estimate,
        kosis_ind_estimate=kosis_ind_estimate,
        kosis_joint_estimate=kosis_joint_estimate,
        kgss_observed=kgss_observed,
    )

    print(f"Wrote {OUT_CSV.relative_to(ROOT)}")
    print(f"Wrote {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
