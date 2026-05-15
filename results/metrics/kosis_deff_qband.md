# KOSIS design-effect-adjusted q-band sensitivity

Headline: 4/6 original §6.1 diagnostic flags survive the stricter q-band robust flag at DEFF=1.5; the survivors are 1_관리자, 3_사무, 7_기능원, 8_장치조작.
Using the q-band alone, 4/9 buckets are naively outside [0.8, 1.25], and 4/9 remain outside after requiring q ± 2 SE_q to exclude the band under DEFF=1.5.
At the more conservative DEFF=2.0 setting, 3/9 q-band flags remain; 3_사무 is the only central-case survivor that becomes marginal.
Boundary buckets: 5_판매 q=0.945, robust_DEFF1.5=False; 9_단순노무 q=0.831, robust_DEFF1.5=False.
Buckets becoming marginal relative to the six original paper flags are 4_서비스, 9_단순노무; these are delta-only or in-band q cases rather than robust q-band failures.

Method note:
- DT_1ES3B32J metadata lists RSE item ids T001, T101, T111, but the OpenAPI returned no RSE rows (KOSIS returned err=30 for DT_1ES3B32J: 데이터가 존재하지 않습니다.); used Kish DEFF fallback.
- Fallback SE uses a Kish approximation with DEFF in {1.3, 1.5, 2.0}; the denominator anchor is 36,000 EAPS households, allocated to KSCO buckets in proportion to KOSIS 2025H2 bucket employment.
- KOSIS source is DT_1ES3B32J 2025H2. The EAPS survey outline states a household survey of approximately 36,000 households in 1,791 sample enumeration districts: https://www.kostat.go.kr/menu.es?mid=a20204010000
- SE_NPK is the exact binomial SE from the deterministic NPK bucket count; it is small relative to the KOSIS design-effect term.

Per-bucket table:

| bucket     |   p_npk |   p_kosis |   q_b |   se_q | q_band_flag_naive   | q_band_flag_robust_deff15   | q_band_flag_robust_deff20   | original_paper_diagnostic_flag   |
|:-----------|--------:|----------:|------:|-------:|:--------------------|:----------------------------|:----------------------------|:---------------------------------|
| 1_관리자   |   0.395 |     0.188 | 2.1   |  0.243 | True                | True                        | True                        | True                             |
| 2_전문가   |   0.49  |     0.483 | 1.014 |  0.014 | False               | False                       | False                       | False                            |
| 3_사무     |   0.409 |     0.528 | 0.774 |  0.011 | True                | True                        | False                       | True                             |
| 4_서비스   |   0.59  |     0.691 | 0.854 |  0.011 | False               | False                       | False                       | True                             |
| 5_판매     |   0.496 |     0.525 | 0.945 |  0.02  | False               | False                       | False                       | False                            |
| 6_농림어업 |   0.448 |     0.379 | 1.184 |  0.052 | False               | False                       | False                       | False                            |
| 7_기능원   |   0.249 |     0.111 | 2.241 |  0.149 | True                | True                        | True                        | True                             |
| 8_장치조작 |   0.293 |     0.097 | 3.027 |  0.189 | True                | True                        | True                        | True                             |
| 9_단순노무 |   0.427 |     0.514 | 0.831 |  0.015 | False               | False                       | False                       | True                             |
