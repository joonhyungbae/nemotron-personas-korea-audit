"""Common-schema adapter across the Nemotron-Personas sovereign-AI family.

Inputs:
    Locale-specific parquet shards under data/raw/{korea|usa|japan}/.

Outputs:
    polars LazyFrames with a unified column set so cross-lingual metrics
    operate on the same field names across NPK-Korea / NPK-USA / NPK-Japan.

Schema intersection (19 columns shared by all 3 locales):
    uuid, country
    6 persona narratives: professional, sports, arts, travel, culinary, persona
    6 attribute texts: cultural_background, skills_and_expertise(+list),
                       hobbies_and_interests(+list), career_goals_and_ambitions
    5 demographics: sex, age, marital_status, education_level, occupation

Locale-specific geo column collapsed into single ``geo_primary`` field:
    Korea  → province (17 si/do short form)
    USA    → state    (52 incl. DC + territories)
    Japan  → prefecture (47 todofuken)

Plus a ``locale`` column tagging the source dataset.

Citation defense:
    - Same persona-generation framework (NVIDIA Nemotron) across 3 locales
      controls for generator effects, isolating language + cultural-grounding
      variance. This is exactly the cross-lingual setup audit_strategy_v2.md
      §0 requires for the T(j,L) cross-lingual transferability index.
"""

from __future__ import annotations

from pathlib import Path

import polars as pl

from src import REPO_ROOT, setup_logging

LOG = setup_logging("common_schema")

LOCALE_DIRS = {
    "korea":     REPO_ROOT / "data" / "raw" / "data",   # legacy layout
    "usa":       REPO_ROOT / "data" / "raw" / "usa",
    "japan":     REPO_ROOT / "data" / "raw" / "japan",
    "india":     REPO_ROOT / "data" / "raw" / "india",
    "brazil":    REPO_ROOT / "data" / "raw" / "brazil",
    "singapore": REPO_ROOT / "data" / "raw" / "singapore",
    "france":    REPO_ROOT / "data" / "raw" / "france",
}

# Geo column per locale (locale-specific name → unified ``geo_primary``)
GEO_COL_PER_LOCALE = {
    "korea":     "province",
    "usa":       "state",
    "japan":     "prefecture",
    "india":     "state",          # India also has district/zone
    "brazil":    "state",          # Brazil also has municipality
    "singapore": "planning_area",  # city-state, no province level
    "france":    "departement",    # France also has commune
}

# Locale-specific female sex label(s) — list because India encodes the same
# binary in three transliterations (English / Romanised Hindi / Devanagari).
FEMALE_LABELS_PER_LOCALE: dict[str, list[str]] = {
    "korea":     ["여자"],
    "usa":       ["Female"],
    "japan":     ["女"],
    "india":     ["Female", "Mahila", "महिला"],
    "brazil":    ["Feminino"],
    "singapore": ["Female"],
    "france":    ["Femme"],
}

# Backwards-compat single-label form (first item) for old metric code.
FEMALE_LABEL_PER_LOCALE: dict[str, str] = {
    k: v[0] for k, v in FEMALE_LABELS_PER_LOCALE.items()
}


def is_female_expr(locale: str):
    """Return a polars expression that evaluates to True for any female-encoding label in `locale`."""
    import polars as _pl
    labels = FEMALE_LABELS_PER_LOCALE[locale]
    return _pl.col("sex").is_in(labels)

COMMON_COLS = [
    "uuid",
    "country",
    "professional_persona",
    "sports_persona",
    "arts_persona",
    "travel_persona",
    "culinary_persona",
    "persona",
    "cultural_background",
    "skills_and_expertise",
    "skills_and_expertise_list",
    "hobbies_and_interests",
    "hobbies_and_interests_list",
    "career_goals_and_ambitions",
    "sex",
    "age",
    "marital_status",
    "education_level",
    "occupation",
]


def _parquet_paths(locale: str) -> list[Path]:
    p = LOCALE_DIRS[locale]
    paths = sorted(p.rglob("*.parquet"))
    if not paths:
        raise FileNotFoundError(f"No parquet under {p} for locale={locale}")
    return paths


def load_locale_unified(locale: str, lazy: bool = True) -> pl.LazyFrame | pl.DataFrame:
    """Return a frame with the 19 common columns + ``geo_primary`` + ``locale``."""
    if locale not in LOCALE_DIRS:
        raise ValueError(f"unknown locale: {locale}; pick from {list(LOCALE_DIRS)}")
    paths = _parquet_paths(locale)
    geo_src = GEO_COL_PER_LOCALE[locale]
    lf = pl.scan_parquet([str(p) for p in paths])
    avail = set(lf.collect_schema().names())
    keep = [c for c in COMMON_COLS if c in avail]
    missing = [c for c in COMMON_COLS if c not in avail]
    if missing:
        LOG.warning("locale=%s missing common columns: %s", locale, missing)
    lf = lf.select(keep + [pl.col(geo_src).alias("geo_primary")])
    lf = lf.with_columns(pl.lit(locale).alias("locale"))
    if lazy:
        return lf
    return lf.collect()


def load_all_unified(lazy: bool = True) -> pl.LazyFrame | pl.DataFrame:
    """Concat all 3 locales into one unified frame (3M rows when materialised)."""
    frames = [load_locale_unified(loc, lazy=True) for loc in LOCALE_DIRS]
    out = pl.concat(frames, how="vertical")
    return out if lazy else out.collect()


def quick_summary() -> pl.DataFrame:
    """Per-locale row count + sex breakdown + age range, sanity check."""
    rows = []
    for loc in LOCALE_DIRS:
        df = load_locale_unified(loc, lazy=False)
        sex_share = (
            df.group_by("sex")
            .len()
            .with_columns((pl.col("len") / df.height).alias("share"))
            .sort("share", descending=True)
        )
        rows.append({
            "locale": loc,
            "n_rows": df.height,
            "n_sex_classes": df["sex"].n_unique(),
            "sex_top": sex_share.row(0)[0] if sex_share.height else None,
            "sex_top_share": float(sex_share.row(0)[2]) if sex_share.height else None,
            "age_min": int(df["age"].min()),
            "age_max": int(df["age"].max()),
            "n_geo_classes": df["geo_primary"].n_unique(),
            "n_occupations": df["occupation"].n_unique(),
            "n_education_levels": df["education_level"].n_unique(),
        })
    return pl.DataFrame(rows)


if __name__ == "__main__":
    print(quick_summary())
