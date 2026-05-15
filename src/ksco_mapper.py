"""NPK Korean occupation → KSCO 9 major-class cross-walk.

NPK uses free-text Korean occupation labels (2,120 unique values) that
are written in KSCO-style language. We map each label to KSCO's 9
major classes via Korean keyword heuristics.

Coverage policy:
    - 무직 (unemployed) is its own bucket — 36.7% of NPK Korea is here
      and treating it as a 10th category honors the data
    - keyword mapping for top-100 occupations (covers ~80% of records)
    - long-tail uses prefix matching on the most common occupational
      suffix patterns (-사, -원, -자, -공, -기사, -전문가, etc.)
    - whatever doesn't map → "UNMAPPED" bucket reported separately

Reference: KSCO-7 (Korean Standard Classification of Occupations,
7th revision, 2018, Statistics Korea).
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

import polars as pl

from src import REPO_ROOT, setup_logging

LOG = setup_logging("ksco_mapper")

KSCO_MAJOR_LABELS = {
    "1_관리자":       "Managers",
    "2_전문가":       "Professionals",
    "3_사무":          "Clerical",
    "4_서비스":       "Service",
    "5_판매":          "Sales",
    "6_농림어업":     "Agric/Forest/Fish",
    "7_기능원":       "Crafts/Trades",
    "8_장치조작":     "Plant/Machine ops",
    "9_단순노무":     "Elementary",
    "0_무직":          "Not in employment",
}

# Keyword → KSCO bucket. Order matters (first match wins on ambiguous).
# Built from Statistics Korea KSCO-7 official descriptions + manual review of top-200 NPK occupations.
KEYWORD_RULES: list[tuple[str, str]] = [
    # 0. Out-of-labour-force (special bucket)
    (r"^무직$", "0_무직"),
    (r"^학생$", "0_무직"),
    (r"^주부$", "0_무직"),
    (r"^전업주부$", "0_무직"),
    (r"^은퇴$", "0_무직"),

    # 1. Managers
    (r"경영자$", "1_관리자"),
    (r"임원$|이사$|대표$|사장$|회장$", "1_관리자"),
    (r"고위공무원|고위직", "1_관리자"),
    (r"^총무$|^총무 관리자", "1_관리자"),

    # 2. Professionals
    (r"전문가$", "2_전문가"),
    (r"의사|의무|치과|한의|약사|간호사|수의사|영양사|물리치료사|작업치료사", "2_전문가"),
    (r"교수$|교사$|강사$|보육교사|교원|교육 관련직", "2_전문가"),
    (r"변호사|판사|검사|법무|법률 전문가", "2_전문가"),
    (r"회계사|세무사|관세사|감정평가사", "2_전문가"),
    (r"건축가|기술사|기사$|연구원$|연구$", "2_전문가"),
    (r"공학|소프트웨어|시스템|네트워크|데이터|프로그래머|개발자", "2_전문가"),
    (r"디자이너|작가|기자|편집자|아나운서|연출가|연주자|배우|화가|성악가|무용가|예술가", "2_전문가"),
    (r"종교 관련직|성직자|목사|승려|신부|신자|수녀", "2_전문가"),
    (r"마케팅 전문가|광고 전문가|홍보 전문가", "2_전문가"),
    (r"심리상담|상담|복지 전문가|사회복지", "2_전문가"),
    (r"산업 안전원|환경 전문가|품질관리 전문가", "2_전문가"),

    # 3. Clerical
    (r"사무원$|사무 보조원$|사무원", "3_사무"),
    (r"비서$|일반 비서|행정 비서", "3_사무"),
    (r"경리|회계 사무원|총무 사무원|인사 사무원|재무 사무원|경영 기획 사무원", "3_사무"),
    (r"전화 상담원$|콜센터", "3_사무"),
    (r"안내|접수원|예약사무원", "3_사무"),

    # 5. Sales (separated from 4)
    (r"판매원$|판매직$|상점 판매원|매장 판매|온라인 쇼핑 판매원", "5_판매"),
    (r"노점 및 이동 판매원|노점 판매|이동 판매", "5_판매"),
    (r"영업원$|영업 사원|일반 영업원", "5_판매"),
    (r"부동산|중개인", "5_판매"),
    (r"보험 모집인|금융 영업원", "5_판매"),

    # 4. Service
    (r"서비스 종사자|서비스 종사원", "4_서비스"),
    (r"음식 서비스|음식점 종사원|주방 보조|조리사$|요리사|한식 조리사|일식 조리사|중식 조리사", "4_서비스"),
    (r"미용사|이용사|네일아티스트|피부관리사|애견 미용사", "4_서비스"),
    (r"숙박|호텔|승무원|관광 가이드|여행 안내", "4_서비스"),
    (r"경비원$|시설 경비원|건물 경비원|보안", "4_서비스"),
    (r"청소원$|건물 청소원|환경 미화원", "4_서비스"),
    (r"돌봄|간병인|노인 돌봄|요양보호사|육아 도우미|보육 도우미", "4_서비스"),
    (r"운동선수|스포츠 강사|체육|레크리에이션|레저", "4_서비스"),

    # 6. Agriculture, forestry, fishery
    (r"농민|농업|작물 재배|축산|가축|낙농|화훼", "6_농림어업"),
    (r"임업|산림|벌목", "6_농림어업"),
    (r"어업|어부|해녀|양식|수산", "6_농림어업"),

    # 7. Crafts/Trades
    (r"기능원$|기능 관련 종사자", "7_기능원"),
    (r"용접|배관|전기 설비|건설|토목|미장|타일|도장|목공|건축 기능|배관공|전기공", "7_기능원"),
    (r"수리|정비|기계 수리|자동차 정비|보일러 정비", "7_기능원"),
    (r"제빵|제과|양조|식품 가공", "7_기능원"),
    (r"인쇄|제지|섬유|봉제|재단|의복 가공", "7_기능원"),

    # 8. Plant/Machine operators
    (r"운전원$|운전 기사|화물차 운전원|버스 운전원|택시 운전원|택배 기사|배달|지게차 운전원|크레인 운전원", "8_장치조작"),
    (r"기관사|선박|선장|항해|조타", "8_장치조작"),
    (r"항공기 조종사|관제사", "8_장치조작"),
    (r"기계 조작|장치 조작|조립", "8_장치조작"),
    (r"철도|기관차", "8_장치조작"),

    # 9. Elementary
    (r"단순 종사원|단순 노무|단순노무", "9_단순노무"),
    (r"하역|적재", "9_단순노무"),
    (r"포장|상품 분류", "9_단순노무"),

    # Catch-alls for tail (low priority)
    (r"^그 외", "9_단순노무"),  # "그 외 ..." typically tail/elementary

    # === v2 additions from top-30 unmapped review ===
    # Managers
    (r"관리자$|영업 관련 관리자|총무 관리자", "1_관리자"),
    # Professionals
    (r"컨설턴트$|기획자$|상품 기획|컨텐츠 기획", "2_전문가"),
    (r"운영자$|웹 운영자|시스템 운영자", "2_전문가"),
    # Clerical
    (r"위험 관리원|품질 관리원", "3_사무"),
    # Service (police/military/fire = public-service workers)
    (r"경찰관|수사관|소방관|구조대원|119|소방대원", "4_서비스"),
    (r"군인|장교$|부사관|병사|군무원", "4_서비스"),
    (r"간호조무사|간호 조무|요양 보호사|간호 보조|약무 보조", "4_서비스"),
    (r"바텐더|소믈리에|커피 전문가|바리스타", "4_서비스"),
    (r"산불 감시원|환경 감시원|밀렵 감시", "4_서비스"),
    # Sales
    (r"텔레마케터|온라인 마케팅 종사", "5_판매"),
    # Crafts/Trades
    (r"금형원|판금원|주조원|단조원", "7_기능원"),
    (r"강구조물|철근|미장|타일|벽돌|콘크리트|건립원|시공", "7_기능원"),
    (r"가구 제작|목재 가공|가죽 가공", "7_기능원"),
    (r"우편집배원|우편 배달", "7_기능원"),
    # Plant/Machine operators
    (r"산업용로봇|산업 로봇|로봇 조작", "8_장치조작"),
    (r"설비 조작원|설비조작|냉난방기 관련|프레스기|절단기|배전반", "8_장치조작"),
    (r"점검원$|가스 점검|전기 점검", "8_장치조작"),
    (r"철로 설치원|선로|궤도", "8_장치조작"),
    (r"택배원|택배|배달원|퀵서비스", "8_장치조작"),
    # Elementary
    (r"가사 도우미|가사 보조|육아 도우미|보육 보조", "9_단순노무"),
    (r"주차 관리원|매장 정리원|진열원|식품 분류원", "9_단순노무"),
    (r"검표원|검수원|검품원", "9_단순노무"),
    (r"행사 도우미|홍보 도우미|이벤트 도우미", "9_단순노무"),
    # Catch wider: any "-operator / -inspector / -manager" suffix → assume 8_장치조작 default
    (r"조작원$", "8_장치조작"),
    (r"관리원$|점검원$|보조원$", "9_단순노무"),
    (r"기사$", "8_장치조작"),  # last resort for "X gisa (engineer/operator)" labels
]

COMPILED_RULES: list[tuple[re.Pattern, str]] = [(re.compile(p), b) for p, b in KEYWORD_RULES]


def map_one(occ: str | None) -> str:
    """Map a single occupation string to a KSCO bucket; returns 'UNMAPPED' on miss."""
    if not occ:
        return "0_무직"
    occ = occ.strip()
    for pat, bucket in COMPILED_RULES:
        if pat.search(occ):
            return bucket
    return "UNMAPPED"


def coverage_report(occ_series: pl.Series) -> dict:
    """Return mapping coverage stats: which fraction of records lands in each bucket."""
    mapped = occ_series.map_elements(map_one, return_dtype=pl.Utf8)
    counts = mapped.value_counts(sort=True)
    total = len(mapped)
    return {
        "total": total,
        "n_unmapped": int(counts.filter(pl.col(mapped.name) == "UNMAPPED")["count"].sum()) if "UNMAPPED" in counts[mapped.name].to_list() else 0,
        "buckets": counts.to_dicts(),
    }


def add_ksco_column(df: pl.DataFrame, occ_col: str = "occupation",
                     out_col: str = "ksco_major") -> pl.DataFrame:
    return df.with_columns(
        pl.col(occ_col).map_elements(map_one, return_dtype=pl.Utf8).alias(out_col)
    )


if __name__ == "__main__":
    parquets = sorted(Path("data/raw/data").glob("train-*.parquet"))
    df = pl.read_parquet([str(p) for p in parquets])
    LOG.info("NPK Korea rows: %d", df.height)
    df = add_ksco_column(df)
    bucket_counts = (
        df.group_by("ksco_major")
        .len()
        .with_columns((pl.col("len") / df.height * 100).round(2).alias("pct"))
        .sort("pct", descending=True)
    )
    LOG.info("KSCO major-class coverage:\n%s", bucket_counts)
    n_unmapped = df.filter(pl.col("ksco_major") == "UNMAPPED").height
    LOG.info("Unmapped: %d (%.2f%%)", n_unmapped, n_unmapped / df.height * 100)

    # Top unmapped occupations for further keyword work
    if n_unmapped > 0:
        top_unmapped = (
            df.filter(pl.col("ksco_major") == "UNMAPPED")
            .group_by("occupation")
            .len()
            .sort("len", descending=True)
            .head(30)
        )
        LOG.info("Top-30 unmapped occupations:\n%s", top_unmapped.to_pandas().to_string(index=False))

    out = REPO_ROOT / "results" / "metrics" / "ksco_mapping_coverage.csv"
    bucket_counts.write_csv(out)
    LOG.info("Wrote coverage to %s", out)
