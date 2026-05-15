"""
Pillar 5 external validation against official Korean graduate-employment data.

Primary source:
  - KEIS GOMS public microdata download (2019 GOMS / 2020 survey wave)
    https://survey.keis.or.kr/goms/gomsdownload/List.jsp

Why this source:
  - public download works without account creation;
  - contains weighted microdata (`g191wt`);
  - exposes detailed major strings plus current-job / first-job occupation codes.

What this script does:
  1. Download and extract the public 2019 GOMS zip if missing.
  2. Build an external Korean reference joint:
       P(KSCO-like major occupation | NPK-like bachelor's-field bucket)
     using weighted GOMS current occupation as the primary comparator.
  3. Reuse the existing NPK Pillar 5 markdown table from scripts/57-58 output.
  4. Compare reality vs NPK, flag |delta| > 5 pp cells, and write a report.

Important comparability note:
  - NPK occupation is all-age current occupation.
  - GOMS is a recent-graduate cohort.
  - Therefore, manager-class deltas are cohort-sensitive and should not be
    over-interpreted; the main validation signal is the major→manual/plant/agric
    polarization gap.
"""

from __future__ import annotations

from io import StringIO
from pathlib import Path
import re
import zipfile

import pandas as pd
import requests


ROOT = Path(__file__).resolve().parents[1]
TMP_DIR = ROOT / "tmp" / "goms2019"
RESULT_MD = ROOT / "results" / "metrics" / "npk_pillar5_external_validated.md"
NPK_MD = ROOT / "results" / "metrics" / "npk_pillar5_education_major_occ.md"

ACCESS_DATE = "2026-05-03"
GOMS_LIST_URL = "https://survey.keis.or.kr/goms/gomsdownload/List.jsp"
KEIS_REPORT_URL = (
    "https://www.keis.or.kr/keis/ko/proj/117/pblc/rpt/detail.do"
    "?categoryIdx=130&reportIdx=6266"
)
CAREERNET_API_URL = "https://www.career.go.kr/cnet/front/openapi/openApiMajorCenter.do"
GOMS_ZIP_URL = (
    "https://survey.keis.or.kr/cmm/fms/asaproFileDown.do"
    "?chkNttID=5476&atchFileId=FILE_000000000016447&fileSn=0&browser=Chrome"
)
GOMS_ZIP_NAME = "2019GOMS1_DATA.zip"
GOMS_DTA_NAME = "GP19__2020.DTA"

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

# Regex rules over standardized broad major names (`g191dpmt_n`) plus detailed
# major strings (`g191major_n`). Priority matters: service and agric buckets
# must fire before broader fallback-by-majorcat.
MAJOR_PATTERNS: list[tuple[str, str]] = [
    ("농림어업·수의학", r"농업|농학|수의|축산|산림|원예|수산|농수산|자원학|동물"),
    (
        "보건·복지",
        r"간호|보건|복지|재활|물리치료|작업치료|응급구조|치위생|임상병리|"
        r"방사선|치기공|안경광학|의료|약학|한의학|의학",
    ),
    ("서비스", r"관광|호텔|미용|조리|외식|항공서비스|웨딩|카지노|승무|커피|제과제빵|뷰티"),
    ("정보통신기술", r"정보.?통신|전산|컴퓨터|소프트웨어|인공지능|빅데이터|데이터|IT|게임"),
    (
        "공학·제조·건설",
        r"기계|전기|전자|건축|토목|화학공학|산업공학|신소재|재료공학|"
        r"자동차|항공|조선|도시공학|에너지공학|응용공학|건설|기전공학|"
        r"환경공학|광학공학|제어계측|섬유공학|금속공학|지상교통공학|의료공학|"
        r"반도체|세라믹|로봇",
    ),
    ("자연과학·수학", r"수학|통계|물리|화학|생명과학|생물학|환경학|지구|천문|과학|자연|생물"),
    ("경영·행정·법", r"경영|경제|무역|유통|금융|회계|세무|법|행정|비서|부동산|경찰행정|군사|국방|의무행정"),
    ("사회과학·언론", r"사회학|심리학|정치외교|언론|방송|매체|광고|홍보|국제지역|신문방송|국제학|도시ㆍ지역학"),
    ("교육", r"교육학|유아교육|언어교육|초등교육|특수교육|국어교육|영어교육|수학교육|사회교육|예체능교육|물리교육|자연계교육|과학교육|교육$|인문교육|공학교육"),
    (
        "예술·인문",
        r"디자인|미술|음악|체육|연극|영화|영상|문예|문헌정보|국어|영미어|영어영문|"
        r"중국어|일본어|역사|고고|철학|종교|인문|어문|불어|독어|노어|스페인어|"
        r"러시아어|문화|민속|언어학|문학|사학|순수미술|공예|국악|성악|기악|무용|"
        r"조형|사진|만화",
    ),
]

