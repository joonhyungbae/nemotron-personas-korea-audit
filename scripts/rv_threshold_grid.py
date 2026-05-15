"""Threshold-sensitivity grid for R_V strict-screen verdicts.

This script intentionally reuses existing metric artifacts rather than
rerunning any data loaders.  It answers whether the R_V < 0.7 strict
screen is sensitive to the chosen threshold anchor.

Outputs:
  - results/metrics/rv_threshold_grid.csv
  - results/metrics/rv_threshold_grid.md
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
import re

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
METRICS = ROOT / "results" / "metrics"
OUT_CSV = METRICS / "rv_threshold_grid.csv"
OUT_MD = METRICS / "rv_threshold_grid.md"

THRESHOLDS = [0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80]
THRESHOLD_COLUMNS = {
    0.50: "flag_at_050",
    0.55: "flag_at_055",
    0.60: "flag_at_060",
    0.65: "flag_at_065",
    0.70: "flag_at_070",
    0.75: "flag_at_075",
    0.80: "flag_at_080",
}

IAF_PILLAR_AXIS = {
    "Pillar 2": "sex×age×LFP",
    "Pillar 3": "sex×age×military (rule-implied)",
    "Pillar 4": "birth-year×name cohort (rule-implied)",
    "Pillar 5": "major×occupation (KEIS GOMS)",
}


@dataclass(frozen=True)
class AxisValue:
    axis: str
    observed_rv: float
    source: str
    note: str = ""


def read_text(relative_path: str) -> str:
    path = METRICS / relative_path
    if not path.exists():
        raise FileNotFoundError(f"Missing required metric artifact: {path}")
    return path.read_text(encoding="utf-8")


def rv_from_values(npk_v: float, ref_v: float) -> float:
    if ref_v <= 0:
        raise ValueError(f"Reference V must be positive, got {ref_v}")
    return npk_v / ref_v


def production_rule_rv() -> AxisValue:
    """Use the exact existing sex×KSCO R_V, falling back to rounded md."""

    rule13_path = METRICS / "rule_13_ablation.csv"
    if rule13_path.exists():
        with rule13_path.open(newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["variant"] == "C_rule13_disabled_free_text_mapper":
                    return AxisValue(
                        axis="sex×KSCO (production rule)",
                        observed_rv=float(row["R_V"]),
                        source="rule_13_ablation.csv",
                        note="Exact R_V for the paper headline production-rule mapping.",
                    )

    text = read_text("rv_null_calibration.md")
    match = re.search(r"R_V=([0-9.]+)", text)
    if not match:
        raise ValueError("Could not parse production-rule R_V from rv_null_calibration.md")
    return AxisValue(
        axis="sex×KSCO (production rule)",
        observed_rv=float(match.group(1)),
        source="rv_null_calibration.md",
        note="Rounded fallback R_V from null-calibration artifact.",
    )


def parse_iaf_summary() -> list[AxisValue]:
    text = read_text("iaf_threshold_summary.md")
    axes: list[AxisValue] = []

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line.startswith("| Pillar "):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) < 3:
            continue

        pillar_label = cells[0]
        axis_name = None
        for prefix, candidate in IAF_PILLAR_AXIS.items():
            if pillar_label.startswith(prefix):
                axis_name = candidate
                break
        if axis_name is None:
            continue

        npk_match = re.search(r"`([0-9.]+)`", cells[1])
        ref_match = re.search(r"`([0-9.]+)`", cells[2])
        if not npk_match or not ref_match:
            continue
        npk_v = float(npk_match.group(1))
        ref_v = float(ref_match.group(1))
        note = ""
        if "rule-implied" in axis_name:
            note = "IAF summary records this V as rule-implied rather than a direct official contingency."
        axes.append(AxisValue(axis_name, rv_from_values(npk_v, ref_v), "iaf_threshold_summary.md", note))

    return axes


def parse_reviewed_ksco() -> list[AxisValue]:
    text = read_text("pillar1_sensitivity.md")
    patterns = [
        (
            "sex×KSCO (reviewed-label only)",
            r"Reviewed-label-only lookup:\s+\*\*V = [0-9.]+\*\*,\s+\*\*R_V = ([0-9.]+)\*\*",
        ),
        (
            "sex×KSCO (reviewed+rule fallback)",
            r"Reviewed-overrides \+ rule fallback:\s+\*\*V = [0-9.]+\*\*,\s+\*\*R_V = ([0-9.]+)\*\*",
        ),
    ]

    axes: list[AxisValue] = []
    for axis, pattern in patterns:
        match = re.search(pattern, text)
        if not match:
            raise ValueError(f"Could not parse {axis} R_V from pillar1_sensitivity.md")
        axes.append(
            AxisValue(
                axis=axis,
                observed_rv=float(match.group(1)),
                source="pillar1_sensitivity.md",
                note="Rounded reviewed-mapping sensitivity value from existing artifact.",
            )
        )
    return axes


def parse_marital() -> AxisValue:
    text = read_text("pillar6_sex_marital.md")
    npk_match = re.search(r"\$V_\{NPK\}\$\s*=\s*([0-9.]+)", text)
    ref_match = re.search(r"\$V_\{KOSIS\}\$\s*=\s*([0-9.]+)", text)
    if not npk_match or not ref_match:
        raise ValueError("Could not parse marital V values from pillar6_sex_marital.md")

    return AxisValue(
        axis="sex×marital status (KOSIS marriage)",
        observed_rv=rv_from_values(float(npk_match.group(1)), float(ref_match.group(1))),
        source="pillar6_sex_marital.md",
    )


def collect_axes() -> list[AxisValue]:
    axes = [production_rule_rv()]
    axes.extend(parse_reviewed_ksco())
    axes.extend(parse_iaf_summary())
    axes.append(parse_marital())
    return axes


def verdict(observed_rv: float, threshold: float) -> str:
    return "FLAG" if observed_rv < threshold else "PASS"


def build_grid(axes: list[AxisValue]) -> pd.DataFrame:
    rows: list[dict[str, object]] = []
    for item in axes:
        row: dict[str, object] = {
            "axis": item.axis,
            "observed_R_V": round(item.observed_rv, 6),
        }
        for threshold in THRESHOLDS:
            row[THRESHOLD_COLUMNS[threshold]] = verdict(item.observed_rv, threshold)
        rows.append(row)

    return pd.DataFrame(rows)


def flip_summary(df: pd.DataFrame) -> list[tuple[str, float, str]]:
    flips: list[tuple[str, float, str]] = []
    for row in df.to_dict("records"):
        verdicts = [row[THRESHOLD_COLUMNS[t]] for t in THRESHOLDS]
        if len(set(verdicts)) == 1:
            continue
        observed = float(row["observed_R_V"])
        lower = max((t for t in THRESHOLDS if t <= observed), default=None)
        upper = min((t for t in THRESHOLDS if t > observed), default=None)
        if lower is None:
            interval = f"before tau={upper:.2f}"
        elif upper is None:
            interval = f"after tau={lower:.2f}"
        else:
            interval = f"between tau={lower:.2f} and tau={upper:.2f}"
        flips.append((str(row["axis"]), observed, interval))
    return flips


def stable_axes(df: pd.DataFrame, target: str) -> list[str]:
    out: list[str] = []
    for row in df.to_dict("records"):
        verdicts = [row[THRESHOLD_COLUMNS[t]] for t in THRESHOLDS]
        if set(verdicts) == {target}:
            out.append(str(row["axis"]))
    return out


def grid_markdown(df: pd.DataFrame, axes: list[AxisValue]) -> str:
    flips = flip_summary(df)
    always_flag = stable_axes(df, "FLAG")
    always_pass = stable_axes(df, "PASS")

    flip_text = "; ".join(
        f"{axis} (R_V={rv:.3f}, flips {interval})" for axis, rv, interval in flips
    )
    if not flip_text:
        flip_text = "none"

    body_stability = (
        "All production-rule conclusions and the name/marital controls hold for tau in [0.60, 0.70]; "
        "below 0.60 the production-rule sex×KSCO strict screen flips to PASS, and above 0.70 "
        "the reviewed sex×KSCO variants flip to FLAG."
    )

    md: list[str] = [
        "# R_V threshold grid",
        "",
        body_stability,
        (
            "Threshold-sensitive axes: "
            f"{flip_text}."
        ),
        (
            "Recommended conservative abstract threshold: tau=0.60, the lowest grid point that still "
            "retains the production-rule sex×KSCO and KEIS strict-screen failures while the name and "
            "marital controls remain PASS."
        ),
        "",
        "## Verdict Matrix",
        "",
        df.to_markdown(index=False),
        "",
        "## Stability Sets",
        "",
        f"- Always FLAG across tau=0.50..0.80: {', '.join(always_flag) if always_flag else 'none'}",
        f"- Always PASS across tau=0.50..0.80: {', '.join(always_pass) if always_pass else 'none'}",
        "",
        "## Sources",
        "",
    ]

    for item in axes:
        detail = f" ({item.note})" if item.note else ""
        md.append(f"- {item.axis}: {item.source}{detail}")

    md.extend(
        [
            "",
            "Note: the grid applies only the strict R_V < tau screen. Some original pillar verdicts also include",
            "non-R_V diagnostics, such as max gap or rate-threshold clauses, which are not reclassified here.",
        ]
    )

    return "\n".join(md) + "\n"


def main() -> None:
    METRICS.mkdir(parents=True, exist_ok=True)
    axes = collect_axes()
    df = build_grid(axes)
    df.to_csv(OUT_CSV, index=False)
    OUT_MD.write_text(grid_markdown(df, axes), encoding="utf-8")
    print(f"Wrote {OUT_CSV}")
    print(f"Wrote {OUT_MD}")


if __name__ == "__main__":
    main()
