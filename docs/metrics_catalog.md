# Metrics catalog

Historical reference: this catalog captures the original 15-25 metric audit envelope (three core dimensions plus a Korean-specific overlay). The released audit pipeline (Pillars 1-6, cross-locale, sensitivities) is the operational successor; entries below are kept as design provenance.

Legend:

- `NPK` = `nvidia/Nemotron-Personas-Korea`
- `GT` = external reference data
- KOSIS table references (`P-1`, `E-1`, ...) refer to [docs/kosis_inventory.md](/home/jhbae/nemotron-personas-korea-audit/docs/kosis_inventory.md)
- Metrics marked `intrinsic` use only the synthetic dataset

## Primary Phase 2 metric set

| Metric ID | Dimension | Formula / Method | Reference Data Needed | Notes |
|---|---|---|---|---|
| F-01 | Fidelity | `KL(P_NPK(age) || P_GT(age))` over adult single-year ages | `P-1` | Headline age-marginal fidelity metric. |
| F-02 | Fidelity | 1D Wasserstein distance `W_1(age)` in years | `P-1` | Robustness check against the asymmetry of KL. |
| F-03 | Fidelity | Total-variation distance on `sex` | `P-1` | Small, interpretable marginal-gap metric. |
| F-04 | Fidelity | Chi-square goodness-of-fit on `province`; report standardized residuals per province | `P-1` | Highlights which provinces drive mismatch, not just overall divergence. |
| F-05 | Fidelity | `KL(P_NPK(age, sex) || P_GT(age, sex))` | `P-1` | Tests whether balanced marginals still hide sex-by-age distortions. |
| F-06 | Fidelity | `KL(P_NPK(age_band, education) || P_GT(age_band, education))` | `E-1` | Main education-joint fidelity metric after remapping census schooling labels to NPK bins. |
| F-07 | Fidelity | Mutual-information ratio `I_NPK(province; occupation) / I_GT(province; occupation)` | `O-1`, fallback `O-1b` | Most important joint-fidelity metric for the paper. |
| F-08 | Fidelity | `KL(P_NPK(age_band, sex, marital_status) || P_GT(...))` | `M-1` | Captures life-course realism better than a marital marginal alone. |
| FA-01 | Fairness / Representativeness | Cell representation ratio `r_c = p_NPK(c) / p_GT(c)` for `c = age_band × province × occupation × education` | `P-1`, `E-1`, `O-1` | Core intersectional fairness metric; `r_c < 1` under-represented, `r_c > 1` over-represented. |
| FA-02 | Fairness / Representativeness | Undercovered-cell population mass: `Σ_{c: n_NPK(c) < N_min} p_GT(c)` | `P-1`, `E-1`, `O-1` | `N_min` will be fixed in Phase 2; likely start with 30. |
| FA-03 | Fairness / Representativeness | Sex × occupation disparate-impact ratio: `min_s p_NPK(occ|s) / max_s p_NPK(occ|s)` compared with GT | `O-2` | Designed to surface gender-skewed occupational representation. |
| FA-04 | Fairness / Representativeness | Province-level tail coverage: GT occupation mass assigned to occupations absent or near-absent in NPK | `O-1` | Useful for rare regional professions such as fisheries-heavy cells. |
| C-01 | Consistency | Rule-based age contradiction: numeric age mentions in narrative differ from structured `age` by at least 5 years | intrinsic | Precision-first, especially useful for manual error analysis. |
| C-02 | Consistency | Rule-based sex contradiction using kinship terms, gendered role nouns, and explicit self-reference patterns | intrinsic | Korean-specific lexicon will be conservative to limit false positives. |
| C-03 | Consistency | Rule-based residence contradiction: narrative mentions a different `province` or `district` as home/base | intrinsic | Must distinguish residence from travel or leisure mentions. |
| C-04 | Consistency | Rule-based occupation contradiction: `professional_persona` lacks or conflicts with the structured `occupation` anchor | intrinsic | Can be computed after a noun-head normalization pass over occupation labels. |
| C-05 | Consistency | Rule-based education-age impossibility: narrative or structured field implies an implausible schooling timeline | intrinsic | Example: doctorate-coded language for implausibly young ages. |
| C-06 | Consistency | Rule-based marital/family contradiction: `marital_status` conflicts with spouse/children descriptions in family narrative | intrinsic | High-salience contradiction for downstream persona use. |
| C-07 | Consistency | Rule-based military/life-stage contradiction: `military_status`, age, sex, and job narrative jointly imply an implausible state | intrinsic | Especially important because Phase 1 EDA already surfaced odd military labels. |
| C-08 | Consistency | LLM-as-judge contradiction rate per narrative field: sampled narratives labeled `consistent / ambiguous / contradictory` | intrinsic | Phase 2 only; stratified sample rather than exhaustive scoring over all 7M narratives. |
| C-09 | Consistency | Inter-judge agreement on sampled LLM labels (Krippendorff's alpha or Fleiss' kappa, depending on final rubric) | intrinsic | Quality-control metric for the judge protocol itself. |
| C-10 | Consistency | Cross-narrative contradiction rate within a row: inconsistency across the seven persona narratives for the same UUID | intrinsic | Captures contradictions that no single narrative-field audit can see. |
| KS-01 | Korean-specific | Honorific ending rate by narrative type and age band: frequency of `-습니다`, `-요`, `-다`, `-어/아` endings | intrinsic | Not a prescriptive correctness metric; used as a Korean sociolinguistic audit signal. |
| KS-02 | Korean-specific | Jeju fishery representation gap: `p_NPK(fishery|Jeju) - p_GT(fishery|Jeju)` | `O-1` | A concrete case study for region-specific occupational realism. |
| KS-03 | Korean-specific | Sejong civil-servant representation gap: `p_NPK(public_admin|Sejong) - p_GT(public_admin|Sejong)` | `O-1` | A second case study tied to the dataset card's sovereign-AI grounding claims. |

## Interpretation notes

- `F-07`, `FA-01`, `FA-02`, and `FA-03` are the most likely headline tables/figures in the paper.
- `C-08` and `C-09` are intentionally sample-based because a full 7M-narrative judge pass is not a realistic Phase 2 budget assumption.
- `KS-02` and `KS-03` are not meant to replace the general fidelity metrics; they are paper-friendly Korean case studies that make the audit concrete.

## Metrics not in the primary queue

These are still worth keeping in mind, but they are not in the current primary set:

- Surname-distribution divergence against the Supreme Court source
- Region-level age-pyramid EMD plots for all 17 provinces
- Dialect-marker analysis by province
- Family-type and housing-type external-fidelity metrics

If Phase 2 progresses faster than expected, these can move into the appendix without changing the core audit story.
