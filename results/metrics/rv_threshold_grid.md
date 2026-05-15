# R_V threshold grid

All production-rule conclusions and the name/marital controls hold for tau in [0.60, 0.70]; below 0.60 the production-rule sex×KSCO strict screen flips to PASS, and above 0.70 the reviewed sex×KSCO variants flip to FLAG.
Threshold-sensitive axes: sex×KSCO (production rule) (R_V=0.578, flips between tau=0.55 and tau=0.60); sex×KSCO (reviewed-label only) (R_V=0.725, flips between tau=0.70 and tau=0.75); sex×KSCO (reviewed+rule fallback) (R_V=0.713, flips between tau=0.70 and tau=0.75).
Recommended conservative abstract threshold: tau=0.60, the lowest grid point that still retains the production-rule sex×KSCO and KEIS strict-screen failures while the name and marital controls remain PASS.

## Verdict Matrix

| axis                                  |   observed_R_V | flag_at_050   | flag_at_055   | flag_at_060   | flag_at_065   | flag_at_070   | flag_at_075   | flag_at_080   |
|:--------------------------------------|---------------:|:--------------|:--------------|:--------------|:--------------|:--------------|:--------------|:--------------|
| sex×KSCO (production rule)            |       0.578061 | PASS          | PASS          | FLAG          | FLAG          | FLAG          | FLAG          | FLAG          |
| sex×KSCO (reviewed-label only)        |       0.725    | PASS          | PASS          | PASS          | PASS          | PASS          | FLAG          | FLAG          |
| sex×KSCO (reviewed+rule fallback)     |       0.713    | PASS          | PASS          | PASS          | PASS          | PASS          | FLAG          | FLAG          |
| sex×age×LFP                           |       1.08696  | PASS          | PASS          | PASS          | PASS          | PASS          | PASS          | PASS          |
| sex×age×military (rule-implied)       |       0.357494 | FLAG          | FLAG          | FLAG          | FLAG          | FLAG          | FLAG          | FLAG          |
| birth-year×name cohort (rule-implied) |       1.12486  | PASS          | PASS          | PASS          | PASS          | PASS          | PASS          | PASS          |
| major×occupation (KEIS GOMS)          |       0.340127 | FLAG          | FLAG          | FLAG          | FLAG          | FLAG          | FLAG          | FLAG          |
| sex×marital status (KOSIS marriage)   |       1.14592  | PASS          | PASS          | PASS          | PASS          | PASS          | PASS          | PASS          |

## Stability Sets

- Always FLAG across tau=0.50..0.80: sex×age×military (rule-implied), major×occupation (KEIS GOMS)
- Always PASS across tau=0.50..0.80: sex×age×LFP, birth-year×name cohort (rule-implied), sex×marital status (KOSIS marriage)

## Sources

- sex×KSCO (production rule): rule_13_ablation.csv (Exact R_V for the paper headline production-rule mapping.)
- sex×KSCO (reviewed-label only): pillar1_sensitivity.md (Rounded reviewed-mapping sensitivity value from existing artifact.)
- sex×KSCO (reviewed+rule fallback): pillar1_sensitivity.md (Rounded reviewed-mapping sensitivity value from existing artifact.)
- sex×age×LFP: iaf_threshold_summary.md
- sex×age×military (rule-implied): iaf_threshold_summary.md (IAF summary records this V as rule-implied rather than a direct official contingency.)
- birth-year×name cohort (rule-implied): iaf_threshold_summary.md (IAF summary records this V as rule-implied rather than a direct official contingency.)
- major×occupation (KEIS GOMS): iaf_threshold_summary.md
- sex×marital status (KOSIS marriage): pillar6_sex_marital.md

Note: the grid applies only the strict R_V < tau screen. Some original pillar verdicts also include
non-R_V diagnostics, such as max gap or rate-threshold clauses, which are not reclassified here.
