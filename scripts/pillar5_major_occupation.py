"""
Pillar 5 — education × bachelors_field × occupation joint independence-assumption footprint.

NPK card explicitly names the independence factors:
"demographic factors (sex, INCOME, EDUCATION, MAJOR field) are
assumed to independently influence occupation assignment".
We have measured sex; this script measures education and major.

Strategy:
  1. NPK self-data: bachelors_field (11 cls) × occupation (KSCO mapped) joint.
     Compute mutual information / Cramér's V vs. observed sex×occupation in §7.1.
  2. KOSIS reference: DT_1ES3B03J table includes education level (3 levels: middle-school-or-less / high-school / bachelor-or-higher).
     Compare NPK education x occupation joint with KOSIS education x age share.
  3. Headline test: do humanities graduates appear in KSCO 7_Crafts /
     8_Plant ops at the same rate as engineering majors? If the card's independence
     assumption is enforced, yes; if Korean reality is preserved, no.
"""
from pathlib import Path
import pandas as pd
import numpy as np
from scipy.stats import chi2_contingency

NPK_DIR = Path('data/raw/data')
KOSIS_ACTIVE = Path('data/kosis/processed/DT_1ES3B03J__prdSe-H__202502-202502__leaf__no_total.csv')
OUT = Path('results/metrics/npk_pillar5_education_major_occ.md')
OUT.parent.mkdir(parents=True, exist_ok=True)

# Reuse KSCO crosswalk from previous LFP audit
NOT_IN_LF_KEYWORDS = ['무직', '실업', '구직', '주부', '전업주부', '학생', '대학생',
                      '고등학생', '중학생', '초등학생', '유치원', '퇴직자', '은퇴',
                      '은퇴자', '자영업 폐업', '실업자']

# KSCO 9-major class keyword crosswalk (lightweight, body-text style)
# We use a coarser mapping than the production crosswalk since the goal is
# major × KSCO leak measurement at the major-class level only.
KSCO_KEYWORDS = {
    '1_Managers':   ['관리자', '대표', '경영자', '임원', '이사', '본부장', '팀장', '부장', '차장', '경영기획'],
    '2_Profess':    ['교수', '교사', '의사', '간호사', '변호사', '판사', '검사', '회계사', '엔지니어',
                     '연구원', '약사', '교육강사', '디자이너', '작곡가', '작가', '기자', '아나운서', '운동선수'],
    '3_Clerical':   ['사무원', '비서', '경리', '서무', '총무', '인사', '회계 사무'],
    '4_Service':    ['요리사', '미용사', '경비', '간병', '서비스', '배달', '여행 가이드', '베이비시터'],
    '5_Sales':      ['판매', '영업', '점원', '계산원', '캐셔', '상점'],
    '6_Agric':      ['농부', '어부', '임업', '양식', '농민', '낙농', '축산'],
    '7_Crafts':     ['목수', '용접', '도배', '미장', '배관', '전기', '제봉', '자수', '도공'],
    '8_Plant':      ['운전원', '기관사', '조종사', '오퍼레이터', '제조'],
    '9_Element':    ['단순', '청소', '경비원', '주방보조', '환경미화'],
}

def map_ksco(occ):
    if not isinstance(occ, str) or not occ.strip():
        return '0_Unknown'
    for kw in NOT_IN_LF_KEYWORDS:
        if kw in occ:
            return '0_NotInLF'
    for ksco, kws in KSCO_KEYWORDS.items():
        for kw in kws:
            if kw in occ:
                return ksco
    return '_unmapped'

print('Loading 9 parquet shards...')
df = pd.concat(
    [pd.read_parquet(p) for p in sorted(NPK_DIR.glob('train-*.parquet'))],
    ignore_index=True,
)
print(f'Total rows: {len(df):,}')

df['ksco'] = df['occupation'].apply(map_ksco)
print(f'\n=== KSCO mapping coverage ===')
print(df['ksco'].value_counts())
mapping_coverage = (~df['ksco'].isin(['0_Unknown', '_unmapped'])).mean()
print(f'  total mapping coverage: {mapping_coverage:.4f}')

# === bachelors_field × KSCO joint (employed only) ===
employed = df[~df['ksco'].isin(['0_Unknown', '0_NotInLF', '_unmapped'])].copy()
print(f'\nEmployed (mapped to KSCO 1-9): {len(employed):,}')
print(f'\n=== bachelors_field cardinality ===')
print(employed['bachelors_field'].value_counts())

# 11×9 joint table
joint = pd.crosstab(employed['bachelors_field'], employed['ksco'])
print('\n=== bachelors_field × KSCO joint (counts) ===')
print(joint)

# Conditional probabilities: P(KSCO | major)
joint_pct = joint.div(joint.sum(axis=1), axis=0) * 100
print('\n=== P(KSCO | major) percent ===')
print(joint_pct.round(1))

# Cramér's V
chi2, p, dof, _ = chi2_contingency(joint.values)
n = joint.values.sum()
cramers_v = np.sqrt(chi2 / (n * (min(joint.shape) - 1)))
print(f'\nχ² test on bachelors_field × KSCO: χ²={chi2:.0f}, dof={dof}, p={p:.3e}')
print(f"Cramér's V = {cramers_v:.4f}")

