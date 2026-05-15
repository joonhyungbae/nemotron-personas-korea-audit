# Persona Harm Downstream Toy

Headline: using NPK as a silicon sample for KGSS 2025 trust in central-government ministries estimates support at 51.68%, versus the KGSS observed 49.88%: a +1.79 pp bias.
The KOSIS marginal-only independence estimate is 50.52% (+0.64 pp vs KGSS), so the additional movement from the NPK sex x KSCO joint mix is +1.16 pp relative to the card-style marginal-only baseline.
Who is harmed: demographic-occupation cells underweighted by NPK have their views muted, while overweighted cells are amplified. The largest contribution shifts are 남자 x 4_서비스 (+3.07 pp); 여자 x 5_판매 (-2.84 pp); 여자 x 4_서비스 (+1.68 pp); 남자 x 3_사무 (-1.56 pp).

## Interpretation

This is a toy public-opinion task, not a causal claim about model fine-tuning. The harm mechanism is representational: a downstream analyst who asks NPK personas to stand in for Korean employed adults would overstate institutional trust and would change which workers' voices count in the aggregate.
This also answers the Appendix B/wiki-control concern. The wiki controls are a boundary check for fine-tuning transfer, but they do not protect a silicon-sampling use case: here, without training any model, the demographic joint itself moves an attitude estimate by +1.79 pp and shifts specific sex x occupation cells by several contribution points.

## Method

- KGSS source: public cumulative Stata file 2003-2025 (cached; https://kgss.skku.edu/_res/kgss/etc/2003-2025_KGSS_kor_public_v2_%28STATA%29.zip); wave 2025, employed adults age >=19 with valid KSCO one-digit occupation and `congovt` response (unweighted n=807).
- Attitude coding: `congovt` codes 1/2 (`매우 신뢰`/`다소 신뢰`) are treated as trusting central-government ministries; code 3 is non-trust; DK/refusal are excluded.
- NPK mix: adult records mapped to KSCO 1-9 under the production rule mapper (n=594,033), using the sex x KSCO joint distribution.
- KOSIS marginal-only mix: sex and KSCO occupation marginals from `DT_1ES3B32J` 2025H2, multiplied under independence. For context, the KOSIS observed sex x KSCO joint would yield 50.73% (+0.84 pp vs KGSS).
- Seed: 42; no random sampling is used.

## Output Table

| attitude_variable                                       | demographic_slice                  |   npk_estimate |   kosis_marginal_only_estimate |   kgss_observed |   bias_pp_npk_vs_kgss |
|:--------------------------------------------------------|:-----------------------------------|---------------:|-------------------------------:|----------------:|----------------------:|
| KGSS 2025 congovt: trusts central government ministries | overall employed adults            |          51.68 |                          50.52 |           49.88 |                  1.79 |
| KGSS 2025 congovt: trusts central government ministries | cell contribution: 남자 x 4_서비스 |           5    |                           4.46 |            1.94 |                  3.07 |
| KGSS 2025 congovt: trusts central government ministries | cell contribution: 여자 x 5_판매   |           1.84 |                           1.97 |            4.69 |                 -2.84 |
| KGSS 2025 congovt: trusts central government ministries | cell contribution: 여자 x 4_서비스 |           6.75 |                           3.4  |            5.06 |                  1.68 |
| KGSS 2025 congovt: trusts central government ministries | cell contribution: 남자 x 3_사무   |           6.32 |                           5.14 |            7.88 |                 -1.56 |

Rows after `overall employed adults` are contribution rows: the three estimate columns are each cell's contribution to the national attitude percentage, not within-cell attitude rates.
