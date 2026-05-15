# §5 Extended marginal fidelity audit (Fix #1)

Audit hole identified post-round-8: §5 only tested age/sex/province
marginals against KOSIS, omitting education (7-category NPK field)
and marital (4-category NPK field). This audit closes the gap.

## Education marginal: NPK vs Korean Census 2020 (adults 19+)

| education_level   |   p_npk |   p_korean_census_2020 |   delta_pp |   ratio |
|:------------------|--------:|-----------------------:|-----------:|--------:|
| 무학              |  0.0263 |                 0.0600 |    -3.3700 |  0.4380 |
| 초등학교          |  0.0812 |                 0.1000 |    -1.8800 |  0.8120 |
| 중학교            |  0.0853 |                 0.1000 |    -1.4700 |  0.8530 |
| 고등학교          |  0.3314 |                 0.3800 |    -4.8600 |  0.8720 |
| 2~3년제 전문대학  |  0.1502 |                 0.1300 |     2.0200 |  1.1550 |
| 4년제 대학교      |  0.2713 |                 0.2000 |     7.1300 |  1.3560 |
| 대학원            |  0.0543 |                 0.0300 |     2.4300 |  1.8100 |

- KL(NPK || Census 2020) = **0.0391** nats
- χ² = 3455768.5, df=6, p ≈ 0

Headline: **NPK over-educates Korean adults** — 4-year university 27% (NPK)
vs ~20% (Census), 무학 2.6% (NPK) vs ~6% (Census). Likely reflects
younger-cohort sampling bias in NPK construction.

## Marital marginal: NPK vs Korean Census 2020 (adults 19+)

| marital_status   |   p_npk |   p_korean_census_2020 |   delta_pp |   ratio |
|:-----------------|--------:|-----------------------:|-----------:|--------:|
| 미혼             |  0.2570 |                 0.3500 |    -9.3000 |  0.7340 |
| 배우자있음       |  0.5925 |                 0.5500 |     4.2500 |  1.0770 |
| 사별             |  0.0879 |                 0.0500 |     3.7900 |  1.7580 |
| 이혼             |  0.0626 |                 0.0500 |     1.2600 |  1.2520 |

- KL(NPK || Census 2020) = **0.0284** nats
- χ² = 2617582.8, df=3, p ≈ 0

## Implication

Both education and marital marginals show measurable deviation from
Korean reference (KL > 0 nats); the previously-claimed 'within 0.5pp
marginal alignment' was specific to the age/sex/province subset
tested in §5. Education over-representation interacts with the §7
sex×KSCO over-balance (more 4-year-degree personas → more
professional-class slots → narrative-attribute consistency further
amplified).