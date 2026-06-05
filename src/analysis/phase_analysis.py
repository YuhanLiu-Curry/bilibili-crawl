import pandas as pd
import numpy as np

df = pd.read_csv('../data/moral_foundation_result_daily_stats.csv', encoding='utf-8-sig')

dim_cols = {
    'altr': 2, 'auth': 4, 'care': 6, 'dili': 8,
    'fair': 10, 'general': 12, 'libe': 14, 'loya': 16,
    'mode': 18, 'resi': 20, 'sanc': 22, 'wast': 24
}

phases = [
    ('P1_ANNIV(9/25-10/3)', '2025-09-25', '2025-10-03'),
    ('P2_CONFLICT(10/5-8)', '2025-10-05', '2025-10-08'),
    ('P3_REPAIR(10/9-18)', '2025-10-09', '2025-10-18'),
]

print('THREE-PHASE MORAL FOUNDATION COMPARISON')
print('=' * 70)

for name, s, e in phases:
    p = df[(df.iloc[:, 0] >= s) & (df.iloc[:, 0] <= e)]
    total = int(p.iloc[:, 1].sum())
    days = len(p)
    print(f'\n--- {name} | total={total} days={days} avg={total // days} ---')
    for dim, col_idx in dim_cols.items():
        m = p.iloc[:, col_idx].mean()
        s_val = p.iloc[:, col_idx + 1].mean()
        print(f'  {dim:>8}: mean={m:.4f} std={s_val:.4f}')

print('\n' + '=' * 70)
print('DELTA ANALYSIS')
print('=' * 70)

p1 = df[(df.iloc[:, 0] >= '2025-09-25') & (df.iloc[:, 0] <= '2025-10-03')]
p2 = df[(df.iloc[:, 0] >= '2025-10-05') & (df.iloc[:, 0] <= '2025-10-08')]
p3 = df[(df.iloc[:, 0] >= '2025-10-09') & (df.iloc[:, 0] <= '2025-10-18')]

header = f'{"dim":>8}  {"P1":>8}  {"P2":>8}  {"P3":>8}  {"P2-P1":>8}  {"P3-P2":>8}  {"P3-P1":>8}'
print(header)
print('-' * 65)

results = []
for dim, col_idx in dim_cols.items():
    m1 = p1.iloc[:, col_idx].mean()
    m2 = p2.iloc[:, col_idx].mean()
    m3 = p3.iloc[:, col_idx].mean()
    results.append((dim, m1, m2, m3, m2 - m1, m3 - m2, m3 - m1))

# Sort by P2-P1 shock magnitude
results.sort(key=lambda x: abs(x[4]), reverse=True)

for dim, m1, m2, m3, d21, d32, d31 in results:
    print(f'{dim:>8}: {m1:>8.4f} {m2:>8.4f} {m3:>8.4f} {d21:>+8.4f} {d32:>+8.4f} {d31:>+8.4f}')

# Check: are the differences meaningful?
print('\n' + '=' * 70)
print('EFFECT SIZE (P2-P1 change / P1 std)')
print('=' * 70)
for dim, col_idx in dim_cols.items():
    m1 = p1.iloc[:, col_idx].mean()
    m2 = p2.iloc[:, col_idx].mean()
    std1 = p1.iloc[:, col_idx + 1].mean()
    effect = (m2 - m1) / std1
    print(f'{dim:>8}: cohens_d={effect:+.3f}')

# Top moral dimensions per phase
print('\n' + '=' * 70)
print('RANKING PER PHASE (top 5)')
print('=' * 70)
for name, s, e in phases:
    p = df[(df.iloc[:, 0] >= s) & (df.iloc[:, 0] <= e)]
    rankings = []
    for dim, col_idx in dim_cols.items():
        rankings.append((dim, p.iloc[:, col_idx].mean()))
    rankings.sort(key=lambda x: x[1], reverse=True)
    print(f'\n{name}:')
    for i, (dim, val) in enumerate(rankings[:5]):
        print(f'  {i+1}. {dim}: {val:.4f}')
