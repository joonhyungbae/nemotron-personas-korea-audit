"""Schema alignment between Nemotron-Personas-Korea (NPK) and KOSIS reference tables.

Why this module exists:
    NPK uses short, colloquial labels (e.g. ``전북``, ``경상남``, single-year ``age``,
    7-class ``education_level``). KOSIS uses formal codes/labels
    (e.g. ``3500 전라북도``, age bands, multi-class education taxonomies).
    Every Phase-2 fidelity / fairness metric needs a deterministic mapping
    between the two before the divergence is meaningful.

What lives here:
    - ``PROVINCE_NPK_TO_CODE`` — NPK ``province`` label → KOSIS 시도 numeric code.
    - ``PROVINCE_CODE_TO_NPK`` — inverse mapping (KOSIS → NPK).
    - ``PROVINCE_KOSIS_TO_NPK`` — full KOSIS Korean name (``서울특별시``) → NPK
      short form (``서울``).
    - ``AGE_BANDS_5YR`` / ``age_to_band`` — collapse single-year age into bands
      that KOSIS publishes.
    - ``EDUCATION_NPK_BUCKETS`` — placeholder for the census education
      collapsing map; populated once we inspect the E-1 raw download.
    - ``normalize_npk_province`` / ``normalize_kosis_province`` — column-level
      helpers used in metric code.

This module is intentionally side-effect-free; it only exposes constants and
pure functions so the metrics layer can stay declarative.
"""

from __future__ import annotations

import polars as pl

PROVINCE_NPK_TO_CODE: dict[str, str] = {
    "서울":   "1100",
    "부산":   "2100",
    "대구":   "2200",
    "인천":   "2300",
    "광주":   "2400",
    "대전":   "2500",
    "울산":   "2600",
    "세종":   "2900",
    "경기":   "3100",
    "강원":   "3200",
    "충청북": "3300",
    "충청남": "3400",
    "전북":   "3500",
    "전라남": "3600",
    "경상북": "3700",
    "경상남": "3800",
    "제주":   "3900",
}
PROVINCE_CODE_TO_NPK: dict[str, str] = {v: k for k, v in PROVINCE_NPK_TO_CODE.items()}

PROVINCE_KOSIS_TO_NPK: dict[str, str] = {
    "서울특별시":     "서울",
    "부산광역시":     "부산",
    "대구광역시":     "대구",
    "인천광역시":     "인천",
    "광주광역시":     "광주",
    "대전광역시":     "대전",
    "울산광역시":     "울산",
    "세종특별자치시": "세종",
    "경기도":         "경기",
    "강원도":         "강원",
    "강원특별자치도": "강원",
    "충청북도":       "충청북",
    "충청남도":       "충청남",
    "전라북도":       "전북",
    "전북특별자치도": "전북",
    "전라남도":       "전라남",
    "경상북도":       "경상북",
    "경상남도":       "경상남",
    "제주도":         "제주",
    "제주특별자치도": "제주",
}

AGE_BANDS_5YR: list[tuple[int, int, str]] = [
    (19, 24, "19-24"),
    (25, 29, "25-29"),
    (30, 34, "30-34"),
    (35, 39, "35-39"),
    (40, 44, "40-44"),
    (45, 49, "45-49"),
    (50, 54, "50-54"),
    (55, 59, "55-59"),
    (60, 64, "60-64"),
    (65, 69, "65-69"),
    (70, 74, "70-74"),
    (75, 79, "75-79"),
    (80, 84, "80-84"),
    (85, 89, "85-89"),
    (90, 99, "90+"),
]


def age_to_band_5yr(age: int) -> str:
    """Map a single-year age to its 5-year band label."""
    for low, high, label in AGE_BANDS_5YR:
        if low <= age <= high:
            return label
    raise ValueError(f"age {age} outside expected adult range 19..99")


def add_age_band_5yr(df: pl.DataFrame, age_col: str = "age", out_col: str = "age_band") -> pl.DataFrame:
    """Add a 5-year age band column to a polars DataFrame."""
    breaks = [b[1] for b in AGE_BANDS_5YR[:-1]]
    labels = [b[2] for b in AGE_BANDS_5YR]
    return df.with_columns(
        pl.col(age_col).cut(breaks=breaks, labels=labels).alias(out_col)
    )


def normalize_npk_province(col: pl.Expr) -> pl.Expr:
    """Identity for now — NPK province values are already canonical NPK shortforms."""
    return col


def normalize_kosis_province(col: pl.Expr) -> pl.Expr:
    """Map a KOSIS Korean province name column to NPK shortform via PROVINCE_KOSIS_TO_NPK."""
    return col.replace_strict(PROVINCE_KOSIS_TO_NPK, default=None)


SEX_KOSIS_TO_NPK: dict[str, str] = {
    "남자": "남자",
    "여자": "여자",
    "남":   "남자",
    "여":   "여자",
    "Male": "남자",
    "Female": "여자",
}


EDUCATION_NPK_BUCKETS = {
    "무학": ("무학",),
    "초등학교": ("초등학교", "초등학교 졸업"),
    "중학교": ("중학교", "중학교 졸업"),
    "고등학교": ("고등학교", "고등학교 졸업"),
    "2~3년제 전문대학": ("전문대학", "전문대학 졸업", "2년제 대학 졸업", "초급대학 졸업"),
    "4년제 대학교": ("대학교", "대학교 졸업", "4년제 대학 졸업"),
    "대학원": ("대학원", "대학원 졸업", "석사", "박사"),
}
