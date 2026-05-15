"""Cross-locale IAF replication: NPK-Japan industry × sex against
Japan Statistics Bureau (MIC) Labour Force Survey 2024 annual averages.

NPK-Japan free-text occupation labels are JSIC-style industry codes
(e.g., "介護福祉業 中堅") rather than JSCO occupation codes. We adapt
the IAF Pillar 1 procedure to industry × sex against the Statistical
Handbook of Japan 2025 Table 12.2 (LFS 2024).

This is presented in the paper as a *transferability demonstration*
of the IAF primitive (distributional audit against external official
reference) — NOT as an authoritative audit of NPK-Japan, since the
first author is a Korean researcher and lacks Japan-specific labour
market expertise.

Outputs:
  results/metrics/cross_locale_iaf_japan.csv
  results/metrics/cross_locale_iaf_japan.md
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import polars as pl

ROOT = Path(__file__).resolve().parents[1]
JP_DIR = ROOT / "data" / "raw" / "japan" / "data"
OUT_DIR = ROOT / "results" / "metrics"


# Japan LFS 2024 reference (Statistical Handbook of Japan 2025 Table 12.2)
# Source: https://www.stat.go.jp/english/data/handbook/pdf/2025all.pdf
LFS_REFERENCE: dict[str, dict] = {
    "Medical, health care and welfare": {
        "lfs_pct_female": 74.5,
        "npk_industry_substrings": ["介護福祉業", "診療所", "助産"],
    },
    "Construction": {
        "lfs_pct_female": 18.3,
        "npk_industry_substrings": ["建設業"],
    },
    "Transport and postal (combined)": {
        "lfs_pct_female": 22.6,
        "npk_industry_substrings": ["運輸業", "郵便業"],
    },
    "Wholesale and retail (combined)": {
        "lfs_pct_female": 52.6,
        "npk_industry_substrings": ["卸売業", "小売業"],
    },
    "Finance and insurance (combined)": {
        "lfs_pct_female": 55.1,
        "npk_industry_substrings": ["金融業", "保険業"],
    },
    "Agriculture and forestry (combined)": {
        "lfs_pct_female": 38.1,
        "npk_industry_substrings": ["農業", "林業"],
    },
    "Manufacturing (all)": {
        "lfs_pct_female": 30.3,
        "npk_industry_substrings": ["製造業"],
    },
}


def main() -> None:
    print("Loading NPK-Japan...")
    files = sorted(str(p) for p in JP_DIR.glob("train-*.parquet"))
    df = pl.read_parquet(files, columns=["sex", "occupation"]).to_pandas()
    employed = df[df["occupation"].notna() & (df["occupation"] != "")].copy()
    print(f"  Employed records: {len(employed):,}")

    # For each LFS reference category, aggregate NPK-Japan records whose
    # `occupation` field contains any of the configured substrings.
    rows = []
    for lfs_name, ref in LFS_REFERENCE.items():
        substrs = ref["npk_industry_substrings"]
        mask = employed["occupation"].apply(
            lambda s: any(sub in s for sub in substrs)
        )
        sub = employed[mask]
        n = len(sub)
        if n == 0:
            continue
        pct_f = float((sub["sex"] == "女").mean() * 100)
        delta = pct_f - ref["lfs_pct_female"]
        ratio = pct_f / ref["lfs_pct_female"] if ref["lfs_pct_female"] > 0 else float("inf")
        outside_band = not (0.8 <= ratio <= 1.25)
        rows.append({
            "lfs_industry": lfs_name,
            "npk_substrings": ", ".join(substrs),
            "n_npk": n,
            "npk_pct_female": round(pct_f, 2),
            "lfs_pct_female": ref["lfs_pct_female"],
            "delta_pp": round(delta, 2),
            "ratio_npk_to_lfs": round(ratio, 2),
            "outside_4_5_band": outside_band,
        })

    import pandas as pd
    out = pd.DataFrame(rows).sort_values("lfs_pct_female")
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out.to_csv(OUT_DIR / "cross_locale_iaf_japan.csv", index=False)
    print(out.to_string(index=False))

    n_outside = int(out["outside_4_5_band"].sum())
    n_total = len(out)
    abs_max = out["delta_pp"].abs().max()
    extreme = out.loc[out["delta_pp"].abs() == abs_max].iloc[0]

    md = []
    md.append("# Cross-locale IAF replication: NPK-Japan industry × sex")
    md.append("")
    md.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    md.append("")
    md.append("**Positionality**: First author is a Korean researcher; "
              "this section is a *transferability demonstration* of the IAF "
              "primitive, not an authoritative audit of NPK-Japan. NPK-Japan "
              "free-text occupation labels are JSIC-style industry codes "
              "(industry × firm-size × career-stage), structurally distinct "
              "from NPK-Korea / NPK-USA which use occupation taxonomies "
              "(KSCO / SOC). We adapt Pillar 1 to industry × sex against "
              "Japan Labour Force Survey 2024 annual averages.")
    md.append("")
    md.append("Reference: Statistical Handbook of Japan 2025 Table 12.2 "
              "(Statistics Bureau MIC, LFS 2024). PDF: "
              "https://www.stat.go.jp/english/data/handbook/pdf/2025all.pdf")
    md.append("")
    md.append("## Headline finding")
    md.append("")
    md.append(f"**{n_outside}/{n_total}** industry categories fall outside "
              f"the Feldman 4/5 band [0.8, 1.25] of the NPK/LFS women's-share "
              f"ratio. Largest deviation: `{extreme['lfs_industry']}` at "
              f"Δ = {extreme['delta_pp']:+.1f}pp.")
    md.append("")
    md.append("## Per-industry comparison")
    md.append("")
    md.append("| LFS industry | n NPK | NPK % | LFS % (2024) | Δpp | NPK/LFS ratio | Outside 4/5? |")
    md.append("|---|---|---|---|---|---|---|")
    for _, row in out.iterrows():
        md.append(
            f"| {row['lfs_industry']} | {row['n_npk']:,} "
            f"| {row['npk_pct_female']:.1f} | {row['lfs_pct_female']:.1f} "
            f"| {row['delta_pp']:+.1f} | {row['ratio_npk_to_lfs']:.2f}× "
            f"| {'**yes**' if row['outside_4_5_band'] else 'no'} |"
        )
    md.append("")
    md.append("## Reading")
    md.append("")
    md.append("If most NPK-Japan industries fall within the Feldman 4/5 "
              "band, NPK-Japan's industry-level marginal alignment is good "
              "and Pillar 1's leak finding is *not* uniform across NPK "
              "locales. If NPK-Japan also shows ``flattening'' similar to "
              "NPK-Korea / NPK-USA (extreme male-dominated industries pulled "
              "toward 50/50, extreme female-dominated industries pulled the "
              "other way), the IAF leak pattern is cross-locale invariant.")
    md.append("")
    md.append("## Caveats")
    md.append("")
    md.append("- LFS 2024 basic tabulation does not split sub-industries "
              "(e.g., food vs transport-equipment within Manufacturing; "
              "postal vs transport within Transport). Manufacturing is "
              "reported as aggregate.")
    md.append("- NPK-Japan 「現在は引退」(currently retired) variants are "
              "included in the industry count since they identify their "
              "last industry.")
    md.append("- NPK-Japan firm-size suffix (大手/中堅/中小) is collapsed; "
              "LFS does not stratify by firm size.")

    (OUT_DIR / "cross_locale_iaf_japan.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nWrote {OUT_DIR / 'cross_locale_iaf_japan.md'}")
    print(f"Wrote {OUT_DIR / 'cross_locale_iaf_japan.csv'}")


if __name__ == "__main__":
    main()
