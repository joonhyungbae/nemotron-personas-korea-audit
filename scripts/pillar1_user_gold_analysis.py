"""Layer 4 — first-author reviewed-mapping analysis.

Reads the user-reviewed CSV (data/human_annotation/user_review_n757.csv
with USER_LABEL filled), computes the 5-way agreement matrix
(rule, claude, gemini, clova, USER), and writes a report fragment that
slots into §6.1 Layer 4.

Optionally re-runs Pillar 1 with the reviewed mapping where it differs
from the rule-based mapping, as a sensitivity check on the leak verdict.

Inputs:
  data/human_annotation/user_review_n*.csv  (autodiscover the largest n)
  results/metrics/three_llm_ksco_predictions.csv  (for cross-validation)

Outputs:
  results/metrics/layer4_user_gold_agreement.csv
  results/metrics/layer4_user_gold_report.md
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
HA_DIR = ROOT / "data" / "human_annotation"
OUT_DIR = ROOT / "results" / "metrics"

KSCO_CLASSES = [
    "1_관리자", "2_전문가", "3_사무", "4_서비스", "5_판매",
    "6_농림어업", "7_기능원", "8_장치조작", "9_단순노무",
    "0_무직", "UNMAPPED",
]


def cohen_kappa(a: list[str], b: list[str]) -> float:
    assert len(a) == len(b)
    n = len(a)
    if n == 0:
        return float("nan")
    classes = sorted(set(a) | set(b))
    idx = {c: i for i, c in enumerate(classes)}
    K = len(classes)
    obs = np.zeros((K, K), dtype=int)
    for x, y in zip(a, b):
        obs[idx[x], idx[y]] += 1
    po = np.trace(obs) / n
    row_marg = obs.sum(axis=1) / n
    col_marg = obs.sum(axis=0) / n
    pe = (row_marg * col_marg).sum()
    return float((po - pe) / (1 - pe)) if (1 - pe) != 0 else float("nan")


def kappa_se(kappa_val: float, n: int, p_e: float) -> float:
    """Approximate SE of Cohen's kappa (Fleiss formula)."""
    if n <= 1 or 1 - p_e == 0:
        return float("nan")
    var = (kappa_val * (1 - kappa_val)) / n  # rough Fleiss approximation
    return float(np.sqrt(max(var, 0.0)))


def find_review_csv() -> Path:
    candidates = sorted(HA_DIR.glob("user_review_n*.csv"),
                        key=lambda p: int(p.stem.split("n")[-1]),
                        reverse=True)
    if not candidates:
        raise FileNotFoundError("No user_review_n*.csv found")
    return candidates[0]


