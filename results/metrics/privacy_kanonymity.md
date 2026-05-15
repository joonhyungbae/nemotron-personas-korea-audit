# Privacy axis: k-anonymity on NPK demographic combinations

Generated: 2026-05-08T16:37:56.984174+00:00

Belgodere 2023's resource-validation framework lists privacy as one of five trust dimensions. Although NPK is a synthetic dataset (no real individuals), k-anonymity on quasi-identifier combinations is still meaningful for two reasons: (i) downstream users may inadvertently treat per-persona records with rare demographic combinations as real-person evidence, and (ii) a generative model trained on rare-combination personas may memorise them. Rare combinations also indicate where the joint distribution is structurally sparse.

## k-anonymity by quasi-identifier set

| QI set | classes | mean | median | k=1 (records) | k<5 (records) | k<10 (records) | k_min | k_max |
|---|---|---|---|---|---|---|---|---|
| sex+age_band+province | 204 | 4902.0 | 3036 | 0 (0.00%) | 0 (0.00%) | 0 (0.00%) | 278 | 28568 |
| sex+age_band+province+education_level | 1,191 | 839.6 | 352 | 13 (0.00%) | 39 (0.01%) | 68 (0.03%) | 1 | 13584 |
| sex+age_band+province+education_level+occupation | 164,274 | 6.1 | 1 | 89,215 (8.92%) | 136,500 (21.22%) | 151,360 (30.80%) | 1 | 7022 |
| sex+age_band+province+education_level+occupation+marital_status+military_status | 226,026 | 4.4 | 1 | 138,868 (13.89%) | 197,919 (28.95%) | 213,560 (38.96%) | 1 | 4502 |

## Reading

Increasing the QI set monotonically increases the share of records in singleton (k=1) equivalence classes. The 7-attribute QI is essentially per-record unique, which is expected for any rich tabular dataset. The interesting threshold is the 5-QI (sex/age-band/province/education/occupation): records with k<5 in this slice mark NPK 'micro-cohorts' that downstream researchers should not treat as marginal-population evidence without additional aggregation.