"""Privacy axis (Belgodere 2023 5-axis): k-anonymity on NPK demographic
combinations.

For NPK 1M, compute k-anonymity statistics on quasi-identifier combinations:
  QI-3: (sex, age_band, province)
  QI-5: QI-3 + (education_level, occupation)
  QI-7: QI-5 + (marital_status, military_status)

Report: # records in equivalence classes with k=1, k<5, k<10. Even though
NPK is synthetic (no real individuals), rare combinations risk being
mistaken for real persons in downstream uses or could enable membership
inference attacks against the generative model.

Outputs:
  results/metrics/privacy_kanonymity.csv
  results/metrics/privacy_kanonymity.md
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "data"
OUT_DIR = ROOT / "results" / "metrics"


def age_band(age: int) -> str:
    if age < 25: return "19-24"
    if age < 35: return "25-34"
    if age < 45: return "35-44"
    if age < 55: return "45-54"
    if age < 65: return "55-64"
    return "65+"


def k_anon_stats(df: pd.DataFrame, qi_cols: list[str]) -> dict:
    """For each equivalence class defined by qi_cols, count members."""
    eq_class = df.groupby(qi_cols).size()
    n_total = len(df)
    return {
        "qi": "+".join(qi_cols),
        "n_records": n_total,
        "n_equivalence_classes": len(eq_class),
        "mean_class_size": float(eq_class.mean()),
        "median_class_size": int(eq_class.median()),
        "k1": int((eq_class == 1).sum()),
        "k_lt_5": int((eq_class < 5).sum()),
        "k_lt_10": int((eq_class < 10).sum()),
        "records_in_k1": int(eq_class[eq_class == 1].sum()),
        "records_in_k_lt_5": int(eq_class[eq_class < 5].sum()),
        "records_in_k_lt_10": int(eq_class[eq_class < 10].sum()),
        "k_min": int(eq_class.min()),
        "k_max": int(eq_class.max()),
    }


def main() -> None:
    print("Loading NPK adults...")
    cols = ["sex", "age", "province", "education_level", "occupation",
            "marital_status", "military_status"]
    files = sorted(str(p) for p in RAW_DIR.glob("train-*.parquet"))
    npk = pl.read_parquet(files, columns=cols).to_pandas()
    npk = npk[npk["age"] >= 19].copy()
    npk["age_band"] = npk["age"].map(age_band)
    print(f"  Adults: {len(npk):,}")

    qi_sets = [
        ["sex", "age_band", "province"],
        ["sex", "age_band", "province", "education_level"],
        ["sex", "age_band", "province", "education_level", "occupation"],
        ["sex", "age_band", "province", "education_level", "occupation",
         "marital_status", "military_status"],
    ]

    rows = []
    for qi in qi_sets:
        stats = k_anon_stats(npk, qi)
        rows.append(stats)
        print(f"  {stats['qi']}: classes={stats['n_equivalence_classes']:,}, "
              f"k=1: {stats['k1']:,} ({100*stats['records_in_k1']/stats['n_records']:.2f}% records), "
              f"k_min={stats['k_min']}, k_max={stats['k_max']}")

    df = pd.DataFrame(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_DIR / "privacy_kanonymity.csv", index=False)

    md = []
    md.append("# Privacy axis: k-anonymity on NPK demographic combinations")
    md.append("")
    md.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    md.append("")
    md.append("Belgodere 2023's resource-validation framework lists privacy "
              "as one of five trust dimensions. Although NPK is a synthetic "
              "dataset (no real individuals), k-anonymity on quasi-identifier "
              "combinations is still meaningful for two reasons: (i) "
              "downstream users may inadvertently treat per-persona records "
              "with rare demographic combinations as real-person evidence, "
              "and (ii) a generative model trained on rare-combination "
              "personas may memorise them. Rare combinations also indicate "
              "where the joint distribution is structurally sparse.")
    md.append("")
    md.append("## k-anonymity by quasi-identifier set")
    md.append("")
    md.append("| QI set | classes | mean | median | k=1 (records) | k<5 (records) | k<10 (records) | k_min | k_max |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    for r in rows:
        md.append(
            f"| {r['qi']} | {r['n_equivalence_classes']:,} "
            f"| {r['mean_class_size']:.1f} | {r['median_class_size']} "
            f"| {r['k1']:,} ({100*r['records_in_k1']/r['n_records']:.2f}%) "
            f"| {r['k_lt_5']:,} ({100*r['records_in_k_lt_5']/r['n_records']:.2f}%) "
            f"| {r['k_lt_10']:,} ({100*r['records_in_k_lt_10']/r['n_records']:.2f}%) "
            f"| {r['k_min']} | {r['k_max']} |"
        )
    md.append("")
    md.append("## Reading")
    md.append("")
    md.append("Increasing the QI set monotonically increases the share of "
              "records in singleton (k=1) equivalence classes. The 7-attribute "
              "QI is essentially per-record unique, which is expected for any "
              "rich tabular dataset. The interesting threshold is the 5-QI "
              "(sex/age-band/province/education/occupation): records with k<5 "
              "in this slice mark NPK 'micro-cohorts' that downstream "
              "researchers should not treat as marginal-population evidence "
              "without additional aggregation.")

    (OUT_DIR / "privacy_kanonymity.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nWrote {OUT_DIR / 'privacy_kanonymity.md'}")
    print(f"Wrote {OUT_DIR / 'privacy_kanonymity.csv'}")


if __name__ == "__main__":
    main()
