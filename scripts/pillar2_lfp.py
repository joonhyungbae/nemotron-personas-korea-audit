"""
T2 — KOSIS LFP M-curve audit (extends §7 KSCO finding).

NPK card explicitly assumes "demographic factors independently influence
occupation assignment". §7 measured one footprint: sex × occupation.
This script measures another: sex × age × labor-force participation.

Reference: KOSIS DT_1ES3B03J (economically active population) + DT_1ES3B14J (economically inactive population), 2025 H2.
LFP rate = active / (active + inactive) at sex × age-band level.

NPK analog: 1 - share(0_무직) at sex × age-band level. We rebuild 0_무직 mapping
from the KSCO crosswalk used in §7.

Hypothesis: Korean labour market shows a pronounced M-curve in female LFP
(30-39 trough as childcare-driven labor exit). NPK's documented independence
assumption between sex × age × occupation should flatten this curve relative
to KOSIS reference.
"""
from pathlib import Path
import pandas as pd
import numpy as np

NPK_DIR = Path('data/raw/data')
KOSIS_ACTIVE = Path('data/kosis/processed/DT_1ES3B03J__prdSe-H__202502-202502__leaf__no_total.csv')
KOSIS_INACTIVE = Path('data/kosis/processed/DT_1ES3B14J__prdSe-H__202502-202502__leaf__no_total.csv')
OUT = Path('results/metrics/npk_lfp_mcurve_report.md')
OUT.parent.mkdir(parents=True, exist_ok=True)

# Load KOSIS — sum across provinces
def load_kosis(path):
    df = pd.read_csv(path)
    age_rows = df[df.ITM_NM.str.startswith('- 연령별')].copy()
    age_rows['age_band'] = age_rows.ITM_NM.str.extract(r'\(([^)]+)\)')[0]
    # Sum across provinces (C1_NM)
    agg = age_rows.groupby(['C2_NM', 'age_band'])['DT'].sum().unstack()
    return agg

active = load_kosis(KOSIS_ACTIVE)
inactive = load_kosis(KOSIS_INACTIVE)
print('=== KOSIS active (k persons), nationwide sum ===')
print(active)
print('=== KOSIS inactive (k persons), nationwide sum ===')
print(inactive)

# LFP rate by sex × age-band
lfp = active / (active + inactive)
print('\n=== KOSIS LFP rate by sex × age-band ===')
print(lfp)

# NPK: load and bucket into matching age bands
print('\nLoading NPK...')
df = pd.concat(
    [pd.read_parquet(p) for p in sorted(NPK_DIR.glob('train-*.parquet'))],
    ignore_index=True,
)
print(f'Total NPK rows: {len(df):,}')

# NPK age 19-99 → KOSIS bands 15-29 (=19-29 since NPK is adults), 30-39, 40-49, 50-59, 60+
def npk_band(age):
    if age <= 29: return '15~29세'
    if age <= 39: return '30~39세'
    if age <= 49: return '40~49세'
    if age <= 59: return '50~59세'
    return '60세이상'

df['age_band'] = df['age'].apply(npk_band)

# NPK "in labour force" = NOT 0_무직 (out-of-labour-force)
# Approximation: occupation strings that map to KSCO 0_무직 buckets.
# Direct rule: presence of clear "무직" (unemployed) markers OR specific student/retired/homemaker keywords.
NOT_IN_LF_KEYWORDS = ['무직', '실업', '구직', '주부', '전업주부', '학생', '대학생', '고등학생',
                       '중학생', '초등학생', '유치원', '퇴직자', '은퇴', '은퇴자', '자영업 폐업',
                       '실업자']

def in_lf(occ):
    if not isinstance(occ, str):
        return False
    for kw in NOT_IN_LF_KEYWORDS:
        if kw in occ:
            return False
    return bool(occ.strip())

df['in_lf'] = df['occupation'].apply(in_lf)
print(f'NPK in_lf overall rate: {df.in_lf.mean():.4f}')

# Also report the share of personas that match each not-in-LF marker
print('\n=== NPK occupation top-30 ===')
print(df.occupation.value_counts().head(30))

# NPK LFP by sex × age_band
npk_lfp = df.groupby(['sex', 'age_band'])['in_lf'].agg(['mean', 'count'])
print('\n=== NPK estimated LFP rate by sex × age_band ===')
print(npk_lfp)

# Reshape for comparison
npk_table = df.groupby(['sex', 'age_band'])['in_lf'].mean().unstack()
# Match column order
band_order = ['15~29세', '30~39세', '40~49세', '50~59세', '60세이상']
npk_table = npk_table[band_order]
lfp = lfp[band_order]

print('\n=== Side-by-side LFP rates ===')
side = pd.DataFrame({
    'KOSIS_M': lfp.loc['남자'],
    'NPK_M':   npk_table.loc['남자'],
    'M_delta_pp': (npk_table.loc['남자'] - lfp.loc['남자']) * 100,
    'KOSIS_F': lfp.loc['여자'],
    'NPK_F':   npk_table.loc['여자'],
    'F_delta_pp': (npk_table.loc['여자'] - lfp.loc['여자']) * 100,
})
print(side.round(4))

# M-curve depth: drop from 20s to 30s for women
kosis_f_drop = lfp.loc['여자', '15~29세'] - lfp.loc['여자', '30~39세']
npk_f_drop = npk_table.loc['여자', '15~29세'] - npk_table.loc['여자', '30~39세']
kosis_f_30v40 = lfp.loc['여자', '30~39세'] - lfp.loc['여자', '40~49세']
npk_f_30v40 = npk_table.loc['여자', '30~39세'] - npk_table.loc['여자', '40~49세']

print(f'\n=== M-curve depth (female) ===')
print(f'KOSIS:  20s→30s drop = {kosis_f_drop:.4f}, 30s→40s = {kosis_f_30v40:.4f}')
print(f'NPK:    20s→30s drop = {npk_f_drop:.4f},   30s→40s = {npk_f_30v40:.4f}')

# Write report
lines = ['# NPK LFP M-curve audit (T2) — sex × age × labor-force participation', '']
lines += [f'**KOSIS reference**: DT_1ES3B03J + DT_1ES3B14J (2025 H2 nationwide).', '']
lines += [f'**NPK LFP proxy**: 1 − share(occupation in {{무직, 실업, 학생, 주부, 은퇴, ...}}).', '']
lines += ['## Side-by-side LFP rate by sex × age-band', '', side.round(4).to_markdown(), '']
lines += ['## M-curve depth (female)', '']
lines += [f'- KOSIS Korean female 20s → 30s LFP drop: **{kosis_f_drop:.4f}** ({kosis_f_drop*100:.1f} pp)']
lines += [f'- NPK female 20s → 30s drop: **{npk_f_drop:.4f}** ({npk_f_drop*100:.1f} pp)']
lines += [f'- Ratio NPK/KOSIS: **{npk_f_drop/kosis_f_drop:.3f}** (1.0 = perfect match)']
lines += ['']
lines += [f'- KOSIS 30s → 40s recovery: **{kosis_f_30v40:.4f}**']
lines += [f'- NPK 30s → 40s drop/recovery: **{npk_f_30v40:.4f}**']
lines += ['']
lines += ['## Audit primitive']
lines += ['NPK card states demographic factors independently influence occupation.']
lines += ['Korean LFP is famously M-shaped for women, driven by childcare exit at 30-39.']
lines += ['Independence assumption predicts no M-curve in NPK; reality has it.']
lines += [f'Measured deviation = empirical footprint of the documented assumption.']

OUT.write_text('\n'.join(lines), encoding='utf-8')
print(f'\nWrote {OUT}')
