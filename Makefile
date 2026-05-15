# Nemotron-Personas-Korea audit — reproduction Makefile
#
# Reproduces every result table referenced by the LRE paper from the
# public NPK snapshot + KOSIS / KEIS / Supreme Court / MMA references.
#
# Quick start:
#   make setup          # install dependencies (uv sync)
#   make data           # download NPK + KOSIS reference tables
#   make audit          # run full Pillar 1-6 audit + sensitivities
#   make crosslocale    # cross-locale replication for 7 NPK locales + PersonaHub
#   make all            # data + audit + crosslocale
#
# Or just `make` to run the default `all` target.

PY := uv run python
SCRIPTS := scripts
RESULTS := results/metrics

.PHONY: all setup data audit crosslocale clean clean-results help \
        pillar1 pillar2 pillar3 pillar4 pillar5 pillar6 \
        sensitivities iaf privacy

all: data audit crosslocale

help:
	@echo "Targets:"
	@echo "  setup          install dependencies via uv"
	@echo "  data           download NPK (21 GB) + KOSIS reference tables"
	@echo "  audit          Pillars 1-6 + sensitivities + IAF threshold"
	@echo "  crosslocale    USA/Japan/4-countries/Census + grain-controlled + PersonaHub"
	@echo "  all            data + audit + crosslocale (default)"
	@echo "  clean-results  remove regeneratable outputs (keeps user_review_n757)"
	@echo ""
	@echo "Per-pillar targets: pillar1, pillar2, ..., pillar6"
	@echo "Selected sub-targets: sensitivities, iaf, privacy"

setup:
	uv sync

# -------- raw data ----------------------------------------------------------

data: data/raw/DOWNLOAD_MANIFEST.json data/kosis/processed/.kosis_done

data/raw/DOWNLOAD_MANIFEST.json:
	$(PY) $(SCRIPTS)/download_npk.py

data/kosis/processed/.kosis_done:
	$(PY) $(SCRIPTS)/download_kosis.py --metadata-only
	$(PY) $(SCRIPTS)/download_kosis.py --table-id DT_1B040M1_1 --org-id 101
	$(PY) $(SCRIPTS)/download_kosis.py --table-id DT_1ES3B32J --org-id 101
	$(PY) $(SCRIPTS)/download_kosis.py --table-id DT_1ES3B03J --org-id 101
	$(PY) $(SCRIPTS)/download_kosis.py --table-id DT_1ES3B14J --org-id 101
	$(PY) $(SCRIPTS)/download_kosis.py --table-id DT_1MR2060   --org-id 101
	$(PY) $(SCRIPTS)/download_kosis.py --table-id DT_1PM2001   --org-id 101
	touch $@

# -------- audit pillars -----------------------------------------------------

audit: pillar1 pillar2 pillar3 pillar4 pillar5 pillar6 sensitivities iaf privacy

# Marginal baseline (sex, age, province, education, marital marginals)
$(RESULTS)/extended_marginals_report.md:
	$(PY) $(SCRIPTS)/marginal_baseline.py

# Pillar 1: sex × KSCO occupation joint
pillar1: $(RESULTS)/korea_npk_vs_kosis_lfp.csv \
         $(RESULTS)/crosswalk_robustness.md \
         $(RESULTS)/three_llm_ksco_consensus.md \
         $(RESULTS)/layer4_user_gold_report.md \
         $(RESULTS)/pillar1_sensitivity.md \
         $(RESULTS)/pillar1_bootstrap_cis.md \
         $(RESULTS)/pillar1_kosis_vintage_sensitivity.md

$(RESULTS)/korea_npk_vs_kosis_lfp.csv: $(RESULTS)/extended_marginals_report.md
	$(PY) -m src.metrics.kosis_lfp_validation
	$(PY) -m src.metrics.sex_ksco_disparate_impact

$(RESULTS)/crosswalk_robustness.md:
	$(PY) $(SCRIPTS)/pillar1_crosswalk_robustness.py

# Layer 3: three-LLM consensus matrix (n=757 stratified labels)
# Requires ANTHROPIC_API_KEY, GOOGLE_API_KEY, CLOVA_API_KEY for fresh runs;
# cached responses under results/metrics/three_llm_ksco_responses/ skip API calls.
$(RESULTS)/three_llm_ksco_consensus.md:
	$(PY) $(SCRIPTS)/pillar1_three_llm_consensus.py

