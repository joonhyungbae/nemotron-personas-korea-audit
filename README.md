# Nemotron-Personas-Korea Official-Reference Audit

Reproduction pipeline for an official-reference audit of
[`nvidia/Nemotron-Personas-Korea`][npk] (NPK) as a Korean
synthetic-persona language resource.

The audit introduces the *Independence-Assumption Footprint* (IAF), an
audit primitive that contrasts attribute combinations a dataset card
documents as treated independently against external official joint
distributions. Applied to NPK-Korea against KOSIS, KEIS GOMS, the
Supreme Court of Korea name statistics, the Military Manpower
Administration yearbook, and the KOSIS marriage table, with
cross-locale replication across the seven NPK country variants and a
PersonaHub external comparator.

## Repository layout

```text
.
├── Makefile              End-to-end reproduction pipeline
├── scripts/              Reproduction scripts (download, audit, cross-locale, figures)
├── src/                  Reusable modules (KSCO crosswalk, KOSIS loaders, metrics)
├── data/
│   ├── kosis/processed/  KOSIS reference tables (cleaned long-form CSV)
│   ├── human_annotation/ n=757 first-author KSCO spot-check (Layer 4 inputs)
│   └── raw/              NPK + cross-locale raw downloads (gitignored, manifests committed)
├── results/metrics/      Audit output tables and per-axis reports
├── KoBBQ/                Inlined external benchmark (MIT, NAVER Cloud Corp)
├── docs/                 KOSIS table inventory, schema, metric catalog
├── pyproject.toml        Dependencies (managed by uv)
├── uv.lock               Pinned dependency lockfile
└── LICENSE               Apache-2.0
```

Not redistributed (see `.gitignore`):

- `data/raw/` — NPK source data (21 GB, public on HuggingFace,
  re-downloadable via `scripts/download_npk.py`)
- `models/` — LoRA fine-tunes for downstream boundary checks
  (not paper-shipped; reproducible separately)

## Setup

```bash
uv sync
uv run huggingface-cli login        # for NPK download
```

API keys in `.env`:

- `KOSIS_API_KEY` — KOSIS OpenAPI (free with Korean phone verification)
- `ANTHROPIC_API_KEY`, `GOOGLE_API_KEY`, `CLOVA_API_KEY` — only needed
  if re-running the three-LLM consensus matrix from scratch. Cached
  responses ship under `results/metrics/three_llm_ksco_responses/`, so a
  default rebuild does not re-incur the ~USD $5 API cost.

## Reproduction

```bash
make setup          # uv sync
make data           # download NPK + KOSIS reference tables
make audit          # Pillar 1-6 + sensitivities + IAF threshold + privacy
make crosslocale    # 7 NPK locales + grain-controlled + PersonaHub + KGSS
make all            # data + audit + crosslocale
```

`make help` lists per-pillar and sub-targets (`pillar1`, ..., `pillar6`,
`sensitivities`, `iaf`, `privacy`).

## Script → paper section map

| Paper section | Script(s) |
|---|---|
| §3 Marginal baseline | `marginal_baseline.py` |
| §4.1 Sex × KSCO occupation | `src.metrics.kosis_lfp_validation`, `src.metrics.sex_ksco_disparate_impact`, `pillar1_crosswalk_robustness.py`, `pillar1_three_llm_consensus.py`, `pillar1_user_gold_analysis.py`, `pillar1_sensitivity.py`, `pillar1_bootstrap.py`, `pillar1_kosis_vintage_sensitivity.py`, `kosis_vintage_drift_per_bucket.py`, `kosis_deff_qband.py`, `age_standardized_ksco.py`, `bootstrap_multiplicity.py`, `rv_threshold_grid.py`, `rv_null_calibration.py`, `rv_null_stratified.py`, `leave_one_rule_out.py`, `rule_13_ablation.py`, `fleiss_kappa_sensitivity.py` |
| §4.2 Sex × age × LFP M-curve | `pillar2_lfp.py` |
| §4.3 Military / conscription | `pillar3_military.py`, `conscription_rate_derivation.py` |
| §4.4 Birth-year × name (control) | `pillar4_names.py` |
| §4.5 Bachelor's field × occupation (KEIS) | `pillar5_major_occupation.py`, `pillar5_external_reference.py`, `keis_universe_matched.py`, `keis_loo_major.py`, `agric_employment_status_decomp.py` |
| §4.6 Sex × marital (control) | `pillar6_sex_marital.py` |
| §5 IAF threshold artefact | `iaf_thresholds.py` |
| §6 Privacy k-anonymity | `privacy_kanonymity.py` |
| §7 Cross-locale replication | `crosslocale_usa.py`, `crosslocale_japan.py`, `crosslocale_4countries.py`, `crosslocale_census.py`, `cross_locale_grain_controlled.py` |
| §7 PersonaHub external demo | `external_persona_iaf_demo.py` |
| §8 Use-case guidance / KGSS | `native_survey_comparator.py`, `persona_harm_downstream_toy.py` |

## License and external sources

- **Code** (`scripts/`, `src/`): Apache-2.0 (see `LICENSE`)
- **NPK** ([HuggingFace][npk]): CC BY 4.0
- **KoBBQ** (`KoBBQ/`): MIT, NAVER Cloud Corp
- **KOSIS, KEIS GOMS, Supreme Court name statistics, MMA yearbook**:
  redistribute by URL only; access via each issuing body

[npk]: https://huggingface.co/datasets/nvidia/Nemotron-Personas-Korea
