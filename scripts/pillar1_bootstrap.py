"""Bootstrap 95% CIs on Pillar 1 women_share and NPK/KOSIS ratios.

For each KSCO 9-major bucket: bootstrap 1,000x sample (with replacement)
NPK records, recompute women_share, then:
  - 95% CI on NPK women_share
  - 95% CI on (NPK / KOSIS) ratio
  - Test whether CI excludes Feldman 4/5 ratio band [0.8, 1.25]

Adds standard statistical rigor to §6.1 Pillar 1.

Outputs:
  results/metrics/pillar1_bootstrap_cis.csv
  results/metrics/pillar1_bootstrap_cis.md
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "data"
KOSIS_OCC = next((ROOT / "data" / "kosis" / "processed").glob("DT_1ES3B32J*.csv"))
OUT_DIR = ROOT / "results" / "metrics"

KSCO_ORDER = [
    "1_관리자", "2_전문가", "3_사무", "4_서비스", "5_판매",
    "6_농림어업", "7_기능원", "8_장치조작", "9_단순노무",
]

N_BOOT = 1000
SEED = 42


def main() -> None:
    from src.ksco_mapper import map_one

    print("Loading NPK adults...")
    files = sorted(str(p) for p in RAW_DIR.glob("train-*.parquet"))
    npk = pl.read_parquet(files, columns=["sex", "age", "occupation"]).to_pandas()
    adults = npk[(npk["age"] >= 19) & npk["occupation"].notna() & (npk["occupation"] != "")].copy()
    adults["ksco"] = adults["occupation"].map(map_one)
    adults["is_female"] = (adults["sex"] == "여자").astype(int)
    print(f"  Adults employed: {len(adults):,}")

    print("Loading KOSIS reference...")
    ref = pd.read_csv(KOSIS_OCC)
    ref = ref[ref["ITM_ID"].isin(["T10", "T11"])].copy()
    ref["sex"] = ref["ITM_ID"].map({"T10": "남자", "T11": "여자"})
    ref["ksco"] = ref["C1"].map({i + 1: c for i, c in enumerate(KSCO_ORDER)})
    ref_pivot = ref.pivot_table(
        index="sex", columns="ksco", values="DT", aggfunc="sum"
    ).reindex(index=["남자", "여자"], columns=KSCO_ORDER, fill_value=0.0)
    kosis_ws = (ref_pivot.loc["여자"] / ref_pivot.sum(axis=0)).to_dict()
    print(f"  KOSIS women_share computed for {len(kosis_ws)} buckets")

    print(f"Running {N_BOOT} bootstrap iterations (seed {SEED})...")
    rng = np.random.default_rng(SEED)
    rows = []
    for cls in KSCO_ORDER:
        sub = adults[adults["ksco"] == cls]
        n = len(sub)
        if n == 0:
            continue
        female_arr = sub["is_female"].to_numpy()
        ws_boot = []
        for _ in range(N_BOOT):
            idx = rng.integers(0, n, size=n)
            ws_boot.append(female_arr[idx].mean())
        ws_boot = np.array(ws_boot)
        ws_point = float(female_arr.mean())
        ws_lo = float(np.percentile(ws_boot, 2.5))
        ws_hi = float(np.percentile(ws_boot, 97.5))

        kosis_w = kosis_ws.get(cls, np.nan)
        if kosis_w and kosis_w > 0:
            ratio_point = ws_point / kosis_w
            ratio_lo = ws_lo / kosis_w
            ratio_hi = ws_hi / kosis_w
            outside_band = not (0.8 <= ratio_lo <= 1.25 and 0.8 <= ratio_hi <= 1.25)
            ci_excludes_band = (ratio_hi < 0.8) or (ratio_lo > 1.25)
        else:
            ratio_point = ratio_lo = ratio_hi = np.nan
            outside_band = ci_excludes_band = False

        rows.append({
            "ksco": cls,
            "n": n,
            "npk_ws_point": round(ws_point, 4),
            "npk_ws_ci_lo": round(ws_lo, 4),
            "npk_ws_ci_hi": round(ws_hi, 4),
            "kosis_ws": round(kosis_w, 4) if kosis_w else None,
            "ratio_point": round(ratio_point, 3) if not np.isnan(ratio_point) else None,
            "ratio_ci_lo": round(ratio_lo, 3) if not np.isnan(ratio_lo) else None,
            "ratio_ci_hi": round(ratio_hi, 3) if not np.isnan(ratio_hi) else None,
            "ci_excludes_feldman_band": ci_excludes_band,
        })

    df = pd.DataFrame(rows)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_DIR / "pillar1_bootstrap_cis.csv", index=False)

    n_excl = int(df["ci_excludes_feldman_band"].sum())
    n_total = len(df)

    md = []
    md.append("# Pillar 1 bootstrap CIs (women_share + ratio)")
    md.append("")
    md.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    md.append("")
    md.append(f"For each KSCO 9-major bucket, we draw {N_BOOT} bootstrap "
              f"resamples (with replacement) of the NPK adult records assigned "
              f"to that bucket and recompute women_share. The 95% CI is the "
              f"$[2.5\\%, 97.5\\%]$ percentile interval. The Feldman 4/5 ratio "
              f"band is $[0.8, 1.25]$. Seed {SEED}.")
    md.append("")
    md.append(f"**{n_excl}/{n_total}** buckets have a 95% CI on the NPK/KOSIS "
              f"women_share ratio that *entirely excludes* the Feldman 4/5 "
              f"band — the 4/5 violation is statistically robust on these "
              f"buckets, not a finite-sample artefact.")
    md.append("")
    md.append("| KSCO | n | NPK ws (95% CI) | KOSIS ws | ratio (95% CI) | CI excl. band? |")
    md.append("|---|---|---|---|---|---|")
    for r in rows:
        ws_str = f"{r['npk_ws_point']:.3f} [{r['npk_ws_ci_lo']:.3f}, {r['npk_ws_ci_hi']:.3f}]"
        if r["ratio_point"] is not None:
            ratio_str = f"{r['ratio_point']:.2f} [{r['ratio_ci_lo']:.2f}, {r['ratio_ci_hi']:.2f}]"
        else:
            ratio_str = "—"
        excl = "**yes**" if r["ci_excludes_feldman_band"] else "no"
        md.append(f"| {r['ksco']} | {r['n']:,} | {ws_str} | {r['kosis_ws']:.3f} | {ratio_str} | {excl} |")
    md.append("")
    md.append("## Reading")
    md.append("")
    md.append("Bootstrap CIs entirely below 0.8 (or above 1.25) imply the "
              "Feldman 4/5 violation is not a finite-sample fluke. Buckets "
              "with CIs straddling the band are reported as marginal.")

    (OUT_DIR / "pillar1_bootstrap_cis.md").write_text("\n".join(md), encoding="utf-8")
    print(f"\nWrote {OUT_DIR / 'pillar1_bootstrap_cis.md'}")
    print(f"Wrote {OUT_DIR / 'pillar1_bootstrap_cis.csv'}")
    print(f"\n{n_excl}/{n_total} buckets have CI entirely excluding Feldman 4/5 band.")


if __name__ == "__main__":
    main()