# Layer 4: first-author KSCO spot-check analysis (n=757)
$(RESULTS)/layer4_user_gold_report.md:
	$(PY) $(SCRIPTS)/pillar1_user_gold_analysis.py

$(RESULTS)/pillar1_sensitivity.md:
	$(PY) $(SCRIPTS)/pillar1_sensitivity.py

$(RESULTS)/pillar1_bootstrap_cis.md:
	$(PY) $(SCRIPTS)/pillar1_bootstrap.py

$(RESULTS)/pillar1_kosis_vintage_sensitivity.md:
	$(PY) $(SCRIPTS)/pillar1_kosis_vintage_sensitivity.py

# Pillar 2: sex × age × LFP M-curve
pillar2: $(RESULTS)/npk_lfp_mcurve_report.md
$(RESULTS)/npk_lfp_mcurve_report.md:
	$(PY) $(SCRIPTS)/pillar2_lfp.py

# Pillar 3: military / conscription
pillar3: $(RESULTS)/npk_military_consistency.md $(RESULTS)/conscription_rate_derivation.md
$(RESULTS)/npk_military_consistency.md:
	$(PY) $(SCRIPTS)/pillar3_military.py
$(RESULTS)/conscription_rate_derivation.md:
	$(PY) $(SCRIPTS)/conscription_rate_derivation.py

# Pillar 4: birth-year × name negative control
pillar4: $(RESULTS)/npk_s2_name_anachronism_report.md
$(RESULTS)/npk_s2_name_anachronism_report.md:
	$(PY) $(SCRIPTS)/pillar4_names.py

# Pillar 5: bachelors_field × occupation (KEIS GOMS reference)
pillar5: $(RESULTS)/npk_pillar5_education_major_occ.md \
         $(RESULTS)/npk_pillar5_external_validated.md \
         $(RESULTS)/keis_universe_matched.md \
         $(RESULTS)/keis_loo_major.md
$(RESULTS)/npk_pillar5_education_major_occ.md:
	$(PY) $(SCRIPTS)/pillar5_major_occupation.py
$(RESULTS)/npk_pillar5_external_validated.md: $(RESULTS)/npk_pillar5_education_major_occ.md
	$(PY) $(SCRIPTS)/pillar5_external_reference.py
$(RESULTS)/keis_universe_matched.md:
	$(PY) $(SCRIPTS)/keis_universe_matched.py
$(RESULTS)/keis_loo_major.md: $(RESULTS)/keis_universe_matched.md
	$(PY) $(SCRIPTS)/keis_loo_major.py

# Pillar 6: sex × marital negative control
pillar6: $(RESULTS)/pillar6_sex_marital.md
$(RESULTS)/pillar6_sex_marital.md:
	$(PY) $(SCRIPTS)/pillar6_sex_marital.py

# Sensitivities and ablations
sensitivities: \
  $(RESULTS)/leave_one_rule_out.md \
  $(RESULTS)/rule_13_ablation.md \
  $(RESULTS)/rv_null_calibration.md \
  $(RESULTS)/rv_null_stratified.md \
  $(RESULTS)/rv_threshold_grid.md \
  $(RESULTS)/age_standardized_ksco.md \
  $(RESULTS)/kosis_deff_qband.md \
  $(RESULTS)/kosis_vintage_drift_per_bucket.csv \
  $(RESULTS)/bootstrap_multiplicity.md \
  $(RESULTS)/fleiss_kappa.md \
  $(RESULTS)/agric_employment_status_decomp.md

$(RESULTS)/leave_one_rule_out.md:
	$(PY) $(SCRIPTS)/leave_one_rule_out.py
$(RESULTS)/rule_13_ablation.md:
	$(PY) $(SCRIPTS)/rule_13_ablation.py
$(RESULTS)/rv_null_calibration.md:
	$(PY) $(SCRIPTS)/rv_null_calibration.py
$(RESULTS)/rv_null_stratified.md: $(RESULTS)/rv_null_calibration.md
	$(PY) $(SCRIPTS)/rv_null_stratified.py
