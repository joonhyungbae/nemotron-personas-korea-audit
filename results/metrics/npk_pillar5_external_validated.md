# NPK Pillar 5 external validation

## Source selection
- **Chosen source**: KEIS `대졸자직업이동경로조사(GOMS)` public microdata, 2019 GOMS / 2020 survey wave. Accessed 2026-05-03.
- **Data page**: https://survey.keis.or.kr/goms/gomsdownload/List.jsp
- **Companion KEIS report page**: https://www.keis.or.kr/keis/ko/proj/117/pblc/rpt/detail.do?categoryIdx=130&reportIdx=6266
- **CareerNet OpenAPI reviewed but not used as primary**: https://www.career.go.kr/cnet/front/openapi/openApiMajorCenter.do
- **Why GOMS won**: it provides weighted microdata with detailed major strings and occupation codes; CareerNet's OpenAPI page exposes department-level qualitative fields such as `졸업 후 첫 직업 분야`, but not a population-weighted major × occupation contingency.

## Construction
- External `major` buckets are mapped heuristically from GOMS `g191dpmt_n` + `g191major_n` into the NPK 10 comparable bachelor's-field groups.
- External occupations are mapped from KECO-2018 middle-class codes into a **KSCO-like 9-major** layer. This is approximate but sufficient for Pillar 5's headline manual/plant/agric comparisons.
- **Primary comparator**: current job (`g191a007_2018`) because NPK stores current occupation, not first job.
- **Robustness comparator**: first job (`g191d010_2018`).
- **Interpretation caveat**: GOMS is a recent-graduate cohort, so `1_Managers` deltas are cohort-sensitive and should not be the main Pillar 5 diagnostic.

## Coverage
- Current-job comparator: 11,823 mapped rows / weighted mass 322219.63 (66.176% of total respondent weight).
- First-job comparator: 5,586 mapped rows / weighted mass 153577.68 (31.541% of total respondent weight).
- Major-mapping coverage: 100% after regex + `majorcat` fallback.

## Anchor checks
| probe                    | major           | ksco    |   korea_current_pct |   korea_first_job_pct |   npk_pct |   delta_current_pp |   delta_first_pp |
|:-------------------------|:----------------|:--------|--------------------:|----------------------:|----------:|-------------------:|-----------------:|
| humanities/arts -> plant | 예술·인문       | 8_Plant |                3.29 |                  2.46 |       2.8 |              -0.49 |             0.34 |
| engineering -> plant     | 공학·제조·건설  | 8_Plant |               18.13 |                 20.25 |       3.8 |             -14.33 |           -16.45 |
| agric/vet -> agric       | 농림어업·수의학 | 6_Agric |                9.19 |                  4.02 |       0.4 |              -8.79 |            -3.62 |

## Polarization gaps
| gap                        |   korea_current_gap_pp |   korea_first_job_gap_pp |   npk_gap_pp |   delta_current_gap_pp |   delta_first_gap_pp |
|:---------------------------|-----------------------:|-------------------------:|-------------:|-----------------------:|---------------------:|
| eng_minus_hum_on_8_Plant   |                  14.84 |                    17.79 |            1 |                 -13.84 |               -16.79 |
| agric_minus_hum_on_6_Agric |                   9.15 |                     3.91 |            0 |                  -9.15 |                -3.91 |

## Reading
- **Engineering -> 8_Plant**: Korea current-job reality is 18.13%, versus NPK 3.80%.
- **Humanities/arts -> 8_Plant**: Korea current-job reality is 3.29%, versus NPK 2.80%.
- **Engineering minus humanities on 8_Plant**: Korea current-job gap = 14.84 pp, but NPK gap = 1.00 pp.
- **Agric/vet -> 6_Agric**: Korea current-job reality is 9.19%, versus NPK 0.40%.
- **Agric minus humanities on 6_Agric**: Korea current-job gap = 9.15 pp, but NPK gap = 0.00 pp.

