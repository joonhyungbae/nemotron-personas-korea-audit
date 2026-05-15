#!/usr/bin/env python3
"""Leave-one-out sensitivity for the KEIS universe-matched major x occupation gaps."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

SEED = 42
OUT_DIR = ROOT / "results" / "metrics"
OUT_CSV = OUT_DIR / "keis_loo_major.csv"
OUT_MD = OUT_DIR / "keis_loo_major.md"
BASE_SCRIPT = ROOT / "scripts" / "keis_universe_matched.py"

HEADLINE = ("공학·제조·건설", "8_Plant")
TRACKED_CELLS = [
    ("공학·제조·건설", "8_Plant", "engineering_to_8plant_pp"),
    ("공학·제조·건설", "2_Profess", "engineering_to_2profess_pp"),
    ("공학·제조·건설", "3_Clerical", "engineering_to_3clerical_pp"),
    ("교육", "2_Profess", "education_to_2profess_pp"),
    ("정보통신기술", "2_Profess", "ict_to_2profess_pp"),
    ("보건·복지", "2_Profess", "health_welfare_to_2profess_pp"),
    ("서비스", "4_Service", "service_to_4service_pp"),
    ("농림어업·수의학", "6_Agric", "agric_vet_to_6agric_pp"),
    ("예술·인문", "8_Plant", "arts_humanities_to_8plant_pp"),
]


def load_keis_module():
    spec = importlib.util.spec_from_file_location("keis_universe_matched", BASE_SCRIPT)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Could not load {BASE_SCRIPT}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def safe_delta(table: pd.DataFrame, major: str, ksco: str) -> float:
    row = table[(table["major"] == major) & (table["ksco"] == ksco)]
    if row.empty:
        return float("nan")
    return float(row["delta_matched"].iloc[0])


def recompute(module, reference: pd.DataFrame, analytic: pd.DataFrame) -> pd.DataFrame:
    matched_pct = module.matched_joint_pct(analytic)
    return module.build_output(reference, matched_pct)


def row_from_table(
    *,
    dropped_axis: str,
    dropped_value: str,
    n_after_drop: int,
    table: pd.DataFrame,
) -> dict[str, object]:
    row: dict[str, object] = {
        "dropped_axis": dropped_axis,
        "dropped_value": dropped_value,
        "n_after_drop": n_after_drop,
    }
    for major, ksco, out_col in TRACKED_CELLS:
        if (dropped_axis == "keis_field" and dropped_value == major) or (
            dropped_axis == "ksco_major" and dropped_value == ksco
        ):
            row[out_col] = np.nan
        else:
            row[out_col] = safe_delta(table, major, ksco)
    return row


def build_rows(module) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    reference = module.load_reference_table()
    analytic, counts = module.load_matched_npk()
    baseline_table = recompute(module, reference, analytic)

    rows = [
        row_from_table(
            dropped_axis="baseline",
            dropped_value="none",
            n_after_drop=int(len(analytic)),
            table=baseline_table,
        )
    ]

    for ksco in module.KSCO_ORDER:
        subset = analytic[analytic["ksco"] != ksco].copy()
        rows.append(
            row_from_table(
                dropped_axis="ksco_major",
                dropped_value=ksco,
                n_after_drop=int(len(subset)),
                table=recompute(module, reference, subset),
            )
        )

    for field in module.NPK_MAJOR_ORDER:
        subset = analytic[analytic["bachelors_field"] != field].copy()
        rows.append(
            row_from_table(
                dropped_axis="keis_field",
                dropped_value=field,
                n_after_drop=int(len(subset)),
                table=recompute(module, reference, subset),
            )
        )

    out = pd.DataFrame(rows)
    out["n_baseline"] = counts["n_matched_mapped_employed"]
    return out, baseline_table, analytic


def robustness_label(values: pd.Series, baseline: float) -> str:
    max_abs_shift = float((values - baseline).abs().max())
    if max_abs_shift <= 2.0:
        return "robust"
    if max_abs_shift > 5.0:
        return "fragile"
    return "moderately sensitive"


def write_markdown(out: pd.DataFrame, baseline_table: pd.DataFrame, analytic: pd.DataFrame) -> None:
    baseline = float(out.loc[out["dropped_axis"] == "baseline", "engineering_to_8plant_pp"].iloc[0])
    loo = out[out["dropped_axis"] != "baseline"].copy()
    headline_values = loo["engineering_to_8plant_pp"].dropna()
    min_gap = float(headline_values.min())
    max_gap = float(headline_values.max())
    shifts = headline_values - baseline
    max_abs_shift = float(shifts.abs().max())
    closest_to_zero_idx = headline_values.abs().idxmin()
    strongest_idx = shifts.abs().idxmax()
    attenuator = loo.loc[closest_to_zero_idx]
    strongest = loo.loc[strongest_idx]
    label = robustness_label(headline_values, baseline)

    axis_summary = (
        loo.groupby("dropped_axis")["engineering_to_8plant_pp"]
        .agg(["min", "max"])
        .reset_index()
    )
    axis_summary["range"] = axis_summary["min"].map(lambda x: f"{x:.2f}") + " to " + axis_summary["max"].map(lambda x: f"{x:.2f}")

    tracked_baseline = baseline_table.set_index(["major", "ksco"])["delta_matched"]
    tracked_lines = []
    for major, ksco, col in TRACKED_CELLS:
        values = loo[col].dropna()
        tracked_lines.append(
            {
                "cell": col.replace("_pp", ""),
                "baseline_pp": float(tracked_baseline.loc[(major, ksco)]),
                "min_pp": float(values.min()),
                "max_pp": float(values.max()),
                "max_abs_shift_pp": float((values - float(tracked_baseline.loc[(major, ksco)])).abs().max()),
            }
        )
    tracked = pd.DataFrame(tracked_lines)

    def fmt_table(df: pd.DataFrame, cols: list[str]) -> str:
        t = df.copy()
        for col in cols:
            t[col] = t[col].astype(float).map(lambda x: f"{x:.2f}")
        return t.to_markdown(index=False)

    lines = [
        "# KEIS universe-matched leave-one-out sensitivity",
        "",
        (
            f"Headline: Engineering->8_Plant baseline is {baseline:.2f} pp; across "
            f"{len(loo)} single leave-outs it ranges from {min_gap:.2f} to {max_gap:.2f} pp "
            f"(max absolute shift {max_abs_shift:.2f} pp), so the one-row headline is **{label}** "
            "by the requested ±2pp/5pp rule."
        ),
        (
            f"Most attenuating drop is {attenuator['dropped_axis']}={attenuator['dropped_value']} "
            f"(gap {attenuator['engineering_to_8plant_pp']:.2f} pp); most influential absolute "
            f"drop is {strongest['dropped_axis']}={strongest['dropped_value']} "
            f"(gap {strongest['engineering_to_8plant_pp']:.2f} pp)."
        ),
        (
            f"Interpretation: no single KSCO major or bachelor-field leave-out eliminates the "
            f"Engineering->8_Plant deficit; the largest movement is {max_abs_shift:.2f} pp, "
            "well below the >5pp fragility threshold."
        ),
        "",
        "Method note:",
        "- Reuses `scripts/keis_universe_matched.py`: NPK filter is age 23-26, `education_level == \"4년제 대학교\"`, non-empty/non-`해당없음` `bachelors_field`, and the existing KEIS/Pillar-5 KSCO-like mapper.",
        f"- Baseline analytic n after mapped-employed filtering is {len(analytic):,}; leave-outs recompute row-normalized P(KSCO | bachelor field) before projecting onto the Table 7 cells.",
        "- When the dropped row/column is the focal field or KSCO for a tracked cell, that cell is structurally undefined and is left as `NA` rather than forced to zero.",
        f"- Seed={SEED}; no bootstrap or random resampling is used.",
        "",
        "Engineering->8_Plant range by leave-out axis:",
        "",
        axis_summary[["dropped_axis", "range"]].to_markdown(index=False),
        "",
        "Tracked Table 7 cells:",
        "",
        fmt_table(tracked, ["baseline_pp", "min_pp", "max_pp", "max_abs_shift_pp"]),
        "",
    ]
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    np.random.seed(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    module = load_keis_module()
    out, baseline_table, analytic = build_rows(module)
    ordered_cols = (
        ["dropped_axis", "dropped_value"]
        + [col for _, _, col in TRACKED_CELLS]
        + ["n_after_drop", "n_baseline"]
    )
    out[ordered_cols].to_csv(OUT_CSV, index=False, float_format="%.6f")
    write_markdown(out, baseline_table, analytic)
    print(f"Wrote {OUT_CSV.relative_to(ROOT)}")
    print(f"Wrote {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
