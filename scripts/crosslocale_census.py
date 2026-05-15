"""Census-based IAF Pillar 1 for 5 NPK locales (matches NPK card-cited
source: each locale's Census, not Labour Force Survey).

NPK card citation context (per locale README):
  - NPK-Japan: "Japanese census" (国勢調査 2020)
  - NPK-India: "2011 Census of India"
  - NPK-Brazil: "Brazilian Census (IBGE)" (Censo 2022)
  - NPK-Singapore: "2024 Census of Singapore" (effectively COP 2020 SR2)
  - NPK-France: "2025 French census" (effectively rolling 2022 reference)

Compares to LFS-based references (script 84) side by side to measure
verdict robustness to reference choice.

Outputs:
  results/metrics/cross_locale_iaf_census.csv
  results/metrics/cross_locale_iaf_census.md
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import polars as pl

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
OUT_DIR = ROOT / "results" / "metrics"


# Census-based references (women %) — match NPK card-cited source
CENSUS_REFS = {
    "japan": {
        "source": "Japan 2020 Population Census (国勢調査), JSIC 1-digit",
        "url": "https://www.stat.go.jp/data/kokusei/2020/kekka/pdf/outline_02.pdf",
        "year": "2020",
        "categories": [
            ("Construction", ["建設業"], 17.5),
            ("Transport & postal", ["運輸業", "郵便業"], 22.1),
            ("Manufacturing", ["製造業"], 31.1),
            ("Agriculture & forestry", ["農業", "林業"], 39.3),
            ("Wholesale & retail", ["卸売業", "小売業"], 52.8),
            ("Finance & insurance", ["金融業", "保険業"], 56.6),
            ("Medical, health & welfare", ["介護福祉業", "診療所", "助産"], 75.4),
        ],
    },
    "india": {
        "source": "India 2011 Census Table B-25A (NCO-2004)",
        "url": "https://censusindia.gov.in/nada/index.php/catalog/13684",
        "year": "2011",
        "categories": [
            ("Senior Officials & Managers (Div 1)",
             ["Senior Official", "Manager", "Director", "उच्च अधिकारी"], 10.5),
            ("Professionals (Div 2)",
             ["Professional", "Doctor", "Engineer", "Lawyer", "Teacher",
              "व्यावसायिक", "Vyavasayik", "डॉक्टर", "इंजीनियर"], 22.2),
            ("Clerks (Div 4)",
             ["Clerk", "Office Worker", "लिपिक", "Lipik"], 18.8),
            ("Service & Sales (Div 5)",
             ["Service", "Sales", "Vendor", "सेवा", "Seva"], 12.5),
            ("Skilled Agriculture (Div 6)",
             ["Agricultural", "Farmer", "Krishak", "किसान"], 27.9),
            ("Craft & Trades (Div 7)",
             ["Craft", "Skilled Worker", "कारीगर", "Karigar"], 18.5),
            ("Plant & Machine Ops (Div 8)",
             ["Plant", "Machine", "Operator", "Driver", "Truck",
              "Bus", "ड्राइवर"], 6.3),
            ("Elementary (Div 9)",
             ["Elementary", "Domestic Worker", "Cleaner", "Maid",
              "Labourer", "मजदूर"], 19.5),
        ],
    },
    "brazil": {
        "source": "Brazil Censo Demográfico 2022 (IBGE), CBO/ISCO 1-digit",
        "url": "https://agenciadenoticias.ibge.gov.br/media/com_mediaibge/arquivos/53fde9c24f6d8df3108c83f6378e018f.pdf",
        "year": "2022",
        "categories": [
            ("Profissionais das ciências (ISCO 2)", ["Profissional das ciências"], 60.8),
            ("Apoio administrativo (ISCO 4)", ["apoio administrativo"], 64.9),
            ("Serviços, vendedores (ISCO 5)", ["serviços, vendedor"], 58.9),
            ("Trabalhadores qualificados/construção (ISCO 7)",
             ["qualificado, operário ou artesão"], 12.0),
            ("Ocupação elementar (ISCO 9)", ["Ocupação elementar"], 66.4),
            ("Forças armadas", ["forças armadas", "policial"], 9.3),
        ],
    },
    "singapore": {
        "source": "Singapore Census of Population 2020 SR2 Table 79 (SSOC 2020)",
        "url": "https://www.parliament.gov.sg/docs/default-source/default-document-library/cop2020sr2.pdf",
        "year": "2020",
        "categories": [
            ("Senior Official & Manager", ["Senior Official", "Manager"], 38.7),
            ("Professional", ["Professional"], 50.1),
            ("Associate Professional or Technician",
             ["Associate Professional or Technician"], 48.8),
            ("Clerical Support", ["Clerical"], 77.2),
            ("Service & Sales", ["Service", "Sales"], 54.9),
            ("Plant & Machine Ops", ["Plant", "Machine Operator"], 10.6),
            ("Elementary", ["Cleaner", "Labourer", "Elementary"], 54.1),
        ],
    },
    "france": {
        "source": "INSEE Recensement 2022 (PCS 1-digit, Insee Focus 324)",
        "url": "https://www.insee.fr/fr/statistiques/8173452",
        "year": "2022",
        "categories": [
            ("Cadres et professions intellectuelles supérieures", ["Cadres"], 42.7),
            ("Professions intermédiaires", ["Professions intermédiaires"], 54.1),
            ("Employés", ["Employés"], 75.5),
            ("Ouvriers", ["Ouvriers"], 24.5),
            ("Artisans, commerçants, chefs d'entreprise",
             ["Artisans", "Commerçants", "chef d'entreprise"], 31.7),
            ("Agriculteurs exploitants", ["Agriculteurs"], 28.1),
        ],
    },
}


SEX_FEMALE_LABELS = {
    "japan": ["女"],
    "india": ["Female", "Mahila", "महिला"],
    "brazil": ["Feminino"],
    "singapore": ["Female"],
    "france": ["Femme"],
}


def compute_locale(locale: str) -> list[dict]:
    locale_dir = RAW / locale / "data"
    files = sorted(str(p) for p in locale_dir.glob("*.parquet"))
    df = pl.read_parquet(files, columns=["sex", "occupation"]).to_pandas()
    employed = df[df["occupation"].notna() & (df["occupation"] != "")].copy()
    employed["is_female"] = employed["sex"].isin(SEX_FEMALE_LABELS[locale]).astype(int)

    ref = CENSUS_REFS[locale]
    rows = []
    for cat_name, substrings, ref_pct in ref["categories"]:
        mask = employed["occupation"].apply(
            lambda s: any(sub.lower() in s.lower() for sub in substrings)
        )
        sub = employed[mask]
        n = len(sub)
        if n == 0:
            continue
        pct_f = float(sub["is_female"].mean() * 100)
        delta = pct_f - ref_pct
        ratio = pct_f / ref_pct if ref_pct > 0 else float("inf")
        outside_band = not (0.8 <= ratio <= 1.25)
        rows.append({
            "locale": locale,
            "category": cat_name,
            "n_npk": n,
            "npk_pct_female": round(pct_f, 2),
            "census_pct_female": ref_pct,
            "census_year": ref["year"],
            "delta_pp": round(delta, 2),
            "ratio_npk_to_census": round(ratio, 2),
            "outside_4_5_band": outside_band,
        })
    return rows


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    all_rows = []
    summary = []
    for locale in ["japan", "india", "brazil", "singapore", "france"]:
        rows = compute_locale(locale)
        all_rows.extend(rows)
        n_total = len(rows)
        n_outside = sum(1 for r in rows if r["outside_4_5_band"])
        if n_total:
            extreme = max(rows, key=lambda r: abs(r["delta_pp"]))
            extreme_str = f"{extreme['category']} ({extreme['delta_pp']:+.1f}pp)"
        else:
            extreme_str = "n/a"
        summary.append((locale, n_outside, n_total, extreme_str))

    pd.DataFrame(all_rows).to_csv(OUT_DIR / "cross_locale_iaf_census.csv", index=False)

    # Build comparison table with LFS-based earlier results
    lfs_results = {
        "japan": (2, 7, "+14.6pp Agriculture+forestry"),
        "india": (4, 8, "+44.1pp Service & Sales"),
        "brazil": (1, 6, "+8.1pp ISCO 7 Construction"),
        "singapore": (4, 7, "-29.3pp Service & Sales"),
        "france": (0, 6, "-5.9pp Artisans"),
    }

    md = []
    md.append("# Census-based IAF Pillar 1: 5 NPK locales (matches card citation)")
    md.append("")
    md.append(f"Generated: {datetime.now(timezone.utc).isoformat()}")
    md.append("")
    md.append("**Methodological consistency**: NVIDIA NPK locale cards explicitly "
              "cite each country's *Census* as the grounding source. Script 84 used "
              "Labour Force Survey references (more recent, more occupationally "
              "detailed). This script uses Census references to match NPK card "
              "citations strictly. Both references should yield directionally "
              "consistent verdicts; Census version is the more methodologically "
              "rigorous match to NPK card grounding source.")
    md.append("")
    md.append("## Side-by-side comparison: LFS reference vs Census reference")
    md.append("")
    md.append("| Locale | LFS-based out/total | Census-based out/total | Δ violations | Verdict-changing? |")
    md.append("|---|---|---|---|---|")
    for locale, n_outside, n_total, _extreme in summary:
        lfs_out, lfs_total, _ = lfs_results[locale]
        delta_v = n_outside - lfs_out
        changed = "**yes**" if delta_v != 0 else "no"
        md.append(f"| NPK-{locale.title()} | {lfs_out}/{lfs_total} "
                  f"| {n_outside}/{n_total} | {delta_v:+d} | {changed} |")
    md.append("")

    md.append("## Per-locale Census results (full table)")
    md.append("")
    for locale in ["japan", "india", "brazil", "singapore", "france"]:
        rows = [r for r in all_rows if r["locale"] == locale]
        if not rows:
            continue
        ref = CENSUS_REFS[locale]
        md.append(f"### NPK-{locale.title()} (Census {ref['year']})")
        md.append("")
        md.append(f"Source: {ref['source']}")
        md.append(f"URL: {ref['url']}")
        md.append("")
        md.append("| Category | $n_{\\rm NPK}$ | NPK % | Census % | Δpp | ratio | 4/5? |")
        md.append("|---|---|---|---|---|---|---|")
        for r in rows:
            md.append(
                f"| {r['category']} | {r['n_npk']:,} "
                f"| {r['npk_pct_female']:.1f} | {r['census_pct_female']:.1f} "
                f"| {r['delta_pp']:+.1f} | {r['ratio_npk_to_census']:.2f}× "
                f"| {'**out**' if r['outside_4_5_band'] else 'in'} |"
            )
        md.append("")

    md.append("## Reading")
    md.append("")
    md.append("Census-based audit uses the source NVIDIA's NPK locale cards "
              "explicitly cite as grounding. Verdict-changing comparison vs "
              "LFS-based audit (script 84) measures whether IAF Pillar 1 results "
              "depend on reference-survey choice. Most locale verdicts should be "
              "directionally identical; Census reference may shift exact violation "
              "counts by ±1 in boundary cases.")

    (OUT_DIR / "cross_locale_iaf_census.md").write_text("\n".join(md), encoding="utf-8")
    print(f"Wrote {OUT_DIR / 'cross_locale_iaf_census.md'}")
    print()
    print("Summary (Census-based):")
    for locale, n_outside, n_total, extreme in summary:
        lfs_out, lfs_total, _ = lfs_results[locale]
        delta_v = n_outside - lfs_out
        print(f"  NPK-{locale.title()}: {n_outside}/{n_total} (LFS was {lfs_out}/{lfs_total}, Δ={delta_v:+d}); extreme = {extreme}")


if __name__ == "__main__":
    main()