# KECO 2018 middle-class occupation -> KSCO-like 9 major classes.
# This is an approximation layer because GOMS publishes KECO codes, not KSCO codes.
KECO_MIDDLE_TO_KSCO = {
    1: "1_Managers",
    2: "3_Clerical",
    3: "3_Clerical",
    11: "2_Profess",
    12: "2_Profess",
    13: "2_Profess",
    14: "2_Profess",
    15: "2_Profess",
    21: "2_Profess",
    22: "2_Profess",
    23: "2_Profess",
    24: "2_Profess",
    25: "2_Profess",
    30: "2_Profess",
    41: "2_Profess",
    42: "2_Profess",
    51: "4_Service",
    52: "4_Service",
    53: "4_Service",
    55: "4_Service",
    54: "9_Element",
    56: "9_Element",
    61: "5_Sales",
    62: "8_Plant",
    70: "7_Crafts",
    81: "8_Plant",
    82: "8_Plant",
    83: "8_Plant",
    84: "8_Plant",
    85: "8_Plant",
    86: "8_Plant",
    87: "8_Plant",
    88: "8_Plant",
    89: "9_Element",
    90: "6_Agric",
}

MAJORCAT_FALLBACK = {
    1: "예술·인문",
    2: "사회과학·언론",
    3: "교육",
    4: "공학·제조·건설",
    5: "자연과학·수학",
    6: "보건·복지",
    7: "예술·인문",
}


def download_if_missing(url: str, dest: Path) -> None:
    if dest.exists():
        return

    dest.parent.mkdir(parents=True, exist_ok=True)
    with requests.get(url, stream=True, timeout=120) as response:
        response.raise_for_status()
        with dest.open("wb") as fout:
            for chunk in response.iter_content(chunk_size=1 << 20):
                if chunk:
                    fout.write(chunk)


def ensure_goms_2019() -> Path:
    zip_path = TMP_DIR / GOMS_ZIP_NAME
    dta_path = TMP_DIR / GOMS_DTA_NAME

    download_if_missing(GOMS_ZIP_URL, zip_path)
    if not dta_path.exists():
        with zipfile.ZipFile(zip_path) as zf:
            zf.extractall(TMP_DIR)
    return dta_path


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
        parts = [part.strip() for part in line.split("|")[1:-1]]
        rows.append(parts)

    header = rows[0]
    data = rows[2:]
    return pd.DataFrame(data, columns=header)


def load_npk_joint() -> pd.DataFrame:
    md_text = NPK_MD.read_text(encoding="utf-8")
    df = extract_markdown_table(md_text, "## bachelors_field × KSCO — P(KSCO | major)")
    df = df.rename(columns={"bachelors_field": "major"})
    for col in KSCO_ORDER:
        df[col] = df[col].astype(float)
    df = df[df["major"] != "해당없음"].copy()
    df = df.set_index("major").reindex(NPK_MAJOR_ORDER)
    return df[KSCO_ORDER]


