"""Load KOSIS processed CSVs into NPK-aligned long-form polars DataFrames.

Inputs:
    - CSV files under ``data/kosis/processed/`` produced by
      ``scripts/download_kosis.py``.

Outputs:
    - polars DataFrames with stable, NPK-aligned column names
      (``province``, ``sex``, ``age``, ``occupation``, ``population``).

Runtime:
    Each table is small (KB to a few MB); reading is sub-second.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from src import REPO_ROOT
from src.align import (
    PROVINCE_KOSIS_TO_NPK,
    SEX_KOSIS_TO_NPK,
)

KOSIS_PROCESSED_DIR = REPO_ROOT / "data" / "kosis" / "processed"

P1_GLOB = "DT_1B040M1_1__*.csv"
O1_GLOB = "DT_1ES3B06J__*.csv"
O2_GLOB = "DT_1ES3B32J__*.csv"
M1_GLOB = "DT_1MR2060__*.csv"
E1_GLOB = "DT_1PM2001__*.csv"


def _latest(glob: str) -> Path:
    paths = sorted(KOSIS_PROCESSED_DIR.glob(glob))
    if not paths:
        raise FileNotFoundError(f"No KOSIS CSV matching {glob} in {KOSIS_PROCESSED_DIR}")
    return paths[-1]


def _parse_age_label(label: str) -> int | None:
    """Extract a single integer age from labels like '0세', '85세이상', '20세미만'."""
    if label is None:
        return None
    s = str(label)
    if s.endswith("세이상"):
        try:
            return int(s.removesuffix("세이상"))
        except ValueError:
            return None
    if s.endswith("세미만"):
        try:
            return int(s.removesuffix("세미만")) - 1
        except ValueError:
            return None
    if s.endswith("세"):
        try:
            return int(s.removesuffix("세"))
        except ValueError:
            return None
    return None


def load_p1_population_age_sex_province() -> pl.DataFrame:
    """P-1: KOSIS resident population by province × sex × single-year age.

    Returns columns: ``province`` (NPK shortform), ``sex`` (남자/여자),
    ``age`` (int, 0–100), ``population`` (int).
    Filters to adult ages (>=19) to match the NPK release.
    """
    raw = pl.read_csv(_latest(P1_GLOB))
    df = raw.with_columns(
        pl.col("C1_NM").replace_strict(PROVINCE_KOSIS_TO_NPK, default=None).alias("province"),
        pl.col("C2_NM").replace_strict(SEX_KOSIS_TO_NPK, default=None).alias("sex"),
        pl.col("C3_NM").map_elements(_parse_age_label, return_dtype=pl.Int64).alias("age"),
        pl.col("DT").cast(pl.Int64).alias("population"),
    )
    df = df.select(["province", "sex", "age", "population"]).drop_nulls()
    df = df.filter(pl.col("age") >= 19)
    return df


def load_o1_employed_province_occupation() -> pl.DataFrame:
    """O-1: employed persons by province × KSCO mid-class occupation.

    Returns columns: ``province``, ``occupation_kosis_code``,
    ``occupation_kosis_name``, ``employed_thousand`` (float, unit: thousand persons).
    """
    raw = pl.read_csv(_latest(O1_GLOB))
    df = raw.with_columns(
        pl.col("C1_NM").replace_strict(PROVINCE_KOSIS_TO_NPK, default=None).alias("province"),
        pl.col("C2").cast(pl.Utf8).alias("occupation_kosis_code"),
        pl.col("C2_NM").alias("occupation_kosis_name"),
        pl.col("DT").cast(pl.Float64, strict=False).alias("employed_thousand"),
    )
    return df.select(
        ["province", "occupation_kosis_code", "occupation_kosis_name", "employed_thousand"]
    ).drop_nulls(subset=["province"])


def load_o2_occupation_by_sex() -> pl.DataFrame:
    """O-2: employed persons by KSCO major-class occupation × sex (national).

    Returns columns: ``occupation_kosis_code``, ``occupation_kosis_name``,
    ``sex`` (남자/여자/계), ``employed_thousand``.
    """
    raw = pl.read_csv(_latest(O2_GLOB))
    sex_map = {
        "T00": "계",
        "T10": "남자",
        "T11": "여자",
    }
    df = raw.with_columns(
        pl.col("ITM_ID").replace_strict(sex_map, default=None).alias("sex"),
        pl.col("C1").cast(pl.Utf8).alias("occupation_kosis_code"),
        pl.col("C1_NM").alias("occupation_kosis_name"),
        pl.col("DT").cast(pl.Float64, strict=False).alias("employed_thousand"),
    )
    return df.select(
        ["occupation_kosis_code", "occupation_kosis_name", "sex", "employed_thousand"]
    ).drop_nulls(subset=["sex"])
