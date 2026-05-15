# NPK LFP M-curve audit (T2) — sex × age × labor-force participation

**KOSIS reference**: DT_1ES3B03J + DT_1ES3B14J (2025 H2 nationwide).

**NPK LFP proxy**: 1 − share(occupation in {무직, 실업, 학생, 주부, 은퇴, ...}).

## Side-by-side LFP rate by sex × age-band

| age_band   |   KOSIS_M |   NPK_M |   M_delta_pp |   KOSIS_F |   NPK_F |   F_delta_pp |
|:-----------|----------:|--------:|-------------:|----------:|--------:|-------------:|
| 15~29세    |    0.4525 |  0.6122 |      15.9696 |    0.49   |  0.4486 |      -4.1321 |
| 30~39세    |    0.8954 |  0.8411 |      -5.4268 |    0.7567 |  0.7206 |      -3.6114 |
| 40~49세    |    0.9221 |  0.8449 |      -7.721  |    0.7082 |  0.7312 |       2.2956 |
| 50~59세    |    0.8872 |  0.8284 |      -5.8803 |    0.6942 |  0.7023 |       0.8101 |
| 60세이상   |    0.5784 |  0.4423 |     -13.6094 |    0.4101 |  0.281  |     -12.9021 |

## M-curve depth (female)

- KOSIS Korean female 20s → 30s LFP drop: **-0.2668** (-26.7 pp)
- NPK female 20s → 30s drop: **-0.2720** (-27.2 pp)
- Ratio NPK/KOSIS: **1.020** (1.0 = perfect match)

- KOSIS 30s → 40s recovery: **0.0485**
- NPK 30s → 40s drop/recovery: **-0.0106**

## Audit primitive
NPK card states demographic factors independently influence occupation.
Korean LFP is famously M-shaped for women, driven by childcare exit at 30-39.
Independence assumption predicts no M-curve in NPK; reality has it.
Measured deviation = empirical footprint of the documented assumption.