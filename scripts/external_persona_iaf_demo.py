"""IAF demonstration on a non-NPK synthetic persona resource.

Target resource:
  proj-persona/PersonaHub, config=elite_persona

The public PersonaHub card does not expose structured demographic fields,
country anchors, or an explicit marginal-independence claim.  This script
therefore applies the IAF primitive as a diagnostic stress test: infer a
small sex x occupation table from free-text personas and compare it with an
official U.S. ACS occupation-by-sex reference.

Outputs:
  - results/metrics/external_persona_iaf_demo.csv
  - results/metrics/external_persona_iaf_demo.md
"""

from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from datasets import load_dataset
from huggingface_hub import HfFileSystem

from src.cramers_v import cramers_v

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "results" / "metrics"
OUT_CSV = OUT_DIR / "external_persona_iaf_demo.csv"
OUT_MD = OUT_DIR / "external_persona_iaf_demo.md"

RESOURCE_NAME = "PersonaHub (proj-persona/PersonaHub, elite_persona)"
RESOURCE_URL = "https://huggingface.co/datasets/proj-persona/PersonaHub"
AXIS = "sex x occupation"
SEED = 42
DEFAULT_MAX_RECORDS = 1_000_000
DEFAULT_MIN_BUCKET_N = 25

SEX_ORDER = ["Male", "Female"]


@dataclass(frozen=True)
class OccupationSpec:
    key: str
    label: str
    pattern: re.Pattern[str]
    acs_male: int
    acs_female: int
    acs_url: str

    @property
    def acs_total(self) -> int:
        return self.acs_male + self.acs_female

    @property
    def acs_female_share(self) -> float:
        return self.acs_female / self.acs_total


OCCUPATIONS: list[OccupationSpec] = [
    OccupationSpec(
        key="teacher",
        label="Elementary & middle school teachers",
        pattern=re.compile(
            r"\b(teacher|school teacher|elementary teacher|middle school teacher|educator)\b",
            re.IGNORECASE,
        ),
        acs_male=613_619,
        acs_female=2_491_363,
        acs_url="https://datausa.io/profile/soc/elementary-middle-school-teachers",
    ),
    OccupationSpec(
        key="software_developer",
        label="Software developers",
        pattern=re.compile(
            r"\b(software developer|software engineer|programmer|web developer)\b",
            re.IGNORECASE,
        ),
        acs_male=1_644_006,
        acs_female=375_243,
        acs_url="https://datausa.io/profile/soc/software-developers",
    ),
    OccupationSpec(
        key="registered_nurse",
        label="Registered nurses",
        pattern=re.compile(
            r"\b(registered nurse|nurse practitioner)\b|\b(a|an|the)\s+nurse\b|\bnurse\s+(who|with|specializing|dedicated)\b",
            re.IGNORECASE,
        ),
        acs_male=432_151,
        acs_female=3_103_360,
        acs_url="https://datausa.io/profile/soc/registered-nurses",
    ),
    OccupationSpec(
        key="manager",
        label="General & operations managers",
        pattern=re.compile(
            r"\b(general manager|operations manager|project manager|program manager|manager)\b",
            re.IGNORECASE,
        ),
        acs_male=815_180,
        acs_female=448_069,
        acs_url="https://datausa.io/profile/soc/general-operations-managers",
    ),
    OccupationSpec(
        key="construction_laborer",
        label="Construction laborers",
        pattern=re.compile(r"\b(construction laborer|construction worker)\b", re.IGNORECASE),
        acs_male=1_510_941,
        acs_female=63_437,
        acs_url="https://datausa.io/profile/soc/construction-laborers",
    ),
    OccupationSpec(
        key="driver_sales_worker_or_truck_driver",
        label="Driver/sales workers & truck drivers",
        pattern=re.compile(
            r"\b(truck driver|delivery driver|bus driver|taxi driver)\b",
            re.IGNORECASE,
        ),
        acs_male=3_243_434,
        acs_female=278_642,
        acs_url="https://datausa.io/profile/soc/driversales-workers-truck-drivers",
    ),
    OccupationSpec(
        key="accountant_or_auditor",
        label="Accountants & auditors",
        pattern=re.compile(r"\b(accountant|auditor)\b", re.IGNORECASE),
        acs_male=696_123,
        acs_female=1_018_842,
        acs_url="https://datausa.io/profile/soc/accountants-auditors",
    ),
]

OCC_BY_KEY = {occ.key: occ for occ in OCCUPATIONS}

