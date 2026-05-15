# NVIDIA Hugging Face Blog: Nemotron-Personas-Korea

Source: <https://huggingface.co/blog/nvidia/build-korean-agents-with-nemotron-personas>
Fetched: 2026-05-10

This file records the factual claims from the blog so they can be
referenced (and audited) without re-fetching.

## Cited grounding sources

The blog states the dataset is "grounded in official statistics and
seed data from":

1. Korean Statistical Information Service (KOSIS) — <https://kosis.kr>
2. Supreme Court of Korea — <https://scourt.go.kr>
3. National Health Insurance Service (NHIS) — <https://www.nhis.or.kr>
4. Korea Rural Economic Institute (KREI) — <https://www.krei.re.kr>
5. NAVER Cloud — seed data + design-time domain expertise

## KOSIS reference window (the headline claim)

> Population data comes from KOSIS (2020–2026 releases); name
> distributions come from the Supreme Court of Korea.

No specific KOSIS table identifiers are listed in the blog. The
"2020–2026" range is the only temporal anchor given for the
population-side grounding.

## Other facts cited

- **Total personas**: 7 million (1 million records × 7 narrative
  personas each).
- **Names**: ~209K unique (118 surnames, ~21.4K given names) sourced
  from Supreme Court of Korea name distributions.
- **Occupations**: 2K+ categories.
- **Geographic coverage**: all 17 Korean provinces and 25 districts.
- **Persona types**: professional, family, sports, arts, travel,
  culinary, concise.
- **Life stages**: student, military service, employed, unemployed,
  retired.
- **License**: CC BY 4.0.

## Generative pipeline

> Nemotron-Personas-Korea was generated using NeMo Data Designer.
> The pipeline pairs a Probabilistic Graphical Model (Apache-2.0) for
> statistical grounding with Gemma-4-31B for Korean-language
> narrative generation.

The blog does not document independence assumptions inside the PGM,
sampling design, or any validation against KOSIS joint distributions.

## Intended use cases

- Healthcare agents (hospital booking, vaccination scheduling).
- Retail-banking advisors.
- Education tutoring.
- Government-services agents.
- Domain-specific filters by occupation, region, age, life stage.

## What the blog omits (relevant for audit framing)

- No KOSIS table IDs (DT_xxx) for any of the population, occupation,
  or labour-force tables.
- No per-locale reference year for the seven NPK country variants.
- No documented validation against external KOSIS joint
  distributions.
- No PGM dependency-graph diagram or independence-assumption
  schedule.