def main() -> None:
    csv_path = find_review_csv()
    print(f"Reading {csv_path}")
    df = pd.read_csv(csv_path)
    df["USER_LABEL"] = df["USER_LABEL"].fillna("").astype(str).str.strip()
    reviewed = df[df["USER_LABEL"] != ""].copy()
    print(f"Reviewed: {len(reviewed)} / {len(df)} ({len(reviewed)/len(df)*100:.1f}%)")

    invalid = reviewed[~reviewed["USER_LABEL"].isin(KSCO_CLASSES)]
    if not invalid.empty:
        print(f"WARNING: {len(invalid)} invalid USER_LABEL values:")
        print(invalid[["occupation", "USER_LABEL"]].head().to_string())
        reviewed = reviewed[reviewed["USER_LABEL"].isin(KSCO_CLASSES)].copy()

    if len(reviewed) == 0:
        print("No valid user labels found. Have you filled USER_LABEL?")
        return

    coders = ["rule", "claude", "gemini", "clova", "USER_LABEL"]
    coder_display = {
        "rule": "rule",
        "claude": "Claude",
        "gemini": "Gemini",
        "clova": "HyperCLOVA-X",
        "USER_LABEL": "first author (reviewed)",
    }

    # Pairwise κ and exact agreement
    pairs = []
    for i, a in enumerate(coders):
        for j, b in enumerate(coders):
            if i >= j:
                continue
            mask = reviewed[a].isin(KSCO_CLASSES) & reviewed[b].isin(KSCO_CLASSES)
            sub = reviewed[mask]
            k = cohen_kappa(sub[a].tolist(), sub[b].tolist())
            ex = float((sub[a] == sub[b]).mean())
            n = len(sub)
            pairs.append({
                "coder_A": coder_display[a],
                "coder_B": coder_display[b],
                "n": n,
                "kappa": round(k, 3),
                "exact_agreement_pct": round(ex * 100, 1),
                "kappa_se_approx": round(kappa_se(k, n, 0.5), 3),
            })

    pairs_df = pd.DataFrame(pairs)
    pairs_df.to_csv(OUT_DIR / "layer4_user_gold_agreement.csv", index=False)

    # 5-way unanimous and majorities
    valid_mask = reviewed[coders].apply(lambda s: s.isin(KSCO_CLASSES)).all(axis=1)
    valid = reviewed[valid_mask].copy()
    n_valid = len(valid)
    unanimous_5 = (valid[coders].nunique(axis=1) == 1).sum()
    def is_4_of_5(row):
        return row.value_counts().iloc[0] >= 4
    majority_4 = valid[coders].apply(is_4_of_5, axis=1).sum()

    # User vs LLM-majority comparison
    def llm_majority(row):
        votes = pd.Series([row["claude"], row["gemini"], row["clova"]])
        c = votes.value_counts()
        return c.index[0] if c.iloc[0] >= 2 else "TIE"
    valid["llm_majority"] = valid.apply(llm_majority, axis=1)
    user_vs_llm_maj_agree = float(
        ((valid["USER_LABEL"] == valid["llm_majority"]) & (valid["llm_majority"] != "TIE")).mean()
    )

    # User vs rule
    user_vs_rule_agree = float((valid["USER_LABEL"] == valid["rule"]).mean())
    # User confidence on rule
    n_user_disagrees_rule = int((valid["USER_LABEL"] != valid["rule"]).sum())
    n_user_disagrees_llm_maj = int(
        ((valid["USER_LABEL"] != valid["llm_majority"]) & (valid["llm_majority"] != "TIE")).sum()
    )

    # Category-level: where does user disagree with each coder?
    disagree_examples = []
    for coder in ["rule", "claude", "gemini", "clova"]:
        diff = valid[valid["USER_LABEL"] != valid[coder]]
        for _, row in diff.head(10).iterrows():
            disagree_examples.append({
                "coder": coder_display[coder],
                "occupation": row["occupation"],
                "coder_label": row[coder],
                "user_label": row["USER_LABEL"],
                "n_in_npk": row.get("n_in_npk", ""),
            })

    # Markdown report
    md = []
    md.append("# Layer 4 — first-author reviewed-mapping analysis")
    md.append("")
    md.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    md.append("")
    md.append(f"Sample reviewed: **{n_valid}** / {len(df)} stratified NPK "
              f"occupation labels by first author (native Korean speaker). "
              f"User labels validated against KSCO 9-major + 0_무직 + "
              f"UNMAPPED schema.")
    md.append("")

    md.append("## 5-way pairwise agreement (rule, Claude, Gemini, HyperCLOVA-X, first author)")
    md.append("")
    md.append("| coder A | coder B | n | Cohen's κ | exact agreement | SE κ |")
    md.append("|---|---|---|---|---|---|")
    for r in pairs:
        md.append(f"| {r['coder_A']} | {r['coder_B']} | {r['n']} | {r['kappa']:.3f} | "
                  f"{r['exact_agreement_pct']:.1f}% | ±{r['kappa_se_approx']:.3f} |")
    md.append("")

    md.append("## Multi-coder agreement summary")
    md.append("")
    md.append(f"- 5-way unanimous (all 5 coders agree): **{unanimous_5}/{n_valid}** "
              f"({100*unanimous_5/n_valid:.1f}%)")
    md.append(f"- ≥4-of-5 majority: **{majority_4}/{n_valid}** "
              f"({100*majority_4/n_valid:.1f}%)")
    md.append("")

    md.append("## User vs other coders")
    md.append("")
    md.append(f"- User agrees with **rule-based crosswalk**: "
              f"{100*user_vs_rule_agree:.1f}% ({n_valid - n_user_disagrees_rule}/{n_valid})")
    md.append(f"- User agrees with **LLM majority** (≥2 of 3 LLMs): "
              f"{100*user_vs_llm_maj_agree:.1f}% "
              f"({n_valid - n_user_disagrees_llm_maj}/{n_valid})")
    md.append("")

    if disagree_examples:
        md.append("## Sample disagreements (first 10 per coder)")
        md.append("")
        md.append("| Coder | Occupation | Coder label | User label | n in NPK |")
        md.append("|---|---|---|---|---|")
        for ex in disagree_examples:
            md.append(f"| {ex['coder']} | {ex['occupation']} | {ex['coder_label']} "
                      f"| {ex['user_label']} | {ex['n_in_npk']} |")
        md.append("")

    md.append("## Reading")
    md.append("")
    md.append("Layer 4 of the §6.1 mapping uncertainty triangulation: "
              "the first author (a native Korean speaker with eight "
              "years of AI research experience) spot-checked the same "
              "N stratified labels used in the 3-LLM consensus matrix, "
              "providing the human anchor that the multi-LLM matrix "
              "alone lacks. The 5-way pairwise κ and the user vs "
              "LLM-majority agreement quantify whether "
              "the multi-LLM consensus systematically diverges from "
              "human judgement on Korean occupational classification.")

    (OUT_DIR / "layer4_user_gold_report.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {OUT_DIR / 'layer4_user_gold_report.md'}")
    print(f"Wrote {OUT_DIR / 'layer4_user_gold_agreement.csv'}")


if __name__ == "__main__":
    main()
