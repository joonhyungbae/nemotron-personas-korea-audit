# Korea sex × KSCO disparate impact — KOSIS LFP cross-validation

**Question**: Does NPK reproduce the actual Korean Labor Force Participation
gender gap, or does it amplify / dampen it?

**Method**: Compare NPK women_share per KSCO 9-major-class against KOSIS
DT_1ES3B32J (전국 직업/성별 취업자(소분류), 2025년 하반기).

| ksco_major   |   n_npk |   npk_women_share |      남자 |      여자 |   kosis_women_share |    delta |    ratio | label             |
|:-------------|--------:|------------------:|----------:|----------:|--------------------:|---------:|---------:|:------------------|
| 0_무직       |  367349 |            0.6114 |  nan      |  nan      |            nan      | nan      | nan      | Not in employment |
| 1_관리자     |   16372 |            0.3950 |  319.0000 |   73.9000 |              0.1881 |   0.2069 |   2.1001 | Managers          |
| 2_전문가     |  132465 |            0.4902 | 3465.8000 | 3241.9000 |              0.4833 |   0.0069 |   1.0142 | Professionals     |
| 3_사무       |  122685 |            0.4088 | 2467.1000 | 2762.0000 |              0.5282 |  -0.1194 |   0.7739 | Clerical          |
| 4_서비스     |  113402 |            0.5904 | 1133.2000 | 2539.3000 |              0.6914 |  -0.1010 |   0.8539 | Service           |
| 5_판매       |   43054 |            0.4963 | 1181.8000 | 1307.0000 |              0.5252 |  -0.0288 |   0.9451 | Sales             |
| 6_농림어업   |    2192 |            0.4484 |  892.3000 |  543.8000 |              0.3787 |   0.0698 |   1.1843 | Agric/Forest/Fish |
| 7_기능원     |   45556 |            0.2486 | 1990.0000 |  248.3000 |              0.1109 |   0.1377 |   2.2412 | Crafts/Trades     |
| 8_장치조작   |   71283 |            0.2928 | 2630.9000 |  281.8000 |              0.0967 |   0.1961 |   3.0269 | Plant/Machine ops |
| 9_단순노무   |   47024 |            0.4275 | 1924.6000 | 2037.3000 |              0.5142 |  -0.0868 |   0.8313 | Elementary        |
| UNMAPPED     |   38618 |            0.4321 |  nan      |  nan      |            nan      | nan      | nan      | UNMAPPED          |

Interpretation:
- `delta` = npk_women_share − kosis_women_share. Positive = NPK over-represents women in that bucket.
- `ratio` = npk / kosis. >1 = NPK female-amplified, <1 = NPK female-dampened.
- KSCO buckets present in NPK but absent in KOSIS (e.g., 0_무직, UNMAPPED) have no KOSIS counterpart.

Findings (auto-extracted):
- Most NPK female-amplified bucket: **Managers** (Δ = +0.207)
- Most NPK female-dampened bucket:  **Clerical** (Δ = -0.119)
- Mean |Δ| across 9 comparable buckets: 0.1059