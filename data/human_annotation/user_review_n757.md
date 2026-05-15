# First-author spot-check review (N=200)

File to review: `data/human_annotation/user_review_n757.csv`
Total rows: 757

## How to review

Open the CSV in your favorite tool (LibreOffice Calc, Numbers, VS Code with rainbow CSV extension, or `pandas` if you prefer code).

For each row:

1. Read the `occupation` column (Korean free-text label).
2. Look at `rule`, `claude`, `gemini`, `clova` — these are the four existing classifications.
3. Decide on the correct KSCO 9-major class. Fill the `USER_LABEL` column with one of:
   - `1_관리자` (Managers: executives, senior officials)
   - `2_전문가` (Professionals: doctors, teachers, engineers, lawyers)
   - `3_사무` (Clerical: office clerks, secretaries, customer service)
   - `4_서비스` (Service: cooks, hairdressers, security, child care)
   - `5_판매` (Sales: retail, real-estate agents)
   - `6_농림어업` (Agriculture/Forestry/Fishery)
   - `7_기능원` (Crafts/Trades: welders, carpenters, plumbers, mechanics)
   - `8_장치조작` (Plant/Machine ops: drivers, machine operators)
   - `9_단순노무` (Elementary: cleaners, day laborers)
   - `0_무직` (Not in employment: unemployed, students, retired, homemaker)
   - `UNMAPPED` (cannot be classified — too ambiguous or out of scope)

4. Optionally fill `USER_NOTE` if the case is borderline or if you disagree with all 4 existing labels.

## Review priority

Rows are sorted with the most contested cases first:

| Pattern | Count | Priority |
|---|---|---|
| 1.unanimous | 403 | 🟢 EASY |
| 2.three_vs_one (claude) | 7 | 🟡 IMPORTANT |
| 2.three_vs_one (clova) | 38 | 🟡 IMPORTANT |
| 2.three_vs_one (gemini) | 5 | 🟡 IMPORTANT |
| 2.three_vs_one (rule) | 232 | 🟡 IMPORTANT |
| 3.two_vs_two | 27 | 🟡 IMPORTANT |
| 4.three_way_split | 41 | 🔴 CRITICAL |
| 5.four_way_split | 4 | 🔴 CRITICAL |

If pressed for time:
- **Must review** all `4.three_way_split` and `5.four_way_split` rows.
- **Should review** all `3.two_vs_two` and `2.three_vs_one` rows.
- For `1.unanimous` rows, you can skim and accept the consensus (set `USER_LABEL` to whatever the unanimous label is) unless you spot something clearly wrong.

## Time estimate

- Critical / Important rows: ~30 sec each (read, decide).
- Unanimous rows: ~5 sec each (skim, accept).
- Total: roughly 2–4 hours for a careful pass.

## Output

Save the file as the same path. Once finished, the next Claude session will compute the user-vs-{rule, Claude, Gemini, Clova} agreement matrix and add Layer 4 to §6.1 of the LRE paper.