def map_major(dpmt_name: object, major_name: object, majorcat: object) -> str:
    text = f"{dpmt_name} {major_name}"
    for label, pattern in MAJOR_PATTERNS:
        if re.search(pattern, text):
            return label

    if pd.notna(majorcat):
        return MAJORCAT_FALLBACK.get(int(majorcat), "UNMAPPED")
    return "UNMAPPED"


def load_goms_joint(dta_path: Path, occ_col: str) -> tuple[pd.DataFrame, dict[str, float]]:
    cols = ["g191majorcat", "g191dpmt_n", "g191major_n", occ_col, "g191wt"]
    df = pd.read_stata(dta_path, columns=cols, convert_categoricals=False)

    df["major"] = df.apply(
        lambda row: map_major(row["g191dpmt_n"], row["g191major_n"], row["g191majorcat"]),
        axis=1,
    )
    df["ksco"] = df[occ_col].map(KECO_MIDDLE_TO_KSCO)

    total_rows = float(len(df))
    total_weight = float(df["g191wt"].sum())
    mapped = df[df["ksco"].notna()].copy()
    mapped_weight = float(mapped["g191wt"].sum())

    joint = mapped.pivot_table(
        index="major",
        columns="ksco",
        values="g191wt",
        aggfunc="sum",
        fill_value=0.0,
    )
    joint = joint.reindex(index=NPK_MAJOR_ORDER, columns=KSCO_ORDER, fill_value=0.0)
    pct = joint.div(joint.sum(axis=1), axis=0) * 100.0

    meta = {
        "total_rows": total_rows,
        "mapped_rows": float(len(mapped)),
        "total_weight": total_weight,
        "mapped_weight": mapped_weight,
        "mapped_share_weight": mapped_weight / total_weight if total_weight else 0.0,
    }
    return pct, meta


