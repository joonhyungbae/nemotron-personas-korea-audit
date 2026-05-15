# KOSIS reference table inventory

Phase 1 목적은 **Phase 2에서 실제로 받을 기준 통계표를 확정**하는 것입니다. 이 문서는 `Nemotron-Personas-Korea` 감사에 필요한 KOSIS 표 ID, 용도, 변수, 수집 경로를 정리한 인벤토리이며, **Phase 1에서는 다운로드를 수행하지 않습니다**.

## Fetch plan for Phase 2

공식 KOSIS OpenAPI 문서에 따르면, Phase 2 수집은 아래 두 단계로 진행하는 것이 가장 안정적입니다.

1. `statisticsSearch.do?method=getList`
   - 용도: 표 ID 검색과 메타데이터 확인
   - 핵심 파라미터: `apiKey`, `searchNm`, `format=json`, `jsonVD=Y`
   - 공식 가이드: <https://kosis.kr/openapi/devGuide/devGuide_0701List.do>

2. `statisticsParameterData.do?method=getList`
   - 용도: `orgId`, `tblId`, 분류코드(`objL1`, `objL2`, ...), `itmId`, `prdSe`를 지정해 long-form 셀 데이터를 받기
   - 공식 가이드: <https://kosis.kr/openapi/devGuide/devGuide_0201List.do>

Phase 2의 `src/kosis.py`는 다음 순서를 구현할 예정입니다.

1. 검색 API로 `tblId`와 표 제목을 검증한다.
2. `statHtml.do` 표 페이지에서 분류 축과 항목 코드 구조를 확인한다.
3. `statisticsParameterData.do`로 원시 JSON을 내려받아 `data/kosis/raw/`에 저장한다.
4. 연구용 long-form CSV로 정규화해 `data/kosis/processed/`에 저장한다.

## Reference-year policy

- `Nemotron-Personas-Korea`는 2026-04-20/21 공개본이므로, **단일 연도 행정통계가 있는 경우 2024~2025 최신치**를 우선 사용합니다.
- 결합분포가 행정통계로 제공되지 않는 경우에는 **2020 인구총조사**를 우선 사용합니다.
- 시군구 표만 제공되는 경우, Phase 2에서 `district -> province`로 집계해 `province` 기준 메트릭도 함께 계산합니다.
- 데이터셋이 성인(19+)만 포함하므로, KOSIS 표도 Phase 2 전처리에서 `age >= 19`로 맞춥니다.

## Required tables

