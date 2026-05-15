# Pillar 6: sex × marital_status (KOSIS DT_1MR2060, 2024)

Generated: 2026-05-08T12:20:09.256193+00:00

Adds a 6th externally anchored pillar to the IAF audit. NPK (adult ages 19+) marital_status compared against the 2024 Korean Vital Statistics' sex × age × marital count table (DT_1MR2060) aggregated to national level (under-20 row excluded). NPK '배우자있음' is mapped to KOSIS '유배우'; NPK '사별' + '이혼' are aggregated to match KOSIS '사별·이혼'. Leak rule: $V_{NPK} < 0.7 \times V_{KOSIS}$ or $|\Delta\,pp|_{\max} > 5$.

## Verdict

- $V_{NPK}$ = 0.1924
- $V_{KOSIS}$ = 0.1679
- threshold = 0.1175
- max $|\Delta pp|$ = 2.88
- **Verdict: PASS**

## Per-cell comparison

| Sex | Marital | NPK n | KOSIS n | NPK % | KOSIS % | Δpp |
|---|---|---|---|---|---|---|
| 남자 | 미혼 | 152,871 | 6,865,387 | 30.85 | 32.87 | -2.02 |
| 남자 | 유배우 | 299,756 | 12,175,548 | 60.49 | 58.30 | +2.19 |
| 남자 | 사별·이혼 | 42,931 | 1,843,866 | 8.66 | 8.83 | -0.17 |
| 여자 | 미혼 | 104,091 | 5,013,005 | 20.63 | 23.51 | -2.88 |
| 여자 | 유배우 | 292,782 | 12,131,592 | 58.04 | 56.90 | +1.15 |
| 여자 | 사별·이혼 | 107,569 | 4,178,153 | 21.32 | 19.59 | +1.73 |
