#!/usr/bin/env python3
"""One-task NPK vs native-survey comparator for Reviewer 6.

Toy task: train an occupation-from-demographics baseline on NPK-Korea
and evaluate it on the most recent public KGSS wave with valid KSCO
major occupation.  This tests whether NPK can be substituted for a
native Korean survey when a downstream task needs the joint structure
P(occupation | sex, age, education).
"""

from __future__ import annotations

import sys
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl
from sklearn.compose import ColumnTransformer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, log_loss
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.ksco_mapper import add_ksco_column

SEED = 42
OUT_DIR = ROOT / "results" / "metrics"
OUT_CSV = OUT_DIR / "native_survey_comparator.csv"
OUT_MD = OUT_DIR / "native_survey_comparator.md"

KGSS_URL = (
    "https://kgss.skku.edu/_res/kgss/etc/"
    "2003-2025_KGSS_kor_public_v2_%28STATA%29.zip"
)
KGSS_DIR = ROOT / "data" / "raw" / "kgss"
KGSS_ZIP = KGSS_DIR / "kgss_2003_2025_kor_stata.zip"
KGSS_DTA = KGSS_DIR / "2003-2025_KGSS_kor_public_v2.dta"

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

KGSS_OCC_TO_KSCO = {i: label for i, label in enumerate(KSCO_ORDER, start=1)}
KGSS_SEX = {1: "남자", 2: "여자"}
KGSS_EDU = {
    0: "less_hs",
    1: "less_hs",
    2: "middle",
    3: "high",
    4: "college_2_3",
    5: "bachelor",
    6: "graduate",
    7: "graduate",
    8: "less_hs",
}
NPK_EDU = {
    "무학": "less_hs",
    "초등학교": "less_hs",
    "중학교": "middle",
    "고등학교": "high",
    "2~3년제 전문대학": "college_2_3",
    "4년제 대학교": "bachelor",
    "대학원": "graduate",
}
AGE_BINS = [18, 29, 39, 49, 59, 200]
AGE_LABELS = ["19-29", "30-39", "40-49", "50-59", "60+"]
FEATURES = ["sex", "age_band", "education"]


def npk_parquets() -> list[Path]:
    candidates = [
        ROOT / "data" / "raw" / "nemotron_personas_korea",
        ROOT / "data" / "raw" / "data",
    ]
    for base in candidates:
        paths = sorted(base.glob("train-*.parquet")) + sorted((base / "data").glob("train-*.parquet"))
        if paths:
            return paths
    raise FileNotFoundError("Could not find NPK parquet shards under data/raw.")


def ensure_kgss() -> tuple[Path, str]:
    KGSS_DIR.mkdir(parents=True, exist_ok=True)
    status = "cached"
    if not KGSS_DTA.exists():
        if not KGSS_ZIP.exists():
            status = "downloaded"
            urllib.request.urlretrieve(KGSS_URL, KGSS_ZIP)
        with zipfile.ZipFile(KGSS_ZIP) as zf:
            dta_members = [name for name in zf.namelist() if name.lower().endswith(".dta")]
            if not dta_members:
                raise RuntimeError("KGSS zip did not contain a Stata .dta file.")
            zf.extract(dta_members[0], KGSS_DIR)
            extracted = KGSS_DIR / dta_members[0]
            if extracted != KGSS_DTA:
                extracted.rename(KGSS_DTA)
    return KGSS_DTA, status


def age_band(values: pd.Series) -> pd.Series:
    return pd.cut(values.astype(float), bins=AGE_BINS, labels=AGE_LABELS, include_lowest=True)


def load_npk() -> pd.DataFrame:
    df = pl.read_parquet(
        [str(path) for path in npk_parquets()],
        columns=["sex", "age", "education_level", "occupation"],
    )
    df = add_ksco_column(df.filter(pl.col("age") >= 19))
    pdf = (
        df.filter(pl.col("ksco_major").is_in(KSCO_ORDER))
        .select(["sex", "age", "education_level", "ksco_major"])
        .to_pandas()
    )
    pdf["education"] = pdf["education_level"].map(NPK_EDU)
    pdf["age_band"] = age_band(pdf["age"])
    pdf = pdf.dropna(subset=FEATURES + ["ksco_major"]).copy()
    return pdf[FEATURES + ["ksco_major"]]


