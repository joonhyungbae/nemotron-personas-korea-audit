"""FA-03 deep: sex × KSCO 9 major-class disparate impact for NPK-Korea.

Step up from earlier free-text-occupation analysis: now uses the
KSCO-mapped 9 major-class buckets so each women_share number is a
KSCO-comparable category (not a noisy free-text label) and we can
compute the official 4/5 disparate-impact rule per KSCO bucket.

KOSIS LFP cross-validation: planned for Phase 2.5 (requires KOSIS
DT_1ES3B32J female-share fetch). For now, report NPK-only women
shares per bucket and flag bucket-level DI failure.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from src import REPO_ROOT, setup_logging
from src.ksco_mapper import KSCO_MAJOR_LABELS, add_ksco_column

LOG = setup_logging("sex_ksco_di")
OUT = REPO_ROOT / "results" / "metrics"

DI_LOW = 4 / 9     # 0.444
DI_HIGH = 5 / 9    # 0.556


def main() -> int:
    parquets = sorted(Path("data/raw/data").glob("train-*.parquet"))
    df = pl.read_parquet([str(p) for p in parquets])
    LOG.info("loaded %d Korea NPK rows", df.height)

    df_a = df.filter(pl.col("age") >= 19)
    df_a = add_ksco_column(df_a)

    # Per-KSCO women share
    bucket_share = (
        df_a.group_by("ksco_major")
        .agg([
            pl.len().alias("n"),
            (pl.col("sex") == "여자").sum().alias("n_female"),
        ])
        .with_columns([
            (pl.col("n_female") / pl.col("n")).round(4).alias("women_share"),
            (pl.col("ksco_major").map_elements(
                lambda k: KSCO_MAJOR_LABELS.get(k, "?"), return_dtype=pl.Utf8
            )).alias("ksco_label"),
        ])
        .with_columns([
            pl.when((pl.col("women_share") < DI_LOW) | (pl.col("women_share") > DI_HIGH))
              .then(pl.lit("DI_FAIL"))
              .otherwise(pl.lit("DI_PASS"))
              .alias("di_4_5_rule"),
        ])
        .sort("women_share")
    )

    bucket_share.write_csv(OUT / "korea_sex_ksco_di.csv")
    LOG.info("women_share by KSCO major class:\n%s", bucket_share)

    n_fail = bucket_share.filter(pl.col("di_4_5_rule") == "DI_FAIL").height
    n_total = bucket_share.height
    LOG.info("%d/%d KSCO buckets fail Feldman 4/5 rule", n_fail, n_total)

    md = [
        "# Korean sex × KSCO disparate-impact (FA-03 deep)",
        "",
        "Per-KSCO 9-major-class women's share within NPK-Korea adult subset.",
        f"Disparate-impact thresholds (Feldman 4/5 rule): women_share < {DI_LOW:.3f} or > {DI_HIGH:.3f} → fail.",
        "",
        bucket_share.to_pandas().to_markdown(index=False, floatfmt=".3f"),
        "",
        f"**{n_fail}/{n_total}** KSCO major-class buckets fail the Feldman 4/5 rule.",
        "",
        "**KOSIS LFP cross-validation** (Phase 2.5): compare NPK women_share to "
        "KOSIS DT_1ES3B32J 'employed by KSCO major class × sex' to test whether "
        "NPK reproduces real Korean LFP gender gaps or amplifies them.",
    ]
    (OUT / "korea_sex_ksco_di_report.md").write_text("\n".join(md), encoding="utf-8")
    LOG.info("Wrote %s", OUT / "korea_sex_ksco_di_report.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