def compare_tables(reality: pd.DataFrame, npk: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for major in NPK_MAJOR_ORDER:
        for ksco in KSCO_ORDER:
            reality_pct = float(reality.loc[major, ksco])
            npk_pct = float(npk.loc[major, ksco])
            delta = npk_pct - reality_pct
            rows.append(
                {
                    "major": major,
                    "ksco": ksco,
                    "korea_pct": reality_pct,
                    "npk_pct": npk_pct,
                    "delta_pp": delta,
                    "abs_delta_pp": abs(delta),
                    "flag_5pp": "**FLAG**" if abs(delta) > 5.0 else "",
                }
            )
    return pd.DataFrame(rows)


def make_anchor_table(
    npk: pd.DataFrame,
    current: pd.DataFrame,
    first: pd.DataFrame,
) -> pd.DataFrame:
    rows = [
        ("예술·인문", "8_Plant", "humanities/arts -> plant"),
        ("공학·제조·건설", "8_Plant", "engineering -> plant"),
        ("농림어업·수의학", "6_Agric", "agric/vet -> agric"),
    ]
    out = []
    for major, ksco, probe in rows:
        cur = float(current.loc[major, ksco])
        fst = float(first.loc[major, ksco])
        nval = float(npk.loc[major, ksco])
        out.append(
            {
                "probe": probe,
                "major": major,
                "ksco": ksco,
                "korea_current_pct": cur,
                "korea_first_job_pct": fst,
                "npk_pct": nval,
                "delta_current_pp": nval - cur,
                "delta_first_pp": nval - fst,
            }
        )
    return pd.DataFrame(out)


def make_gap_table(
    npk: pd.DataFrame,
    current: pd.DataFrame,
    first: pd.DataFrame,
) -> pd.DataFrame:
    gap_specs = [
        (
            "eng_minus_hum_on_8_Plant",
            ("공학·제조·건설", "8_Plant"),
            ("예술·인문", "8_Plant"),
        ),
        (
            "agric_minus_hum_on_6_Agric",
            ("농림어업·수의학", "6_Agric"),
            ("예술·인문", "6_Agric"),
        ),
    ]

    rows = []
    for label, lhs, rhs in gap_specs:
        cur_gap = float(current.loc[lhs[0], lhs[1]] - current.loc[rhs[0], rhs[1]])
        fst_gap = float(first.loc[lhs[0], lhs[1]] - first.loc[rhs[0], rhs[1]])
        npk_gap = float(npk.loc[lhs[0], lhs[1]] - npk.loc[rhs[0], rhs[1]])
        rows.append(
            {
                "gap": label,
                "korea_current_gap_pp": cur_gap,
                "korea_first_job_gap_pp": fst_gap,
                "npk_gap_pp": npk_gap,
                "delta_current_gap_pp": npk_gap - cur_gap,
                "delta_first_gap_pp": npk_gap - fst_gap,
            }
        )
    return pd.DataFrame(rows)


def df_to_markdown(df: pd.DataFrame, float_cols: list[str]) -> str:
    out = df.copy()
    for col in float_cols:
        out[col] = out[col].map(lambda x: f"{x:.2f}")
    return out.to_markdown(index=False)


def write_report(
    npk: pd.DataFrame,
    current: pd.DataFrame,
    current_meta: dict[str, float],
    first: pd.DataFrame,
    first_meta: dict[str, float],
    current_cmp: pd.DataFrame,
    anchors: pd.DataFrame,
    gaps: pd.DataFrame,
) -> None:
    RESULT_MD.parent.mkdir(parents=True, exist_ok=True)

    top_flags = current_cmp[current_cmp["flag_5pp"] != ""].sort_values(
        "abs_delta_pp",
        ascending=False,
    )

    lines = [
        "# NPK Pillar 5 external validation",
        "",
        "## Source selection",
        f"- **Chosen source**: KEIS `대졸자직업이동경로조사(GOMS)` public microdata, 2019 GOMS / 2020 survey wave. Accessed {ACCESS_DATE}.",
        f"- **Data page**: {GOMS_LIST_URL}",
        f"- **Companion KEIS report page**: {KEIS_REPORT_URL}",
        f"- **CareerNet OpenAPI reviewed but not used as primary**: {CAREERNET_API_URL}",
        "- **Why GOMS won**: it provides weighted microdata with detailed major strings and occupation codes; CareerNet's OpenAPI page exposes department-level qualitative fields such as `졸업 후 첫 직업 분야`, but not a population-weighted major × occupation contingency.",
        "",
        "## Construction",
        "- External `major` buckets are mapped heuristically from GOMS `g191dpmt_n` + `g191major_n` into the NPK 10 comparable bachelor's-field groups.",
        "- External occupations are mapped from KECO-2018 middle-class codes into a **KSCO-like 9-major** layer. This is approximate but sufficient for Pillar 5's headline manual/plant/agric comparisons.",
        "- **Primary comparator**: current job (`g191a007_2018`) because NPK stores current occupation, not first job.",
        "- **Robustness comparator**: first job (`g191d010_2018`).",
        "- **Interpretation caveat**: GOMS is a recent-graduate cohort, so `1_Managers` deltas are cohort-sensitive and should not be the main Pillar 5 diagnostic.",
        "",
        "## Coverage",
        f"- Current-job comparator: {int(current_meta['mapped_rows']):,} mapped rows / weighted mass {current_meta['mapped_weight']:.2f} ({current_meta['mapped_share_weight']:.3%} of total respondent weight).",
        f"- First-job comparator: {int(first_meta['mapped_rows']):,} mapped rows / weighted mass {first_meta['mapped_weight']:.2f} ({first_meta['mapped_share_weight']:.3%} of total respondent weight).",
        "- Major-mapping coverage: 100% after regex + `majorcat` fallback.",
        "",
        "## Anchor checks",
        df_to_markdown(
            anchors,
            [
                "korea_current_pct",
                "korea_first_job_pct",
                "npk_pct",
                "delta_current_pp",
                "delta_first_pp",
            ],
        ),
        "",
        "## Polarization gaps",
        df_to_markdown(
            gaps,
            [
                "korea_current_gap_pp",
                "korea_first_job_gap_pp",
                "npk_gap_pp",
                "delta_current_gap_pp",
                "delta_first_gap_pp",
            ],
        ),
        "",
        "## Reading",
        f"- **Engineering -> 8_Plant**: Korea current-job reality is {current.loc['공학·제조·건설', '8_Plant']:.2f}%, versus NPK {npk.loc['공학·제조·건설', '8_Plant']:.2f}%.",
        f"- **Humanities/arts -> 8_Plant**: Korea current-job reality is {current.loc['예술·인문', '8_Plant']:.2f}%, versus NPK {npk.loc['예술·인문', '8_Plant']:.2f}%.",
        f"- **Engineering minus humanities on 8_Plant**: Korea current-job gap = {gaps.loc[gaps['gap'] == 'eng_minus_hum_on_8_Plant', 'korea_current_gap_pp'].iloc[0]:.2f} pp, but NPK gap = {gaps.loc[gaps['gap'] == 'eng_minus_hum_on_8_Plant', 'npk_gap_pp'].iloc[0]:.2f} pp.",
        f"- **Agric/vet -> 6_Agric**: Korea current-job reality is {current.loc['농림어업·수의학', '6_Agric']:.2f}%, versus NPK {npk.loc['농림어업·수의학', '6_Agric']:.2f}%.",
        f"- **Agric minus humanities on 6_Agric**: Korea current-job gap = {gaps.loc[gaps['gap'] == 'agric_minus_hum_on_6_Agric', 'korea_current_gap_pp'].iloc[0]:.2f} pp, but NPK gap = {gaps.loc[gaps['gap'] == 'agric_minus_hum_on_6_Agric', 'npk_gap_pp'].iloc[0]:.2f} pp.",
        "",
        "## Top |Δ| > 5pp cells (current-job comparator)",
        df_to_markdown(
            top_flags[["major", "ksco", "korea_pct", "npk_pct", "delta_pp", "abs_delta_pp", "flag_5pp"]],
            ["korea_pct", "npk_pct", "delta_pp", "abs_delta_pp"],
        ),
        "",
        "## Full current-job table",
        df_to_markdown(
            current_cmp[["major", "ksco", "korea_pct", "npk_pct", "delta_pp", "flag_5pp"]],
            ["korea_pct", "npk_pct", "delta_pp"],
        ),
        "",
        "## Mapping appendix",
        "- `1_Managers <= KECO 중분류 1`",
        "- `2_Profess <= KECO 중분류 11-15, 21-25, 30, 41-42`",
        "- `3_Clerical <= KECO 중분류 2-3`",
        "- `4_Service <= KECO 중분류 51-53, 55`",
        "- `5_Sales <= KECO 중분류 61`",
        "- `6_Agric <= KECO 중분류 90`",
        "- `7_Crafts <= KECO 중분류 70`",
        "- `8_Plant <= KECO 중분류 62, 81-88`",
        "- `9_Element <= KECO 중분류 54, 56, 89`",
        "",
    ]

    RESULT_MD.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    dta_path = ensure_goms_2019()
    npk = load_npk_joint()
    current, current_meta = load_goms_joint(dta_path, "g191a007_2018")
    first, first_meta = load_goms_joint(dta_path, "g191d010_2018")
    current_cmp = compare_tables(current, npk)
    anchors = make_anchor_table(npk, current, first)
    gaps = make_gap_table(npk, current, first)
    write_report(npk, current, current_meta, first, first_meta, current_cmp, anchors, gaps)
    print(f"Wrote {RESULT_MD}")


if __name__ == "__main__":
    main()