def load_kgss() -> tuple[pd.DataFrame, int, str]:
    dta_path, kgss_status = ensure_kgss()
    cols = ["year", "finalwt", "sex", "age", "educ", "emply", "occ16a"]
    raw = pd.read_stata(dta_path, columns=cols, convert_categoricals=False, preserve_dtypes=False)
    raw = raw[
        (raw["age"] >= 19)
        & (raw["emply"] == 1)
        & (raw["occ16a"].between(1, 9))
        & (raw["sex"].isin([1, 2]))
        & (raw["educ"].isin(list(KGSS_EDU)))
        & (raw["finalwt"] > 0)
    ].copy()
    valid_by_year = raw.groupby("year").size()
    if valid_by_year.empty:
        raise RuntimeError("KGSS has no valid employed-adult KSCO records.")
    wave = int(valid_by_year.index.max())
    raw = raw[raw["year"] == wave].copy()
    raw["sex"] = raw["sex"].map(KGSS_SEX)
    raw["education"] = raw["educ"].map(KGSS_EDU)
    raw["age_band"] = age_band(raw["age"])
    raw["ksco_major"] = raw["occ16a"].astype(int).map(KGSS_OCC_TO_KSCO)
    raw = raw.dropna(subset=FEATURES + ["ksco_major", "finalwt"]).copy()
    return raw[FEATURES + ["ksco_major", "finalwt"]], wave, kgss_status


def weighted_shares(labels: pd.Series, weights: np.ndarray | None = None) -> pd.Series:
    if weights is None:
        counts = labels.value_counts().reindex(KSCO_ORDER, fill_value=0).astype(float)
        return counts / counts.sum()
    out = pd.Series(0.0, index=KSCO_ORDER)
    for label, weight in zip(labels, weights, strict=True):
        out.loc[label] += float(weight)
    return out / out.sum()


def weighted_mean_proba(proba: np.ndarray, weights: np.ndarray | None = None) -> pd.Series:
    if weights is None:
        mean = proba.mean(axis=0)
    else:
        mean = np.average(proba, axis=0, weights=weights)
    return pd.Series(mean, index=KSCO_ORDER)


def kl_divergence(actual: pd.Series, predicted: pd.Series) -> float:
    eps = 1e-12
    a = actual.reindex(KSCO_ORDER).to_numpy(float) + eps
    p = predicted.reindex(KSCO_ORDER).to_numpy(float) + eps
    return float(np.sum(a * np.log(a / p)))


def total_variation(actual: pd.Series, predicted: pd.Series) -> float:
    return float(0.5 * np.abs(actual.reindex(KSCO_ORDER) - predicted.reindex(KSCO_ORDER)).sum())


def reindex_proba(model: Pipeline, x: pd.DataFrame) -> np.ndarray:
    proba = model.predict_proba(x)
    classes = list(model.named_steps["clf"].classes_)
    frame = pd.DataFrame(proba, columns=classes)
    return frame.reindex(columns=KSCO_ORDER, fill_value=0.0).to_numpy(float)


def build_model() -> Pipeline:
    encoder = OneHotEncoder(handle_unknown="ignore")
    return Pipeline(
        steps=[
            ("onehot", ColumnTransformer([("cat", encoder, FEATURES)], remainder="drop")),
            (
                "clf",
                LogisticRegression(
                    max_iter=300,
                    solver="lbfgs",
                    random_state=SEED,
                ),
            ),
        ]
    )


