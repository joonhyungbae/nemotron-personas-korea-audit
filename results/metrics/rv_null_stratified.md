# Stratified R_V null: sex permuted within age x sido x KSCO cells

Headline: the observed R_V=0.578061 does not beat the literal stratified null; the null is degenerate because KSCO is included in the permutation cell, so all 5,000 replicates equal the observed value.
Upper-tail plus-one p=P(R_V_null >= observed) is 1.000000 (5,000/5,000 hits; MC SE=0.000000).
Null percentiles are p5=0.578061, p50=0.578061, and p95=0.578061; observed V_NPK=0.208977, V_KOSIS=0.361514.
Comparison: Existing global KSCO-marginal permutation null: p5=0.000000, p50=0.000000, p95=0.009556. The global null is a genuine independence null for sex and KSCO; the requested age x sido x KSCO null is instead a conditioning exercise that preserves the sex x KSCO table exactly.

Methodology note:
- Age bands are 5-year bins: 19-24, then 25-29 through 85-89 in this NPK snapshot.
- Sido uses the NPK `province` field; the comparable KSCO universe has 17 distinct provinces.
- Stratification creates 2,078 non-empty age x sido x KSCO cells over 14 age bands and 17 sido.
- Isolates with no permutation freedom: 51 records in 51 singleton cells.
- Single-sex cells: 349 records in 119 cells; mixed-sex cells: 593,684 records in 1,959 cells.
- Maximum stratum size is 5,593. Even mixed-sex non-singleton cells do not change the aggregate sex x KSCO table when sex is permuted within age x sido x KSCO.
- Replicates: 5,000; seed=42; runtime=6.48s; degenerate=True.

Interpretation: this is an important negative result for the proposed adversarial null. It is stricter than the global permutation, but too strict for testing sex-KSCO attenuation because it conditions on the outcome category being audited.
