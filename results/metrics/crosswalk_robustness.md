# KSCO crosswalk robustness analysis

Generated: 2026-05-08T11:58:51.160685+00:00

Three-layer annotation-free mapping uncertainty quantification for the §6.1 Pillar 1 result. Replaces single-author validation with: (A) round-trip closure on official KOSIS labels, (B) coverage uniformity check (script 32), (C) Pillar 1 sensitivity under random label perturbation.

## Part A — Round-trip closure on official labels

Test set: 35 unambiguous Korean occupation labels — 9 official KOSIS class labels (verbatim) + 21 KSCO 2018 sub-class exemplars + 4 무직 keywords.

Match rate: **71.4% (25/35)**.

Mismatches:

| label | expected | mapped |
|---|---|---|
| 전문가 및 관련 종사자 | 2_전문가 | UNMAPPED |
| 사무 종사자 | 3_사무 | UNMAPPED |
| 판매 종사자 | 5_판매 | UNMAPPED |
| 기능원 및 관련 기능 종사자 | 7_기능원 | UNMAPPED |
| 경비원 | 9_단순노무 | 4_서비스 |
| 농부 | 6_농림어업 | UNMAPPED |
| 택배기사 | 8_장치조작 | 2_전문가 |
| 버스기사 | 8_장치조작 | 2_전문가 |
| 청소원 | 9_단순노무 | 4_서비스 |
| 일용직 노동자 | 9_단순노무 | UNMAPPED |

## Part B — Pillar 1 baseline (no perturbation)

- NPK Cramér's V: 0.2090
- KOSIS Cramér's V: 0.3615
- Threshold (0.7×V_ref): 0.2531
- Max women-share gap: 20.69pp
- Leak verdict (baseline): **LEAK**

## Part C — Sensitivity under random label perturbation

Each row: NPK→KSCO assignments for `frac` proportion of records are flipped to a uniformly random *different* KSCO class. Pillar 1 verdict (NPK V < 0.7×V_ref OR max gap > 5pp) is recomputed and the leak-rate over `n_iter` bootstrap iterations is reported. Seed 42.

| Perturbation | NPK V (mean ± std) | Max gap pp (mean ± std) | Leak verdict rate |
|---|---|---|---|
| 5% | 0.1977 ± 0.0004 | 21.63 ± 0.18 | 100% |
| 10% | 0.1863 ± 0.0006 | 22.32 ± 0.21 | 100% |
| 20% | 0.1639 ± 0.0007 | 23.31 ± 0.23 | 100% |

## Reading

If the leak-verdict rate stays at 100% under 20% random perturbation, the Pillar 1 conclusion is robust to mapping noise an order of magnitude larger than any plausible rule-based crosswalk error.

If round-trip match rate is high (≥90%), the mapper does not systematically misroute the official class boundary, ruling out the most direct form of crosswalk bias on the published KSCO 9-class taxonomy.
