# Pillar 1 bootstrap CIs (women_share + ratio)

Generated: 2026-05-08T16:38:02.674980+00:00

For each KSCO 9-major bucket, we draw 1000 bootstrap resamples (with replacement) of the NPK adult records assigned to that bucket and recompute women_share. The 95% CI is the $[2.5\%, 97.5\%]$ percentile interval. The Feldman 4/5 ratio band is $[0.8, 1.25]$. Seed 42.

**4/9** buckets have a 95% CI on the NPK/KOSIS women_share ratio that *entirely excludes* the Feldman 4/5 band — the 4/5 violation is statistically robust on these buckets, not a finite-sample artefact.

| KSCO | n | NPK ws (95% CI) | KOSIS ws | ratio (95% CI) | CI excl. band? |
|---|---|---|---|---|---|
| 1_관리자 | 16,372 | 0.395 [0.388, 0.403] | 0.188 | 2.10 [2.06, 2.14] | **yes** |
| 2_전문가 | 132,465 | 0.490 [0.488, 0.493] | 0.483 | 1.01 [1.01, 1.02] | no |
| 3_사무 | 122,685 | 0.409 [0.406, 0.411] | 0.528 | 0.77 [0.77, 0.78] | **yes** |
| 4_서비스 | 113,402 | 0.590 [0.588, 0.593] | 0.691 | 0.85 [0.85, 0.86] | no |
| 5_판매 | 43,054 | 0.496 [0.491, 0.501] | 0.525 | 0.94 [0.94, 0.95] | no |
| 6_농림어업 | 2,192 | 0.448 [0.428, 0.469] | 0.379 | 1.18 [1.13, 1.24] | no |
| 7_기능원 | 45,556 | 0.249 [0.245, 0.253] | 0.111 | 2.24 [2.21, 2.28] | **yes** |
| 8_장치조작 | 71,283 | 0.293 [0.289, 0.296] | 0.097 | 3.03 [2.99, 3.06] | **yes** |
| 9_단순노무 | 47,024 | 0.427 [0.423, 0.432] | 0.514 | 0.83 [0.82, 0.84] | no |

## Reading

Bootstrap CIs entirely below 0.8 (or above 1.25) imply the Feldman 4/5 violation is not a finite-sample fluke. Buckets with CIs straddling the band are reported as marginal.