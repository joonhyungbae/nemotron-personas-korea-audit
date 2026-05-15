#!/usr/bin/env python3
"""Derive the 2024 Korea male 19-22 conscription stock-rate baseline."""

from __future__ import annotations

from pathlib import Path

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
KOSIS_POP_2024 = (
    ROOT / "data" / "kosis" / "processed" / "DT_1B040M1_1__prdSe-Y__2024-2024__leaf__no_total.csv"
)
OUT_DIR = ROOT / "results" / "metrics"
CSV_OUT = OUT_DIR / "conscription_rate_derivation.csv"
MD_OUT = OUT_DIR / "conscription_rate_derivation.md"

MMA_YEARBOOK_URL = "https://www.mma.go.kr/download/ebook/2024_bmtgyb_1.pdf"
MMA_SERVICE_PERIOD_URL = "https://www.mma.go.kr/contents.do?mc=usr0000041"

# MMA 2024 yearbook, p.125, "2-1-5. Active-duty draft entrants by age".
DRAFT_ACTIVE_BY_AGE = {
    19: 5_824,
    20: 50_046,
    21: 16_251,
    22: 4_696,
}

# MMA 2024 yearbook, p.141, "2-3-3. Active-duty recruit entrants by age".
# The source prints 20~22 as one bucket, so split only for per-age display.
RECRUITED_ACTIVE_AGE_19 = 17_080
RECRUITED_ACTIVE_AGE_20_22 = 78_060

# MMA 2024 yearbook, p.141, "2-3-3. Active-duty recruit entrants by branch".
RECRUITED_ACTIVE_BY_BRANCH = {
    "army": 61_201,
    "navy": 10_628,
    "marine": 11_944,
    "air_force": 18_700,
}

# MMA 2024 yearbook, p.125, p.141.
DRAFT_ACTIVE_TOTAL = 83_393
RECRUITED_ACTIVE_TOTAL = sum(RECRUITED_ACTIVE_BY_BRANCH.values())

# MMA service-period page: army/marine 18, navy 20, air-force 21, social-service-worker 21 months.
SERVICE_MONTHS_BY_BRANCH = {
    "draft_active": 18.0,
    "army": 18.0,
    "navy": 20.0,
    "marine": 18.0,
    "air_force": 21.0,
}
SOCIAL_SERVICE_MONTHS = 21.0

# MMA 2024 yearbook, p.181, "3-2-5. Social-service-worker call-ups by age".
SOCIAL_SERVICE_BY_AGE = {
    19: 11,
    20: 2_776,
    21: 5_239,
    22: 6_340,
}


def load_kosis_male_pop() -> dict[int, float]:
    if not KOSIS_POP_2024.exists():
        raise FileNotFoundError(
            f"{KOSIS_POP_2024} not found. Download DT_1B040M1_1 for 2024 first."
        )
    pop = pd.read_csv(KOSIS_POP_2024)
    pop = pop[
        (pop["C2_NM"] == "남자")
        & (pop["C3_NM"].astype(str).isin([f"{age}세" for age in range(19, 23)]))
    ].copy()
    pop["age"] = pop["C3_NM"].str.extract(r"(\d+)").astype(int)
    return pop.groupby("age")["DT"].sum().to_dict()


def active_service_months() -> float:
    numerator = DRAFT_ACTIVE_TOTAL * SERVICE_MONTHS_BY_BRANCH["draft_active"]
    numerator += sum(
        RECRUITED_ACTIVE_BY_BRANCH[branch] * SERVICE_MONTHS_BY_BRANCH[branch]
        for branch in RECRUITED_ACTIVE_BY_BRANCH
    )
    return numerator / (DRAFT_ACTIVE_TOTAL + RECRUITED_ACTIVE_TOTAL)


