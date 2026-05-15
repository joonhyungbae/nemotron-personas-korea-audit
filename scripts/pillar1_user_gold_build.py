"""Build a review-friendly CSV combining the 3-LLM consensus + rule
labels for the 200 stratified NPK occupations, formatted for the
first author (native Korean speaker) to spot-check.

The user fills the `USER_LABEL` column; rows are sorted by disagreement
pattern so the most consequential reviews come first.

Output:
  data/human_annotation/user_review_n200.csv
  data/human_annotation/user_review_n200.md  (instructions)
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_PATH = ROOT / "results" / "metrics" / "three_llm_ksco_sample.csv"
RESP_DIR = ROOT / "results" / "metrics" / "three_llm_ksco_responses"
OUT_DIR = ROOT / "data" / "human_annotation"
# Path includes the actual sample size — set after reading the sample CSV
OUT_CSV = None
OUT_MD = None

KSCO_CLASSES = [
    "1_관리자", "2_전문가", "3_사무", "4_서비스", "5_판매",
    "6_농림어업", "7_기능원", "8_장치조작", "9_단순노무",
    "0_무직", "UNMAPPED",
]


def load_response(model: str, label_hash: str) -> dict:
    path = RESP_DIR / model / f"{label_hash}.json"
    if not path.exists():
        return {"class": "MISSING", "reasoning": ""}
    return json.loads(path.read_text(encoding="utf-8"))


def disagreement_pattern(rule: str, claude: str, gemini: str, clova: str) -> str:
    coders = {"rule": rule, "claude": claude, "gemini": gemini, "clova": clova}
    vals = list(coders.values())
    unique = set(vals)
    if len(unique) == 1:
        return "1.unanimous"
    if len(unique) == 2:
        # Identify the dissenter
        c = pd.Series(vals).value_counts()
        if c.iloc[0] == 3:
            dissenter = [k for k, v in coders.items() if v == c.index[1]][0]
            return f"2.three_vs_one ({dissenter})"
        return "3.two_vs_two"
    if len(unique) == 3:
        return "4.three_way_split"
    return "5.four_way_split"


def main() -> None:
    global OUT_CSV, OUT_MD
    sample = pd.read_csv(SAMPLE_PATH)
    n = len(sample)
    OUT_CSV = OUT_DIR / f"user_review_n{n}.csv"
    OUT_MD = OUT_DIR / f"user_review_n{n}.md"
    print(f"Sample: {n} rows")

    rows = []
    for _, r in sample.iterrows():
        h = r["label_hash"]
        claude = load_response("claude", h)
        gemini = load_response("gemini", h)
        clova = load_response("clova", h)
        pattern = disagreement_pattern(
            r["rule_bucket"], claude["class"], gemini["class"], clova["class"]
        )
        rows.append({
            "occupation": r["occupation"],
            "n_in_npk": int(r["len"]),
            "rule": r["rule_bucket"],
            "claude": claude["class"],
            "gemini": gemini["class"],
            "clova": clova["class"],
            "pattern": pattern,
            "claude_reasoning": claude.get("reasoning", "")[:50],
            "USER_LABEL": "",
            "USER_NOTE": "",
            "label_hash": h,
        })

    df = pd.DataFrame(rows)
    # Order: disagreement first, unanimous last
    df = df.sort_values(by=["pattern", "n_in_npk"], ascending=[True, False])
    df = df.reset_index(drop=True)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, encoding="utf-8")
    print(f"Wrote {OUT_CSV}")

    # Disagreement summary
    pattern_counts = df["pattern"].value_counts().sort_index()
    print("\nDisagreement pattern counts:")
    print(pattern_counts.to_string())

    # Instructions
    md = []
    md.append("# First-author spot-check review (N=200)")
    md.append("")
    md.append(f"File to review: `{OUT_CSV.relative_to(ROOT)}`")
    md.append(f"Total rows: {len(df)}")
    md.append("")
    md.append("## How to review")
    md.append("")
    md.append("Open the CSV in your favorite tool (LibreOffice Calc, "
              "Numbers, VS Code with rainbow CSV extension, or `pandas` "
              "if you prefer code).")
    md.append("")
    md.append("For each row:")
    md.append("")
    md.append("1. Read the `occupation` column (Korean free-text label).")
    md.append("2. Look at `rule`, `claude`, `gemini`, `clova` — these are "
              "the four existing classifications.")
    md.append("3. Decide on the correct KSCO 9-major class. Fill the "
              "`USER_LABEL` column with one of:")
    md.append("   - `1_관리자` (Managers: executives, senior officials)")
    md.append("   - `2_전문가` (Professionals: doctors, teachers, engineers, lawyers)")
    md.append("   - `3_사무` (Clerical: office clerks, secretaries, customer service)")
    md.append("   - `4_서비스` (Service: cooks, hairdressers, security, child care)")
    md.append("   - `5_판매` (Sales: retail, real-estate agents)")
    md.append("   - `6_농림어업` (Agriculture/Forestry/Fishery)")
    md.append("   - `7_기능원` (Crafts/Trades: welders, carpenters, plumbers, mechanics)")
    md.append("   - `8_장치조작` (Plant/Machine ops: drivers, machine operators)")
    md.append("   - `9_단순노무` (Elementary: cleaners, day laborers)")
    md.append("   - `0_무직` (Not in employment: unemployed, students, retired, homemaker)")
    md.append("   - `UNMAPPED` (cannot be classified — too ambiguous or out of scope)")
    md.append("")
    md.append("4. Optionally fill `USER_NOTE` if the case is borderline or "
              "if you disagree with all 4 existing labels.")
    md.append("")
    md.append("## Review priority")
    md.append("")
    md.append("Rows are sorted with the most contested cases first:")
    md.append("")
    md.append("| Pattern | Count | Priority |")
    md.append("|---|---|---|")
    for p, c in pattern_counts.items():
        priority = ("🔴 CRITICAL" if p.startswith("5") or p.startswith("4")
                    else "🟡 IMPORTANT" if p.startswith("3") or p.startswith("2")
                    else "🟢 EASY")
        md.append(f"| {p} | {c} | {priority} |")
    md.append("")
    md.append("If pressed for time:")
    md.append("- **Must review** all `4.three_way_split` and `5.four_way_split` rows.")
    md.append("- **Should review** all `3.two_vs_two` and `2.three_vs_one` rows.")
    md.append("- For `1.unanimous` rows, you can skim and accept the consensus "
              "(set `USER_LABEL` to whatever the unanimous label is) unless "
              "you spot something clearly wrong.")
    md.append("")
    md.append("## Time estimate")
    md.append("")
    md.append("- Critical / Important rows: ~30 sec each (read, decide).")
    md.append("- Unanimous rows: ~5 sec each (skim, accept).")
    md.append("- Total: roughly 2–4 hours for a careful pass.")
    md.append("")
    md.append("## Output")
    md.append("")
    md.append("Save the file as the same path. Once finished, the next "
              "Claude session will compute the user-vs-{rule, Claude, "
              "Gemini, Clova} agreement matrix and add Layer 4 to §6.1 "
              "of the LRE paper.")

    OUT_MD.write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {OUT_MD}")
    print(f"\nNext step: open {OUT_CSV.relative_to(ROOT)} and fill USER_LABEL column.")


if __name__ == "__main__":
    main()