| Ref ID | Table ID | Title (KO / EN gloss) | Latest release | Variables of interest | Grounds NPK fields | URL | Notes |
|---|---|---|---|---|---|---|---|
| P-1 | `DT_1B040M1_1` | 시군구/성/연령(1세)별 주민등록연앙인구(2023~) / Resident annual population by sigungu × sex × single-year age | 2025 | `district`, `sex`, `age`, `population` | `district`, `province` (after aggregation), `sex`, `age` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1B040M1_1> | Primary table for age/sex/region marginals. Use adult-only slice in Phase 2. |
| P-2 | `DT_1B040M5_1` | 시군구/성/연령(5세)별 주민등록연앙인구(2023~) / Resident annual population by sigungu × sex × five-year age band | 2025 | `district`, `sex`, `age_band`, `population` | `district`, `province`, `sex`, `age_band` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1B040M5_1> | Stability fallback for sparse-cell chi-square tests and age-band fairness tables. |
| E-1 | `DT_1PM2001` | 성, 연령 및 교육정도, 교육상태별 인구(6세이상, 내국인)-시군구 / Population by sex × age × education attainment × enrollment status (age 6+, Korean nationals) at sigungu | 2020 | `district`, `sex`, `age`, `education_attainment`, `education_status`, `count` | `education_level`, `age`, `district`, `province` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1PM2001> | Closest direct census table for `education_level × age × region`; requires collapsing enrollment-status detail into NPK education bins. |
| O-1 | `DT_1ES3B06J` | 시도/직업별 취업자 / Employed persons by province × occupation | 2025 | `province`, `occupation`, `employed_persons`, `RSE` | `province`, `occupation` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1ES3B06J> | Primary table for the region × occupation fidelity audit; more detailed than the coarser EAPS table below. |
| O-1b | `DT_1DA7E34S_NEW` | 행정구역(시도)/직업별 취업자 / Employed persons by province × occupation (EAPS) | 2026 | `province`, `occupation_major_group`, `employed_persons` | `province`, `occupation` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1DA7E34S_NEW> | Coarser but newer fallback. Useful if KSCO mapping from free-text occupations is noisy at fine granularity. |
| O-2 | `DT_1ES3B32J` | 전국 직업/성별 취업자(소분류) / National employed persons by occupation × sex (minor groups) | 2025 | `occupation`, `sex`, `employed_persons`, `RSE` | `occupation`, `sex` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1ES3B32J> | Primary table for sex × occupation representativeness and gender-bias analysis. |
| M-1 | `DT_1MR2060` | 성, 연령 및 혼인상태별 인구 - 시군구 / Population by sex × age × marital status at sigungu | 2024 | `district`, `sex`, `age`, `marital_status`, `count` | `marital_status`, `sex`, `age`, `district`, `province` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1MR2060> | Direct source for marital-status fidelity; aggregate to province or national totals as needed. |
| L-1 | `DT_1ES3B03J` | 시도/성/연령/교육정도별 경제활동인구 / Economically active population by province × sex × age × education | 2025 | `province`, `sex`, `age_band`, `education`, `economically_active` | `life_stage`, `sex`, `age`, `province` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1ES3B03J> | Phase 2 will aggregate over education to recover `age × sex × region` labor-force participation denominators. |
| L-2 | `DT_1ES3B04J` | 시도/성/연령/교육정도별 취업자 / Employed persons by province × sex × age × education | 2025 | `province`, `sex`, `age_band`, `education`, `employed` | `life_stage`, `occupation`, `sex`, `age`, `province` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1ES3B04J> | Used with L-1/L-3/L-4 to validate the NPK life-stage heuristic. |
| L-3 | `DT_1ES3B30J` | 시도/성/연령/교육정도별 실업자 / Unemployed persons by province × sex × age × education | 2025 | `province`, `sex`, `age_band`, `education`, `unemployed` | `life_stage`, `sex`, `age`, `province` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1ES3B30J> | Complements L-1/L-2 for unemployment-sensitive life-stage checks. |
| L-4 | `DT_1ES3B14J` | 시도/성/연령/교육정도별 비경제활동인구 / Economically inactive population by province × sex × age × education | 2025 | `province`, `sex`, `age_band`, `education`, `inactive` | `life_stage`, `sex`, `age`, `province` | <https://kosis.kr/statHtml/statHtml.do?orgId=101&tblId=DT_1ES3B14J> | Needed to distinguish unemployed from inactive adults when validating `student`, `retired`, and `unemployed` buckets. |

## Non-KOSIS name source

The dataset card explicitly cites the Supreme Court of Korea for name grounding, so Phase 2 also needs a non-KOSIS reference source.

| Ref ID | Source | Title / access point | Latest visible date | Variables of interest | Grounds NPK fields | URL | Notes |
|---|---|---|---|---|---|---|---|
| N-1 | Supreme Court of Korea electronic family-registration statistics | 전자가족관계등록시스템 통계정보 / Electronic Family Registration System statistics portal | live portal, accessed 2026-05-01 | surname frequency, preferred birth names by sex/year, family-registration counts | implicit name distribution claims in the dataset card (`118 surnames`, `21.4K given names`) | <https://efamily.scourt.go.kr/index.jsp> | Public root portal is accessible, but stable deep links to the specific statistics panes are not indexed by search engines; Phase 2 likely requires manual navigation or browser automation for exact exports. |
| N-2 | Supreme Court of Korea press release | 가족관계 통계자료 오픈 보도자료 / Family-relation statistics opening press release | 2014-05-26 | confirms that the Supreme Court publishes preferred birth names and other family-registration statistics online | provenance check for the name source claim | <https://www.scourt.go.kr/portal/news/NewsViewAction.work?currentPage=&gubun=6&searchOption=&searchWord=&seqnum=958> | Use as provenance confirmation, not as the population table itself. |

## Priority order for Phase 2

1. `P-1`, `E-1`, `O-1`, `O-2`, `M-1`
   - These directly ground the three headline audit dimensions.
2. `L-1` to `L-4`
   - These support the life-stage validation and anomaly analysis.
3. `P-2`, `O-1b`, `N-1`, `N-2`
   - These are robustness or provenance-supporting references.

## Open questions to carry into Phase 2

- `O-1` vs `O-1b`: do we want the main paper to privilege finer `지역별고용조사` occupation detail, or the newer but coarser `경제활동인구조사` table?
- `E-1` is a 2020 census table and includes detailed schooling-status categories. We will need an explicit category-collapsing map from census labels to the NPK `education_level` labels before metrics are computed.
- The Supreme Court statistics portal is clearly the documented source family, but the exact surname-distribution page is not stably indexable from public search results. Phase 2 should treat the name-fidelity sub-audit as a partly manual data-acquisition task unless an export endpoint is discovered.