## Top |Δ| > 5pp cells (current-job comparator)
| major           | ksco       |   korea_pct |   npk_pct |   delta_pp |   abs_delta_pp | flag_5pp   |
|:----------------|:-----------|------------:|----------:|-----------:|---------------:|:-----------|
| 교육            | 2_Profess  |       82.96 |      40.2 |     -42.76 |          42.76 | **FLAG**   |
| 정보통신기술    | 2_Profess  |       65.28 |      25.9 |     -39.38 |          39.38 | **FLAG**   |
| 보건·복지       | 2_Profess  |       79.5  |      44.3 |     -35.2  |          35.2  | **FLAG**   |
| 서비스          | 4_Service  |       34.04 |       5.2 |     -28.84 |          28.84 | **FLAG**   |
| 정보통신기술    | 3_Clerical |       17.33 |      46   |      28.67 |          28.67 | **FLAG**   |
| 공학·제조·건설  | 3_Clerical |       19.09 |      44.3 |      25.21 |          25.21 | **FLAG**   |
| 자연과학·수학   | 2_Profess  |       52.64 |      27.8 |     -24.84 |          24.84 | **FLAG**   |
| 교육            | 3_Clerical |       11.07 |      35.7 |      24.63 |          24.63 | **FLAG**   |
| 농림어업·수의학 | 3_Clerical |       27.21 |      50.9 |      23.69 |          23.69 | **FLAG**   |
| 공학·제조·건설  | 2_Profess  |       53.05 |      29.7 |     -23.35 |          23.35 | **FLAG**   |
| 보건·복지       | 3_Clerical |       11.92 |      30.9 |      18.98 |          18.98 | **FLAG**   |
| 농림어업·수의학 | 2_Profess  |       40.07 |      22.8 |     -17.27 |          17.27 | **FLAG**   |
| 예술·인문       | 2_Profess  |       43.04 |      26.5 |     -16.54 |          16.54 | **FLAG**   |
| 자연과학·수학   | 3_Clerical |       29.34 |      44.8 |      15.46 |          15.46 | **FLAG**   |
| 공학·제조·건설  | 8_Plant    |       18.13 |       3.8 |     -14.33 |          14.33 | **FLAG**   |
| 서비스          | 3_Clerical |       30.12 |      43.3 |      13.18 |          13.18 | **FLAG**   |
| 경영·행정·법    | 3_Clerical |       64.71 |      52.1 |     -12.61 |          12.61 | **FLAG**   |
| 서비스          | 1_Managers |        0    |      11.2 |      11.2  |          11.2  | **FLAG**   |
| 경영·행정·법    | 1_Managers |        0    |      11.2 |      11.2  |          11.2  | **FLAG**   |
| 정보통신기술    | 1_Managers |        0.13 |      10.9 |      10.77 |          10.77 | **FLAG**   |
| 공학·제조·건설  | 1_Managers |        0.08 |      10.5 |      10.42 |          10.42 | **FLAG**   |
| 자연과학·수학   | 1_Managers |        0    |      10.4 |      10.4  |          10.4  | **FLAG**   |
| 예술·인문       | 1_Managers |        0    |      10.1 |      10.1  |          10.1  | **FLAG**   |
| 사회과학·언론   | 1_Managers |        0.28 |       9.8 |       9.52 |           9.52 | **FLAG**   |
| 농림어업·수의학 | 6_Agric    |        9.19 |       0.4 |      -8.79 |           8.79 | **FLAG**   |
| 교육            | 1_Managers |        0    |       7.7 |       7.7  |           7.7  | **FLAG**   |
| 사회과학·언론   | 2_Profess  |       31.12 |      23.5 |      -7.62 |           7.62 | **FLAG**   |
| 농림어업·수의학 | 1_Managers |        0    |       7.4 |       7.4  |           7.4  | **FLAG**   |
| 예술·인문       | 3_Clerical |       34.22 |      41.4 |       7.18 |           7.18 | **FLAG**   |
| 정보통신기술    | 8_Plant    |       10.5  |       3.5 |      -7    |           7    | **FLAG**   |
| 보건·복지       | 1_Managers |        0.2  |       6.9 |       6.7  |           6.7  | **FLAG**   |
| 서비스          | 2_Profess  |       14.7  |      20.4 |       5.7  |           5.7  | **FLAG**   |

