# Native Survey Comparator: NPK vs KGSS

Source: KGSS public cumulative Stata file 2003-2025 (cached; https://kgss.skku.edu/_res/kgss/etc/2003-2025_KGSS_kor_public_v2_%28STATA%29.zip); the comparator uses wave 2025, employed adults age >= 19 with valid respondent KSCO-6 one-digit occupation mapped to the paper's 9 KSCO buckets (unweighted n=816).
Toy task: train a multinomial logistic baseline on NPK-Korea using `sex`, broad `age_band`, and harmonized `education`, then predict KSCO major on an NPK holdout and on KGSS.

Headline: the NPK-trained model is much less calibrated on KGSS than on NPK itself: occupation-distribution total variation is 0.159 on KGSS versus 0.001 on the NPK holdout, and mean absolute bucket error is 3.5 pp.
Directional bias: substituting NPK would most over-predict 4_서비스 by +8.0 pp and most under-predict 5_판매 by -6.2 pp relative to KGSS.
Top-1 accuracy also drops by 0.115 from the NPK holdout to KGSS, so a computational sociologist should not substitute NPK for KGSS/KLIPS when the estimand depends on real population occupation-demography joints.

Access notes:
- KGSS was tried first and succeeded via the public SKKU cumulative Stata download; KLIPS/KEEP were not used because the first-source path was feasible.
- KOSIS Social Survey `DT_1SSLA030R` was inspected as a fallback; it is public but aggregate-only, whereas KGSS provides the individual-level cross-tab needed for this task.

Decision rubric: NPK is preferable for stress-testing generated-persona text, probing rare synthetic personas, and prototyping large-scale annotation or prompting workflows where ground-truth representativeness is not the estimand. A native survey such as KGSS/KLIPS/KEEP is preferable for estimating Korean population rates, demographic covariance, labor-market transitions, attitudes, or any downstream model whose validity depends on observed survey weights and real joint distributions.

Training sizes: NPK train n=475,226, NPK holdout n=118,807, KGSS evaluation n=816. Features: sex, age_band, education.

Per-bucket comparison:

| bucket     |   kgss_actual_share |   kgss_pred_share |   kgss_pred_minus_actual_pp |   npk_holdout_actual_share |   npk_holdout_pred_share |
|:-----------|--------------------:|------------------:|----------------------------:|---------------------------:|-------------------------:|
| 1_관리자   |               0.018 |             0.026 |                       0.82  |                      0.028 |                    0.027 |
| 2_전문가   |               0.183 |             0.22  |                       3.66  |                      0.223 |                    0.222 |
| 3_사무     |               0.256 |             0.209 |                      -4.692 |                      0.207 |                    0.206 |
| 4_서비스   |               0.113 |             0.194 |                       8.012 |                      0.191 |                    0.192 |
| 5_판매     |               0.135 |             0.073 |                      -6.243 |                      0.072 |                    0.072 |
| 6_농림어업 |               0.047 |             0.004 |                      -4.328 |                      0.004 |                    0.004 |
| 7_기능원   |               0.063 |             0.074 |                       1.043 |                      0.077 |                    0.077 |
| 8_장치조작 |               0.094 |             0.117 |                       2.335 |                      0.12  |                    0.12  |
| 9_단순노무 |               0.089 |             0.083 |                      -0.607 |                      0.079 |                    0.079 |

Largest KGSS bucket errors:
- 4_서비스: +8.0 pp
- 5_판매: -6.2 pp
- 3_사무: -4.7 pp