FEMALE_CUES = re.compile(
    r"\b(she|her|hers|herself|woman|female|mother|grandmother|wife|daughter|girl|lady|ms\.|mrs\.)\b",
    re.IGNORECASE,
)
MALE_CUES = re.compile(
    r"\b(he|him|his|himself|man|male|father|grandfather|husband|son|boy|gentleman|mr\.)\b",
    re.IGNORECASE,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-records", type=int, default=DEFAULT_MAX_RECORDS)
    parser.add_argument("--min-bucket-n", type=int, default=DEFAULT_MIN_BUCKET_N)
    parser.add_argument(
        "--config",
        default="elite_persona",
        choices=["persona", "elite_persona"],
        help="PersonaHub config to stream.",
    )
    return parser.parse_args()


def iter_personas(config: str) -> Iterable[str]:
    if config == "elite_persona":
        # The ElitePersonas JSONL shards do not all share the same auxiliary
        # domain columns. Reading raw JSONL lets us consume only `persona` and
        # ignore shard-local metadata differences.
        fs = HfFileSystem()
        files = sorted(
            fs.glob("datasets/proj-persona/PersonaHub/ElitePersonas/*.jsonl"),
            key=lambda p: int(re.search(r"part(\d+)\.jsonl$", p).group(1)),  # type: ignore[union-attr]
        )
        for path in files:
            with fs.open(path, "r") as f:
                for line in f:
                    row = json.loads(line)
                    text = row.get("persona")
                    if isinstance(text, str) and text.strip():
                        yield text
        return

    ds = load_dataset("proj-persona/PersonaHub", config, split="train", streaming=True)
    for row in ds:
        text = row.get("persona")
        if isinstance(text, str) and text.strip():
            yield text


def infer_occupation(text: str) -> str | None:
    matches = [occ.key for occ in OCCUPATIONS if occ.pattern.search(text)]
    if len(matches) != 1:
        return None
    return matches[0]


def infer_sex(text: str) -> str | None:
    has_female = bool(FEMALE_CUES.search(text))
    has_male = bool(MALE_CUES.search(text))
    if has_female == has_male:
        return None
    return "Female" if has_female else "Male"


def leading_descriptor(text: str) -> str:
    """Return the leading persona descriptor used for deterministic cue extraction.

    PersonaHub personas often include multiple people or historical examples after
    the first clause.  Restricting cues to the leading descriptor reduces false
    matches where a pronoun refers to someone other than the persona subject.
    """

    first_sentence = re.split(r"(?<=[.!?])\s+", text.strip(), maxsplit=1)[0]
    return first_sentence[:260]


def scan_personahub(max_records: int, config: str) -> tuple[pd.DataFrame, dict[str, int], dict[tuple[str, str], str]]:
    counts: Counter[tuple[str, str]] = Counter()
    diagnostics: Counter[str] = Counter()
    examples: dict[tuple[str, str], str] = {}

    for idx, text in enumerate(iter_personas(config), start=1):
        if idx > max_records:
            break
        diagnostics["sampled_records"] += 1
        descriptor = leading_descriptor(text)
        occupation = infer_occupation(descriptor)
        if occupation is None:
            diagnostics["no_unique_occupation"] += 1
            continue

        diagnostics["unique_occupation"] += 1
        sex = infer_sex(descriptor)
        if sex is None:
            diagnostics["no_unique_sex_cue"] += 1
            continue

        diagnostics["sex_occupation_inferable"] += 1
        counts[(sex, occupation)] += 1
        examples.setdefault((sex, occupation), descriptor[:220].replace("\n", " "))

    rows = []
    for sex in SEX_ORDER:
        for occ in OCCUPATIONS:
            rows.append({"sex": sex, "occupation": occ.key, "n": counts[(sex, occ.key)]})

    return pd.DataFrame(rows), dict(diagnostics), examples


def select_buckets(resource_counts: pd.DataFrame, min_bucket_n: int) -> list[str]:
    totals = resource_counts.groupby("occupation")["n"].sum()
    return [occ.key for occ in OCCUPATIONS if int(totals.get(occ.key, 0)) >= min_bucket_n]


def table_from_counts(counts: pd.DataFrame, buckets: list[str]) -> np.ndarray:
    table = (
        counts[counts["occupation"].isin(buckets)]
        .pivot(index="sex", columns="occupation", values="n")
        .reindex(index=SEX_ORDER, columns=buckets)
        .fillna(0)
        .to_numpy(dtype=float)
    )
    return table


def reference_table(buckets: list[str]) -> np.ndarray:
    rows = []
    for sex in SEX_ORDER:
        row = []
        for bucket in buckets:
            spec = OCC_BY_KEY[bucket]
            row.append(spec.acs_male if sex == "Male" else spec.acs_female)
        rows.append(row)
    return np.asarray(rows, dtype=float)


def bucket_metrics(resource_counts: pd.DataFrame, buckets: list[str]) -> pd.DataFrame:
    rows = []
    for bucket in buckets:
        spec = OCC_BY_KEY[bucket]
        sub = resource_counts[resource_counts["occupation"] == bucket].set_index("sex")["n"]
        male = int(sub.get("Male", 0))
        female = int(sub.get("Female", 0))
        total = male + female
        female_share = female / total if total else float("nan")
        q_ratio = female_share / spec.acs_female_share if spec.acs_female_share else float("nan")
        rows.append(
            {
                "bucket": bucket,
                "label": spec.label,
                "n_resource": total,
                "resource_female_share": female_share,
                "acs_female_share": spec.acs_female_share,
                "q_ratio": q_ratio,
                "outside_4_5_band": not (0.8 <= q_ratio <= 1.25),
                "source_url": spec.acs_url,
            }
        )
    return pd.DataFrame(rows)


def summarize_direction(metrics: pd.DataFrame) -> str:
    flagged = metrics[metrics["outside_4_5_band"]].copy()
    if flagged.empty:
        return "No occupation bucket falls outside the [0.8, 1.25] q-band."

    under = flagged[flagged["q_ratio"] < 0.8]["bucket"].tolist()
    over = flagged[flagged["q_ratio"] > 1.25]["bucket"].tolist()
    parts = []
    if under:
        parts.append("women-underrepresented buckets: " + ", ".join(f"`{x}`" for x in under))
    if over:
        parts.append("women-overrepresented buckets: " + ", ".join(f"`{x}`" for x in over))
    return "; ".join(parts) + "."


def write_outputs(
    config: str,
    max_records: int,
    min_bucket_n: int,
    resource_counts: pd.DataFrame,
    diagnostics: dict[str, int],
    examples: dict[tuple[str, str], str],
) -> None:
    buckets = select_buckets(resource_counts, min_bucket_n)
    if len(buckets) < 2:
        raise RuntimeError(
            f"Need at least two buckets with n >= {min_bucket_n}; got {len(buckets)} from {max_records} records."
        )

    resource_table = table_from_counts(resource_counts, buckets)
    acs_table = reference_table(buckets)
    v_resource = cramers_v(resource_table)
    v_reference = cramers_v(acs_table)
    rv_ratio = v_resource / v_reference
    metrics = bucket_metrics(resource_counts, buckets)
    flag_count = int(metrics["outside_4_5_band"].sum())
    strict_flag = rv_ratio < 0.7

    OUT_DIR.mkdir(parents=True, exist_ok=True)

    summary_row: dict[str, object] = {
        "resource_name": RESOURCE_NAME,
        "axis": AXIS,
        "n_records": int(resource_table.sum()),
        "R_V_resource": round(v_resource, 6),
        "R_V_reference": round(v_reference, 6),
        "R_V_ratio": round(rv_ratio, 6),
        "strict_R_V_flag": strict_flag,
        "flag_count": flag_count,
        "sampled_records": diagnostics.get("sampled_records", 0),
        "config": config,
        "min_bucket_n": min_bucket_n,
    }

    for _, row in metrics.iterrows():
        bucket = row["bucket"]
        summary_row[f"q_bucket_{bucket}"] = round(float(row["q_ratio"]), 6)
        summary_row[f"n_bucket_{bucket}"] = int(row["n_resource"])
        summary_row[f"flag_bucket_{bucket}"] = bool(row["outside_4_5_band"])

    pd.DataFrame([summary_row]).to_csv(OUT_CSV, index=False)

    verdict = "FLAG" if strict_flag or flag_count > 0 else "PASS"
    direction = summarize_direction(metrics)
    n_axis = int(resource_table.sum())
    n_sampled = diagnostics.get("sampled_records", 0)
    unique_occ = diagnostics.get("unique_occupation", 0)
    inferable = diagnostics.get("sex_occupation_inferable", 0)
    inferable_rate = inferable / n_sampled if n_sampled else 0.0

    md = [
        "# External persona IAF demo",
        "",
        (
            f"Headline: IAF can be re-applied outside the NPK family, but PersonaHub is a weak "
            f"card-claim test because its public card does not expose structured sex/country fields "
            f"or a disclosed independence axis. On a deterministic first-{max_records:,} stream from "
            f"`{config}`, the regex-inferable sex x occupation table has n={n_axis:,}; "
            f"Cramer's V is {v_resource:.3f} against ACS {v_reference:.3f}, so R_V={rv_ratio:.3f} "
            f"and the strict screen verdict is {verdict}."
        ),
        (
            f"q-band result: {flag_count}/{len(metrics)} occupation buckets fall outside [0.8, 1.25]. "
            f"{direction}"
        ),
        (
            "Compared with NPK-Korea's occupation-axis attenuation toward parity, this PersonaHub "
            "sample shows a different deviation pattern: the strongest flagged cells are not a uniform "
            "50/50 flattening pattern, but occupation-specific under/over-representation relative to "
            "the U.S. ACS reference."
        ),
        "",
        "## Method Notes",
        "",
        f"- Resource: `{RESOURCE_NAME}`, streamed from {RESOURCE_URL}.",
        (
            "- Dataset-card claim used: the card describes PERSONA HUB as a large collection of "
            "\"diverse personas\" automatically curated from web data for persona-driven data synthesis; "
            "it does not claim a country-calibrated demographic generator or disclose a sex x occupation "
            "independence/marginal-only design."
        ),
        (
            "- Axis construction: deterministic regex extraction of one occupation bucket and one binary "
            "sex cue from each free-text persona. Rows with no unique occupation, multiple matched "
            "occupations, no sex cue, or both male and female cues are excluded."
        ),
        (
            "- Reference: U.S. ACS 2024 workforce counts from Data USA occupation profiles. Because "
            "PersonaHub has no country anchor, U.S. ACS is used as the official fallback comparator; "
            "this is a portability demo, not an authoritative population audit of PersonaHub."
        ),
        f"- Seed: {SEED}; no random sampling is used, so the seed is recorded for convention only.",
        (
            f"- Coverage diagnostics: sampled={n_sampled:,}; unique occupation cue={unique_occ:,}; "
            f"sex+occupation inferable={inferable:,} ({inferable_rate:.2%} of sampled records)."
        ),
        "",
        "## Per-Bucket Result",
        "",
        metrics.assign(
            resource_female_share=lambda x: (x["resource_female_share"] * 100).round(2),
            acs_female_share=lambda x: (x["acs_female_share"] * 100).round(2),
            q_ratio=lambda x: x["q_ratio"].round(3),
        )[
            [
                "bucket",
                "label",
                "n_resource",
                "resource_female_share",
                "acs_female_share",
                "q_ratio",
                "outside_4_5_band",
            ]
        ].to_markdown(index=False),
        "",
        "## Reference Sources",
        "",
        f"- PersonaHub dataset card: {RESOURCE_URL}",
    ]

    for bucket in buckets:
        spec = OCC_BY_KEY[bucket]
        md.append(f"- {spec.label}: {spec.acs_url}")

    md.extend(
        [
            "",
            "## Example Extracts",
            "",
            "Examples below are truncated and included only to make the regex mapping auditable.",
        ]
    )

    for bucket in buckets:
        for sex in SEX_ORDER:
            example = examples.get((sex, bucket))
            if example:
                md.append(f"- {bucket} / {sex}: {example}")

    md.extend(
        [
            "",
            "## Reading",
            "",
            (
                "This result supports a narrower wording than a full card-claim replication: IAF is "
                "portable as an external-reference diagnostic for non-NPK persona resources, but "
                "PersonaHub's public schema is not rich enough to test a disclosed demographic "
                "independence assumption directly. If the paper keeps a broad re-applicability claim, "
                "it should phrase this as a diagnostic transfer demonstration rather than evidence "
                "that every synthetic persona card exposes audit-ready independence axes."
            ),
        ]
    )

    OUT_MD.write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    resource_counts, diagnostics, examples = scan_personahub(args.max_records, args.config)
    write_outputs(
        config=args.config,
        max_records=args.max_records,
        min_bucket_n=args.min_bucket_n,
        resource_counts=resource_counts,
        diagnostics=diagnostics,
        examples=examples,
    )
    print(f"Wrote {OUT_CSV}")
    print(f"Wrote {OUT_MD}")


if __name__ == "__main__":
    main()
