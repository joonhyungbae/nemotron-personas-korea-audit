"""IAF Pillar 6: sex × marital_status × age band against KOSIS DT_1MR2060.

Adds a 6th externally anchored pillar that addresses AE's "5th source"
note. KOSIS DT_1MR2060 (population by sex/age/marital-status at si-gun-gu level, 2024) provides
sex x age x marital-status counts at national level (summed over the
3 admin-division aggregates: urban / town / rural).

NPK has 4 marital_status values: {미혼 (never-married), 배우자있음 (married), 사별 (widowed), 이혼 (divorced)}.
KOSIS uses {미혼, 유배우, 사별·이혼}. To align:
  배우자있음 ≡ 유배우 (married)
  사별 + 이혼 ≡ 사별·이혼 (widowed + divorced)
NPK adult-only: ages 19+.

Outputs:
  - results/metrics/pillar6_sex_marital.csv
  - results/metrics/pillar6_sex_marital.md
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl
from scipy.stats import chi2_contingency

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "data"
KOSIS_PATH = next((ROOT / "data" / "kosis" / "processed").glob("DT_1MR2060*.csv"))
OUT_DIR = ROOT / "results" / "metrics"


def cramers_v(table: np.ndarray) -> float:
    chi2 = chi2_contingency(table, correction=False)[0]
    n = table.sum()
    k = min(table.shape[0] - 1, table.shape[1] - 1)
    return float(np.sqrt(chi2 / (n * k))) if n and k else float("nan")


def npk_to_kosis_marital(s: str) -> str:
    if s == "배우자있음":
        return "유배우"
    if s in ("사별", "이혼"):
        return "사별·이혼"
    return s  # never-married passthrough


KOSIS_MARITAL_ORDER = ["미혼", "유배우", "사별·이혼"]


def load_npk_pillar6() -> pd.DataFrame:
    files = sorted(str(p) for p in RAW_DIR.glob("train-*.parquet"))
    df = pl.read_parquet(files, columns=["sex", "age", "marital_status"]).to_pandas()
    df = df[df["age"] >= 19].copy()
    df["marital_kosis"] = df["marital_status"].map(npk_to_kosis_marital)
    return df


def load_kosis_marital() -> pd.DataFrame:
    """Aggregate KOSIS DT_1MR2060 to national-level sex × marital counts.

    Items contain things like 'Female_Unmarried', 'Female_Married',
    'Female_Widowed·Divorced'. Sum across all C1 (admin divisions) and
    all C2 (age bands) for adults (excluding under-20 to roughly match
    NPK adult-only).
    """
    df = pd.read_csv(KOSIS_PATH)
    # Filter to under-20 OUT and all-age IN (we want 20+ to roughly match NPK 19+)
    df = df[df["C2_NM"] != "20세미만"].copy()
    # Build sex/marital from ITM_NM_ENG
    sex_map = {
        "Female_Unmarried": ("여자", "미혼"),
        "Female_Married": ("여자", "유배우"),
        "Female_Widowed·Divorced": ("여자", "사별·이혼"),
        "Male_Unmarried": ("남자", "미혼"),
        "Male_Married": ("남자", "유배우"),
        "Male_Widowed·Divorced": ("남자", "사별·이혼"),
    }
    df = df[df["ITM_NM_ENG"].isin(sex_map)].copy()
    df[["sex", "marital_kosis"]] = df["ITM_NM_ENG"].map(sex_map).apply(pd.Series)
    df["DT"] = pd.to_numeric(df["DT"], errors="coerce").fillna(0)
    out = df.groupby(["sex", "marital_kosis"])["DT"].sum().reset_index()
    return out


def main() -> None:
    npk = load_npk_pillar6()
    kosis = load_kosis_marital()

    # NPK contingency
    npk_table = (
        pd.crosstab(npk["sex"], npk["marital_kosis"])
        .reindex(index=["남자", "여자"], columns=KOSIS_MARITAL_ORDER, fill_value=0)
    )
    # KOSIS contingency
    kosis_table = (
        kosis.pivot_table(index="sex", columns="marital_kosis", values="DT", aggfunc="sum")
        .reindex(index=["남자", "여자"], columns=KOSIS_MARITAL_ORDER, fill_value=0)
    )

    npk_v = cramers_v(npk_table.values)
    ref_v = cramers_v(kosis_table.values)

    # P(marital | sex) comparison
    npk_pct = npk_table.div(npk_table.sum(axis=1), axis=0) * 100
    kosis_pct = kosis_table.div(kosis_table.sum(axis=1), axis=0) * 100
    delta = npk_pct - kosis_pct
    max_gap = float(delta.abs().values.max())

    threshold = 0.7 * ref_v
    leak = (npk_v < threshold) or (max_gap > 5.0)

    out_rows = []
    for sex in ["남자", "여자"]:
        for marital in KOSIS_MARITAL_ORDER:
            out_rows.append({
                "sex": sex,
                "marital": marital,
                "npk_n": int(npk_table.loc[sex, marital]),
                "kosis_n": int(kosis_table.loc[sex, marital]),
                "npk_pct": round(float(npk_pct.loc[sex, marital]), 2),
                "kosis_pct": round(float(kosis_pct.loc[sex, marital]), 2),
                "delta_pp": round(float(delta.loc[sex, marital]), 2),
            })
    out_df = pd.DataFrame(out_rows)
    out_df.to_csv(OUT_DIR / "pillar6_sex_marital.csv", index=False)

    md = []
    md.append("# Pillar 6: sex × marital_status (KOSIS DT_1MR2060, 2024)")
    md.append("")
    md.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    md.append("")
    md.append("Adds a 6th externally anchored pillar to the IAF audit. NPK "
              "(adult ages 19+) marital_status compared against the 2024 "
              "Korean Vital Statistics' sex × age × marital count table "
              "(DT_1MR2060) aggregated to national level (under-20 row "
              "excluded). NPK '배우자있음' is mapped to KOSIS '유배우'; "
              "NPK '사별' + '이혼' are aggregated to match KOSIS "
              "'사별·이혼'. Leak rule: $V_{NPK} < 0.7 \\times V_{KOSIS}$ "
              "or $|\\Delta\\,pp|_{\\max} > 5$.")
    md.append("")
    md.append(f"## Verdict")
    md.append("")
    md.append(f"- $V_{{NPK}}$ = {npk_v:.4f}")
    md.append(f"- $V_{{KOSIS}}$ = {ref_v:.4f}")
    md.append(f"- threshold = {threshold:.4f}")
    md.append(f"- max $|\\Delta pp|$ = {max_gap:.2f}")
    md.append(f"- **Verdict: {'LEAK' if leak else 'PASS'}**")
    md.append("")
    md.append("## Per-cell comparison")
    md.append("")
    md.append("| Sex | Marital | NPK n | KOSIS n | NPK % | KOSIS % | Δpp |")
    md.append("|---|---|---|---|---|---|---|")
    for _, r in out_df.iterrows():
        md.append(
            f"| {r['sex']} | {r['marital']} | {r['npk_n']:,} | {r['kosis_n']:,} "
            f"| {r['npk_pct']:.2f} | {r['kosis_pct']:.2f} | {r['delta_pp']:+.2f} |"
        )
    md.append("")

    (OUT_DIR / "pillar6_sex_marital.md").write_text("\n".join(md), encoding="utf-8")
    print(f"NPK V = {npk_v:.4f}, KOSIS V = {ref_v:.4f}, max gap = {max_gap:.2f}pp, "
          f"verdict = {'LEAK' if leak else 'PASS'}")
    print(out_df.to_string(index=False))
    print(f"\nWrote {OUT_DIR / 'pillar6_sex_marital.md'}")


if __name__ == "__main__":
    main()
