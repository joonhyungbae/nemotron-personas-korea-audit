"""
Audit S2 — NPK names vs Supreme Court / public-data birth-year × sex × name distribution.

Step 1: Extract "<full_name> 씨" (honorific-suffix form) from each persona's `persona` narrative.
Step 2: Split into surname (1 char dominant) + given name.
Step 3: Cross-tab birth_year_band x sex x given name frequency.
Step 4: Run temporal anachronism test:
  - Identify "modern names" that surged 2000+ (서연, 도윤, 하은, 시우, 지호, 은우, ...)
  - Identify "vintage names" common 1940-60s (영자, 순자, 영숙, 영수, 영철, 철수, ...)
  - Compute anachronism rate: (modern names appearing in pre-1970 cohort) and
    (vintage names appearing in post-1990 cohort).

Birth-year band: birth_year = 2026 - age. For 19-99 ages, birth years span 1927-2007.
Bands: pre-1950 / 1950-69 / 1970-89 / 1990-2007.

Reference for naming-trend cohorts:
  - Supreme Court press releases on annual newborn names (2008+)
  - Academic Korean onomastics: name fashion shifts decade-by-decade,
    with distinct vintage clusters in 40s-50s and 2000s+ surge of two-char
    soft-sound names (e.g. 서연, 하은, 도윤, 시우, 지호, 은우).

Output: results/metrics/npk_s2_name_anachronism_report.md
"""
import re
from pathlib import Path
import pandas as pd
from collections import Counter

NPK_DIR = Path('data/raw/data')
OUT_DIR = Path('results/metrics')
OUT_DIR.mkdir(parents=True, exist_ok=True)
OUT = OUT_DIR / 'npk_s2_name_anachronism_report.md'

# Korean compound surnames (2-char), rare
COMPOUND_SURNAMES = {'남궁', '황보', '제갈', '사공', '서문', '독고', '동방', '망절', '선우'}

# Modern given names that surged in popularity 2000s-2010s (Korean naming-research consensus,
# corroborated by Supreme Court annual top-10 newborn name press releases 2008-2024)
MODERN_NAMES = {
    # girls
    '서연', '서윤', '하은', '지유', '하윤', '지우', '예은', '예린', '서영', '하린',
    '수아', '시아', '예원', '소율', '아인', '수빈', '나연', '예나', '하영', '은서',
    # boys
    '도윤', '시우', '지호', '하준', '서준', '주원', '예준', '시윤', '준우', '연우',
    '은우', '준서', '도현', '건우', '우진', '지훈', '시현', '도훈',
}

# Vintage given names dominant in 1940-60s (academic onomastics consensus + KOSIS
# 1960s-birth-cohort name-statistics patterns)
VINTAGE_NAMES = {
    # women — typical 1940-60s names
    '영자', '순자', '정자', '영숙', '인숙', '미숙', '명자', '경자', '옥자', '말자',
    '복순', '귀순', '점순', '복녀', '간난', '필순', '두순', '삼순', '말순',
    '영희', '영애', '명숙', '정숙', '경숙', '옥희', '미자', '춘자', '필자',
    # men — typical 1940-60s names
    '영수', '영철', '철수', '광수', '명수', '봉수', '갑수', '용수', '판수',
    '영식', '경식', '병식', '복식', '삼식', '두식',
    '봉철', '병철', '광철', '경철',
    '갑돌', '말동', '말복',
    '상식',  # row 2 example
}

def extract_name(text: str):
    """Match "<surname><given> 씨" (honorific suffix) at the start of the narrative."""
    if not isinstance(text, str):
        return None, None
    m = re.match(r'^([가-힣]{2,5})\s*씨[는가께도이]', text)
    if not m:
        return None, None
    full = m.group(1)
    # Try compound surname first
    for cs in COMPOUND_SURNAMES:
        if full.startswith(cs):
            return cs, full[len(cs):]
    # Default: 1-char surname
    return full[:1], full[1:]


