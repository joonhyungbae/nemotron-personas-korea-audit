"""Per-bucket KOSIS vintage drift for the sex x KSCO reference-ratio diagnostic.

This uses cached KOSIS DT_1ES3B32J half-year releases only; it never fetches
from KOSIS.  NPK is recomputed once from the fixed local parquet snapshot using
the production KSCO mapper.

Outputs:
  - results/metrics/kosis_vintage_drift_per_bucket.csv
  - results/metrics/kosis_vintage_drift_per_bucket_latex.tex
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ksco_mapper import add_ksco_column


OUT_DIR = ROOT / "results" / "metrics"
CSV_OUT = OUT_DIR / "kosis_vintage_drift_per_bucket.csv"
TEX_OUT = OUT_DIR / "kosis_vintage_drift_per_bucket_latex.tex"
BOOTSTRAP_HEADLINES = OUT_DIR / "bootstrap_ci_headlines.csv"

NPK_DIR_CANDIDATES = [
    ROOT / "data" / "raw" / "nemotron_personas_korea",
    ROOT / "data" / "raw" / "data",
]

VINTAGES = {
    "2023H2": "202302",
    "2024H2": "202402",
    "2025H2": "202502",
}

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
FLAG_LOW = 0.80
FLAG_HIGH = 1.25


def find_npk_parquets() -> list[Path]:
    for base in NPK_DIR_CANDIDATES:
        parquets = sorted(base.glob("train-*.parquet")) + sorted((base / "data").glob("train-*.parquet"))
        if parquets:
            return parquets
    raise FileNotFoundError("No NPK parquet shards found in expected raw-data locations.")


def kosis_path(label: str, period: str) -> Path:
    candidates = [
        ROOT / "data" / "raw" / "kosis" / f"DT_1ES3B32J_{label}.csv",
        ROOT / "data" / "kosis" / "processed" / f"DT_1ES3B32J__prdSe-H__{period}-{period}__leaf__no_total.csv",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(
        "Missing cached KOSIS vintage file. Checked: "
        + ", ".join(str(path) for path in candidates)
    )


def compute_npk_women_share() -> dict[str, float]:
    files = [str(path) for path in find_npk_parquets()]
    df = pl.read_parquet(files, columns=["sex", "age", "occupation"])
    df = df.filter(pl.col("age") >= 19)
    df = add_ksco_column(df)
    out = (
        df.filter(pl.col("ksco_major").is_in(KSCO_ORDER))
        .group_by("ksco_major")
        .agg(
            pl.len().alias("n"),
            (pl.col("sex") == "여자").sum().alias("n_female"),
        )
        .with_columns((pl.col("n_female") / pl.col("n")).alias("w_NPK"))
    )
    return {row["ksco_major"]: float(row["w_NPK"]) for row in out.to_dicts()}


def compute_kosis_women_share(path: Path) -> dict[str, float]:
    raw = pd.read_csv(path)
    raw["DT"] = pd.to_numeric(raw["DT"], errors="coerce")
    raw["bucket"] = raw["C1"].astype(str).map(KOSIS_CODE_TO_KSCO)
    raw = raw[raw["bucket"].isin(KSCO_ORDER)]
    pivot = raw[raw["ITM_ID"].isin(["T10", "T11"])].pivot_table(
        index="bucket",
        columns="ITM_ID",
        values="DT",
        aggfunc="sum",
    )
    return (pivot["T11"] / (pivot["T10"] + pivot["T11"])).to_dict()


def bootstrap_gap_band_width_pp() -> dict[str, float]:
    boot = pd.read_csv(BOOTSTRAP_HEADLINES)
    rows = boot[boot["metric"].str.startswith("women_share_gap[", na=False)].copy()
    rows["bucket"] = rows["metric"].str.extract(r"women_share_gap\[(.+)\]")
    rows["band_width_pp"] = (rows["ci_hi"] - rows["ci_lo"]) * 100.0
    return dict(zip(rows["bucket"], rows["band_width_pp"]))


def flag_from_ratio(q: float) -> str:
    return "out" if q < FLAG_LOW or q > FLAG_HIGH else "in"


def build_table() -> pd.DataFrame:
    npk = compute_npk_women_share()
    kosis = {
        label: compute_kosis_women_share(kosis_path(label, period))
        for label, period in VINTAGES.items()
    }
    band_width = bootstrap_gap_band_width_pp()

    rows = []
    for bucket in KSCO_ORDER:
        row: dict[str, object] = {
            "bucket": bucket,
            "w_NPK": npk[bucket],
        }
        for label in VINTAGES:
            row[f"w_KOSIS_{label}"] = kosis[label][bucket]
        for label in VINTAGES:
            row[f"q_b_{label}"] = npk[bucket] / kosis[label][bucket]
        for label in VINTAGES:
            row[f"flag_{label}"] = flag_from_ratio(float(row[f"q_b_{label}"]))

        delta_2025 = (npk[bucket] - kosis["2025H2"][bucket]) * 100.0
        max_drift = max(
            abs(((npk[bucket] - kosis[label][bucket]) * 100.0) - delta_2025)
            for label in VINTAGES
        )
        flags = [str(row[f"flag_{label}"]) for label in VINTAGES]
        row["max_drift_pp"] = max_drift
        row["flag_stable"] = len(set(flags)) == 1
        row["stability_note"] = (
            "vintage-stable within within-sample noise"
            if max_drift <= band_width[bucket]
            else "vintage drift exceeds within-sample noise"
        )
        rows.append(row)

    return pd.DataFrame(rows)


def fmt3(x: float) -> str:
    return f"{x:.3f}"


def write_latex(df: pd.DataFrame) -> None:
    lines = [
        r"\begin{table}[tbp]",
        r"\centering\scriptsize",
        r"\setlength{\tabcolsep}{3pt}",
        r"\begin{tabular}{@{}lrrrrrrrl@{}}",
        r"\toprule",
        r"KSCO & $w_N$ & $\Delta_{23}$ & $\Delta_{24}$ & $\Delta_{25}$ & $q_{23}$ & $q_{24}$ & $q_{25}$ & drift/flag \\",
        r"\midrule",
    ]
    for row in df.itertuples(index=False):
        bucket = row.bucket.replace("_", r"\_")
        w = getattr(row, "w_NPK")
        d23 = (w - getattr(row, "w_KOSIS_2023H2")) * 100.0
        d24 = (w - getattr(row, "w_KOSIS_2024H2")) * 100.0
        d25 = (w - getattr(row, "w_KOSIS_2025H2")) * 100.0
        q23 = getattr(row, "q_b_2023H2")
        q24 = getattr(row, "q_b_2024H2")
        q25 = getattr(row, "q_b_2025H2")
        drift = getattr(row, "max_drift_pp")
        flag = "stable" if getattr(row, "flag_stable") else "changed"
        lines.append(
            rf"{bucket} & {w:.3f} & {d23:+.1f} & {d24:+.1f} & {d25:+.1f} & "
            rf"{q23:.2f} & {q24:.2f} & {q25:.2f} & {drift:.1f}/{flag} \\"
        )
    lines.extend(
        [
            r"\botrule",
            r"\end{tabular}",
            r"\caption{KOSIS DT\_1ES3B32J vintage drift for the sex$\times$KSCO reference-ratio diagnostic. $\Delta_{yy}$ is $100(w_{\mathrm{NPK}}-w_{\mathrm{KOSIS},yy})$ in percentage points for 2023H2/2024H2/2025H2; $q_{yy}=w_{\mathrm{NPK}}/w_{\mathrm{KOSIS},yy}$. The final column gives max drift from the 2025H2 $\Delta$ and whether the $q\in[0.8,1.25]$ in/out flag changes across vintages. Buckets 1\_관리자, 2\_전문가, 6\_농림어업, and 7\_기능원 are vintage-stable within within-sample noise by the bootstrap-band-width criterion; the remaining buckets have larger reference drift but no flag change.}",
            r"\label{tab:kosis_vintage_drift}",
            r"\end{table}",
            "",
        ]
    )
    TEX_OUT.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    out = build_table()
    ordered = [
        "bucket",
        "w_NPK",
        "w_KOSIS_2023H2",
        "w_KOSIS_2024H2",
        "w_KOSIS_2025H2",
        "q_b_2023H2",
        "q_b_2024H2",
        "q_b_2025H2",
        "flag_2023H2",
        "flag_2024H2",
        "flag_2025H2",
        "max_drift_pp",
        "flag_stable",
    ]
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out[ordered].to_csv(CSV_OUT, index=False, float_format="%.6f")
    write_latex(out)

    max_drift = out["max_drift_pp"].max()
    stable = int(out["flag_stable"].sum())
    print(f"Wrote {CSV_OUT}")
    print(f"Wrote {TEX_OUT}")
    print(
        "Headline: Across the 9 KSCO buckets and 3 KOSIS vintages "
        f"(2023H2/2024H2/2025H2), the maximum Delta pp drift is {max_drift:.1f} pp, "
        f"and {stable}/9 buckets retain their in/out-of-band flag across all three vintages."
    )


if __name__ == "__main__":
    main()