def active_by_age_for_display() -> dict[int, float]:
    recruited_split = RECRUITED_ACTIVE_AGE_20_22 / 3.0
    return {
        19: DRAFT_ACTIVE_BY_AGE[19] + RECRUITED_ACTIVE_AGE_19,
        20: DRAFT_ACTIVE_BY_AGE[20] + recruited_split,
        21: DRAFT_ACTIVE_BY_AGE[21] + recruited_split,
        22: DRAFT_ACTIVE_BY_AGE[22] + recruited_split,
    }


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    male_pop = load_kosis_male_pop()
    service_months = active_service_months()
    active_by_age = active_by_age_for_display()

    rows = []
    for age in [19, 20, 21, 22]:
        pop = male_pop[age]
        active_count = active_by_age[age]
        active_stock = active_count * service_months / 12.0
        social_stock = SOCIAL_SERVICE_BY_AGE[age] * SOCIAL_SERVICE_MONTHS / 12.0
        rows.append(
            {
                "age": str(age),
                "kosis_male_pop": pop,
                "mma_enlistment_count": active_count,
                "service_months": service_months,
                "rate_hyunyeok_only": active_stock / pop,
                "rate_inc_bochungyok": (active_stock + social_stock) / pop,
            }
        )

    total_pop = sum(male_pop.values())
    total_active_count = sum(active_by_age.values())
    total_active_stock = total_active_count * service_months / 12.0
    total_social_stock = sum(SOCIAL_SERVICE_BY_AGE.values()) * SOCIAL_SERVICE_MONTHS / 12.0
    rows.append(
        {
            "age": "19-22_total",
            "kosis_male_pop": total_pop,
            "mma_enlistment_count": total_active_count,
            "service_months": service_months,
            "rate_hyunyeok_only": total_active_stock / total_pop,
            "rate_inc_bochungyok": (total_active_stock + total_social_stock) / total_pop,
        }
    )

    out = pd.DataFrame(rows)
    out.to_csv(CSV_OUT, index=False)

    total = out[out["age"] == "19-22_total"].iloc[0]
    social_total = sum(SOCIAL_SERVICE_BY_AGE.values())
    md = [
        "# Conscription rate derivation: ages 19-22",
        "",
        "Sources: KOSIS `DT_1B040M1_1` resident-registration mid-year population, 2024, male rows for ages 19-22; "
        f"MMA 2024 yearbook ({MMA_YEARBOOK_URL}), p.125 for active-duty draft age counts, p.141 for active-duty recruit age/branch counts, and p.181 for social-service-worker age counts; "
        f"MMA service-period page ({MMA_SERVICE_PERIOD_URL}) for current service months (army/marine 18, navy 20, air-force 21, social-service worker 21).",
        "",
        "Step 1, denominator: KOSIS male resident-registration mid-year population is "
        + ", ".join(f"age {age}={male_pop[age]:,.1f}" for age in [19, 20, 21, 22])
        + f", total={total_pop:,.1f}.",
        "",
        "Step 2, active-duty entrants: p.125 gives draft age counts "
        + ", ".join(f"{age}={DRAFT_ACTIVE_BY_AGE[age]:,}" for age in [19, 20, 21, 22])
        + f"; p.141 gives recruit 19={RECRUITED_ACTIVE_AGE_19:,} and 20-22={RECRUITED_ACTIVE_AGE_20_22:,}. "
        "Because p.141 reports 20-22 only as a lump, the per-age rows split it evenly for display; the band total uses the exact lump.",
        "",
        f"Step 3, service period: active-duty branch-weighted months = (83,393*18 + 61,201*18 + 10,628*20 + 11,944*18 + 18,700*21) / 185,866 = {service_months:.2f} months; social-service workers use 21 months.",
        "",
        f"Step 4, band arithmetic: active-duty stock = {total_active_count:,.0f} * ({service_months:.2f}/12) = {total_active_stock:,.1f}; "
        f"social-service stock = {social_total:,} * (21/12) = {total_social_stock:,.1f}.",
        "",
        f"Therefore, 19-22 active-duty-only rate = {total_active_stock:,.1f} / {total_pop:,.1f} = {total['rate_hyunyeok_only']:.3%}; "
        f"active-duty + supplementary/social-service rate = ({total_active_stock:,.1f} + {total_social_stock:,.1f}) / {total_pop:,.1f} = {total['rate_inc_bochungyok']:.3%}.",
        "",
        "Reading: the age-specific derivation supports a high-20s baseline, not the earlier 30-40% wording. "
        "A ~33% figure is recoverable only from a broader shortcut that puts all 2024 active and social-service entrants, including ages outside 19-22, over the 19-22 denominator; that is not the age-specific calculation requested here.",
    ]
    MD_OUT.write_text("\n".join(md) + "\n", encoding="utf-8")

    print(f"Wrote {CSV_OUT}")
    print(f"Wrote {MD_OUT}")
    print(
        f"19-22 rates: active-duty only={total['rate_hyunyeok_only']:.3%}, "
        f"active-duty+supplementary={total['rate_inc_bochungyok']:.3%}"
    )


if __name__ == "__main__":
    main()
