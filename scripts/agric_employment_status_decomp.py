"""Document feasibility of the agriculture employment-status decomposition.

The requested target is the 6_Agriculture NPK--KOSIS women-share gap split by
employment status. That requires a KOSIS aggregate with all three dimensions:
sex, occupation, and employment status. The requested DT_1ES4B05 table is not
retrievable through the current KOSIS API/statHtml path, and the fallback
DT_1DA7102 is a sex-by-age unemployment-rate table.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
METADATA_DIR = REPO_ROOT / "data" / "kosis" / "raw" / "metadata"
METRICS_DIR = REPO_ROOT / "results" / "metrics"
OUT_CSV = METRICS_DIR / "agric_employment_status_decomp.csv"
OUT_MD = METRICS_DIR / "agric_employment_status_decomp.md"
TARGET_CSV = METRICS_DIR / "korea_npk_vs_kosis_lfp.csv"


def read_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def table_summary(tbl_id: str) -> dict[str, Any] | None:
    return read_json(METADATA_DIR / f"{tbl_id}__metadata_summary.json")


def target_agriculture_gap() -> tuple[float, float, float]:
    with TARGET_CSV.open(newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["ksco_major"] == "6_농림어업":
                npk = float(row["npk_women_share"])
                kosis = float(row["kosis_women_share"])
                return npk, kosis, npk - kosis
    raise RuntimeError("6_농림어업 row not found in korea_npk_vs_kosis_lfp.csv")


def try_dt_1es4b05() -> str:
    try:
        from src.kosis import fetch_table_metadata, search_tables

        try:
            rows = search_tables("DT_1ES4B05", limit=5)
            search_msg = f"search returned {len(rows)} row(s)"
        except Exception as exc:  # KOSIS returns err=30 as a dict here.
            search_msg = f"search failed: {type(exc).__name__}: {exc}"

        try:
            fetch_table_metadata("101", "DT_1ES4B05")
            fetch_msg = "metadata fetch succeeded"
        except Exception as exc:
            fetch_msg = f"metadata fetch failed: {type(exc).__name__}: {exc}"
        return f"{search_msg}; {fetch_msg}"
    except Exception as exc:
        return f"not attempted: {type(exc).__name__}: {exc}"


def has_dimension(summary: dict[str, Any] | None, needle: str) -> bool:
    if not summary:
        return False
    haystack = json.dumps(summary, ensure_ascii=False)
    return needle in haystack


def main() -> int:
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    npk_share, kosis_share, gap = target_agriculture_gap()

    rows = [
        {
            "employment_status": "wage",
            "kosis_female_share": "",
            "kosis_empirical_weight": "",
            "npk_implied_weight": "",
        },
        {
            "employment_status": "self_employed",
            "kosis_female_share": "",
            "kosis_empirical_weight": "",
            "npk_implied_weight": "",
        },
        {
            "employment_status": "unpaid_family_worker",
            "kosis_female_share": "",
            "kosis_empirical_weight": "",
            "npk_implied_weight": "",
        },
    ]
    with OUT_CSV.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "employment_status",
                "kosis_female_share",
                "kosis_empirical_weight",
                "npk_implied_weight",
            ],
        )
        writer.writeheader()
        writer.writerows(rows)

    dt_1es4b05_attempt = try_dt_1es4b05().rstrip(".")
    summaries = {
        "DT_1DA7102": table_summary("DT_1DA7102"),
        "DT_1ES3B28J": table_summary("DT_1ES3B28J"),
        "DT_1DA7028S": table_summary("DT_1DA7028S"),
        "DT_1DE6076_8": table_summary("DT_1DE6076_8"),
    }

    md = f"""# Agriculture Employment-Status Decomposition

Headline: NOT-FEASIBLE from the requested public KOSIS aggregate inputs; the +{gap * 100:.2f} pp 6_Agriculture women-share gap cannot be split into wage, self-employed, and unpaid-family-worker contributions without a sex x occupation x employment-status table.

Observed target remains NPK 6_농림어업 women-share = {npk_share:.6f}, KOSIS 2025 H2 women-share = {kosis_share:.6f}, gap = +{gap * 100:.2f} pp. The output CSV therefore preserves the requested employment-status rows but leaves the numeric decomposition fields blank rather than imposing an independence assumption from incompatible margins.

Attempt log:
- `DT_1ES4B05`: {dt_1es4b05_attempt}.
- `DT_1DA7102`: cached metadata title is "{summaries["DT_1DA7102"].get("tbl_name_ko", "missing") if summaries["DT_1DA7102"] else "missing"}"; it has sex/age unemployment-rate dimensions, not occupation/status employment counts.
- `DT_1ES3B28J`: cached metadata title is "{summaries["DT_1ES3B28J"].get("tbl_name_ko", "missing") if summaries["DT_1ES3B28J"] else "missing"}"; it includes occupation and status items, but no sex dimension.
- `DT_1DA7028S`: cached metadata title is "{summaries["DT_1DA7028S"].get("tbl_name_ko", "missing") if summaries["DT_1DA7028S"] else "missing"}"; it includes sex and employment status, but no occupation dimension.
- `DT_1DE6076_8`: cached metadata title is "{summaries["DT_1DE6076_8"].get("tbl_name_ko", "missing") if summaries["DT_1DE6076_8"] else "missing"}"; it includes occupation and non-wage status, but no sex dimension and no wage-worker cell.

Conclusion: no quantitative share of the +{gap * 100:.2f} pp gap is identified as status-mix explained versus residual generative attenuation from these public aggregate tables. The status-collapse explanation should be retained only as a mechanism hypothesis unless KOSIS supplies `DT_1ES4B05` or equivalent microdata/three-way aggregates.
"""
    OUT_MD.write_text(md, encoding="utf-8")

    required = {
        "DT_1DA7102": ("성별", "연령계층별"),
        "DT_1ES3B28J": ("직업별", "종사상지위"),
        "DT_1DA7028S": ("성별", "종사상지위별"),
        "DT_1DE6076_8": ("직업별", "비임금근로자"),
    }
    for table_id, needles in required.items():
        missing = [needle for needle in needles if not has_dimension(summaries[table_id], needle)]
        if missing:
            raise RuntimeError(f"{table_id} cached summary missing expected labels: {missing}")

    print(f"Wrote {OUT_CSV.relative_to(REPO_ROOT)}")
    print(f"Wrote {OUT_MD.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
