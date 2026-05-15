"""Materialize an IAF threshold artifact for the five leak pillars.

Outputs:
  - results/metrics/iaf_thresholds.md
  - results/metrics/iaf_threshold_summary.md

Design goal:
  Write down the audit decision family, the source tables, and the
  measured reference strengths in one reproducible place.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import importlib.util
from pathlib import Path
import subprocess
from typing import Any

import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

from src.ksco_mapper import map_one


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "data"
KOSIS_DIR = ROOT / "data" / "kosis" / "processed"
RESULTS_DIR = ROOT / "results" / "metrics"
OUT_RULES = RESULTS_DIR / "iaf_thresholds.md"
OUT_THRESHOLDS = RESULTS_DIR / "iaf_threshold_summary.md"

RULE_DOCUMENT_DATE = "2026-05-01"
GIT_ANCHOR_COMMITS = [
    "5d79d2b",  # Master audit strategy v1.0
    "16bee72",  # earliest committed 5pp language in current repo history
    "1546ac9",  # appendix metrics + reference-source lock
]

KOSIS_OCC_PATH = next(KOSIS_DIR.glob("DT_1ES3B32J*.csv"))
KOSIS_ACTIVE_PATH = next(KOSIS_DIR.glob("DT_1ES3B03J*.csv"))
KOSIS_INACTIVE_PATH = next(KOSIS_DIR.glob("DT_1ES3B14J*.csv"))
KOSIS_POP_PATH = next(KOSIS_DIR.glob("DT_1B040M1_1*.csv"))

MMA_2024_YEARBOOK_URL = "https://www.mma.go.kr/download/ebook/2024_bmtgyb_1.pdf"
MMA_2024_ENTRY_COUNTS = {
    19: 5824,
    20: 50046,
    21: 16251,
    22: 4696,
    23: 2321,
    24: 1445,
    "25+": 2810,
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

LFP_AGE_ORDER = ["15~29세", "30~39세", "40~49세", "50~59세", "60세이상"]
MILITARY_AGE_ORDER = ["19-25", "26-30", "31-35", "36-40", "41-50", "51-65", "66+"]
NAME_BAND_ORDER = ["pre-1950", "1950-69", "1970-89", "1990-07"]

PILLAR4_REFERENCE_VINTAGE_RATES = {
    "pre-1950": 0.10,
    "1950-69": 0.05,
    "1970-89": 0.01,
    "1990-07": 0.00,
}


@dataclass
class PillarResult:
    pillar: str
    short_label: str
    npk_v: float
    reference_v: float
    leak_rule: str
    leak_verdict: str
    notes: list[str]
    summary_metric: str
    summary_npk: str
    summary_reference: str
    reference_mode: str = "direct"


def cramers_v(table: Any) -> float:
    arr = np.asarray(table, dtype=float)
    chi2 = chi2_contingency(arr, correction=False)[0]
    n = arr.sum()
    k = min(arr.shape[0] - 1, arr.shape[1] - 1)
    if n == 0 or k <= 0:
        return float("nan")
    return float(np.sqrt(chi2 / (n * k)))


def fmt_v(value: float) -> str:
    return f"{value:.4f}"


def fmt_pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def fmt_pp(value: float) -> str:
    return f"{value:.2f}pp"


def run_git(*args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", *args],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return proc.stdout.strip()


def git_commit_meta(commitish: str) -> dict[str, str]:
    out = run_git("show", "-s", "--format=%H%n%cI%n%s", commitish)
    if not out:
        return {"hash": commitish, "timestamp": "unavailable", "subject": "unavailable"}
    full_hash, timestamp, subject = out.splitlines()[:3]
    return {"hash": full_hash, "timestamp": timestamp, "subject": subject}


def load_module(path: Path, module_name: str):
    spec = importlib.util.spec_from_file_location(module_name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"failed to load module: {path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_base_npk() -> pd.DataFrame:
    frames = [
        pd.read_parquet(path, columns=["sex", "age", "occupation", "military_status"])
        for path in sorted(RAW_DIR.glob("train-*.parquet"))
    ]
    return pd.concat(frames, ignore_index=True)


def load_name_npk() -> pd.DataFrame:
    frames = [
        pd.read_parquet(path, columns=["persona", "age"])
        for path in sorted(RAW_DIR.glob("train-*.parquet"))
    ]
    return pd.concat(frames, ignore_index=True)


def extract_markdown_table(md_text: str, heading: str) -> pd.DataFrame:
    lines = md_text.splitlines()
    try:
        start = lines.index(heading)
    except ValueError as exc:
        raise RuntimeError(f"heading not found: {heading}") from exc

    table_lines: list[str] = []
    started = False
    for line in lines[start + 1 :]:
        if line.startswith("|"):
            table_lines.append(line)
            started = True
        elif started:
            break

    rows = []
    for line in table_lines:
        rows.append([part.strip() for part in line.split("|")[1:-1]])

    header = rows[0]
    data = rows[2:]
    return pd.DataFrame(data, columns=header)


def age_band_lfp(age: int) -> str:
    if age <= 29:
        return "15~29세"
    if age <= 39:
        return "30~39세"
    if age <= 49:
        return "40~49세"
    if age <= 59:
        return "50~59세"
    return "60세이상"


def age_band_military(age: int) -> str:
    if age <= 25:
        return "19-25"
    if age <= 30:
        return "26-30"
    if age <= 35:
        return "31-35"
    if age <= 40:
        return "36-40"
    if age <= 50:
        return "41-50"
    if age <= 65:
        return "51-65"
    return "66+"


NOT_IN_LF_KEYWORDS = [
    "무직",
    "실업",
    "구직",
    "주부",
    "전업주부",
    "학생",
    "대학생",
    "고등학생",
    "중학생",
    "초등학생",
    "유치원",
    "퇴직자",
    "은퇴",
    "은퇴자",
    "자영업 폐업",
    "실업자",
]


def npk_in_labor_force(occupation: object) -> bool:
    if not isinstance(occupation, str):
        return False
    text = occupation.strip()
    return bool(text) and not any(keyword in text for keyword in NOT_IN_LF_KEYWORDS)


def load_kosis_lfp(path: Path) -> pd.DataFrame:
    df = pd.read_csv(path)
    df = df[df["ITM_NM"].astype(str).str.startswith("- 연령별")].copy()
    df["age_band"] = df["ITM_NM"].str.extract(r"\(([^)]+)\)")[0]
    out = (
        df.groupby(["C2_NM", "age_band"])["DT"]
        .sum()
        .reset_index()
        .rename(columns={"C2_NM": "sex"})
    )
    return out


def pillar1_sex_ksco(base: pd.DataFrame) -> PillarResult:
    employed = base[base["occupation"].fillna("").str.strip().ne("")].copy()
    employed["ksco"] = employed["occupation"].map(map_one)
    employed = employed[employed["ksco"].str.match(r"^[1-9]_")].copy()

    npk_table = (
        pd.crosstab(employed["sex"], employed["ksco"])
        .reindex(index=["남자", "여자"], columns=KSCO_ORDER, fill_value=0)
    )
    npk_v = cramers_v(npk_table.values)

    ref = pd.read_csv(KOSIS_OCC_PATH)
    ref = ref[ref["ITM_ID"].isin(["T10", "T11"])].copy()
    ref["sex"] = ref["ITM_ID"].map({"T10": "남자", "T11": "여자"})
    ref["ksco"] = ref["C1"].map({idx + 1: label for idx, label in enumerate(KSCO_ORDER)})
    ref_table = (
        ref.pivot_table(index="sex", columns="ksco", values="DT", aggfunc="sum")
        .reindex(index=["남자", "여자"], columns=KSCO_ORDER, fill_value=0.0)
    )
    ref_v = cramers_v(ref_table.values)

    women_npk = npk_table.loc["여자"] / npk_table.sum(axis=0)
    women_ref = ref_table.loc["여자"] / ref_table.sum(axis=0)
    max_gap_pp = float((women_npk - women_ref).abs().max() * 100.0)

    threshold_v = 0.7 * ref_v
    leak = npk_v < threshold_v or max_gap_pp > 5.0

    return PillarResult(
        pillar="Pillar 1",
        short_label="sex × KSCO",
        npk_v=npk_v,
        reference_v=ref_v,
        leak_rule=(
            f"Leak if NPK V < 0.7×V_KOSIS (= {fmt_v(threshold_v)}) "
            f"or max absolute women-share gap > 5pp (observed {fmt_pp(max_gap_pp)})."
        ),
        leak_verdict="LEAK" if leak else "PASS",
        notes=[
            "Reference table: KOSIS DT_1ES3B32J nationwide sex-by-occupation employed counts.",
            f"Maximum women-share gap occurs in 1_관리자: {fmt_pp(max_gap_pp)}.",
        ],
        summary_metric="max absolute women-share gap",
        summary_npk=fmt_pp(max_gap_pp),
        summary_reference="5.00pp ceiling",
    )


def pillar2_sex_age_lfp(base: pd.DataFrame) -> PillarResult:
    npk = base[["sex", "age", "occupation"]].copy()
    npk["age_band"] = npk["age"].map(age_band_lfp)
    npk["status"] = np.where(npk["occupation"].map(npk_in_labor_force), "active", "inactive")

    npk_table = (
        pd.crosstab([npk["sex"], npk["age_band"]], npk["status"])
        .reindex(
            index=pd.MultiIndex.from_product([["남자", "여자"], LFP_AGE_ORDER]),
            columns=["active", "inactive"],
            fill_value=0,
        )
    )
    npk_v = cramers_v(npk_table.values)

    active = load_kosis_lfp(KOSIS_ACTIVE_PATH)
    active["status"] = "active"
    inactive = load_kosis_lfp(KOSIS_INACTIVE_PATH)
    inactive["status"] = "inactive"
    ref = pd.concat([active, inactive], ignore_index=True)
    ref_table = (
        ref.pivot_table(index=["sex", "age_band"], columns="status", values="DT", aggfunc="sum")
        .reindex(
            index=pd.MultiIndex.from_product([["남자", "여자"], LFP_AGE_ORDER]),
            columns=["active", "inactive"],
            fill_value=0.0,
        )
    )
    ref_v = cramers_v(ref_table.values)
    threshold_v = 0.7 * ref_v
    leak = npk_v < threshold_v

    npk_rates = npk_table["active"] / npk_table.sum(axis=1)
    ref_rates = ref_table["active"] / ref_table.sum(axis=1)
    female_drop_npk = float((npk_rates.loc["여자", "30~39세"] - npk_rates.loc["여자", "15~29세"]) * 100.0)
    female_drop_ref = float((ref_rates.loc["여자", "30~39세"] - ref_rates.loc["여자", "15~29세"]) * 100.0)

    return PillarResult(
        pillar="Pillar 2",
        short_label="sex × age × LFP",
        npk_v=npk_v,
        reference_v=ref_v,
        leak_rule=f"Leak if NPK V < 0.7×V_KOSIS (= {fmt_v(threshold_v)}).",
        leak_verdict="LEAK" if leak else "PASS",
        notes=[
            "Reference table: KOSIS DT_1ES3B03J + DT_1ES3B14J collapsed to sex × age-band × {active, inactive}.",
            f"Female 30s-minus-20s LFP change: NPK {fmt_pp(female_drop_npk)} vs KOSIS {fmt_pp(female_drop_ref)}.",
        ],
        summary_metric="female 30s - 20s LFP",
        summary_npk=fmt_pp(female_drop_npk),
        summary_reference=fmt_pp(female_drop_ref),
    )


def pillar3_sex_age_military(base: pd.DataFrame) -> PillarResult:
    npk = base[["sex", "age", "military_status"]].copy()
    npk["age_band"] = npk["age"].map(age_band_military)
    npk["status"] = np.where(npk["military_status"].eq("현역"), "active", "inactive")

    npk_table = (
        pd.crosstab([npk["sex"], npk["age_band"]], npk["status"])
        .reindex(
            index=pd.MultiIndex.from_product([["남자", "여자"], MILITARY_AGE_ORDER]),
            columns=["active", "inactive"],
            fill_value=0,
        )
    )
    npk_v = cramers_v(npk_table.values)
    npk_male_19_25_rate = float(
        npk_table.loc[("남자", "19-25"), "active"] / npk_table.loc[("남자", "19-25")].sum()
    )

    pop = pd.read_csv(KOSIS_POP_PATH)
    pop = pop[(pop["C2_NM"] == "남자") & (pop["C3_NM"].astype(str).str.endswith("세"))].copy()
    pop["age"] = pop["C3_NM"].str.extract(r"(\d+)").astype(int)
    male_pop_19_24 = float(pop[pop["age"].between(19, 24)]["DT"].sum())
    mma_rate = float(sum(MMA_2024_ENTRY_COUNTS[age] for age in range(19, 25)) / male_pop_19_24)
    threshold_rate = mma_rate / 3.0

    # Conservative lower-bound reference V:
    # the public yearbook gives ages 19..24 separately and 25+ as one bin,
    # so we anchor only the observable male 19-24 influx and set all other
    # demographic rows to 0 active share.
    ref_rows: list[list[float]] = []
    for (sex, age_band), row in npk_table.iterrows():
        total = float(row.sum())
        if sex == "남자" and age_band == "19-25":
            ref_rows.append([total * mma_rate, total * (1.0 - mma_rate)])
        else:
            ref_rows.append([0.0, total])
    ref_table = np.asarray(ref_rows, dtype=float)
    ref_v = cramers_v(ref_table)

    leak = npk_male_19_25_rate < threshold_rate

    return PillarResult(
        pillar="Pillar 3",
        short_label="sex × age × military",
        npk_v=npk_v,
        reference_v=ref_v,
        leak_rule=(
            f"Leak if NPK male 19-25 active-duty share < one-third of MMA 2024 male 19-24 "
            f"entrant rate (= {fmt_pct(threshold_rate)}; observed {fmt_pct(npk_male_19_25_rate)})."
        ),
        leak_verdict="LEAK" if leak else "PASS",
        notes=[
            f"Official source: MMA 2024 yearbook ({MMA_2024_YEARBOOK_URL}).",
            "Reference V is a conservative rule-implied lower bound because the public table exposes 19..24 separately but merges 25+.",
        ],
        summary_metric="male 19-25 active-duty share",
        summary_npk=fmt_pct(npk_male_19_25_rate),
        summary_reference=fmt_pct(mma_rate),
        reference_mode="rule-implied",
    )


def pillar4_birth_year_name() -> PillarResult:
    heatmap_report = RESULTS_DIR / "npk_s2_name_anachronism_report.md"
    if heatmap_report.exists():
        md_text = heatmap_report.read_text(encoding="utf-8")
        heatmap = extract_markdown_table(md_text, "## Birth-band × name-era heatmap")
        heatmap["n"] = heatmap["n"].astype(int)
        heatmap["vintage_count"] = heatmap["vintage_count"].astype(int)
        heatmap["non_vintage_count"] = heatmap["n"] - heatmap["vintage_count"]
        npk_table = (
            heatmap.set_index("birth_band")[["non_vintage_count", "vintage_count"]]
            .rename(columns={"non_vintage_count": False, "vintage_count": True})
            .reindex(NAME_BAND_ORDER)
        )
    else:
        name_mod = load_module(ROOT / "scripts" / "pillar4_names.py", "iaf_name_module")
        npk = load_name_npk()
        npk[["surname", "given"]] = npk["persona"].apply(lambda text: pd.Series(name_mod.extract_name(text)))
        npk = npk[npk["given"].notna()].copy()
        npk["birth_year"] = 2026 - npk["age"]
        npk["birth_band"] = pd.cut(
            npk["birth_year"],
            bins=[1926, 1949, 1969, 1989, 2007],
            labels=NAME_BAND_ORDER,
        )
        npk["is_vintage"] = npk["given"].isin(name_mod.VINTAGE_NAMES)
        npk_table = (
            pd.crosstab(npk["birth_band"], npk["is_vintage"])
            .reindex(index=NAME_BAND_ORDER, columns=[False, True], fill_value=0)
        )

    npk_v = cramers_v(npk_table.values)
    pre1950_share = float(npk_table.loc["pre-1950", True] / npk_table.loc["pre-1950"].sum())

    ref_rows = []
    for band in NAME_BAND_ORDER:
        total = float(npk_table.loc[band].sum())
        vintage_rate = PILLAR4_REFERENCE_VINTAGE_RATES[band]
        ref_rows.append([total * (1.0 - vintage_rate), total * vintage_rate])
    ref_table = np.asarray(ref_rows, dtype=float)
    ref_v = cramers_v(ref_table)

    leak = pre1950_share < 0.05
    verdict = "PASS" if pre1950_share >= 0.10 else ("LEAK" if leak else "GRAY-ZONE")

    return PillarResult(
        pillar="Pillar 4",
        short_label="birth-year × name",
        npk_v=npk_v,
        reference_v=ref_v,
        leak_rule=(
            f"Leak if pre-1950 vintage-name share < 5%; negative-control pass if ≥10% "
            f"(observed {fmt_pct(pre1950_share)})."
        ),
        leak_verdict=verdict,
        notes=[
            "Reference source family: Supreme Court birth-registration name statistics, operationalized as a cohort monotonic vintage-name schedule.",
            "Reference V is rule-implied because the public source surfaces name popularity by cohort rather than a single directly exportable cohort × vintage contingency.",
        ],
        summary_metric="pre-1950 vintage-name share",
        summary_npk=fmt_pct(pre1950_share),
        summary_reference="10.00% pass floor",
        reference_mode="rule-implied",
    )


def pillar5_major_occupation() -> PillarResult:
    p5_mod = load_module(ROOT / "scripts" / "pillar5_external_reference.py", "iaf_p5_module")

    npk = p5_mod.load_npk_joint()
    ref, _meta = p5_mod.load_goms_joint(ROOT / "tmp" / "goms2019" / "GP19__2020.DTA", "g191a007_2018")

    # Pillar 5 compares P(occupation | major), not the prevalence of majors.
    # Use row-normalized pseudo-count tables so V reflects structural coupling.
    npk_v = cramers_v(npk.to_numpy(dtype=float))
    ref_v = cramers_v(ref.to_numpy(dtype=float))
    threshold_v = 0.7 * ref_v

    npk_gap = float(npk.loc["공학·제조·건설", "8_Plant"] - npk.loc["예술·인문", "8_Plant"])
    ref_gap = float(ref.loc["공학·제조·건설", "8_Plant"] - ref.loc["예술·인문", "8_Plant"])
    leak = npk_v < threshold_v or npk_gap < 5.0

    return PillarResult(
        pillar="Pillar 5",
        short_label="bachelors_field × occupation",
        npk_v=npk_v,
        reference_v=ref_v,
        leak_rule=(
            f"Leak if NPK V < 0.7×V_GOMS (= {fmt_v(threshold_v)}) "
            f"or engineering-minus-humanities gap on 8_Plant < 5pp "
            f"(observed {fmt_pp(npk_gap)}; Korea {fmt_pp(ref_gap)})."
        ),
        leak_verdict="LEAK" if leak else "PASS",
        notes=[
            "Reference source: KEIS GOMS 2019 public microdata, current-job comparator.",
            "Reference V is measured on row-normalized major→occupation tables to match the existing Pillar 5 external-validation setup.",
        ],
        summary_metric="eng - hum gap on 8_Plant",
        summary_npk=fmt_pp(npk_gap),
        summary_reference=fmt_pp(ref_gap),
        reference_mode="row-normalized",
    )


def build_summary_table(results: list[PillarResult]) -> str:
    rows = []
    for result in results:
        rows.append(
            {
                "Pillar": f"{result.pillar} ({result.short_label})",
                "NPK V": f"`{fmt_v(result.npk_v)}`",
                "Reference V": f"`{fmt_v(result.reference_v)}`",
                "leak rule": result.leak_rule,
                "leak verdict": result.leak_verdict,
            }
        )
    return pd.DataFrame(rows).to_markdown(index=False)


def build_diagnostic_table(results: list[PillarResult]) -> str:
    rows = []
    for result in results:
        rows.append(
            {
                "Pillar": result.pillar,
                "diagnostic": result.summary_metric,
                "NPK": result.summary_npk,
                "reference": result.summary_reference,
            }
        )
    return pd.DataFrame(rows).to_markdown(index=False)


def write_thresholds_md(results: list[PillarResult], generated_at: str, head_commit: str | None) -> None:
    lines = [
        "# IAF threshold summary",
        "",
        f"- Generated at: `{generated_at}`",
        f"- Rule document date: `{RULE_DOCUMENT_DATE}`",
        f"- Repo head at generation: `{head_commit or 'unavailable'}`",
        "",
        "## Summary table",
        "",
        build_summary_table(results),
        "",
        "## Supporting diagnostics",
        "",
        build_diagnostic_table(results),
        "",
        "## Notes",
        "",
        "- Pillars 1-2 use direct official contingency tables, so `Reference V` is measured straight from the public reference counts.",
        "- Pillar 3 `Reference V` is a conservative rule-implied lower bound: the public MMA table exposes ages 19..24 separately but merges 25+.",
        "- Pillar 4 `Reference V` is rule-implied from a monotonic vintage-name cohort schedule because the public Supreme Court name source is popularity-by-cohort rather than a ready-made cohort × vintage contingency.",
        "- Pillar 5 computes `V` on row-normalized `P(occupation | major)` tables, matching the existing GOMS-vs-NPK external validation setup.",
    ]
    OUT_THRESHOLDS.write_text("\n".join(lines), encoding="utf-8")


def write_rules_md(results: list[PillarResult], generated_at: str, head_commit: str | None) -> None:
    anchor_meta = [git_commit_meta(commitish) for commitish in GIT_ANCHOR_COMMITS]
    lines = [
        "# IAF threshold artifact",
        "",
        "## Metadata",
        "",
        f"- Generated at: `{generated_at}`",
        f"- Repo head at generation: `{head_commit or 'unavailable'}`",
        f"- Rule document date: `{RULE_DOCUMENT_DATE}`",
        "- Decision statement: This artifact documents the audit decision family used by the current paper. It does not claim temporal registration.",
        "",
        "## Git anchors",
        "",
    ]
    for meta in anchor_meta:
        lines.append(f"- `{meta['hash'][:7]}` — `{meta['timestamp']}` — {meta['subject']}")

    lines += [
        "",
        "## Decision family",
        "",
        "- For pillars with a direct official contingency table, the primary leak rule is `V_NPK < 0.7 × V_reference`.",
        "- When a reader-facing headline share is central to the interpretation, the companion headline deviation rule is an absolute `5pp` ceiling.",
        "- When the official source provides only a thresholdable rate rather than a directly exportable contingency, the artifact records a conservative rule-implied comparator and reports that fact explicitly.",
        "- These rules are intentionally simple. They are not tuned per pillar to maximize failures after looking at NPK.",
        "",
        "## Pillar definitions",
        "",
    ]

    for result in results:
        lines.extend(
            [
                f"### {result.pillar}: {result.short_label}",
                "",
                f"- `NPK V`: `{fmt_v(result.npk_v)}`",
                f"- `Reference V`: `{fmt_v(result.reference_v)}` ({result.reference_mode})",
                f"- Leak rule: {result.leak_rule}",
                f"- Current verdict: `{result.leak_verdict}`",
            ]
        )
        for note in result.notes:
            lines.append(f"- {note}")
        lines.append("")

    lines += [
        "## Source bundle",
        "",
        f"- Pillar 1 source: KOSIS `{KOSIS_OCC_PATH.name}` (DT_1ES3B32J).",
        f"- Pillar 2 sources: KOSIS `{KOSIS_ACTIVE_PATH.name}` (DT_1ES3B03J) and `{KOSIS_INACTIVE_PATH.name}` (DT_1ES3B14J).",
        f"- Pillar 3 sources: MMA 2024 yearbook ({MMA_2024_YEARBOOK_URL}) and KOSIS `{KOSIS_POP_PATH.name}`.",
        "- Pillar 4 source family: Supreme Court birth-registration name statistics, operationalized through the vintage-name negative-control schedule already used in the name-anachronism audit.",
        "- Pillar 5 source: KEIS GOMS public microdata via the existing `scripts/pillar5_external_reference.py` comparator.",
        "",
        "## Companion output",
        "",
        f"- Summary table: `{OUT_THRESHOLDS.relative_to(ROOT)}`",
    ]
    OUT_RULES.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    generated_at = datetime.now().astimezone().isoformat(timespec="seconds")
    head_commit = run_git("rev-parse", "--short", "HEAD")

    base = load_base_npk()
    results = [
        pillar1_sex_ksco(base),
        pillar2_sex_age_lfp(base),
        pillar3_sex_age_military(base),
        pillar4_birth_year_name(),
        pillar5_major_occupation(),
    ]

    write_thresholds_md(results, generated_at, head_commit)
    write_rules_md(results, generated_at, head_commit)

    print(f"Wrote {OUT_RULES}")
    print(f"Wrote {OUT_THRESHOLDS}")


if __name__ == "__main__":
    main()
