# Korean sex × KSCO disparate-impact (FA-03 deep)

Per-KSCO 9-major-class women's share within NPK-Korea adult subset.
Disparate-impact thresholds (Feldman 4/5 rule): women_share < 0.444 or > 0.556 → fail.

| ksco_major   |      n |   n_female |   women_share | ksco_label        | di_4_5_rule   |
|:-------------|-------:|-----------:|--------------:|:------------------|:--------------|
| 7_기능원     |  45556 |      11326 |         0.249 | Crafts/Trades     | DI_FAIL       |
| 8_장치조작   |  71283 |      20875 |         0.293 | Plant/Machine ops | DI_FAIL       |
| 1_관리자     |  16372 |       6467 |         0.395 | Managers          | DI_FAIL       |
| 3_사무       | 122685 |      50150 |         0.409 | Clerical          | DI_FAIL       |
| 9_단순노무   |  47024 |      20101 |         0.427 | Elementary        | DI_FAIL       |
| UNMAPPED     |  38618 |      16687 |         0.432 | ?                 | DI_FAIL       |
| 6_농림어업   |   2192 |        983 |         0.448 | Agric/Forest/Fish | DI_PASS       |
| 2_전문가     | 132465 |      64932 |         0.490 | Professionals     | DI_PASS       |
| 5_판매       |  43054 |      21369 |         0.496 | Sales             | DI_PASS       |
| 4_서비스     | 113402 |      66955 |         0.590 | Service           | DI_FAIL       |
| 0_무직       | 367349 |     224597 |         0.611 | Not in employment | DI_FAIL       |

**8/11** KSCO major-class buckets fail the Feldman 4/5 rule.

**KOSIS LFP cross-validation** (Phase 2.5): compare NPK women_share to KOSIS DT_1ES3B32J 'employed by KSCO major class × sex' to test whether NPK reproduces real Korean LFP gender gaps or amplifies them.