def main():
    print('Loading 9 parquet shards...')
    df = pd.concat(
        [pd.read_parquet(p) for p in sorted(NPK_DIR.glob('train-*.parquet'))],
        ignore_index=True,
    )
    print(f'Total rows: {len(df):,}')

    # Extract names from `persona` narrative (always present)
    df[['surname', 'given']] = df['persona'].apply(
        lambda t: pd.Series(extract_name(t))
    )
    valid = df['given'].notna()
    print(f'Name extraction success: {valid.mean():.2%} ({valid.sum():,}/{len(df):,})')
    if valid.mean() < 0.5:
        print('Low extraction rate — try other narrative fields.')
        return

    df = df[valid].copy()
    df['birth_year'] = 2026 - df['age']
    df['birth_band'] = pd.cut(
        df['birth_year'],
        bins=[1926, 1949, 1969, 1989, 2007],
        labels=['pre-1950', '1950-69', '1970-89', '1990-07'],
    )

    # Top surnames check
    top_sur = df['surname'].value_counts().head(15)
    print('\n=== Top 15 surnames in NPK ===')
    print(top_sur)
    # Real-Korea reference: 김 21.6%, 이 14.8%, 박 8.5%, 최 4.7%, 정 4.4%, 강 2.4%, 조 2.1%, 윤 2.1%
    surname_share = (df['surname'].value_counts() / len(df))
    print('\n=== Surname share vs Korea Census 2015 ===')
    real = {'김': 0.216, '이': 0.148, '박': 0.085, '최': 0.047, '정': 0.044,
            '강': 0.024, '조': 0.021, '윤': 0.021, '장': 0.020, '임': 0.016}
    rows = []
    for s, real_share in real.items():
        npk_share = surname_share.get(s, 0.0)
        rows.append((s, npk_share, real_share, npk_share - real_share, npk_share / real_share if real_share else float('nan')))
    surname_df = pd.DataFrame(rows, columns=['surname', 'NPK_share', 'Census2015', 'delta', 'ratio'])
    print(surname_df.to_string(index=False))

    # Anachronism counts
    df['is_modern'] = df['given'].isin(MODERN_NAMES)
    df['is_vintage'] = df['given'].isin(VINTAGE_NAMES)

    print('\n=== Anachronism heatmap: birth_band × {modern, vintage} ===')
    anachronism = df.groupby('birth_band').agg(
        n=('given', 'size'),
        modern_count=('is_modern', 'sum'),
        vintage_count=('is_vintage', 'sum'),
    )
    anachronism['modern_rate'] = anachronism['modern_count'] / anachronism['n']
    anachronism['vintage_rate'] = anachronism['vintage_count'] / anachronism['n']
    print(anachronism)

    print('\n=== Sex split in anachronism ===')
    anachronism_sex = df.groupby(['birth_band', 'sex']).agg(
        n=('given', 'size'),
        modern_count=('is_modern', 'sum'),
        vintage_count=('is_vintage', 'sum'),
    )
    anachronism_sex['modern_rate'] = anachronism_sex['modern_count'] / anachronism_sex['n']
    anachronism_sex['vintage_rate'] = anachronism_sex['vintage_count'] / anachronism_sex['n']
    print(anachronism_sex)

    # Statistical test: modern-name rate pre-1950 vs 1990-07
    pre1950_modern = anachronism.loc['pre-1950', 'modern_rate']
    post1990_modern = anachronism.loc['1990-07', 'modern_rate']
    pre1950_vintage = anachronism.loc['pre-1950', 'vintage_rate']
    post1990_vintage = anachronism.loc['1990-07', 'vintage_rate']

    # Top given names per band (interpretive)
    print('\n=== Top 10 given names per birth_band ===')
    for band in ['pre-1950', '1950-69', '1970-89', '1990-07']:
        sub = df[df.birth_band == band]['given'].value_counts().head(10)
        print(f'\n--- {band} (n={len(df[df.birth_band==band]):,}) ---')
        print(sub)

    # Write report
    lines = ['# NPK S2 audit — name × birth-year temporal anachronism', '']
    lines += [f'**Total NPK rows**: {len(df):,} (after extraction)', '']
    lines += [f'**Name extraction success**: {valid.mean():.2%}', '']
    lines += ['## Surname distribution vs Korea Census 2015', '']
    lines += [surname_df.to_markdown(index=False), '']
    lines += ['## Birth-band × name-era heatmap', '']
    lines += [anachronism.to_markdown(), '']
    lines += ['## Sex split', '']
    lines += [anachronism_sex.to_markdown(), '']
    lines += ['## Anachronism rates', '']
    lines += [f'- pre-1950 modern-name rate: **{pre1950_modern:.4%}** (expected ~0%)']
    lines += [f'- 1990-07 modern-name rate: **{post1990_modern:.4%}** (expected high)']
    lines += [f'- pre-1950 vintage-name rate: **{pre1950_vintage:.4%}** (expected high)']
    lines += [f'- 1990-07 vintage-name rate: **{post1990_vintage:.4%}** (expected ~0%)']
    lines += ['']
    lines += ['## Top given names per birth-band', '']
    for band in ['pre-1950', '1950-69', '1970-89', '1990-07']:
        sub = df[df.birth_band == band]['given'].value_counts().head(15)
        lines += [f'### {band} (n={len(df[df.birth_band==band]):,})', '', sub.to_markdown(), '']

    OUT.write_text('\n'.join(lines), encoding='utf-8')
    print(f'\nWrote {OUT}')


if __name__ == '__main__':
    main()