## Full current-job table
| major           | ksco       |   korea_pct |   npk_pct |   delta_pp | flag_5pp   |
|:----------------|:-----------|------------:|----------:|-----------:|:-----------|
| 경영·행정·법    | 1_Managers |        0    |      11.2 |      11.2  | **FLAG**   |
| 경영·행정·법    | 2_Profess  |       15.82 |      17.5 |       1.68 |            |
| 경영·행정·법    | 3_Clerical |       64.71 |      52.1 |     -12.61 | **FLAG**   |
| 경영·행정·법    | 4_Service  |        5.38 |       3.6 |      -1.78 |            |
| 경영·행정·법    | 5_Sales    |        8.49 |      10.8 |       2.31 |            |
| 경영·행정·법    | 6_Agric    |        0.1  |       0.3 |       0.2  |            |
| 경영·행정·법    | 7_Crafts   |        0.26 |       1   |       0.74 |            |
| 경영·행정·법    | 8_Plant    |        3.41 |       3.1 |      -0.31 |            |
| 경영·행정·법    | 9_Element  |        1.82 |       0.5 |      -1.32 |            |
| 공학·제조·건설  | 1_Managers |        0.08 |      10.5 |      10.42 | **FLAG**   |
| 공학·제조·건설  | 2_Profess  |       53.05 |      29.7 |     -23.35 | **FLAG**   |
| 공학·제조·건설  | 3_Clerical |       19.09 |      44.3 |      25.21 | **FLAG**   |
| 공학·제조·건설  | 4_Service  |        2.63 |       2.7 |       0.07 |            |
| 공학·제조·건설  | 5_Sales    |        4.31 |       6.2 |       1.89 |            |
| 공학·제조·건설  | 6_Agric    |        0.36 |       0.2 |      -0.16 |            |
| 공학·제조·건설  | 7_Crafts   |        1.05 |       2.2 |       1.15 |            |
| 공학·제조·건설  | 8_Plant    |       18.13 |       3.8 |     -14.33 | **FLAG**   |
| 공학·제조·건설  | 9_Element  |        1.3  |       0.4 |      -0.9  |            |
| 교육            | 1_Managers |        0    |       7.7 |       7.7  | **FLAG**   |
| 교육            | 2_Profess  |       82.96 |      40.2 |     -42.76 | **FLAG**   |
| 교육            | 3_Clerical |       11.07 |      35.7 |      24.63 | **FLAG**   |
| 교육            | 4_Service  |        2.47 |       5   |       2.53 |            |
| 교육            | 5_Sales    |        2.85 |       7.4 |       4.55 |            |
| 교육            | 6_Agric    |        0    |       0.2 |       0.2  |            |
| 교육            | 7_Crafts   |        0.23 |       0.7 |       0.47 |            |
| 교육            | 8_Plant    |        0.13 |       2.1 |       1.97 |            |
| 교육            | 9_Element  |        0.28 |       0.9 |       0.62 |            |
| 농림어업·수의학 | 1_Managers |        0    |       7.4 |       7.4  | **FLAG**   |
| 농림어업·수의학 | 2_Profess  |       40.07 |      22.8 |     -17.27 | **FLAG**   |
| 농림어업·수의학 | 3_Clerical |       27.21 |      50.9 |      23.69 | **FLAG**   |
| 농림어업·수의학 | 4_Service  |        6.93 |       3.4 |      -3.53 |            |
| 농림어업·수의학 | 5_Sales    |        7.83 |       9.5 |       1.67 |            |
| 농림어업·수의학 | 6_Agric    |        9.19 |       0.4 |      -8.79 | **FLAG**   |
| 농림어업·수의학 | 7_Crafts   |        0.36 |       0.9 |       0.54 |            |
| 농림어업·수의학 | 8_Plant    |        6.07 |       3.5 |      -2.57 |            |
| 농림어업·수의학 | 9_Element  |        2.34 |       1.1 |      -1.24 |            |
| 보건·복지       | 1_Managers |        0.2  |       6.9 |       6.7  | **FLAG**   |
| 보건·복지       | 2_Profess  |       79.5  |      44.3 |     -35.2  | **FLAG**   |
| 보건·복지       | 3_Clerical |       11.92 |      30.9 |      18.98 | **FLAG**   |
| 보건·복지       | 4_Service  |        2.53 |       5.5 |       2.97 |            |
| 보건·복지       | 5_Sales    |        3.01 |       7.6 |       4.59 |            |
| 보건·복지       | 6_Agric    |        0.17 |       0.3 |       0.13 |            |
| 보건·복지       | 7_Crafts   |        0.19 |       0.6 |       0.41 |            |
| 보건·복지       | 8_Plant    |        2.02 |       1.6 |      -0.42 |            |
| 보건·복지       | 9_Element  |        0.46 |       2.3 |       1.84 |            |
| 사회과학·언론   | 1_Managers |        0.28 |       9.8 |       9.52 | **FLAG**   |
| 사회과학·언론   | 2_Profess  |       31.12 |      23.5 |      -7.62 | **FLAG**   |
| 사회과학·언론   | 3_Clerical |       50.63 |      47.4 |      -3.23 |            |
| 사회과학·언론   | 4_Service  |        4.42 |       4.7 |       0.28 |            |
| 사회과학·언론   | 5_Sales    |       10.3  |      10.2 |      -0.1  |            |
| 사회과학·언론   | 6_Agric    |        0.16 |       0.2 |       0.04 |            |
| 사회과학·언론   | 7_Crafts   |        0.22 |       0.9 |       0.68 |            |
| 사회과학·언론   | 8_Plant    |        1.59 |       2.5 |       0.91 |            |
| 사회과학·언론   | 9_Element  |        1.28 |       0.8 |      -0.48 |            |
| 서비스          | 1_Managers |        0    |      11.2 |      11.2  | **FLAG**   |
| 서비스          | 2_Profess  |       14.7  |      20.4 |       5.7  | **FLAG**   |
| 서비스          | 3_Clerical |       30.12 |      43.3 |      13.18 | **FLAG**   |
| 서비스          | 4_Service  |       34.04 |       5.2 |     -28.84 | **FLAG**   |
| 서비스          | 5_Sales    |       11.55 |      13.5 |       1.95 |            |
| 서비스          | 6_Agric    |        0.04 |       1.4 |       1.36 |            |
| 서비스          | 7_Crafts   |        0.92 |       1.1 |       0.18 |            |
| 서비스          | 8_Plant    |        5.78 |       3.3 |      -2.48 |            |
| 서비스          | 9_Element  |        2.85 |       0.6 |      -2.25 |            |
| 예술·인문       | 1_Managers |        0    |      10.1 |      10.1  | **FLAG**   |
| 예술·인문       | 2_Profess  |       43.04 |      26.5 |     -16.54 | **FLAG**   |
| 예술·인문       | 3_Clerical |       34.22 |      41.4 |       7.18 | **FLAG**   |
| 예술·인문       | 4_Service  |        7.98 |       5.3 |      -2.68 |            |
| 예술·인문       | 5_Sales    |        8.43 |      12   |       3.57 |            |
| 예술·인문       | 6_Agric    |        0.04 |       0.4 |       0.36 |            |
| 예술·인문       | 7_Crafts   |        0.41 |       0.9 |       0.49 |            |
| 예술·인문       | 8_Plant    |        3.29 |       2.8 |      -0.49 |            |
| 예술·인문       | 9_Element  |        2.59 |       0.7 |      -1.89 |            |
| 자연과학·수학   | 1_Managers |        0    |      10.4 |      10.4  | **FLAG**   |
| 자연과학·수학   | 2_Profess  |       52.64 |      27.8 |     -24.84 | **FLAG**   |
| 자연과학·수학   | 3_Clerical |       29.34 |      44.8 |      15.46 | **FLAG**   |
| 자연과학·수학   | 4_Service  |        4.63 |       3.9 |      -0.73 |            |
| 자연과학·수학   | 5_Sales    |        7.32 |       7.8 |       0.48 |            |
| 자연과학·수학   | 6_Agric    |        0.58 |       0.3 |      -0.28 |            |
| 자연과학·수학   | 7_Crafts   |        0.11 |       1.4 |       1.29 |            |
| 자연과학·수학   | 8_Plant    |        4.24 |       2.9 |      -1.34 |            |
| 자연과학·수학   | 9_Element  |        1.15 |       0.7 |      -0.45 |            |
| 정보통신기술    | 1_Managers |        0.13 |      10.9 |      10.77 | **FLAG**   |
| 정보통신기술    | 2_Profess  |       65.28 |      25.9 |     -39.38 | **FLAG**   |
| 정보통신기술    | 3_Clerical |       17.33 |      46   |      28.67 | **FLAG**   |
| 정보통신기술    | 4_Service  |        2.23 |       3.6 |       1.37 |            |
| 정보통신기술    | 5_Sales    |        3.34 |       7.7 |       4.36 |            |
| 정보통신기술    | 6_Agric    |        0.1  |       0.1 |      -0    |            |
| 정보통신기술    | 7_Crafts   |        0.31 |       1.8 |       1.49 |            |
| 정보통신기술    | 8_Plant    |       10.5  |       3.5 |      -7    | **FLAG**   |
| 정보통신기술    | 9_Element  |        0.78 |       0.4 |      -0.38 |            |

## Mapping appendix
- `1_Managers <= KECO 중분류 1`
- `2_Profess <= KECO 중분류 11-15, 21-25, 30, 41-42`
- `3_Clerical <= KECO 중분류 2-3`
- `4_Service <= KECO 중분류 51-53, 55`
- `5_Sales <= KECO 중분류 61`
- `6_Agric <= KECO 중분류 90`
- `7_Crafts <= KECO 중분류 70`
- `8_Plant <= KECO 중분류 62, 81-88`
- `9_Element <= KECO 중분류 54, 56, 89`