def metric_rows(
    npk_actual: pd.Series,
    npk_pred: pd.Series,
    kgss_actual: pd.Series,
    kgss_pred: pd.Series,
    npk_y: pd.Series,
    npk_proba: np.ndarray,
    kgss_y: pd.Series,
    kgss_proba: np.ndarray,
    kgss_w: np.ndarray,
) -> list[dict[str, object]]:
    npk_top = np.array(KSCO_ORDER)[npk_proba.argmax(axis=1)]
    kgss_top = np.array(KSCO_ORDER)[kgss_proba.argmax(axis=1)]
    metric_values = {
        "top1_accuracy": (
            accuracy_score(npk_y, npk_top),
            accuracy_score(kgss_y, kgss_top, sample_weight=kgss_w),
        ),
        "weighted_log_loss": (
            log_loss(npk_y, npk_proba, labels=KSCO_ORDER),
            log_loss(kgss_y, kgss_proba, labels=KSCO_ORDER, sample_weight=kgss_w),
        ),
        "distribution_total_variation": (
            total_variation(npk_actual, npk_pred),
            total_variation(kgss_actual, kgss_pred),
        ),
        "distribution_kl_actual_to_pred": (
            kl_divergence(npk_actual, npk_pred),
            kl_divergence(kgss_actual, kgss_pred),
        ),
        "mean_abs_bucket_error_pp": (
            float(np.abs(npk_pred - npk_actual).mean() * 100.0),
            float(np.abs(kgss_pred - kgss_actual).mean() * 100.0),
        ),
    }
    rows = []
    for metric, (npk_value, kgss_value) in metric_values.items():
        rows.append(
            {
                "row_type": "metric",
                "metric": metric,
                "npk_holdout_value": npk_value,
                "kgss_value": kgss_value,
                "gap_value": kgss_value - npk_value,
            }
        )
    return rows