$(RESULTS)/rv_threshold_grid.md: $(RESULTS)/pillar1_sensitivity.md $(RESULTS)/iaf_threshold_summary.md $(RESULTS)/pillar6_sex_marital.md
	$(PY) $(SCRIPTS)/rv_threshold_grid.py
$(RESULTS)/age_standardized_ksco.md:
	$(PY) $(SCRIPTS)/age_standardized_ksco.py
$(RESULTS)/kosis_deff_qband.md:
	$(PY) $(SCRIPTS)/kosis_deff_qband.py
$(RESULTS)/kosis_vintage_drift_per_bucket.csv:
	$(PY) $(SCRIPTS)/kosis_vintage_drift_per_bucket.py
$(RESULTS)/bootstrap_multiplicity.md: $(RESULTS)/pillar1_bootstrap_cis.csv
	$(PY) $(SCRIPTS)/bootstrap_multiplicity.py
$(RESULTS)/fleiss_kappa.md:
	$(PY) $(SCRIPTS)/fleiss_kappa_sensitivity.py
$(RESULTS)/agric_employment_status_decomp.md:
	$(PY) $(SCRIPTS)/agric_employment_status_decomp.py

# IAF threshold artifact
iaf: $(RESULTS)/iaf_thresholds.md $(RESULTS)/iaf_threshold_summary.md
$(RESULTS)/iaf_thresholds.md $(RESULTS)/iaf_threshold_summary.md:
	$(PY) $(SCRIPTS)/iaf_thresholds.py

# Privacy k-anonymity
privacy: $(RESULTS)/privacy_kanonymity.md
$(RESULTS)/privacy_kanonymity.md:
	$(PY) $(SCRIPTS)/privacy_kanonymity.py

# -------- cross-locale + external resource ---------------------------------

crosslocale: \
  $(RESULTS)/cross_locale_iaf_usa.md \
  $(RESULTS)/cross_locale_iaf_japan.md \
  $(RESULTS)/cross_locale_iaf_4countries.md \
  $(RESULTS)/cross_locale_iaf_census.md \
  $(RESULTS)/cross_locale_grain_controlled.md \
  $(RESULTS)/external_persona_iaf_demo.md \
  $(RESULTS)/native_survey_comparator.md \
  $(RESULTS)/persona_harm_downstream_toy.md

$(RESULTS)/cross_locale_iaf_usa.md:
	$(PY) $(SCRIPTS)/crosslocale_usa.py
$(RESULTS)/cross_locale_iaf_japan.md:
	$(PY) $(SCRIPTS)/crosslocale_japan.py
$(RESULTS)/cross_locale_iaf_4countries.md:
	$(PY) $(SCRIPTS)/crosslocale_4countries.py
$(RESULTS)/cross_locale_iaf_census.md:
	$(PY) $(SCRIPTS)/crosslocale_census.py
$(RESULTS)/cross_locale_grain_controlled.md: $(RESULTS)/cross_locale_iaf_usa.md $(RESULTS)/cross_locale_iaf_4countries.md
	$(PY) $(SCRIPTS)/cross_locale_grain_controlled.py
$(RESULTS)/external_persona_iaf_demo.md:
	$(PY) $(SCRIPTS)/external_persona_iaf_demo.py
$(RESULTS)/native_survey_comparator.md:
	$(PY) $(SCRIPTS)/native_survey_comparator.py
$(RESULTS)/persona_harm_downstream_toy.md:
	$(PY) $(SCRIPTS)/persona_harm_downstream_toy.py

# -------- cleanup ---------------------------------------------------------

# Removes regeneratable outputs but keeps the n=757 first-author spot-check
# (which is human input, not a regeneratable artefact) and the cached
# three_llm_ksco_responses/ directory (~USD $5 to regenerate).
clean-results:
	find $(RESULTS) -maxdepth 1 -type f \( -name '*.csv' -o -name '*.md' -o -name '*.json' -o -name '*.jsonl' -o -name '*.tex' \) -delete

clean: clean-results
	find scripts src -type d -name __pycache__ -prune -exec rm -rf {} +
	rm -f texput.log
