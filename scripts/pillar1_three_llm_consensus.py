"""3-LLM consensus matrix on KSCO crosswalk validation (paid, single-shot).

Annotation-free Layer A of §6.1 mapping uncertainty quantification.
For 200 stratified NPK occupation labels, query Claude / GPT / Gemini
to classify into the 9 KSCO major classes + 0_무직 + UNMAPPED, then
compute the pairwise agreement matrix and the 4-way agreement vs. the
existing rule-based mapper.

This script is single-shot by design:
  - Sample is fixed by `seed` and the resulting 200 labels are
    materialized to disk before any API call.
  - Each (label, model) pair is cached on disk; re-running the script
    only hits the API for cache misses.
  - Prompts are deterministic (temperature=0, system message identical).

Cost target: under USD $5 total (≈200 labels × 3 models × ~600 tokens).

Inputs:
  - NPK parquet shards in data/raw/data/
  - .env (must define ANTHROPIC_API_KEY, OPENAI_API_KEY, GOOGLE_API_KEY)

Outputs:
  - results/metrics/three_llm_ksco_sample.csv (the 200 stratified labels)
  - results/metrics/three_llm_ksco_responses/<model>/<label_hash>.json
    (per-call raw response; cache key = label hash + model id)
  - results/metrics/three_llm_ksco_agreement.csv
  - results/metrics/three_llm_ksco_consensus.md
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd
import polars as pl

from src.ksco_mapper import map_one


ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw" / "data"
OUT_DIR = ROOT / "results" / "metrics"
CACHE_DIR = OUT_DIR / "three_llm_ksco_responses"
SAMPLE_PATH = OUT_DIR / "three_llm_ksco_sample.csv"

KSCO_CLASSES = [
    "1_관리자", "2_전문가", "3_사무", "4_서비스", "5_판매",
    "6_농림어업", "7_기능원", "8_장치조작", "9_단순노무",
    "0_무직", "UNMAPPED",
]

SAMPLE_PER_CLASS = 22  # 9 classes × 22 = 198, plus 2 out-of-labour-force = 200
N_TARGET = 200
SEED = 42

PROMPT_SYSTEM = (
    "You are an expert in Korean occupational classification. Classify "
    "Korean free-text occupation labels into exactly one of the Korean "
    "Standard Classification of Occupations (KSCO) 7th-revision major "
    "classes. Output strict JSON with two keys: \"class\" (one of the "
    "given codes) and \"reasoning\" (Korean, ≤25 자)."
)

PROMPT_TEMPLATE = """다음 한국어 직업 라벨을 KSCO 9개 major class 또는 무직/UNMAPPED 중 하나로 분류하세요.

KSCO 9 major classes:
- 1_관리자: 임원, 고위공무원, 부서장, 매니저
- 2_전문가: 의사, 변호사, 교사, 엔지니어, 연구원, 작가
- 3_사무: 일반사무원, 비서, 회계 사무원, 콜센터 상담원
- 4_서비스: 요리사, 미용사, 경비원, 보육교사, 간병인
- 5_판매: 매장 판매원, 영업사원, 보험설계사
- 6_농림어업: 농업인, 어업인, 임업인, 양봉가
- 7_기능원: 용접공, 배관공, 전기공, 목수, 정비공
- 8_장치조작: 운전기사, 기계 조작원, 공장 조립원
- 9_단순노무: 청소원, 일용 노무자, 단순 운반원

기타:
- 0_무직: 무직, 주부, 학생, 은퇴자, 실업자, 구직중
- UNMAPPED: KSCO 9 class 어디에도 명확히 속하지 않음 (애매하거나 너무 일반적인 경우)

직업 라벨: \"{label}\"

