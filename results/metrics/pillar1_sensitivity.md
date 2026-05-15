# Pillar 1 Sensitivity: rule-based crosswalk vs first-author reviewed mapping (USER_LABEL)

**Question**: Does the §6 sex × KSCO leak verdict depend on which crosswalk we use?
Adversarial reviewer (R1, single-judge concern) requested verdict reproducibility
under both the rule-based crosswalk and the first-author reviewed mapping (757 stratified labels).

**Method**: Apply the rule-based mapper, a reviewed-label-only lookup
(non-reviewed labels = UNMAPPED), and a reviewed-overrides + rule-fallback mapping
to the same 1M NPK adult subset (age≥19), then compute women_share per
KSCO 9-major + A_군인 + 0_무직 + UNMAPPED and test
within-NPK parity band (in if 0.444 ≤ women_share ≤ 0.556).

## Per-class women share (rule vs reviewed lookup) and within-NPK parity flag

| class | n_rule | ws_rule | n_review | ws_review | ws_kosis | Δ_rule | Δ_review | verdict_rule | verdict_review | changed |
|---|---:|---:|---:|---:|---:|---:|---:|---|---|---|
| 1_관리자 | 16,372 | 0.395 | 18,419 | 0.385 | 0.188 | 0.207 | 0.196 | FAIL | FAIL |  |
| 2_전문가 | 132,465 | 0.490 | 92,097 | 0.473 | 0.483 | 0.007 | -0.010 | PASS | PASS |  |
| 3_사무 | 122,685 | 0.409 | 133,772 | 0.420 | 0.528 | -0.119 | -0.108 | FAIL | FAIL |  |
| 4_서비스 | 113,402 | 0.590 | 67,404 | 0.752 | 0.691 | -0.101 | 0.060 | FAIL | FAIL |  |
| 5_판매 | 43,054 | 0.496 | 43,006 | 0.496 | 0.525 | -0.029 | -0.029 | PASS | PASS |  |
| 6_농림어업 | 2,192 | 0.448 | 104 | 0.548 | 0.379 | 0.070 | 0.169 | PASS | PASS |  |
| 7_기능원 | 45,556 | 0.249 | 42,273 | 0.286 | 0.111 | 0.138 | 0.175 | FAIL | FAIL |  |
| 8_장치조작 | 71,283 | 0.293 | 69,186 | 0.292 | 0.097 | 0.196 | 0.195 | FAIL | FAIL |  |
| 9_단순노무 | 47,024 | 0.427 | 84,224 | 0.444 | 0.514 | -0.087 | -0.071 | FAIL | FAIL |  |
| A_군인 | — | — | 5,391 | 0.096 | — | — | — | NA | FAIL | ★ |
| 0_무직 | 367,349 | 0.611 | 367,349 | 0.611 | — | — | — | FAIL | FAIL |  |
| UNMAPPED | 38,618 | 0.432 | 76,775 | 0.401 | — | — | — | FAIL | FAIL |  |

## Verdict summary (9 KSCO comparable buckets)

- Rule-based: **6/9** buckets outside the parity band
- Reviewed-label-only lookup: **6/9** buckets outside the parity band
- Reviewed-overrides + rule fallback: **6/9** buckets outside the parity band
- Parity-flag-changing buckets, reviewed-only: **0**
- Parity-flag-changing buckets, fallback: **0**

## Formal Cramer V sensitivity (9 KSCO comparable buckets)

- KOSIS reference: **V = 0.362**
- Rule-based mapping: **V = 0.209**, **R_V = 0.578**
- Reviewed-label-only lookup: **V = 0.262**, **R_V = 0.725**
- Reviewed-overrides + rule fallback: **V = 0.258**, **R_V = 0.713**
- The reviewed variants remain well below parity retention but cross the pre-specified 0.7 LEAK threshold.
- Therefore Layer 4 supports directional attenuation and parity-flag robustness, not strict formal-threshold invariance.

## Reading

The reviewed mappings do not reproduce the strict formal LEAK threshold,
but they preserve the qualitative attenuation pattern and produce no
within-NPK parity-flag-changing buckets. This addresses R1's
single-judge concern only at the level of directional and parity-flag
robustness, not as independent human ground truth.

## Δ shift on largest-impact reclassifications

Reviewed mapping reclassifies the following high-volume labels:
- 건물/시설/아파트 경비원 (NPK 28,754): rule=4_서비스 -> review=9_단순노무 (KSCO-7 95421)
- 텔레마케터 (NPK 1,736): rule=5_판매 -> review=5_판매 (no change, both 5_판매 in rule)
- 우편집배원 (NPK 1,915): rule varies -> review=4_서비스
- 17 군인 labels (NPK 5,391): rule=various -> review=A_군인 (separated from 1-9)
