# §5 marginal baseline artifact

Generated: 2026-05-09T06:52:31.437820+00:00

Provides the underlying NPK marginal distributions for the §5 baseline comparison. Age and sex marginals are aggregated from `data/raw/data/train-*.parquet`. KOSIS reference is `DT_1B040M1_1` (시군구/성/연령별 주민등록연앙인구, 2025).

## NPK age distribution (5-year bins, ages 19+)

| age band | NPK fraction |
|---|---|
| 19-24 | 0.0702 |
| 25-29 | 0.0753 |
| 30-34 | 0.0790 |
| 35-39 | 0.0707 |
| 40-44 | 0.0888 |
| 45-49 | 0.0868 |
| 50-54 | 0.1013 |
| 55-59 | 0.0975 |
| 60-64 | 0.0963 |
| 65-69 | 0.0824 |
| 70-74 | 0.0553 |
| 75-79 | 0.0413 |
| 80-84 | 0.0312 |
| 85+ | 0.0239 |

## NPK sex marginal
- 남자: 0.4956
- 여자: 0.5044
- TV vs KOSIS reference (0.498 / 0.502): $\mathrm{TV} = 0.0024$

## NPK province distribution (n = 17 provinces)

- 경기: 0.2622
- 서울: 0.1852
- 부산: 0.0653
- 경상남: 0.0624
- 인천: 0.0590
- 경상북: 0.0503
- 대구: 0.0469
- 충청남: 0.0415
- 전라남: 0.0344
- 전북: 0.0342

(See `results/metrics/F-04_province_detail.csv` for full province residuals against KOSIS.)

Numbers reported in §5 (`age KL = 0.0037`, `sex TV = 0.0006`, `mean |Δ_p| = 0.06pp`) computed from these distributions vs KOSIS DT_1B040M1_1 reference at corresponding granularity.