# 3-LLM consensus matrix on KSCO crosswalk

Generated: 2026-05-08T13:35:11.218820+00:00

Sample: 200 stratified NPK occupation labels (seed 42, weighted by frequency within each KSCO class).
Models: Claude (claude-opus-4-5, Anthropic), Gemini (gemini-2.5-flash with thinking_budget=0, Google), HyperCLOVA X (HCX-005, Naver Cloud — Korean-trained). Temperature=0. Prompt identical across models. Note: HyperCLOVA X is a Korean-language LLM not in the same web-scrape training lineage as the two US-trained models, providing a meaningful ``vendor disagreement'' check on shared US-corpus bias.

## Coverage

- Sample size: 757
- Valid (no PARSE_ERROR / ERROR across all 4 coders): 757

## Pairwise Cohen's κ and exact agreement

| coder A | coder B | Cohen's κ | exact agreement |
|---|---|---|---|
| rule | claude | 0.560 | 60.4% |
| rule | gemini | 0.561 | 60.5% |
| rule | clova | 0.520 | 56.5% |
| claude | gemini | 0.934 | 94.3% |
| claude | clova | 0.840 | 86.0% |
| gemini | clova | 0.839 | 86.0% |

## Multi-coder agreement summary

- 4-way unanimous: **403/757** (53.2%)
- ≥3-of-4 majority: **685/757** (90.5%)

## Reading

Pairwise κ between the rule-based crosswalk and the three frontier LLM judges quantifies mapping uncertainty without new human annotation. The crosswalk is *not* posed as ground truth — instead the 4×4 matrix lets reviewers see how often all four coders converge (unanimous), how often three converge (majority), and how often the rule disagrees with the LLM consensus. Combined with the Pillar 1 sensitivity result (leak verdict 100% robust under 20% random perturbation) and the round-trip closure (71.4% on official labels), this gives a three-layer answer to the single-rater critique without hiring external annotators.