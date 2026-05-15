# IAF threshold artifact

## Metadata

- Generated at: `2026-05-03T07:30:30+09:00`
- Repo head at generation: `9386da2`
- Rule document date: `2026-05-01`
- Decision statement: This artifact documents the audit decision family used by the current paper. It does not claim temporal registration.

## Git anchors

- `5d79d2b` — `2026-05-01T09:50:56+09:00` — Master audit strategy v1.0 (deep-read STOP condition met)
- `16bee72` — `2026-05-01T11:08:43+09:00` — Overnight morning report: KoBBQ v2 honesty + 5 cross-locale findings
- `1546ac9` — `2026-05-01T18:52:21+09:00` — Appendix A1/A2/A3 written: metrics, KOSIS+comparator refs, prompts

## Decision family

- For pillars with a direct official contingency table, the primary leak rule is `V_NPK < 0.7 × V_reference`.
- When a reader-facing headline share is central to the interpretation, the companion headline deviation rule is an absolute `5pp` ceiling.
- When the official source provides only a thresholdable rate rather than a directly exportable contingency, the artifact records a conservative rule-implied comparator and reports that fact explicitly.
- These rules are intentionally simple. They are not tuned per pillar to maximize failures after looking at NPK.

## Pillar definitions

### Pillar 1: sex × KSCO

- `NPK V`: `0.2090`
- `Reference V`: `0.3615` (direct)
- Leak rule: Leak if NPK V < 0.7×V_KOSIS (= 0.2531) or max absolute women-share gap > 5pp (observed 20.69pp).
- Current verdict: `LEAK`
- Reference table: KOSIS DT_1ES3B32J nationwide sex-by-occupation employed counts.
- Maximum women-share gap occurs in 1_관리자: 20.69pp.

### Pillar 2: sex × age × LFP

- `NPK V`: `0.4200`
- `Reference V`: `0.3864` (direct)
- Leak rule: Leak if NPK V < 0.7×V_KOSIS (= 0.2705).
- Current verdict: `PASS`
- Reference table: KOSIS DT_1ES3B03J + DT_1ES3B14J collapsed to sex × age-band × {active, inactive}.
- Female 30s-minus-20s LFP change: NPK 27.20pp vs KOSIS 26.68pp.

### Pillar 3: sex × age × military

- `NPK V`: `0.0799`
- `Reference V`: `0.2235` (rule-implied)
- Leak rule: Leak if NPK male 19-25 active-duty share < one-third of MMA 2024 male 19-24 entrant rate (= 1.74%; observed 1.13%).
- Current verdict: `LEAK`
- Official source: MMA 2024 yearbook (https://www.mma.go.kr/download/ebook/2024_bmtgyb_1.pdf).
- Reference V is a conservative rule-implied lower bound because the public table exposes 19..24 separately but merges 25+.

### Pillar 4: birth-year × name

- `NPK V`: `0.2054`
- `Reference V`: `0.1826` (rule-implied)
- Leak rule: Leak if pre-1950 vintage-name share < 5%; negative-control pass if ≥10% (observed 13.95%).
- Current verdict: `PASS`
- Reference source family: Supreme Court birth-registration name statistics, operationalized as a cohort monotonic vintage-name schedule.
- Reference V is rule-implied because the public source surfaces name popularity by cohort rather than a single directly exportable cohort × vintage contingency.

### Pillar 5: bachelors_field × occupation

- `NPK V`: `0.0801`
- `Reference V`: `0.2355` (row-normalized)
- Leak rule: Leak if NPK V < 0.7×V_GOMS (= 0.1648) or engineering-minus-humanities gap on 8_Plant < 5pp (observed 1.00pp; Korea 14.84pp).
- Current verdict: `LEAK`
- Reference source: KEIS GOMS 2019 public microdata, current-job comparator.
- Reference V is measured on row-normalized major→occupation tables to match the existing Pillar 5 external-validation setup.

## Source bundle

- Pillar 1 source: KOSIS `DT_1ES3B32J__prdSe-H__202502-202502__leaf__no_total.csv` (DT_1ES3B32J).
- Pillar 2 sources: KOSIS `DT_1ES3B03J__prdSe-H__202502-202502__leaf__no_total.csv` (DT_1ES3B03J) and `DT_1ES3B14J__prdSe-H__202502-202502__leaf__no_total.csv` (DT_1ES3B14J).
- Pillar 3 sources: MMA 2024 yearbook (https://www.mma.go.kr/download/ebook/2024_bmtgyb_1.pdf) and KOSIS `DT_1B040M1_1__prdSe-Y__2025-2025__leaf__no_total.csv`.
- Pillar 4 source family: Supreme Court birth-registration name statistics, operationalized through the vintage-name negative-control schedule already used in the name-anachronism audit.
- Pillar 5 source: KEIS GOMS public microdata via the existing `scripts/62_pillar5_external_reference.py` comparator.

## Companion output

- Summary table: `results/metrics/iaf_threshold_summary.md`
