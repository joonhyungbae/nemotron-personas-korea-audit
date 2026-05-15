"""KOSIS (Korean Statistical Information Service) fetch + parsing utilities.

Inputs:
    - `KOSIS_API_KEY` in the environment or a local `.env` file
    - a KOSIS `org_id` and `tbl_id`

Outputs:
    - `data/kosis/raw/metadata/*.json` — raw metadata manifests parsed from
      `statHtmlContent.do`
    - `data/kosis/raw/tables/*.json` — raw JSON rows returned by the KOSIS
      OpenAPI
    - `data/kosis/processed/*.csv` — long-form CSV exports for downstream audit

Runtime estimate:
    Metadata fetches are typically sub-second per table. Full-table downloads
    depend on dimensionality; most inventory tables complete in a few seconds to
    a few minutes because the module chunks large classification grids into
    deterministic OpenAPI requests.
"""

from __future__ import annotations

import hashlib
import html
import json
import os
import re
import urllib.parse
import urllib.request
from collections.abc import Iterable
from itertools import product
from pathlib import Path
from typing import Any

import polars as pl
from dotenv import load_dotenv

from src import REPO_ROOT, setup_logging

LOG = setup_logging("kosis")
load_dotenv(REPO_ROOT / ".env")

KOSIS_RAW_DIR = REPO_ROOT / "data" / "kosis" / "raw"
KOSIS_METADATA_DIR = KOSIS_RAW_DIR / "metadata"
KOSIS_TABLE_DIR = KOSIS_RAW_DIR / "tables"
KOSIS_PROCESSED_DIR = REPO_ROOT / "data" / "kosis" / "processed"

