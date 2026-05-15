# IAF threshold summary

- Generated at: `2026-05-03T07:30:30+09:00`
- Rule document date: `2026-05-01`
- Repo head at generation: `9386da2`

## Summary table

| Pillar                                  | NPK V    | Reference V   | leak rule                                                                                                                    | leak verdict   |
|:----------------------------------------|:---------|:--------------|:-----------------------------------------------------------------------------------------------------------------------------|:---------------|
| Pillar 1 (sex × KSCO)                   | `0.2090` | `0.3615`      | Leak if NPK V < 0.7×V_KOSIS (= 0.2531) or max absolute women-share gap > 5pp (observed 20.69pp).                             | LEAK           |
| Pillar 2 (sex × age × LFP)              | `0.4200` | `0.3864`      | Leak if NPK V < 0.7×V_KOSIS (= 0.2705).                                                                                      | PASS           |
| Pillar 3 (sex × age × military)         | `0.0799` | `0.2235`      | Leak if NPK male 19-25 active-duty share < one-third of MMA 2024 male 19-24 entrant rate (= 1.74%; observed 1.13%).          | LEAK           |
| Pillar 4 (birth-year × name)            | `0.2054` | `0.1826`      | Leak if pre-1950 vintage-name share < 5%; negative-control pass if ≥10% (observed 13.95%).                                   | PASS           |
| Pillar 5 (bachelors_field × occupation) | `0.0801` | `0.2355`      | Leak if NPK V < 0.7×V_GOMS (= 0.1648) or engineering-minus-humanities gap on 8_Plant < 5pp (observed 1.00pp; Korea 14.84pp). | LEAK           |

## Supporting diagnostics

| Pillar   | diagnostic                   | NPK     | reference         |
|:---------|:-----------------------------|:--------|:------------------|
| Pillar 1 | max absolute women-share gap | 20.69pp | 5.00pp ceiling    |
| Pillar 2 | female 30s - 20s LFP         | 27.20pp | 26.68pp           |
| Pillar 3 | male 19-25 active-duty share | 1.13%   | 5.22%             |
| Pillar 4 | pre-1950 vintage-name share  | 13.95%  | 10.00% pass floor |
| Pillar 5 | eng - hum gap on 8_Plant     | 1.00pp  | 14.84pp           |

## Notes

- Pillars 1-2 use direct official contingency tables, so `Reference V` is measured straight from the public reference counts.
- Pillar 3 `Reference V` is a conservative rule-implied lower bound: the public MMA table exposes ages 19..24 separately but merges 25+.
- Pillar 4 `Reference V` is rule-implied from a monotonic vintage-name cohort schedule because the public Supreme Court name source is popularity-by-cohort rather than a ready-made cohort × vintage contingency.
- Pillar 5 computes `V` on row-normalized `P(occupation | major)` tables, matching the existing GOMS-vs-NPK external validation setup.
