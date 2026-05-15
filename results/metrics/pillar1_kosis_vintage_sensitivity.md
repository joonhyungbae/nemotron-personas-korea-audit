# Pillar 1 sensitivity to KOSIS reference release vintage

Generated: 2026-05-10T10:25:03.654169+00:00

Re-runs the Pillar 1 sex x KSCO leak verdict (Feldman 4/5 ratio band [0.80, 1.25] OR |Δpp| > 7) against three half-year releases of KOSIS DT_1ES3B32J. Holds NPK side fixed (the published 1M-record NPK is invariant to KOSIS choice).

## Headline FAIL counts by release

| KOSIS release | FAIL buckets / 9 |
|---|---|
| 2023 H2 | 5 / 9 |
| 2024 H2 | 6 / 9 |
| 2025 H2 | 6 / 9 |

**Verdict robustness**: FAIL counts differ across releases (range 5-6 / 9). Headline conclusion drift is 1 bucket(s).

## Per-release per-bucket detail

| Release | KSCO | NPK % | KOSIS % | Δpp | ratio | verdict |
|---|---|---|---|---|---|---|
| 2023 H2 | 1_관리자 | 39.5 | 17.1 | +22.4 | 2.31x | **FAIL** |
| 2023 H2 | 2_전문가 | 49.0 | 48.3 | +0.7 | 1.01x | PASS |
| 2023 H2 | 3_사무 | 40.9 | 52.1 | -11.2 | 0.79x | **FAIL** |
| 2023 H2 | 4_서비스 | 59.0 | 66.2 | -7.2 | 0.89x | **FAIL** |
| 2023 H2 | 5_판매 | 49.6 | 54.2 | -4.6 | 0.92x | PASS |
| 2023 H2 | 6_농림어업 | 44.8 | 39.3 | +5.5 | 1.14x | PASS |
| 2023 H2 | 7_기능원 | 24.9 | 11.6 | +13.3 | 2.15x | **FAIL** |
| 2023 H2 | 8_장치조작 | 29.3 | 11.9 | +17.4 | 2.46x | **FAIL** |
| 2023 H2 | 9_단순노무 | 42.8 | 49.4 | -6.7 | 0.86x | PASS |
| 2024 H2 | 1_관리자 | 39.5 | 18.5 | +21.0 | 2.14x | **FAIL** |
| 2024 H2 | 2_전문가 | 49.0 | 47.8 | +1.2 | 1.03x | PASS |
| 2024 H2 | 3_사무 | 40.9 | 52.2 | -11.3 | 0.78x | **FAIL** |
| 2024 H2 | 4_서비스 | 59.0 | 68.4 | -9.3 | 0.86x | **FAIL** |
| 2024 H2 | 5_판매 | 49.6 | 53.9 | -4.3 | 0.92x | PASS |
| 2024 H2 | 6_농림어업 | 44.8 | 40.0 | +4.8 | 1.12x | PASS |
| 2024 H2 | 7_기능원 | 24.9 | 11.2 | +13.7 | 2.22x | **FAIL** |
| 2024 H2 | 8_장치조작 | 29.3 | 10.6 | +18.6 | 2.75x | **FAIL** |
| 2024 H2 | 9_단순노무 | 42.8 | 51.3 | -8.5 | 0.83x | **FAIL** |
| 2025 H2 | 1_관리자 | 39.5 | 18.8 | +20.7 | 2.10x | **FAIL** |
| 2025 H2 | 2_전문가 | 49.0 | 48.3 | +0.7 | 1.01x | PASS |
| 2025 H2 | 3_사무 | 40.9 | 52.8 | -11.9 | 0.77x | **FAIL** |
| 2025 H2 | 4_서비스 | 59.0 | 69.1 | -10.1 | 0.85x | **FAIL** |
| 2025 H2 | 5_판매 | 49.6 | 52.5 | -2.9 | 0.94x | PASS |
| 2025 H2 | 6_농림어업 | 44.8 | 37.9 | +7.0 | 1.18x | PASS |
| 2025 H2 | 7_기능원 | 24.9 | 11.1 | +13.8 | 2.24x | **FAIL** |
| 2025 H2 | 8_장치조작 | 29.3 | 9.7 | +19.6 | 3.03x | **FAIL** |
| 2025 H2 | 9_단순노무 | 42.8 | 51.4 | -8.7 | 0.83x | **FAIL** |