for directory in [KOSIS_RAW_DIR, KOSIS_METADATA_DIR, KOSIS_TABLE_DIR, KOSIS_PROCESSED_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

KOSIS_BASE_URL = "https://kosis.kr"
SEARCH_URL = f"{KOSIS_BASE_URL}/openapi/statisticsSearch.do"
PARAMETER_DATA_URL = f"{KOSIS_BASE_URL}/openapi/Param/statisticsParameterData.do"
STAT_HTML_CONTENT_URL = f"{KOSIS_BASE_URL}/statHtml/statHtmlContent.do"

DEFAULT_TIMEOUT = 60
DEFAULT_CHUNK_SIZE = 50
DEFAULT_VIEW_CODE = "MT_ZTITLE"
JSON_STAT_INFO_RE = re.compile(r"g_jsonStatInfo\s*=\s*'(?P<blob>.*?)';", re.S)
DISCOVERED_CLASS_CACHE: dict[tuple[str, str, int], list[dict[str, Any]]] = {}

PERIOD_LIST_KEYS = {
    "Y": "listY",
    "H": "listH",
    "Q": "listQ",
    "M": "listM",
    "D": "listD",
    "B": "listB",
    "T": "listT",
    "F": "listF",
}
PERIOD_DEFAULT_KEYS = {
    "Y": "defaultListY",
    "H": "defaultListH",
    "Q": "defaultListQ",
    "M": "defaultListM",
    "D": "defaultListD",
    "B": "defaultListB",
    "T": "defaultListT",
    "F": "defaultListF",
}

INVENTORY_TABLES: dict[str, dict[str, str]] = {
    "P-1": {
        "org_id": "101",
        "tbl_id": "DT_1B040M1_1",
        "title_ko": "시군구/성/연령(1세)별 주민등록연앙인구(2023~)",
    },
    "P-2": {
        "org_id": "101",
        "tbl_id": "DT_1B040M5_1",
        "title_ko": "시군구/성/연령(5세)별 주민등록연앙인구(2023~)",
    },
    "E-1": {
        "org_id": "101",
        "tbl_id": "DT_1PM2001",
        "title_ko": "성, 연령 및 교육정도, 교육상태별 인구(6세이상, 내국인)-시군구",
    },
    "O-1": {
        "org_id": "101",
        "tbl_id": "DT_1ES3B06J",
        "title_ko": "시도/직업별 취업자",
    },
    "O-1b": {
        "org_id": "101",
        "tbl_id": "DT_1DA7E34S_NEW",
        "title_ko": "행정구역(시도)/직업별 취업자",
    },
    "O-2": {
        "org_id": "101",
        "tbl_id": "DT_1ES3B32J",
        "title_ko": "전국 직업/성별 취업자(소분류)",
    },
    "M-1": {
        "org_id": "101",
        "tbl_id": "DT_1MR2060",
        "title_ko": "성, 연령 및 혼인상태별 인구 - 시군구",
    },
    "L-1": {
        "org_id": "101",
        "tbl_id": "DT_1ES3B03J",
        "title_ko": "시도/성/연령/교육정도별 경제활동인구",
    },
    "L-2": {
        "org_id": "101",
        "tbl_id": "DT_1ES3B04J",
        "title_ko": "시도/성/연령/교육정도별 취업자",
    },
    "L-3": {
        "org_id": "101",
        "tbl_id": "DT_1ES3B30J",
        "title_ko": "시도/성/연령/교육정도별 실업자",
    },
    "L-4": {
        "org_id": "101",
        "tbl_id": "DT_1ES3B14J",
        "title_ko": "시도/성/연령/교육정도별 비경제활동인구",
    },
}


def require_api_key() -> str:
    """Return the KOSIS API key or raise a helpful error."""
    api_key = os.environ.get("KOSIS_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError(
            "KOSIS_API_KEY is not set. Add it to the environment or .env before "
            "calling KOSIS utilities."
        )
    return api_key


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _http_get_text(
    url: str,
    params: dict[str, Any] | None = None,
    *,
    timeout: int = DEFAULT_TIMEOUT,
) -> str:
    """GET an endpoint and return decoded UTF-8 text."""
    query = urllib.parse.urlencode(params or {}, doseq=False)
    full_url = f"{url}?{query}" if query else url
    req = urllib.request.Request(
        full_url,
        headers={"User-Agent": "nemotron-korea-audit/0.1 (+https://kosis.kr)"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as response:
        return response.read().decode("utf-8", errors="ignore")


def _http_get_json(
    url: str,
    params: dict[str, Any] | None = None,
    *,
    timeout: int = DEFAULT_TIMEOUT,
) -> Any:
    """GET a JSON endpoint and decode the result."""
    text = _http_get_text(url, params=params, timeout=timeout)
    return json.loads(text)


def _chunked(values: list[str], chunk_size: int) -> list[list[str]]:
    return [values[i : i + chunk_size] for i in range(0, len(values), chunk_size)]


def _slugify(value: str) -> str:
    return re.sub(r"[^A-Za-z0-9._-]+", "_", value).strip("_")


def _class_is_total(item: dict[str, Any]) -> bool:
    code = str(item.get("itmId", ""))
    name = str(item.get("scrKor", ""))
    return name == "계" or set(code) == {"0"}


def _sort_class_items(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def sort_key(item: dict[str, Any]) -> tuple[int, str]:
        code = str(item.get("itmId", ""))
        if code.isdigit():
            return (0, f"{int(code):08d}")
        return (1, code)

    return sorted(items, key=sort_key)


def search_tables(search_nm: str, *, limit: int = 20) -> list[dict[str, Any]]:
    """Search KOSIS tables by Korean query string."""
    api_key = require_api_key()
    rows = _http_get_json(
        SEARCH_URL,
        params={
            "method": "getList",
            "apiKey": api_key,
            "format": "json",
            "jsonVD": "Y",
            "searchNm": search_nm,
        },
    )
    if not isinstance(rows, list):
        raise RuntimeError(f"Unexpected search response for query={search_nm!r}: {rows!r}")
    return rows[:limit]


def fetch_table_metadata(
    org_id: str,
    tbl_id: str,
    *,
    view_code: str = DEFAULT_VIEW_CODE,
    language: str = "ko",
    timeout: int = DEFAULT_TIMEOUT,
) -> dict[str, Any]:
    """Fetch and parse the hidden `g_jsonStatInfo` metadata blob for a KOSIS table."""
    text = _http_get_text(
        STAT_HTML_CONTENT_URL,
        params={
            "orgId": org_id,
            "tblId": tbl_id,
            "vw_cd": view_code,
            "list_id": "",
            "language": language,
        },
        timeout=timeout,
    )
    match = JSON_STAT_INFO_RE.search(text)
    if not match:
        raise RuntimeError(
            f"Could not find g_jsonStatInfo for org_id={org_id}, tbl_id={tbl_id}."
        )
    blob = html.unescape(match.group("blob"))
    try:
        metadata = json.loads(blob)
    except json.JSONDecodeError:
        metadata = json.loads(blob.encode("latin1", "backslashreplace").decode("unicode_escape"))
    return metadata


def resolve_period_code(metadata: dict[str, Any], preferred: str | None = None) -> str:
    """Resolve the active period code for a metadata blob."""
    period_info = metadata.get("periodInfo", {})
    if preferred:
        code = preferred.upper()
        if period_info.get(PERIOD_LIST_KEYS[code]):
            return code
        raise ValueError(
            f"Requested period code {preferred!r} is unavailable for {metadata.get('tblId')}."
        )
    for code in PERIOD_DEFAULT_KEYS:
        if period_info.get(PERIOD_DEFAULT_KEYS[code]):
            return code
    for code in PERIOD_LIST_KEYS:
        if period_info.get(PERIOD_LIST_KEYS[code]):
            return code
    raise ValueError(f"No period list found for {metadata.get('tblId')}.")


def available_periods(metadata: dict[str, Any], prd_se: str | None = None) -> list[str]:
    """Return all available period values for the selected frequency."""
    code = resolve_period_code(metadata, preferred=prd_se)
    return list(metadata.get("periodInfo", {}).get(PERIOD_LIST_KEYS[code], []))


def default_periods(metadata: dict[str, Any], prd_se: str | None = None) -> list[str]:
    """Return the metadata-defined default period list for the selected frequency."""
    code = resolve_period_code(metadata, preferred=prd_se)
    return list(metadata.get("periodInfo", {}).get(PERIOD_DEFAULT_KEYS[code], []))


def discover_numeric_leaf_items(
    metadata: dict[str, Any],
    class_index: int,
    *,
    timeout: int = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Discover hidden numeric child codes for hierarchical KOSIS classes."""
    cache_key = (str(metadata.get("orgId")), str(metadata.get("tblId")), class_index)
    if cache_key in DISCOVERED_CLASS_CACHE:
        return DISCOVERED_CLASS_CACHE[cache_key]

    classes = metadata.get("classInfoList", [])
    cls = classes[class_index]
    visible_items = list(cls.get("itmList", []))
    if int(cls.get("itmCnt", len(visible_items))) <= len(visible_items):
        DISCOVERED_CLASS_CACHE[cache_key] = []
        return []
    if str(cls.get("depthLvl", "1")) != "2":
        DISCOVERED_CLASS_CACHE[cache_key] = []
        return []

    parent_items = [
        item
        for item in visible_items
        if not _class_is_total(item)
        and int(item.get("leaf", 0)) == 0
        and str(item.get("itmId", "")).isdigit()
    ]
    if not parent_items:
        DISCOVERED_CLASS_CACHE[cache_key] = []
        return []

    probe_params: dict[str, str] = {}
    for idx, other_cls in enumerate(classes, start=1):
        if idx - 1 == class_index:
            continue
        total_code = next(
            (
                str(item.get("itmId"))
                for item in other_cls.get("itmList", [])
                if _class_is_total(item)
            ),
            None,
        )
        if total_code:
            probe_params[f"objL{idx}"] = total_code
            continue
        other_codes = [
            str(item.get("itmId"))
            for item in other_cls.get("itmList", [])
            if not _class_is_total(item)
        ]
        if not other_codes and other_cls.get("itmList"):
            other_codes = [str(other_cls["itmList"][0].get("itmId"))]
        if other_codes:
            probe_params[f"objL{idx}"] = other_codes[0]

    periods = available_periods(metadata)
    if not periods:
        DISCOVERED_CLASS_CACHE[cache_key] = []
        return []

    item_id = default_item_ids(metadata)[0]
    prd_se = resolve_period_code(metadata)
    latest_period = periods[-1]
    parent_level = max(int(item.get("lvl", 1)) for item in parent_items)
    visible_codes = {str(item.get("itmId")) for item in visible_items}

    candidate_codes: list[str] = []
    for item in parent_items:
        prefix = str(item.get("itmId"))
        candidate_codes.extend(f"{prefix}{digit}" for digit in range(10))

    discovered: dict[str, dict[str, Any]] = {}
    for batch in _chunked(candidate_codes, DEFAULT_CHUNK_SIZE):
        obj_params = dict(probe_params)
        obj_params[f"objL{class_index + 1}"] = "+".join(batch)
        try:
            rows = fetch_parameter_data(
                org_id=str(metadata["orgId"]),
                tbl_id=str(metadata["tblId"]),
                obj_params=obj_params,
                item_ids=[item_id],
                prd_se=prd_se,
                start_prd_de=latest_period,
                end_prd_de=latest_period,
                timeout=timeout,
            )
        except RuntimeError as exc:
            LOG.info(
                "Skipping hidden-code expansion for %s class %s: %s",
                metadata.get("tblId"),
                cls.get("classId"),
                exc,
            )
            DISCOVERED_CLASS_CACHE[cache_key] = []
            return []
        code_key = f"C{class_index + 1}"
        for row in rows:
            code = str(row.get(code_key, ""))
            if not code or code in visible_codes:
                continue
            discovered[code] = {
                "lvl": parent_level + 1,
                "orgId": metadata["orgId"],
                "tblId": metadata["tblId"],
                "scrEng": row.get(f"{code_key}_NM_ENG", ""),
                "itmId": code,
                "upItmId": code[:-1] if code[:-1] else None,
                "rownum": 0,
                "objVarId": cls.get("classId"),
                "charItmSn": 0,
                "leaf": 1,
                "scrKor": row.get(f"{code_key}_NM", ""),
            }
    result = _sort_class_items(list(discovered.values()))
    DISCOVERED_CLASS_CACHE[cache_key] = result
    return result


def class_items(
    metadata: dict[str, Any],
    class_index: int,
    *,
    expand_hidden: bool = True,
) -> list[dict[str, Any]]:
    """Return visible items plus any discoverable hidden numeric descendants."""
    classes = metadata.get("classInfoList", [])
    visible_items = list(classes[class_index].get("itmList", []))
    if not expand_hidden:
        return visible_items

    discovered = discover_numeric_leaf_items(metadata, class_index)
    if not discovered:
        return visible_items

    merged = list(visible_items)
    existing_codes = {str(item.get("itmId")) for item in visible_items}
    for item in discovered:
        if str(item.get("itmId")) not in existing_codes:
            merged.append(item)
    return _sort_class_items(merged)


def metadata_summary(metadata: dict[str, Any]) -> dict[str, Any]:
    """Return a compact summary that is easier to inspect than raw metadata."""
    prd_se = resolve_period_code(metadata)
    classes: list[dict[str, Any]] = []
    for class_index, cls in enumerate(metadata.get("classInfoList", [])):
        item_list = class_items(metadata, class_index, expand_hidden=True)
        classes.append(
            {
                "class_id": cls.get("classId"),
                "class_name_ko": cls.get("classNm"),
                "class_name_en": cls.get("classEngNm", "").strip(),
                "n_items": len(item_list),
                "n_leaf_items": sum(1 for item in item_list if int(item.get("leaf", 0)) == 1),
                "default_items": list(cls.get("defaultItmList", [])),
                "items": [
                    {
                        "code": item.get("itmId"),
                        "name_ko": item.get("scrKor"),
                        "name_en": item.get("scrEng"),
                        "level": int(item.get("lvl", 0)),
                        "leaf": bool(int(item.get("leaf", 0))),
                    }
                    for item in item_list
                ],
            }
        )
    items = metadata.get("itemInfo", {}).get("itmList", [])
    return {
        "org_id": metadata.get("orgId"),
        "org_name": metadata.get("orgNm"),
        "tbl_id": metadata.get("tblId"),
        "tbl_name_ko": metadata.get("tblNm"),
        "tbl_name_en": metadata.get("tblEngNm"),
        "period_code": prd_se,
        "periods": available_periods(metadata, prd_se),
        "default_periods": default_periods(metadata, prd_se),
        "class_dimensions": classes,
        "item_dimension": [
            {
                "code": item.get("itmId"),
                "name_ko": item.get("scrKor"),
                "name_en": item.get("scrEng"),
            }
            for item in items
        ],
    }


def save_metadata_artifacts(
    metadata: dict[str, Any],
    *,
    summary: dict[str, Any] | None = None,
) -> dict[str, Path]:
    """Persist raw metadata and a compact summary JSON to disk."""
    tbl_id = str(metadata["tblId"])
    raw_path = KOSIS_METADATA_DIR / f"{tbl_id}__metadata_raw.json"
    summary_path = KOSIS_METADATA_DIR / f"{tbl_id}__metadata_summary.json"

    raw_json = json.dumps(metadata, ensure_ascii=False, indent=2)
    raw_path.write_text(raw_json, encoding="utf-8")
    if summary is None:
        summary = metadata_summary(metadata)
    summary_path.write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return {"raw": raw_path, "summary": summary_path}


def select_class_codes(
    metadata: dict[str, Any],
    *,
    leaf_only: bool = True,
    include_total: bool = False,
) -> list[tuple[str, list[str]]]:
    """Pick classification codes in request order for `objL1 ... objL8`."""
    selections: list[tuple[str, list[str]]] = []
    for class_index, cls in enumerate(metadata.get("classInfoList", [])):
        item_list = class_items(metadata, class_index, expand_hidden=True)
        codes: list[str] = []
        for item in item_list:
            is_leaf = int(item.get("leaf", 0)) == 1
            if leaf_only and not is_leaf:
                continue
            if not include_total and _class_is_total(item):
                continue
            codes.append(str(item.get("itmId")))
        if not codes:
            for item in item_list:
                if not include_total and _class_is_total(item):
                    continue
                codes.append(str(item.get("itmId")))
        selections.append((str(cls.get("classId")), codes))
    return selections


def default_item_ids(metadata: dict[str, Any]) -> list[str]:
    """Return the default metric item ids for a table (e.g. value + RSE)."""
    defaults = metadata.get("itemInfo", {}).get("defaultItmList", [])
    if defaults:
        return [str(item) for item in defaults]
    return [str(item["itmId"]) for item in metadata.get("itemInfo", {}).get("itmList", [])]


def build_parameter_requests(
    metadata: dict[str, Any],
    *,
    item_ids: Iterable[str] | None = None,
    prd_se: str | None = None,
    start_prd_de: str | None = None,
    end_prd_de: str | None = None,
    latest_periods: int | None = 1,
    output_fields: Iterable[str] | None = None,
    leaf_only: bool = True,
    include_total: bool = False,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> list[dict[str, str]]:
    """Build chunked OpenAPI requests for an entire table slice."""
    resolved_prd_se = resolve_period_code(metadata, preferred=prd_se)
    periods = available_periods(metadata, resolved_prd_se)
    if not periods:
        raise ValueError(f"No periods found for {metadata.get('tblId')}.")
    if latest_periods is not None:
        if latest_periods < 1:
            raise ValueError("latest_periods must be >= 1 when provided.")
        selected_periods = periods[-latest_periods:]
        start_prd_de = start_prd_de or selected_periods[0]
        end_prd_de = end_prd_de or selected_periods[-1]
    else:
        start_prd_de = start_prd_de or periods[0]
        end_prd_de = end_prd_de or periods[-1]

    class_codes = select_class_codes(
        metadata,
        leaf_only=leaf_only,
        include_total=include_total,
    )
    item_codes = list(item_ids or default_item_ids(metadata))
    dimension_chunks = [_chunked(codes, chunk_size) for _, codes in class_codes]

    requests: list[dict[str, str]] = []
    for chunk_combo in product(*dimension_chunks):
        params: dict[str, str] = {
            "orgId": str(metadata["orgId"]),
            "tblId": str(metadata["tblId"]),
            "itmId": "+".join(item_codes),
            "prdSe": resolved_prd_se,
            "startPrdDe": start_prd_de,
            "endPrdDe": end_prd_de,
        }
        if output_fields:
            params["outputFields"] = "+".join(output_fields)
        for idx, codes in enumerate(chunk_combo, start=1):
            params[f"objL{idx}"] = "+".join(codes)
        requests.append(params)
    return requests


def fetch_parameter_data(
    *,
    org_id: str,
    tbl_id: str,
    obj_params: dict[str, str],
    item_ids: Iterable[str],
    prd_se: str,
    start_prd_de: str,
    end_prd_de: str,
    output_fields: Iterable[str] | None = None,
    timeout: int = DEFAULT_TIMEOUT,
) -> list[dict[str, Any]]:
    """Fetch one KOSIS `statisticsParameterData` chunk."""
    api_key = require_api_key()
    params: dict[str, str] = {
        "method": "getList",
        "apiKey": api_key,
        "format": "json",
        "jsonVD": "Y",
        "orgId": org_id,
        "tblId": tbl_id,
        "itmId": "+".join(item_ids),
        "prdSe": prd_se,
        "startPrdDe": start_prd_de,
        "endPrdDe": end_prd_de,
    }
    params.update(obj_params)
    if output_fields:
        params["outputFields"] = "+".join(output_fields)

    payload = _http_get_json(PARAMETER_DATA_URL, params=params, timeout=timeout)
    if isinstance(payload, dict) and payload.get("err"):
        raise RuntimeError(
            f"KOSIS returned err={payload.get('err')} for {tbl_id}: {payload.get('errMsg')}"
        )
    if not isinstance(payload, list):
        raise RuntimeError(f"Unexpected KOSIS payload for {tbl_id}: {payload!r}")
    return payload


def download_table(
    org_id: str,
    tbl_id: str,
    *,
    prd_se: str | None = None,
    latest_periods: int | None = 1,
    start_prd_de: str | None = None,
    end_prd_de: str | None = None,
    leaf_only: bool = True,
    include_total: bool = False,
    item_ids: Iterable[str] | None = None,
    output_fields: Iterable[str] | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
) -> dict[str, Any]:
    """Download one KOSIS table slice, save raw JSON + long CSV, and return a manifest."""
    metadata = fetch_table_metadata(org_id, tbl_id)
    save_metadata_artifacts(metadata)

    request_plan = build_parameter_requests(
        metadata,
        item_ids=item_ids,
        prd_se=prd_se,
        start_prd_de=start_prd_de,
        end_prd_de=end_prd_de,
        latest_periods=latest_periods,
        output_fields=output_fields,
        leaf_only=leaf_only,
        include_total=include_total,
        chunk_size=chunk_size,
    )
    if not request_plan:
        raise RuntimeError(f"No request plan generated for {tbl_id}.")

    first_request = request_plan[0]
    resolved_prd_se = first_request["prdSe"]
    selected_item_ids = first_request["itmId"].split("+")
    start_prd_de = first_request["startPrdDe"]
    end_prd_de = first_request["endPrdDe"]

    LOG.info(
        "Downloading KOSIS table %s (%s requests, prdSe=%s, %s..%s)",
        tbl_id,
        len(request_plan),
        resolved_prd_se,
        start_prd_de,
        end_prd_de,
    )

    rows: list[dict[str, Any]] = []
    for idx, request in enumerate(request_plan, start=1):
        obj_params = {key: value for key, value in request.items() if key.startswith("objL")}
        LOG.info("  request %d/%d: %s", idx, len(request_plan), obj_params)
        rows.extend(
            fetch_parameter_data(
                org_id=org_id,
                tbl_id=tbl_id,
                obj_params=obj_params,
                item_ids=selected_item_ids,
                prd_se=resolved_prd_se,
                start_prd_de=start_prd_de,
                end_prd_de=end_prd_de,
                output_fields=output_fields,
            )
        )
    if not rows:
        raise RuntimeError(f"KOSIS returned zero rows for {tbl_id}.")

    stem = "__".join(
        [
            tbl_id,
            f"prdSe-{resolved_prd_se}",
            f"{start_prd_de}-{end_prd_de}",
            "leaf" if leaf_only else "alllevels",
            "with_total" if include_total else "no_total",
        ]
    )
    raw_path = KOSIS_TABLE_DIR / f"{stem}.json"
    csv_path = KOSIS_PROCESSED_DIR / f"{stem}.csv"
    manifest_path = KOSIS_TABLE_DIR / f"{stem}__manifest.json"

    raw_json = json.dumps(rows, ensure_ascii=False, indent=2)
    raw_path.write_text(raw_json, encoding="utf-8")
    pl.from_dicts(rows).write_csv(csv_path)

    manifest = {
        "org_id": org_id,
        "tbl_id": tbl_id,
        "tbl_name_ko": metadata.get("tblNm"),
        "tbl_name_en": metadata.get("tblEngNm"),
        "period_code": resolved_prd_se,
        "start_prd_de": start_prd_de,
        "end_prd_de": end_prd_de,
        "leaf_only": leaf_only,
        "include_total": include_total,
        "item_ids": selected_item_ids,
        "output_fields": list(output_fields or []),
        "request_count": len(request_plan),
        "row_count": len(rows),
        "raw_json_path": str(raw_path.relative_to(REPO_ROOT)),
        "csv_path": str(csv_path.relative_to(REPO_ROOT)),
        "raw_sha256": _sha256_text(raw_json),
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def fetch_inventory_metadata() -> list[dict[str, Any]]:
    """Fetch metadata summaries for every KOSIS table in the Phase 1 inventory."""
    summaries: list[dict[str, Any]] = []
    for metric_id, spec in INVENTORY_TABLES.items():
        metadata = fetch_table_metadata(spec["org_id"], spec["tbl_id"])
        summary = metadata_summary(metadata)
        save_metadata_artifacts(metadata, summary=summary)
        summary["inventory_id"] = metric_id
        summaries.append(summary)
    return summaries


def save_inventory_summary(summaries: list[dict[str, Any]]) -> dict[str, Path]:
    """Save compact inventory metadata summaries to JSON + CSV."""
    json_path = KOSIS_METADATA_DIR / "inventory_metadata_summary.json"
    csv_path = KOSIS_PROCESSED_DIR / "inventory_metadata_summary.csv"

    json_path.write_text(json.dumps(summaries, ensure_ascii=False, indent=2), encoding="utf-8")

    csv_rows = []
    for summary in summaries:
        csv_rows.append(
            {
                "inventory_id": summary.get("inventory_id"),
                "org_id": summary.get("org_id"),
                "tbl_id": summary.get("tbl_id"),
                "tbl_name_ko": summary.get("tbl_name_ko"),
                "tbl_name_en": summary.get("tbl_name_en"),
                "period_code": summary.get("period_code"),
                "n_periods": len(summary.get("periods", [])),
                "latest_period": summary.get("periods", [""])[-1] if summary.get("periods") else "",
                "n_classes": len(summary.get("class_dimensions", [])),
                "class_ids": "|".join(
                    str(cls.get("class_id")) for cls in summary.get("class_dimensions", [])
                ),
                "class_names_ko": "|".join(
                    str(cls.get("class_name_ko")) for cls in summary.get("class_dimensions", [])
                ),
                "class_leaf_counts": "|".join(
                    str(cls.get("n_leaf_items")) for cls in summary.get("class_dimensions", [])
                ),
                "item_ids": "|".join(
                    str(item.get("code")) for item in summary.get("item_dimension", [])
                ),
            }
        )
    pl.from_dicts(csv_rows).write_csv(csv_path)
    return {"json": json_path, "csv": csv_path}


__all__ = [
    "DEFAULT_CHUNK_SIZE",
    "INVENTORY_TABLES",
    "KOSIS_METADATA_DIR",
    "KOSIS_PROCESSED_DIR",
    "KOSIS_TABLE_DIR",
    "available_periods",
    "build_parameter_requests",
    "class_items",
    "default_item_ids",
    "discover_numeric_leaf_items",
    "download_table",
    "fetch_inventory_metadata",
    "fetch_parameter_data",
    "fetch_table_metadata",
    "metadata_summary",
    "require_api_key",
    "resolve_period_code",
    "save_inventory_summary",
    "save_metadata_artifacts",
    "search_tables",
    "select_class_codes",
]
