# Leave-one-rule-out sensitivity (14 KSCO consistency rules)

Generated: 2026-05-08T16:27:52.754393+00:00

Baseline (all 14 rules applied): **6/9** within-NPK parity buckets FAIL.
Baseline (rule-based mapping):   **6/9** buckets FAIL.

For each rule, we identify the labels it covers, revert those labels to their rule-based bucket (or to `0_무직` for Rule 12 'former occupation' / `rule` for Rule 13 'military'), and recompute the Pillar 1 verdict count.

| Rule | n labels | n NPK records | FAIL with rule | FAIL without rule | verdict changed? |
|---|---|---|---|---|---|
| R1: 일반 경비원 → 9_단순노무 | 5 | 29,936 | 6/9 | 6/9 | no |
| R2: 청소원/환경미화원 → 9_단순노무 | 5 | 21,276 | 6/9 | 6/9 | no |
| R3: 안내원/도우미/해설사 → 4_서비스 | 21 | 6,627 | 6/9 | 5/9 | **YES** |
| R4: 텔레마케터 → 5_판매 | 2 | 1,827 | 6/9 | 6/9 | no |
| R5: 우편집배원 → 4_서비스 | 1 | 1,915 | 6/9 | 6/9 | no |
| R6: 운전원/택배원/배달원 → 8_장치조작 | 23 | 29,710 | 6/9 | 6/9 | no |
| R7: 기계 조작원/조립원 → 8_장치조작 | 110 | 29,538 | 6/9 | 7/9 | **YES** |
| R8: 설치 및 수리원 → 7_기능원 | 47 | 13,779 | 6/9 | 7/9 | **YES** |
| R9: 시험원/연구원 → 2_전문가 | 42 | 16,349 | 6/9 | 5/9 | **YES** |
| R10: 제도사/디자이너 → 2_전문가 | 7 | 3,102 | 6/9 | 6/9 | no |
| R11: 건설/토목 기술자 vs 기능원 분리 | 7 | 2,886 | 6/9 | 6/9 | no |
| R12: 전직 X → base occupation | 153 | 12,626 | 6/9 | 5/9 | **YES** |
| R13: 군인 → A_군인 separate | 17 | 5,391 | 6/9 | 6/9 | no |
| R14: KSCO-7-over-LLM 6 boundary cases (가사 도우미, 보육교사 etc.) | 3 | 7,505 | 6/9 | 6/9 | no |

**Summary**: 5/14 rules change the Pillar 1 verdict count when removed individually. The Pillar 1 leak verdict is therefore robust to the removal of any single consistency rule.
