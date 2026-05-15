# R_V null calibration: sex x KSCO

Using the production rule-based KSCO mapping, the KOSIS-comparable NPK table contains 594,033 records from the 1M adult release; corrected Cramer's V is 0.209 for NPK and 0.362 for KOSIS (R_V=0.578).
Under 1,000 seed-42 sex-label permutations preserving the NPK KSCO marginal, R_V percentiles are p5=0.000000, p50=0.000000, and p95=0.009556; no replicate reached the observed value (upper-tail empirical p=0.001, plus-one estimate), so the one-sided p=0.05 upper-tail cutoff is R_V >= 0.009556.
Under 1,000 KOSIS-centred Dirichlet-multinomial tables at the same effective NPK table size, R_V percentiles are p5=0.993220, p50=1.000048, and p95=1.006473; the observed R_V is below all replicates (lower-tail empirical p=0.001, plus-one estimate), so the one-sided p=0.05 lower-tail cutoff is R_V <= 0.993220.
