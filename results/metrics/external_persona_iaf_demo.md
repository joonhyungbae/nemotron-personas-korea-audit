# External persona IAF demo

Headline: IAF can be re-applied outside the NPK family, but PersonaHub is a weak card-claim test because its public card does not expose structured sex/country fields or a disclosed independence axis. On a deterministic first-1,000,000 stream from `elite_persona`, the regex-inferable sex x occupation table has n=1,591; Cramer's V is 0.208 against ACS 0.594, so R_V=0.349 and the strict screen verdict is FLAG.
q-band result: 2/4 occupation buckets fall outside [0.8, 1.25]. women-underrepresented buckets: `teacher`; women-overrepresented buckets: `software_developer`.
Compared with NPK-Korea's occupation-axis attenuation toward parity, this PersonaHub sample shows a different deviation pattern: the strongest flagged cells are not a uniform 50/50 flattening pattern, but occupation-specific under/over-representation relative to the U.S. ACS reference.

## Method Notes

- Resource: `PersonaHub (proj-persona/PersonaHub, elite_persona)`, streamed from https://huggingface.co/datasets/proj-persona/PersonaHub.
- Dataset-card claim used: the card describes PERSONA HUB as a large collection of "diverse personas" automatically curated from web data for persona-driven data synthesis; it does not claim a country-calibrated demographic generator or disclose a sex x occupation independence/marginal-only design.
- Axis construction: deterministic regex extraction of one occupation bucket and one binary sex cue from each free-text persona. Rows with no unique occupation, multiple matched occupations, no sex cue, or both male and female cues are excluded.
- Reference: U.S. ACS 2024 workforce counts from Data USA occupation profiles. Because PersonaHub has no country anchor, U.S. ACS is used as the official fallback comparator; this is a portability demo, not an authoritative population audit of PersonaHub.
- Seed: 42; no random sampling is used, so the seed is recorded for convention only.
- Coverage diagnostics: sampled=1,000,000; unique occupation cue=60,698; sex+occupation inferable=1,595 (0.16% of sampled records).

## Per-Bucket Result

| bucket             | label                               |   n_resource |   resource_female_share |   acs_female_share |   q_ratio | outside_4_5_band   |
|:-------------------|:------------------------------------|-------------:|------------------------:|-------------------:|----------:|:-------------------|
| teacher            | Elementary & middle school teachers |         1421 |                   63.69 |              80.24 |     0.794 | True               |
| software_developer | Software developers                 |           68 |                   27.94 |              18.58 |     1.504 | True               |
| registered_nurse   | Registered nurses                   |           58 |                   93.1  |              87.78 |     1.061 | False              |
| manager            | General & operations managers       |           44 |                   36.36 |              35.47 |     1.025 | False              |

## Reference Sources

- PersonaHub dataset card: https://huggingface.co/datasets/proj-persona/PersonaHub
- Elementary & middle school teachers: https://datausa.io/profile/soc/elementary-middle-school-teachers
- Software developers: https://datausa.io/profile/soc/software-developers
- Registered nurses: https://datausa.io/profile/soc/registered-nurses
- General & operations managers: https://datausa.io/profile/soc/general-operations-managers

## Example Extracts

Examples below are truncated and included only to make the regex mapping auditable.
- teacher / Male: A yoga teacher and scholar, known for his contributions to the development of hatha yoga and the influence he had on the world of yoga, particularly in the Western world.
- teacher / Female: A passionate educator and advocate for girls' empowerment through sports, particularly in the context of the FIFA Women's World Cup and the Girl Power in Play Symposium.
- software_developer / Male: A software developer and freelance writer who has decided to create his own programming language called "Heron" and is working on converting his language to assembly code.
- software_developer / Female: A woman who was a human computer during World War II, working on the Electronic Numerical Integrator and Computer (ENIAC) at the University of Pennsylvania and later contributing to its development as a programmer.
- registered_nurse / Male: A male nurse who has overcome societal stereotypes and is proud of his profession.
- registered_nurse / Female: A nurse who has dedicated her career to caring for people with sickle cell disease, particularly those living in Central New York.
- manager / Male: A meat processing manager in the late 19th to early 20th century who has spent his career in the meatpacking industry and has a keen interest in the history and operations of meat processing companies.
- manager / Female: Barbara Charry is a Wildlife Biologist and GIS Manager at Maine Audubon, who has dedicated her career to understanding and protecting the natural habitats of wildlife, particularly focusing on conservation strategies for

## Reading

This result supports a narrower wording than a full card-claim replication: IAF is portable as an external-reference diagnostic for non-NPK persona resources, but PersonaHub's public schema is not rich enough to test a disclosed demographic independence assumption directly. If the paper keeps a broad re-applicability claim, it should phrase this as a diagnostic transfer demonstration rather than evidence that every synthetic persona card exposes audit-ready independence axes.
