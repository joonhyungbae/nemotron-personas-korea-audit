"""KOSIS reference release sensitivity for Pillar 1.

The NVIDIA Nemotron-Personas-Korea announcement says population
grounding draws on "KOSIS 2020-2026 releases" without specifying which
half-year release was actually consumed. This script re-runs the
Pillar 1 (sex x KSCO) leak verdict against the latest three available
half-year releases of KOSIS DT_1ES3B32J (occupation x sex employed
persons) to quantify whether the headline 6/9 leak count is robust to
KOSIS reference vintage.

Inputs:
  data/kosis/processed/DT_1ES3B32J__prdSe-H__YYYYMM-YYYYMM__leaf__no_total.csv
  results/metrics/korea_npk_vs_kosis_lfp.csv      (NPK women_share by KSCO)

Outputs:
  results/metrics/pillar1_kosis_vintage_sensitivity.csv
  results/metrics/pillar1_kosis_vintage_sensitivity.md
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
KOSIS_DIR = ROOT / "data" / "kosis" / "processed"
NPK_CSV = ROOT / "results" / "metrics" / "korea_npk_vs_kosis_lfp.csv"
OUT_DIR = ROOT / "results" / "metrics"

VINTAGES = ["202302", "202402", "202502"]
VINTAGE_LABEL = {"202302": "2023 H2", "202402": "2024 H2", "202502": "2025 H2"}

KSCO_LABELS = {
    1: "1_관리자", 2: "2_전문가", 3: "3_사무", 4: "4_서비스",
    5: "5_판매", 6: "6_농림어업", 7: "7_기능원", 8: "8_장치조작",
    9: "9_단순노무",
}

PP_THRESHOLD = 0.07
RATIO_BAND = (0.80, 1.25)


def kosis_women_share(period: str) -> pd.DataFrame:
    path = KOSIS_DIR / f"DT_1ES3B32J__prdSe-H__{period}-{period}__leaf__no_total.csv"
    raw = pd.read_csv(path)
    raw["DT"] = pd.to_numeric(raw["DT"], errors="coerce")
    male = raw[raw["ITM_ID"] == "T10"][["C1", "DT"]].rename(columns={"DT": "male"})
    female = raw[raw["ITM_ID"] == "T11"][["C1", "DT"]].rename(columns={"DT": "female"})
    df = male.merge(female, on="C1")
    df["C1"] = df["C1"].astype(int)
    df["women_share"] = df["female"] / (df["male"] + df["female"])
    df["ksco"] = df["C1"].map(KSCO_LABELS)
    return df.sort_values("C1").reset_index(drop=True)


def verdict(npk: float, kosis: float) -> str:
    if kosis == 0:
        return "n/a"
    ratio = npk / kosis
    delta = npk - kosis
    if not (RATIO_BAND[0] <= ratio <= RATIO_BAND[1]):
        return "FAIL"
    if abs(delta) > PP_THRESHOLD:
        return "FAIL"
    return "PASS"


def main() -> None:
    npk = pd.read_csv(NPK_CSV)
    npk = npk[npk["ksco_major"].isin(KSCO_LABELS.values())].set_index("ksco_major")

    rows = []
    summary = {}
    for period in VINTAGES:
        kref = kosis_women_share(period).set_index("ksco")
        fails = 0
        for ksco in KSCO_LABELS.values():
            if ksco not in npk.index or ksco not in kref.index:
                continue
            npk_w = float(npk.loc[ksco, "npk_women_share"])
            kosis_w = float(kref.loc[ksco, "women_share"])
            v = verdict(npk_w, kosis_w)
            if v == "FAIL":
                fails += 1
            rows.append({
                "kosis_release": VINTAGE_LABEL[period],
                "ksco_bucket": ksco,
                "npk_women_share": round(npk_w, 4),
                "kosis_women_share": round(kosis_w, 4),
                "delta_pp": round((npk_w - kosis_w) * 100, 2),
                "ratio": round(npk_w / kosis_w, 3) if kosis_w > 0 else None,
                "verdict": v,
            })
        summary[period] = fails

    df = pd.DataFrame(rows)
    df.to_csv(OUT_DIR / "pillar1_kosis_vintage_sensitivity.csv", index=False)

    md = []
    md.append("# Pillar 1 sensitivity to KOSIS reference release vintage")
    md.append("")
    md.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    md.append("")
    md.append("Re-runs the Pillar 1 sex x KSCO leak verdict (Feldman 4/5 ratio "
              "band [0.80, 1.25] OR |Δpp| > 7) against three half-year releases "
              "of KOSIS DT_1ES3B32J. Holds NPK side fixed (the published "
              "1M-record NPK is invariant to KOSIS choice).")
    md.append("")
    md.append("## Headline FAIL counts by release")
    md.append("")
    md.append("| KOSIS release | FAIL buckets / 9 |")
    md.append("|---|---|")
    for p in VINTAGES:
        md.append(f"| {VINTAGE_LABEL[p]} | {summary[p]} / 9 |")
    md.append("")

    consistent = len(set(summary.values())) == 1
    md.append(f"**Verdict robustness**: " + (
        f"All three releases yield the same FAIL count "
        f"({summary[VINTAGES[0]]}/9). The Pillar 1 leak conclusion is "
        f"robust to KOSIS release vintage across the 2023-2025 window."
        if consistent else
        f"FAIL counts differ across releases (range "
        f"{min(summary.values())}-{max(summary.values())} / 9). "
        f"Headline conclusion drift is {max(summary.values()) - min(summary.values())} bucket(s)."
    ))
    md.append("")
    md.append("## Per-release per-bucket detail")
    md.append("")
    md.append("| Release | KSCO | NPK % | KOSIS % | Δpp | ratio | verdict |")
    md.append("|---|---|---|---|---|---|---|")
    for r in rows:
        md.append(
            f"| {r['kosis_release']} | {r['ksco_bucket']} | "
            f"{r['npk_women_share']*100:.1f} | {r['kosis_women_share']*100:.1f} | "
            f"{r['delta_pp']:+.1f} | "
            f"{r['ratio']:.2f}x | "
            f"{'**' + r['verdict'] + '**' if r['verdict'] == 'FAIL' else r['verdict']} |"
        )

    (OUT_DIR / "pillar1_kosis_vintage_sensitivity.md").write_text(
        "\n".join(md), encoding="utf-8"
    )

    print("KOSIS vintage sensitivity:")
    for p in VINTAGES:
        print(f"  {VINTAGE_LABEL[p]}: {summary[p]}/9 FAIL")


if __name__ == "__main__":
    main()
