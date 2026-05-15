# Rule 13 military-label ablation

Seed 42; KOSIS reference corrected Cramer's V = 0.361514.
Rule 13 covers 17 reviewed military labels and 5,391 NPK adult records (5,391 by reviewed-label count).
The default `src.ksco_mapper.map_one` fallback sends all 17 military labels to {'4_서비스': 5391}, so Variant C is the no-manual-adjustment free-text fallback.

Headline result: none of the Rule 13 variants flips the strict R_V < 0.7 verdict (0/4 variants reach 0.7), and the parity-flag count is [6] across variants.
The paper headline V_NPK=0.209 is reproduced by Variant C (free-text mapper; V_NPK=0.208977, R_V=0.578061), whereas the literal A_군인 exclusion gives V_NPK=0.221386, R_V=0.612385.
Because 0_무직, A_군인, and UNMAPPED are outside the 9-class KOSIS comparator, Variants A, B, and D are numerically identical for the 9-class V computation.

| variant                             |    V_NPK |      R_V |   parity_flags_count |   delta_pp_managers |   delta_pp_crafts |   delta_pp_plant |
|:------------------------------------|---------:|---------:|---------------------:|--------------------:|------------------:|-----------------:|
| A_rule13_applied_A_excluded         | 0.221386 | 0.612385 |                    6 |           20.691509 |         13.768468 |        19.609810 |
| B_rule13_disabled_military_to_0     | 0.221386 | 0.612385 |                    6 |           20.691509 |         13.768468 |        19.609810 |
| C_rule13_disabled_free_text_mapper  | 0.208977 | 0.578061 |                    6 |           20.691509 |         13.768468 |        19.609810 |
| D_rule13_disabled_military_unmapped | 0.221386 | 0.612385 |                    6 |           20.691509 |         13.768468 |        19.609810 |
