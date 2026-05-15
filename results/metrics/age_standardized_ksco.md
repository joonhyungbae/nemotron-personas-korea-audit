# Age-standardized sex x KSCO female-share ratios

Headline: the 2.1-3.0x male-dominated-bucket claim survives age standardization as **age-robust**: buckets 7_기능원 and 8_장치조작 move from 2.24-3.03x crude to 2.27-3.03x after direct standardization.
Age standardization changes q by at least 0.1 ratio units for 0/9 buckets; these are marked in the CSV.

Method note:
- NPK uses the production rule mapper in `src/ksco_mapper.map_one`, age >= 19, and 5-year bands [19-24, 25-29, ..., 60-64, 65+].
- KOSIS `DT_1ES3B32J` 2025H2 is only occupation x sex, so it is retained for the crude KOSIS female-share denominator used in the paper.
- KOSIS `DT_1ES3B14J` was inspected but is province x sex x age x education non-economically-active population, not occupation-grained. The age-standardization weights therefore use substituted KOSIS `DT_1PC2010` (2020 Census), a national sex x 5-year-age x KSCO-major employed-population table.
- `DT_1PC2010` does not isolate age 19; its 15-19 and 20-24 cells are pooled onto the NPK 19-24 adult-start band. Its 65-69 and 70+ cells are pooled to 65+.
- NPK missing age-specific rate cells filled by bucket crude rate: None.

Per-bucket table:

| bucket     |   npk_female_share_crude |   npk_female_share_age_std |   kosis_female_share |   q_crude |   q_age_std |   delta_q | age_confound_flag   |
|:-----------|-------------------------:|---------------------------:|---------------------:|----------:|------------:|----------:|:--------------------|
| 1_관리자   |                    0.395 |                      0.378 |                0.188 |     2.1   |       2.011 |    -0.09  | stable_lt_0.1       |
| 2_전문가   |                    0.49  |                      0.495 |                0.483 |     1.014 |       1.024 |     0.01  | stable_lt_0.1       |
| 3_사무     |                    0.409 |                      0.413 |                0.528 |     0.774 |       0.782 |     0.008 | stable_lt_0.1       |
| 4_서비스   |                    0.59  |                      0.573 |                0.691 |     0.854 |       0.828 |    -0.026 | stable_lt_0.1       |
| 5_판매     |                    0.496 |                      0.499 |                0.525 |     0.945 |       0.951 |     0.006 | stable_lt_0.1       |
| 6_농림어업 |                    0.448 |                      0.455 |                0.379 |     1.184 |       1.201 |     0.017 | stable_lt_0.1       |
| 7_기능원   |                    0.249 |                      0.252 |                0.111 |     2.241 |       2.271 |     0.03  | stable_lt_0.1       |
| 8_장치조작 |                    0.293 |                      0.293 |                0.097 |     3.027 |       3.028 |     0.001 | stable_lt_0.1       |
| 9_단순노무 |                    0.427 |                      0.426 |                0.514 |     0.831 |       0.828 |    -0.003 | stable_lt_0.1       |
