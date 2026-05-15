"""
Audit NPK military_status x sex x age consistency against
South Korean conscription law and Military Manpower Administration
(MMA) operational reality.

Ground truth (KMMA / Military Manpower Administration):
- Korean *males* aged 18-35: subject to mandatory service.
  Active-duty cohort concentrates at ages 19-22 (university-leave conscription).
  Post-discharge -> non-active (reserves / alternative-service / exempt).
- By age 30+: ~100% of males should be non-active.
- Korean *females*: military service is voluntary only.
  Currently ~0.5% of female 20s are active-duty (officers, ROK Army nurses, etc.).
  Almost all should be non-active.

Audit logic:
1. males 19-25: how many active vs non-active?  (NPK should show meaningful active-duty share)
2. males 30+: active-duty should be near 0%.
3. females all ages: active-duty should be near 0% (<=1%).
4. Any inconsistency = NPK independence assumption applied
   here too (sex x age x military_status not jointly modelled).
"""
from pathlib import Path
import pandas as pd

NPK_DIR = Path('data/raw/data')
OUT = Path('results/metrics/npk_military_consistency.md')
OUT.parent.mkdir(parents=True, exist_ok=True)

# Read all 9 parquet shards
df = pd.concat(
    [pd.read_parquet(p) for p in sorted(NPK_DIR.glob('train-*.parquet'))],
    ignore_index=True,
)
print(f'Total NPK rows: {len(df):,}')
print(f'Schema: sex × military_status counts')
print(df.groupby(['sex', 'military_status']).size().unstack(fill_value=0))

# Age buckets
df['age_bucket'] = pd.cut(
    df['age'],
    bins=[18, 25, 30, 35, 40, 50, 65, 100],
    labels=['19-25', '26-30', '31-35', '36-40', '41-50', '51-65', '66+'],
    right=True, include_lowest=True,
)

# Joint table: sex × age_bucket × military_status share
joint = (
    df.groupby(['sex', 'age_bucket', 'military_status'])
    .size()
    .unstack(fill_value=0)
)
joint['total'] = joint.sum(axis=1)
joint['active_share'] = joint.get('현역', 0) / joint['total']
print('\n=== sex × age_bucket × military_status ===')
print(joint)

# Audit checks
checks = []

# Check 1: male active-duty share concentrates 19–25
m1925 = joint.loc[('남자', '19-25'), 'active_share']
m2630 = joint.loc[('남자', '26-30'), 'active_share']
m3135 = joint.loc[('남자', '31-35'), 'active_share']
m41p  = joint.loc[('남자', '41-50'), 'active_share']
checks.append(('M 19-25 active share', f'{m1925:.3%}', 'expected: 10–35% (subset of cohort currently serving)'))
checks.append(('M 26-30 active share', f'{m2630:.3%}', 'expected: <10% (post-discharge wave)'))
checks.append(('M 31-35 active share', f'{m3135:.3%}', 'expected: <2%'))
checks.append(('M 41+ active share',   f'{m41p:.3%}',  'expected: ~0%'))

# Check 2: female active-duty share
f_total_active = (df[(df.sex == '여자') & (df.military_status == '현역')]).shape[0]
f_total = (df[df.sex == '여자']).shape[0]
fall = f_total_active / f_total
checks.append(('F all-age active share', f'{fall:.3%}', 'expected: <1% (voluntary only)'))

# Check 3: monotone-decreasing male active share with age?
male_age_act = joint.loc['남자', 'active_share'].to_dict()
checks.append(('M monotone-decreasing?', str(male_age_act), 'expected: 19-25 > 26-30 > 31-35 > ...'))

# Write report
lines = ['# NPK military_status × sex × age consistency audit', '']
lines += [f'**Total NPK rows**: {len(df):,}', '']
lines += ['## Joint distribution', '', joint.to_markdown(), '']
lines += ['## Consistency checks', '']
lines += ['| Check | NPK observed | Ground truth expectation |',
          '|---|---|---|']
for k, v, exp in checks:
    lines.append(f'| {k} | {v} | {exp} |')

OUT.write_text('\n'.join(lines), encoding='utf-8')
print(f'\nWrote {OUT}')
