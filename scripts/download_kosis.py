"""Fetch KOSIS table metadata and, optionally, raw reference data.

Inputs:
    - `KOSIS_API_KEY` in the environment or `.env`
    - optional `--table-id` / `--org-id` pairs for direct downloads
    - optional flags controlling period slices, class selection, and chunk size

Outputs:
    - `data/kosis/raw/metadata/*.json` — per-table metadata manifests
    - `data/kosis/raw/tables/*.json` — raw KOSIS API rows
    - `data/kosis/processed/*.csv` — long-form CSV exports

Runtime estimate:
    `--metadata-only` over the full inventory usually completes within a minute.
    Raw downloads vary with table width; a single latest-period occupation table
    is typically seconds, while district × age tables can take longer because
    they are chunked across many OpenAPI calls.

Usage:
    uv run python scripts/download_kosis.py --metadata-only
    uv run python scripts/download_kosis.py --table-id DT_1ES3B06J --org-id 101
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

from src import setup_logging  # noqa: E402
from src.kosis import (  # noqa: E402
    DEFAULT_CHUNK_SIZE,
    INVENTORY_TABLES,
    download_table,
    fetch_inventory_metadata,
    save_inventory_summary,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--table-id",
        action="append",
        dest="table_ids",
        help="KOSIS table ID to download. Repeat for multiple tables.",
    )
    parser.add_argument(
        "--org-id",
        action="append",
        dest="org_ids",
        help="KOSIS org ID aligned with --table-id order. Defaults to 101.",
    )
    parser.add_argument(
        "--metadata-only",
        action="store_true",
        help="Fetch and save metadata manifests only.",
    )
    parser.add_argument(
        "--period-code",
        help="Override the metadata-inferred period code (e.g. Y, H, M).",
    )
    parser.add_argument(
        "--latest-periods",
        type=int,
        default=1,
        help="How many latest periods to download when using start/end defaults.",
    )
    parser.add_argument(
        "--start-prd-de",
        help="Explicit KOSIS start period, e.g. 202501.",
    )
    parser.add_argument(
        "--end-prd-de",
        help="Explicit KOSIS end period, e.g. 202502.",
    )
    parser.add_argument(
        "--include-total",
        action="store_true",
        help="Retain total rows such as 계 in the class dimensions.",
    )
    parser.add_argument(
        "--all-levels",
        action="store_true",
        help="Keep non-leaf hierarchy codes instead of downloading leaf-only slices.",
    )
    parser.add_argument(
        "--item-id",
        action="append",
        dest="item_ids",
        help="Explicit KOSIS item id (repeatable). Defaults to the table's default items.",
    )
    parser.add_argument(
        "--output-field",
        action="append",
        dest="output_fields",
        help="Optional OpenAPI outputFields selection (repeatable).",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=DEFAULT_CHUNK_SIZE,
        help="Maximum number of class codes per dimension per request chunk.",
    )
    return parser


def _paired_targets(table_ids: list[str], org_ids: list[str] | None) -> list[tuple[str, str]]:
    if not org_ids:
        return [("101", table_id) for table_id in table_ids]
    if len(org_ids) == 1 and len(table_ids) > 1:
        return [(org_ids[0], table_id) for table_id in table_ids]
    if len(org_ids) != len(table_ids):
        raise ValueError("--org-id must be omitted, repeated once, or aligned 1:1 with --table-id.")
    return list(zip(org_ids, table_ids, strict=True))


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    log = setup_logging("kosis_download")

    if not args.table_ids:
        log.info(
            "No --table-id provided; fetching metadata manifests for %d inventory tables.",
            len(INVENTORY_TABLES),
        )
        summaries = fetch_inventory_metadata()
        paths = save_inventory_summary(summaries)
        log.info("Saved inventory metadata summary to %s and %s", paths["json"], paths["csv"])
        return 0

    targets = _paired_targets(args.table_ids, args.org_ids)
    for org_id, table_id in targets:
        log.info("Preparing KOSIS table org_id=%s tbl_id=%s", org_id, table_id)
        if args.metadata_only:
            from src.kosis import fetch_table_metadata, save_metadata_artifacts  # noqa: E402

            metadata = fetch_table_metadata(org_id, table_id)
            paths = save_metadata_artifacts(metadata)
            log.info("Saved metadata to %s and %s", paths["raw"], paths["summary"])
            continue

        manifest = download_table(
            org_id,
            table_id,
            prd_se=args.period_code,
            latest_periods=args.latest_periods,
            start_prd_de=args.start_prd_de,
            end_prd_de=args.end_prd_de,
            leaf_only=not args.all_levels,
            include_total=args.include_total,
            item_ids=args.item_ids,
            output_fields=args.output_fields,
            chunk_size=args.chunk_size,
        )
        log.info(
            "Saved %s rows for %s to %s",
            manifest["row_count"],
            manifest["tbl_id"],
            manifest["csv_path"],
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