JSON으로만 응답:
{{\"class\": \"<code>\", \"reasoning\": \"<25자 이내 한국어 사유>\"}}"""


def label_hash(label: str) -> str:
    return hashlib.sha1(label.encode("utf-8")).hexdigest()[:16]


def load_env() -> dict:
    env_path = ROOT / ".env"
    out = {}
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                out[k.strip()] = v.strip().strip('"').strip("'")
    for k in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GOOGLE_API_KEY",
              "CLOVA_API_KEY"):
        if k in out:
            os.environ[k] = out[k]
    return out


def stratified_sample(seed: int = SEED) -> pd.DataFrame:
    """Sample 200 unique NPK occupation labels stratified by rule mapper bucket."""
    if SAMPLE_PATH.exists():
        return pd.read_csv(SAMPLE_PATH)

    files = sorted(str(p) for p in RAW_DIR.glob("train-*.parquet"))
    df = pl.read_parquet(files, columns=["occupation"])
    df = df.filter(pl.col("occupation").is_not_null() & (pl.col("occupation") != ""))
    counts = (
        df.group_by("occupation")
        .len()
        .sort("len", descending=True)
        .to_pandas()
    )
    counts["rule_bucket"] = counts["occupation"].map(map_one)

    rng = np.random.default_rng(seed)
    samples = []
    # 9 KSCO classes × 22 = 198
    for cls in KSCO_CLASSES[:9]:
        pool = counts[counts["rule_bucket"] == cls]
        if pool.empty:
            continue
        # weight by frequency to favor common labels but include long-tail
        weights = pool["len"].values.astype(float)
        weights = weights / weights.sum()
        n_take = min(SAMPLE_PER_CLASS, len(pool))
        idx = rng.choice(len(pool), size=n_take, replace=False, p=weights)
        samples.append(pool.iloc[idx])
    # 2 from 0_무직 (out-of-labour-force), fill rest from UNMAPPED if available
    pool = counts[counts["rule_bucket"] == "0_무직"]
    if not pool.empty:
        idx = rng.choice(len(pool), size=min(2, len(pool)), replace=False)
        samples.append(pool.iloc[idx])
    out = pd.concat(samples, ignore_index=True)
    out = out.head(N_TARGET).copy()
    out["label_hash"] = out["occupation"].map(label_hash)
    SAMPLE_PATH.parent.mkdir(parents=True, exist_ok=True)
    out.to_csv(SAMPLE_PATH, index=False)
    return out


def parse_response(text: str) -> dict:
    """Robust JSON parsing with class-code recovery."""
    text = text.strip()
    # try strict JSON first
    try:
        obj = json.loads(text)
        if isinstance(obj, dict) and "class" in obj:
            return {"class": obj["class"], "reasoning": obj.get("reasoning", "")}
    except json.JSONDecodeError:
        pass
    # try fenced code block
    m = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", text)
    if m:
        try:
            obj = json.loads(m.group(1))
            return {"class": obj.get("class", "UNMAPPED"),
                    "reasoning": obj.get("reasoning", "")}
        except json.JSONDecodeError:
            pass
    # last resort: extract a bare JSON object
    m = re.search(r"\{[\s\S]*?\}", text)
    if m:
        try:
            obj = json.loads(m.group(0))
            return {"class": obj.get("class", "UNMAPPED"),
                    "reasoning": obj.get("reasoning", "")}
        except json.JSONDecodeError:
            pass
    # fall back: scan for any KSCO code in the text
    for cls in KSCO_CLASSES:
        if cls in text:
            return {"class": cls, "reasoning": "extracted from non-JSON"}
    return {"class": "PARSE_ERROR", "reasoning": text[:80]}


def call_claude(label: str) -> str:
    from anthropic import Anthropic
    client = Anthropic()
    rsp = client.messages.create(
        model="claude-opus-4-5",
        max_tokens=300,
        temperature=0.0,
        system=PROMPT_SYSTEM,
        messages=[{"role": "user", "content": PROMPT_TEMPLATE.format(label=label)}],
    )
    return rsp.content[0].text


def call_clova(label: str) -> str:
    import requests
    url = "https://clovastudio.stream.ntruss.com/v3/chat-completions/HCX-005"
    headers = {
        "Authorization": f"Bearer {os.environ['CLOVA_API_KEY']}",
        "Content-Type": "application/json",
        "X-NCP-CLOVASTUDIO-REQUEST-ID": label_hash(label),
    }
    payload = {
        "messages": [
            {"role": "system", "content": PROMPT_SYSTEM},
            {"role": "user", "content": PROMPT_TEMPLATE.format(label=label)},
        ],
        "topP": 0.8, "topK": 0, "maxTokens": 300, "temperature": 0.0,
        "repeatPenalty": 1.0, "stopBefore": [],
    }
    r = requests.post(url, headers=headers, json=payload, timeout=30)
    r.raise_for_status()
    body = r.json()
    if body.get("status", {}).get("code") != "20000":
        raise RuntimeError(f"Clova error: {body}")
    return body["result"]["message"]["content"]


_GEMINI_CLIENT = None


def call_gemini(label: str) -> str:
    global _GEMINI_CLIENT
    from google import genai
    from google.genai import types
    if _GEMINI_CLIENT is None:
        _GEMINI_CLIENT = genai.Client(api_key=os.environ["GOOGLE_API_KEY"])
    safety = [
        types.SafetySetting(category=c, threshold="BLOCK_NONE")
        for c in ["HARM_CATEGORY_HARASSMENT", "HARM_CATEGORY_HATE_SPEECH",
                  "HARM_CATEGORY_SEXUALLY_EXPLICIT", "HARM_CATEGORY_DANGEROUS_CONTENT"]
    ]
    rsp = _GEMINI_CLIENT.models.generate_content(
        model="gemini-2.5-flash",
        contents=PROMPT_TEMPLATE.format(label=label),
        config=types.GenerateContentConfig(
            system_instruction=PROMPT_SYSTEM,
            temperature=0.0,
            max_output_tokens=300,
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            safety_settings=safety,
        ),
    )
    if rsp.text is None:
        finish = rsp.candidates[0].finish_reason if rsp.candidates else "no_candidate"
        raise RuntimeError(f"Gemini empty response (finish_reason={finish})")
    return rsp.text


MODELS = {
    "claude": call_claude,
    "gemini": call_gemini,
    "clova": call_clova,
}


def query_one(label: str, model_name: str) -> dict:
    h = label_hash(label)
    path = CACHE_DIR / model_name / f"{h}.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = MODELS[model_name](label)
    parsed = parse_response(raw)
    rec = {
        "label": label,
        "label_hash": h,
        "model": model_name,
        "raw": raw,
        "class": parsed["class"],
        "reasoning": parsed["reasoning"],
        "fetched_at": datetime.now(timezone.utc).isoformat(),
    }
    path.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    return rec


def cohen_kappa(a: list[str], b: list[str]) -> float:
    """Cohen's kappa for two coders over a discrete label space."""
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
    if (1 - pe) == 0:
        return float("nan")
    return float((po - pe) / (1 - pe))


def main(test_only: bool = False) -> None:
    load_env()
    sample = stratified_sample()
    print(f"Sample: {len(sample)} stratified labels")

    if test_only:
        print("test_only=True: querying first 3 labels per model")
        labels = sample["occupation"].head(3).tolist()
    else:
        labels = sample["occupation"].tolist()

    rows = sample[["occupation", "rule_bucket", "label_hash"]].copy()
    rows = rows.rename(columns={"rule_bucket": "rule"})

    for model_name in MODELS:
        preds = []
        for i, lab in enumerate(labels):
            try:
                rec = query_one(lab, model_name)
                preds.append(rec["class"])
                if (i + 1) % 25 == 0:
                    print(f"  {model_name}: {i+1}/{len(labels)}")
            except Exception as e:
                print(f"  {model_name} ERROR on {lab!r}: {e}")
                preds.append("ERROR")
                time.sleep(2.0)
        if test_only:
            for lab, pred in zip(labels, preds):
                print(f"  {model_name}: {lab!r} -> {pred}")
            continue
        rows[model_name] = preds

    if test_only:
        return

    rows.to_csv(OUT_DIR / "three_llm_ksco_predictions.csv", index=False)

    # Pairwise agreement matrix (Cohen's kappa)
    coders = ["rule", "claude", "gemini", "clova"]
    kappa = {}
    exact = {}
    for i, a in enumerate(coders):
        for j, b in enumerate(coders):
            if i >= j:
                continue
            mask = rows[a].isin(KSCO_CLASSES) & rows[b].isin(KSCO_CLASSES)
            sub = rows[mask]
            kappa[(a, b)] = cohen_kappa(sub[a].tolist(), sub[b].tolist())
            exact[(a, b)] = float((sub[a] == sub[b]).mean())

    # 4-way unanimous, 3-way majority, any-disagreement
    valid_mask = rows[coders].apply(lambda s: s.isin(KSCO_CLASSES)).all(axis=1)
    valid = rows[valid_mask].copy()
    n_valid = len(valid)
    unanimous = ((valid[coders].nunique(axis=1) == 1)).sum()
    # majority: 3 of 4 agree
    def is_3_of_4(row):
        vals = row.value_counts()
        return vals.iloc[0] >= 3
    majority_3 = valid[coders].apply(is_3_of_4, axis=1).sum()

    # Write report
    md = []
    md.append("# 3-LLM consensus matrix on KSCO crosswalk")
    md.append("")
    md.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    md.append("")
    md.append(f"Sample: 200 stratified NPK occupation labels (seed {SEED}, "
              "weighted by frequency within each KSCO class).")
    md.append(f"Models: Claude (claude-opus-4-5, Anthropic), Gemini "
              f"(gemini-2.5-flash with thinking_budget=0, Google), "
              f"HyperCLOVA X (HCX-005, Naver Cloud — Korean-trained). "
              f"Temperature=0. Prompt identical across models. Note: "
              f"HyperCLOVA X is a Korean-language LLM not in the same "
              f"web-scrape training lineage as the two US-trained models, "
              f"providing a meaningful ``vendor disagreement'' check on "
              f"shared US-corpus bias.")
    md.append("")
    md.append("## Coverage")
    md.append("")
    md.append(f"- Sample size: {len(rows)}")
    md.append(f"- Valid (no PARSE_ERROR / ERROR across all 4 coders): {n_valid}")
    md.append("")

    md.append("## Pairwise Cohen's κ and exact agreement")
    md.append("")
    md.append("| coder A | coder B | Cohen's κ | exact agreement |")
    md.append("|---|---|---|---|")
    for (a, b), k in kappa.items():
        md.append(f"| {a} | {b} | {k:.3f} | {exact[(a,b)]*100:.1f}% |")
    md.append("")

    md.append("## Multi-coder agreement summary")
    md.append("")
    md.append(f"- 4-way unanimous: **{unanimous}/{n_valid}** ({100*unanimous/n_valid:.1f}%)")
    md.append(f"- ≥3-of-4 majority: **{majority_3}/{n_valid}** ({100*majority_3/n_valid:.1f}%)")
    md.append("")

    md.append("## Reading")
    md.append("")
    md.append("Pairwise κ between the rule-based crosswalk and the three "
              "frontier LLM judges quantifies mapping uncertainty without "
              "new human annotation. The crosswalk is *not* posed as ground "
              "truth — instead the 4×4 matrix lets reviewers see how often "
              "all four coders converge (unanimous), how often three converge "
              "(majority), and how often the rule disagrees with the LLM "
              "consensus. Combined with the Pillar 1 sensitivity result (leak "
              "verdict 100% robust under 20% random perturbation) and the "
              "round-trip closure (71.4% on official labels), this gives a "
              "three-layer answer to the single-rater critique without hiring "
              "external annotators.")

    (OUT_DIR / "three_llm_ksco_consensus.md").write_text("\n".join(md), encoding="utf-8")

    # Save kappa matrix
    rows_out = []
    for (a, b), k in kappa.items():
        rows_out.append({"a": a, "b": b, "kappa": k, "exact": exact[(a, b)]})
    pd.DataFrame(rows_out).to_csv(OUT_DIR / "three_llm_ksco_agreement.csv", index=False)

    print(f"\nWrote {OUT_DIR / 'three_llm_ksco_consensus.md'}")
    print(f"Wrote {OUT_DIR / 'three_llm_ksco_agreement.csv'}")
    print(f"Wrote {OUT_DIR / 'three_llm_ksco_predictions.csv'}")


if __name__ == "__main__":
    import sys
    test_only = "--test" in sys.argv
    main(test_only=test_only)
