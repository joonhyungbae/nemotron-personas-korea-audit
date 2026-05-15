"""Universe-matched NPK sensitivity for the KEIS GOMS major x occupation audit.

The headline Pillar 5 table compares GOMS recent 4-year university graduates
against all NPK records carrying a bachelor's-field label.  This script keeps
the existing Pillar 5 KSCO keyword mapper and the existing GOMS-derived
comparator, then restricts NPK to a KEIS-like cohort:

    age 23-26, education_level == "4년제 대학교", bachelors_field present.

Outputs:
  - results/metrics/keis_universe_matched.csv
  - results/metrics/keis_universe_matched.md
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT_CSV = ROOT / "results" / "metrics" / "keis_universe_matched.csv"
OUT_MD = ROOT / "results" / "metrics" / "keis_universe_matched.md"
REFERENCE_MD = ROOT / "results" / "metrics" / "npk_pillar5_external_validated.md"

NPK_DIR_CANDIDATES = [
    ROOT / "data" / "raw" / "nemotron_personas_korea",
    ROOT / "data" / "raw" / "data",
]

KSCO_ORDER = [
    "1_Managers",
    "2_Profess",
    "3_Clerical",
    "4_Service",
    "5_Sales",
    "6_Agric",
    "7_Crafts",
    "8_Plant",
    "9_Element",
]

NPK_MAJOR_ORDER = [
    "경영·행정·법",
    "공학·제조·건설",
    "교육",
    "농림어업·수의학",
    "보건·복지",
    "사회과학·언론",
    "서비스",
    "예술·인문",
    "자연과학·수학",
    "정보통신기술",
]

# Current Table 7 rows in npka_LRE_paper/sn-article.tex, in paper order.
TABLE7_CELLS = [
    ("공학·제조·건설", "8_Plant"),
    ("공학·제조·건설", "2_Profess"),
    ("공학·제조·건설", "3_Clerical"),
    ("농림어업·수의학", "6_Agric"),
    ("교육", "2_Profess"),
    ("정보통신기술", "2_Profess"),
    ("보건·복지", "2_Profess"),
    ("서비스", "4_Service"),
    ("예술·인문", "8_Plant"),
]

BACHELORS_VALUE = "4년제 대학교"
FIELD_EXCLUDE_VALUES = {"", "해당없음"}

# Copied from scripts/pillar5_major_occupation.py rather than imported, because
# that legacy script executes its full report at import time.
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

KSCO_KEYWORDS = {
    "1_Managers": ["관리자", "대표", "경영자", "임원", "이사", "본부장", "팀장", "부장", "차장", "경영기획"],
    "2_Profess": [
        "교수",
        "교사",
        "의사",
        "간호사",
        "변호사",
        "판사",
        "검사",
        "회계사",
        "엔지니어",
        "연구원",
        "약사",
        "교육강사",
        "디자이너",
        "작곡가",
        "작가",
        "기자",
        "아나운서",
        "운동선수",
    ],
    "3_Clerical": ["사무원", "비서", "경리", "서무", "총무", "인사", "회계 사무"],
    "4_Service": ["요리사", "미용사", "경비", "간병", "서비스", "배달", "여행 가이드", "베이비시터"],
    "5_Sales": ["판매", "영업", "점원", "계산원", "캐셔", "상점"],
    "6_Agric": ["농부", "어부", "임업", "양식", "농민", "낙농", "축산"],
    "7_Crafts": ["목수", "용접", "도배", "미장", "배관", "전기", "제봉", "자수", "도공"],
    "8_Plant": ["운전원", "기관사", "조종사", "오퍼레이터", "제조"],
    "9_Element": ["단순", "청소", "경비원", "주방보조", "환경미화"],
}


def map_ksco(occupation: object) -> str:
    if not isinstance(occupation, str) or not occupation.strip():
        return "0_Unknown"
    for keyword in NOT_IN_LF_KEYWORDS:
        if keyword in occupation:
            return "0_NotInLF"
    for ksco, keywords in KSCO_KEYWORDS.items():
        for keyword in keywords:
            if keyword in occupation:
                return ksco
    return "_unmapped"


def find_npk_parquets() -> list[Path]:
    for base in NPK_DIR_CANDIDATES:
        patterns = [base / "train-*.parquet", base / "data" / "train-*.parquet"]
        parquets: list[Path] = []
        for pattern in patterns:
            parquets.extend(sorted(pattern.parent.glob(pattern.name)))
        if parquets:
            return sorted(parquets)
    raise FileNotFoundError("No NPK parquet shards found in expected raw-data locations.")


def markdown_table_after_heading(path: Path, heading: str) -> pd.DataFrame:
    lines = path.read_text(encoding="utf-8").splitlines()
    try:
        start = lines.index(heading)
    except ValueError as exc:
        raise RuntimeError(f"Heading not found in {path}: {heading}") from exc

    table_lines: list[str] = []
    started = False
    for line in lines[start + 1 :]:
        if line.startswith("|"):
            table_lines.append(line)
            started = True
        elif started:
            break

    rows = [[part.strip() for part in line.split("|")[1:-1]] for line in table_lines]
    if len(rows) < 3:
        raise RuntimeError(f"Markdown table under {heading} is empty or malformed.")

    df = pd.DataFrame(rows[2:], columns=rows[0])
    for col in ["korea_pct", "npk_pct", "delta_pp"]:
        df[col] = df[col].str.replace("**", "", regex=False).astype(float)
    return df


def load_reference_table() -> pd.DataFrame:
    df = markdown_table_after_heading(REFERENCE_MD, "## Full current-job table")
    df = df.set_index(["major", "ksco"]).sort_index()
    return df


def load_matched_npk() -> tuple[pd.DataFrame, dict[str, int]]:
    cols = ["age", "education_level", "bachelors_field", "occupation"]
    df = pd.concat(
        [pd.read_parquet(path, columns=cols) for path in find_npk_parquets()],
        ignore_index=True,
    )

    field = df["bachelors_field"].fillna("").astype(str).str.strip()
    matched = df[
        df["age"].between(23, 26, inclusive="both")
        & df["education_level"].eq(BACHELORS_VALUE)
        & ~field.isin(FIELD_EXCLUDE_VALUES)
    ].copy()
    matched["bachelors_field"] = matched["bachelors_field"].astype(str).str.strip()
    matched["ksco"] = matched["occupation"].map(map_ksco)

    analytic = matched[~matched["ksco"].isin(["0_Unknown", "0_NotInLF", "_unmapped"])].copy()
    analytic = analytic[analytic["bachelors_field"].isin(NPK_MAJOR_ORDER)].copy()

    counts = {
        "n_all_npk": int(len(df)),
        "n_matched_records": int(len(matched)),
        "n_matched_mapped_employed": int(len(analytic)),
    }
    return analytic, counts


def matched_joint_pct(analytic: pd.DataFrame) -> pd.DataFrame:
    joint = pd.crosstab(analytic["bachelors_field"], analytic["ksco"])
    joint = joint.reindex(index=NPK_MAJOR_ORDER, columns=KSCO_ORDER, fill_value=0)
    return joint.div(joint.sum(axis=1), axis=0).fillna(0.0) * 100.0


def build_output(reference: pd.DataFrame, matched_pct: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for major, ksco in TABLE7_CELLS:
        ref = reference.loc[(major, ksco)]
        keis_pct = float(ref["korea_pct"])
        npk_full_pct = float(ref["npk_pct"])
        npk_matched_pct = float(matched_pct.loc[major, ksco])
        delta_full = npk_full_pct - keis_pct
        delta_matched = npk_matched_pct - keis_pct
        rows.append(
            {
                "major": major,
                "ksco": ksco,
                "npk_full_pct": npk_full_pct,
                "npk_keis_matched_pct": npk_matched_pct,
                "keis_pct": keis_pct,
                "delta_full": delta_full,
                "delta_matched": delta_matched,
                "delta_shrinkage_pp": abs(delta_full) - abs(delta_matched),
            }
        )
    return pd.DataFrame(rows)


def write_markdown(out: pd.DataFrame, counts: dict[str, int]) -> None:
    lookup = out.set_index(["major", "ksco"])
    eng_plant = lookup.loc[("공학·제조·건설", "8_Plant")]
    eng_prof = lookup.loc[("공학·제조·건설", "2_Profess")]
    edu_prof = lookup.loc[("교육", "2_Profess")]
    ict_prof = lookup.loc[("정보통신기술", "2_Profess")]
    health_prof = lookup.loc[("보건·복지", "2_Profess")]
    service = lookup.loc[("서비스", "4_Service")]

    lines = [
        f"Filter: `age` 23--26, `education_level == \"{BACHELORS_VALUE}\"`, and `bachelors_field` not in {sorted(FIELD_EXCLUDE_VALUES)!r}; n={counts['n_matched_records']:,} before KSCO employment mapping and n={counts['n_matched_mapped_employed']:,} mapped-employed analytic records.",
        f"Engineering->8_Plant does not shrink: delta moves from {eng_plant['delta_full']:.2f}pp to {eng_plant['delta_matched']:.2f}pp (shrinkage {eng_plant['delta_shrinkage_pp']:.2f}pp), while Engineering->2_Profess widens from {eng_prof['delta_full']:.2f}pp to {eng_prof['delta_matched']:.2f}pp.",
        f"Education->2_Profess widens from {edu_prof['delta_full']:.2f}pp to {edu_prof['delta_matched']:.2f}pp; ICT->2_Profess widens from {ict_prof['delta_full']:.2f}pp to {ict_prof['delta_matched']:.2f}pp; Health/Welfare->2_Profess widens from {health_prof['delta_full']:.2f}pp to {health_prof['delta_matched']:.2f}pp.",
        f"Among the nine Table 7 cells, only Service->4_Service materially shrinks ({service['delta_full']:.2f}pp to {service['delta_matched']:.2f}pp); the KEIS-universe restriction explains little of the headline -14/-23/-35/-42pp gaps and leaves the mismatch verdict unchanged.",
    ]
    OUT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    reference = load_reference_table()
    analytic, counts = load_matched_npk()
    matched_pct = matched_joint_pct(analytic)
    out = build_output(reference, matched_pct)

    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    out.round(
        {
            "npk_full_pct": 2,
            "npk_keis_matched_pct": 2,
            "keis_pct": 2,
            "delta_full": 2,
            "delta_matched": 2,
            "delta_shrinkage_pp": 2,
        }
    ).to_csv(OUT_CSV, index=False)
    write_markdown(out, counts)

    print(f"Wrote {OUT_CSV}")
    print(f"Wrote {OUT_MD}")


if __name__ == "__main__":
    main()
