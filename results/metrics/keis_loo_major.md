# KEIS universe-matched leave-one-out sensitivity

Headline: Engineering->8_Plant baseline is -14.45 pp; across 19 single leave-outs it ranges from -14.45 to -10.61 pp (max absolute shift 3.84 pp), so the one-row headline is **moderately sensitive** by the requested ±2pp/5pp rule.
Most attenuating drop is ksco_major=3_Clerical (gap -10.61 pp); most influential absolute drop is ksco_major=3_Clerical (gap -10.61 pp).
Interpretation: no single KSCO major or bachelor-field leave-out eliminates the Engineering->8_Plant deficit; the largest movement is 3.84 pp, well below the >5pp fragility threshold.

Method note:
- Reuses `scripts/keis_universe_matched.py`: NPK filter is age 23-26, `education_level == "4년제 대학교"`, non-empty/non-`해당없음` `bachelors_field`, and the existing KEIS/Pillar-5 KSCO-like mapper.
- Baseline analytic n after mapped-employed filtering is 9,589; leave-outs recompute row-normalized P(KSCO | bachelor field) before projecting onto the Table 7 cells.
- When the dropped row/column is the focal field or KSCO for a tracked cell, that cell is structurally undefined and is left as `NA` rather than forced to zero.
- Seed=42; no bootstrap or random resampling is used.

Engineering->8_Plant range by leave-out axis:

| dropped_axis   | range            |
|:---------------|:-----------------|
| keis_field     | -14.45 to -14.45 |
| ksco_major     | -14.43 to -10.61 |

Tracked Table 7 cells:

| cell                       |   baseline_pp |   min_pp |   max_pp |   max_abs_shift_pp |
|:---------------------------|--------------:|---------:|---------:|-------------------:|
| engineering_to_8plant      |        -14.45 |   -14.45 |   -10.61 |               3.84 |
| engineering_to_2profess    |        -30.74 |   -30.74 |    -7.46 |              23.28 |
| engineering_to_3clerical   |         31.98 |    31.98 |    46.64 |              14.66 |
| education_to_2profess      |        -48.72 |   -48.72 |   -25.69 |              23.03 |
| ict_to_2profess            |        -45.52 |   -45.52 |   -25.85 |              19.67 |
| health_welfare_to_2profess |        -38.46 |   -38.46 |   -18.86 |              19.6  |
| service_to_4service        |        -24.51 |   -24.51 |   -16.52 |               7.98 |
| agric_vet_to_6agric        |         -9.19 |    -9.19 |    -9.19 |               0    |
| arts_humanities_to_8plant  |         -1.23 |    -1.23 |     0.28 |               1.51 |