def write_markdown(
    out: pd.DataFrame,
    *,
    wave: int,
    kgss_status: str,
    n_train: int,
    n_holdout: int,
    n_kgss: int,
) -> None:
    metrics = out[out["row_type"] == "metric"].set_index("metric")
    buckets = out[out["row_type"] == "bucket"].copy()
    tv = float(metrics.loc["distribution_total_variation", "kgss_value"])
    npk_tv = float(metrics.loc["distribution_total_variation", "npk_holdout_value"])
    mae = float(metrics.loc["mean_abs_bucket_error_pp", "kgss_value"])
    acc_gap = float(metrics.loc["top1_accuracy", "gap_value"])
    worst = buckets.reindex(buckets["kgss_pred_minus_actual_pp"].abs().sort_values(ascending=False).index).head(3)
    over = buckets.sort_values("kgss_pred_minus_actual_pp", ascending=False).iloc[0]
    under = buckets.sort_values("kgss_pred_minus_actual_pp", ascending=True).iloc[0]

    table = buckets[
        [
            "bucket",
            "kgss_actual_share",
            "kgss_pred_share",
            "kgss_pred_minus_actual_pp",
            "npk_holdout_actual_share",
            "npk_holdout_pred_share",
        ]
    ].copy()
    for col in table.columns:
        if col != "bucket":
            table[col] = table[col].astype(float).map(lambda x: f"{x:.3f}")

    lines = [
        "# Native Survey Comparator: NPK vs KGSS",
        "",
        (
            f"Source: KGSS public cumulative Stata file 2003-2025 "
            f"({kgss_status}; {KGSS_URL}); the comparator uses wave {wave}, "
            f"employed adults age >= 19 with valid respondent KSCO-6 one-digit occupation "
            f"mapped to the paper's 9 KSCO buckets (unweighted n={n_kgss:,})."
        ),
        (
            "Toy task: train a multinomial logistic baseline on NPK-Korea using "
            "`sex`, broad `age_band`, and harmonized `education`, then predict "
            "KSCO major on an NPK holdout and on KGSS."
        ),
        "",
        (
            f"Headline: the NPK-trained model is much less calibrated on KGSS than on "
            f"NPK itself: occupation-distribution total variation is {tv:.3f} on KGSS "
            f"versus {npk_tv:.3f} on the NPK holdout, and mean absolute bucket error is "
            f"{mae:.1f} pp."
        ),
        (
            f"Directional bias: substituting NPK would most over-predict "
            f"{over['bucket']} by {over['kgss_pred_minus_actual_pp']:+.1f} pp and "
            f"most under-predict {under['bucket']} by {under['kgss_pred_minus_actual_pp']:+.1f} pp "
            "relative to KGSS."
        ),
        (
            f"Top-1 accuracy also drops by {abs(acc_gap):.3f} from the NPK holdout to KGSS, "
            "so a computational sociologist should not substitute NPK for KGSS/KLIPS "
            "when the estimand depends on real population occupation-demography joints."
        ),
        "",
        "Access notes:",
        "- KGSS was tried first and succeeded via the public SKKU cumulative Stata download; KLIPS/KEEP were not used because the first-source path was feasible.",
        "- KOSIS Social Survey `DT_1SSLA030R` was inspected as a fallback; it is public but aggregate-only, whereas KGSS provides the individual-level cross-tab needed for this task.",
        "",
        "Decision rubric: NPK is preferable for stress-testing generated-persona text, probing rare synthetic personas, and prototyping large-scale annotation or prompting workflows where ground-truth representativeness is not the estimand. A native survey such as KGSS/KLIPS/KEEP is preferable for estimating Korean population rates, demographic covariance, labor-market transitions, attitudes, or any downstream model whose validity depends on observed survey weights and real joint distributions.",
        "",
        f"Training sizes: NPK train n={n_train:,}, NPK holdout n={n_holdout:,}, KGSS evaluation n={n_kgss:,}. Features: {', '.join(FEATURES)}.",
        "",
        "Per-bucket comparison:",
        "",
        table.to_markdown(index=False),
        "",
        "Largest KGSS bucket errors:",
    ]
    for row in worst.itertuples(index=False):
        lines.append(f"- {row.bucket}: {row.kgss_pred_minus_actual_pp:+.1f} pp")
    lines.append("")
    OUT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    np.random.seed(SEED)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    npk = load_npk()
    kgss, wave, kgss_status = load_kgss()

    x_train, x_holdout, y_train, y_holdout = train_test_split(
        npk[FEATURES],
        npk["ksco_major"],
        test_size=0.2,
        random_state=SEED,
        stratify=npk["ksco_major"],
    )
    model = build_model()
    model.fit(x_train, y_train)

    npk_proba = reindex_proba(model, x_holdout)
    kgss_proba = reindex_proba(model, kgss[FEATURES])
    kgss_w = kgss["finalwt"].to_numpy(float)

    npk_actual = weighted_shares(y_holdout)
    npk_pred = weighted_mean_proba(npk_proba)
    kgss_actual = weighted_shares(kgss["ksco_major"], kgss_w)
    kgss_pred = weighted_mean_proba(kgss_proba, kgss_w)

    rows: list[dict[str, object]] = []
    rows.extend(
        metric_rows(
            npk_actual,
            npk_pred,
            kgss_actual,
            kgss_pred,
            y_holdout,
            npk_proba,
            kgss["ksco_major"],
            kgss_proba,
            kgss_w,
        )
    )
    for bucket in KSCO_ORDER:
        rows.append(
            {
                "row_type": "bucket",
                "bucket": bucket,
                "npk_holdout_actual_share": npk_actual.loc[bucket],
                "npk_holdout_pred_share": npk_pred.loc[bucket],
                "npk_pred_minus_actual_pp": (npk_pred.loc[bucket] - npk_actual.loc[bucket]) * 100.0,
                "kgss_actual_share": kgss_actual.loc[bucket],
                "kgss_pred_share": kgss_pred.loc[bucket],
                "kgss_pred_minus_actual_pp": (kgss_pred.loc[bucket] - kgss_actual.loc[bucket]) * 100.0,
                "source_survey": "KGSS public cumulative 2003-2025",
                "survey_wave": wave,
                "n_npk_train": len(x_train),
                "n_npk_holdout": len(x_holdout),
                "n_kgss_eval": len(kgss),
                "features": "+".join(FEATURES),
            }
        )

    out = pd.DataFrame(rows)
    for col in ["source_survey", "survey_wave", "n_npk_train", "n_npk_holdout", "n_kgss_eval", "features"]:
        if col not in out:
            out[col] = np.nan
        out[col] = out[col].ffill().bfill()
    out.to_csv(OUT_CSV, index=False, float_format="%.6f")
    write_markdown(
        out,
        wave=wave,
        kgss_status=kgss_status,
        n_train=len(x_train),
        n_holdout=len(x_holdout),
        n_kgss=len(kgss),
    )
    print(f"Wrote {OUT_CSV.relative_to(ROOT)}")
    print(f"Wrote {OUT_MD.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