# Headline anchor: humanities / arts vs engineering — distribution over Crafts / Managers
# Identify likely major groupings
print(f"\n=== bachelors_field unique values ===")
print(employed['bachelors_field'].unique())

# === KOSIS reference: education × occupation ===
# DT_1ES3B03J has ITM_NM '- 교육정도별(중졸이하/고졸/대졸이상)' (education-level breakdown).
# But that's by province, not by occupation. Reasoning: KOSIS doesn't directly publish
# (education × KSCO) at the public table level we have. So we frame our test as:
#   - Does NPK preserve a non-trivial education×occupation joint?
#   - Cramér's V > 0.1 → joint signal exists
#   - V near 0 → independence-assumption footprint
#
# For headline: compute V for bachelors_field × KSCO (NPK self).
# For comparison: compute V for sex × KSCO (using same crosswalk) as our reference signal.
sex_joint = pd.crosstab(employed['sex'], employed['ksco'])
chi2_s, p_s, dof_s, _ = chi2_contingency(sex_joint.values)
v_sex = np.sqrt(chi2_s / (sex_joint.values.sum() * (min(sex_joint.shape) - 1)))
print(f"\nReference sex × KSCO: χ²={chi2_s:.0f}, V={v_sex:.4f}")

# === education_level × KSCO joint ===
edu_joint = pd.crosstab(employed['education_level'], employed['ksco'])
print('\n=== education_level × KSCO joint (counts) ===')
print(edu_joint)
chi2_e, p_e, dof_e, _ = chi2_contingency(edu_joint.values)
v_edu = np.sqrt(chi2_e / (edu_joint.values.sum() * (min(edu_joint.shape) - 1)))
print(f"\neducation_level × KSCO: χ²={chi2_e:.0f}, V={v_edu:.4f}")

# Conditional: P(KSCO | education)
edu_joint_pct = edu_joint.div(edu_joint.sum(axis=1), axis=0) * 100
print('\n=== P(KSCO | education_level) percent ===')
print(edu_joint_pct.round(1))

# === Headline test: humanities → Crafts/Plant rate vs engineering ===
# Identify rough major groupings from value names
hum_kw = ['humanities', '인문', 'arts', '예술', '문학']
eng_kw = ['engineering', '공학', 'STEM']
business_kw = ['business', '경영', '경제']

def major_group(m):
    if not isinstance(m, str): return '_other'
    ml = m.lower()
    for k in hum_kw:
        if k in ml: return 'humanities/arts'
    for k in eng_kw:
        if k in ml: return 'engineering'
    for k in business_kw:
        if k in ml: return 'business'
    return '_other'

employed['major_group'] = employed['bachelors_field'].apply(major_group)
print(f'\n=== major_group distribution ===')
print(employed['major_group'].value_counts())
mg_joint = pd.crosstab(employed['major_group'], employed['ksco'])
mg_joint_pct = mg_joint.div(mg_joint.sum(axis=1), axis=0) * 100
print('\n=== P(KSCO | major_group) percent ===')
print(mg_joint_pct.round(1))

# Headline numbers: humanities → Crafts (7) and Plant (8)?
if 'humanities/arts' in mg_joint_pct.index:
    hum_crafts = mg_joint_pct.loc['humanities/arts', '7_Crafts'] if '7_Crafts' in mg_joint_pct.columns else 0
    hum_plant = mg_joint_pct.loc['humanities/arts', '8_Plant'] if '8_Plant' in mg_joint_pct.columns else 0
    print(f'\nHumanities/arts → Crafts (7): {hum_crafts:.2f}%')
    print(f'Humanities/arts → Plant ops (8): {hum_plant:.2f}%')
if 'engineering' in mg_joint_pct.index:
    eng_crafts = mg_joint_pct.loc['engineering', '7_Crafts'] if '7_Crafts' in mg_joint_pct.columns else 0
    eng_plant = mg_joint_pct.loc['engineering', '8_Plant'] if '8_Plant' in mg_joint_pct.columns else 0
    print(f'Engineering → Crafts (7): {eng_crafts:.2f}%')
    print(f'Engineering → Plant ops (8): {eng_plant:.2f}%')

# === Write report ===
lines = ['# Pillar 5 — education × bachelors_field × occupation IAF audit', '']
lines += [f'**Sample**: {len(employed):,} employed personas (KSCO 1–9 mapped)', '']
lines += ['## Cramér\'s V across joints']
lines += [f'- **bachelors_field × KSCO** (11 × 9): V = **{cramers_v:.4f}**, χ²={chi2:.0f}, p={p:.2e}']
lines += [f'- **education_level × KSCO** (7 × 9): V = **{v_edu:.4f}**, χ²={chi2_e:.0f}, p={p_e:.2e}']
lines += [f'- reference sex × KSCO (2 × 9): V = {v_sex:.4f}', '']
lines += ['## bachelors_field × KSCO — P(KSCO | major)', '']
lines += [joint_pct.round(1).to_markdown(), '']
lines += ['## education_level × KSCO — P(KSCO | education)', '']
lines += [edu_joint_pct.round(1).to_markdown(), '']
lines += ['## major_group headline (humanities vs engineering)', '']
lines += [mg_joint_pct.round(1).to_markdown(), '']
OUT.write_text('\n'.join(lines), encoding='utf-8')
print(f'\nWrote {OUT}')
