# Census-based IAF Pillar 1: 5 NPK locales (matches card citation)

Generated: 2026-05-09T11:25:33.969046+00:00

**Methodological consistency**: NVIDIA NPK locale cards explicitly cite each country's *Census* as the grounding source. Script 84 used Labour Force Survey references (more recent, more occupationally detailed). This script uses Census references to match NPK card citations strictly. Both references should yield directionally consistent verdicts; Census version is the more methodologically rigorous match to NPK card grounding source.

## Side-by-side comparison: LFS reference vs Census reference

| Locale | LFS-based out/total | Census-based out/total | Δ violations | Verdict-changing? |
|---|---|---|---|---|
| NPK-Japan | 2/7 | 2/7 | +0 | no |
| NPK-India | 4/8 | 7/8 | +3 | **yes** |
| NPK-Brazil | 1/6 | 2/6 | +1 | **yes** |
| NPK-Singapore | 4/7 | 4/7 | +0 | no |
| NPK-France | 0/6 | 1/6 | +1 | **yes** |

## Per-locale Census results (full table)

### NPK-Japan (Census 2020)

Source: Japan 2020 Population Census (国勢調査), JSIC 1-digit
URL: https://www.stat.go.jp/data/kokusei/2020/kekka/pdf/outline_02.pdf

| Category | $n_{\rm NPK}$ | NPK % | Census % | Δpp | ratio | 4/5? |
|---|---|---|---|---|---|---|
| Construction | 38,103 | 23.5 | 17.5 | +6.0 | 1.34× | **out** |
| Transport & postal | 52,328 | 22.8 | 22.1 | +0.7 | 1.03× | in |
| Manufacturing | 149,556 | 36.6 | 31.1 | +5.5 | 1.18× | in |
| Agriculture & forestry | 19,993 | 52.7 | 39.3 | +13.4 | 1.34× | **out** |
| Wholesale & retail | 170,289 | 47.8 | 52.8 | -5.0 | 0.91× | in |
| Finance & insurance | 31,673 | 59.3 | 56.6 | +2.7 | 1.05× | in |
| Medical, health & welfare | 156,672 | 84.2 | 75.4 | +8.8 | 1.12× | in |

### NPK-India (Census 2011)

Source: India 2011 Census Table B-25A (NCO-2004)
URL: https://censusindia.gov.in/nada/index.php/catalog/13684

| Category | $n_{\rm NPK}$ | NPK % | Census % | Δpp | ratio | 4/5? |
|---|---|---|---|---|---|---|
| Senior Officials & Managers (Div 1) | 14,404 | 14.2 | 10.5 | +3.7 | 1.35× | **out** |
| Professionals (Div 2) | 32,758 | 36.1 | 22.2 | +13.9 | 1.63× | **out** |
| Clerks (Div 4) | 14,642 | 18.4 | 18.8 | -0.4 | 0.98× | in |
| Service & Sales (Div 5) | 869,070 | 70.9 | 12.5 | +58.4 | 5.67× | **out** |
| Skilled Agriculture (Div 6) | 8,964 | 47.5 | 27.9 | +19.6 | 1.70× | **out** |
| Craft & Trades (Div 7) | 3,950 | 27.6 | 18.5 | +9.1 | 1.49× | **out** |
| Plant & Machine Ops (Div 8) | 107,837 | 19.8 | 6.3 | +13.5 | 3.14× | **out** |
| Elementary (Div 9) | 81,528 | 30.5 | 19.5 | +11.0 | 1.56× | **out** |

### NPK-Brazil (Census 2022)

Source: Brazil Censo Demográfico 2022 (IBGE), CBO/ISCO 1-digit
URL: https://agenciadenoticias.ibge.gov.br/media/com_mediaibge/arquivos/53fde9c24f6d8df3108c83f6378e018f.pdf

| Category | $n_{\rm NPK}$ | NPK % | Census % | Δpp | ratio | 4/5? |
|---|---|---|---|---|---|---|
| Profissionais das ciências (ISCO 2) | 122,559 | 68.7 | 60.8 | +7.9 | 1.13× | in |
| Apoio administrativo (ISCO 4) | 84,248 | 72.2 | 64.9 | +7.3 | 1.11× | in |
| Serviços, vendedores (ISCO 5) | 220,690 | 67.0 | 58.9 | +8.2 | 1.14× | in |
| Trabalhadores qualificados/construção (ISCO 7) | 116,664 | 22.4 | 12.0 | +10.4 | 1.87× | **out** |
| Ocupação elementar (ISCO 9) | 176,868 | 54.8 | 66.4 | -11.6 | 0.83× | in |
| Forças armadas | 5,292 | 11.8 | 9.3 | +2.5 | 1.27× | **out** |

### NPK-Singapore (Census 2020)

Source: Singapore Census of Population 2020 SR2 Table 79 (SSOC 2020)
URL: https://www.parliament.gov.sg/docs/default-source/default-document-library/cop2020sr2.pdf

| Category | $n_{\rm NPK}$ | NPK % | Census % | Δpp | ratio | 4/5? |
|---|---|---|---|---|---|---|
| Senior Official & Manager | 15,497 | 25.9 | 38.7 | -12.8 | 0.67× | **out** |
| Professional | 46,897 | 43.1 | 50.1 | -7.0 | 0.86× | in |
| Associate Professional or Technician | 25,671 | 46.9 | 48.8 | -1.9 | 0.96× | in |
| Clerical Support | 6,806 | 73.2 | 77.2 | -4.0 | 0.95× | in |
| Service & Sales | 7,764 | 28.5 | 54.9 | -26.4 | 0.52× | **out** |
| Plant & Machine Ops | 3,150 | 17.9 | 10.6 | +7.3 | 1.69× | **out** |
| Elementary | 1,601 | 43.0 | 54.1 | -11.1 | 0.80× | **out** |

### NPK-France (Census 2022)

Source: INSEE Recensement 2022 (PCS 1-digit, Insee Focus 324)
URL: https://www.insee.fr/fr/statistiques/8173452

| Category | $n_{\rm NPK}$ | NPK % | Census % | Δpp | ratio | 4/5? |
|---|---|---|---|---|---|---|
| Cadres et professions intellectuelles supérieures | 97,118 | 42.7 | 42.7 | -0.0 | 1.00× | in |
| Professions intermédiaires | 146,441 | 54.4 | 54.1 | +0.3 | 1.01× | in |
| Employés | 162,241 | 74.2 | 75.5 | -1.3 | 0.98× | in |
| Ouvriers | 120,984 | 19.5 | 24.5 | -5.0 | 0.80× | **out** |
| Artisans, commerçants, chefs d'entreprise | 34,796 | 29.3 | 31.7 | -2.4 | 0.93× | in |
| Agriculteurs exploitants | 7,442 | 24.9 | 28.1 | -3.2 | 0.89× | in |

## Reading

Census-based audit uses the source NVIDIA's NPK locale cards explicitly cite as grounding. Verdict-changing comparison vs LFS-based audit (script 84) measures whether IAF Pillar 1 results depend on reference-survey choice. Most locale verdicts should be directionally identical; Census reference may shift exact violation counts by ±1 in boundary cases.