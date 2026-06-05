import pandas as pd
import numpy as np

df = pd.read_csv('../data/moral_foundation_result.csv', encoding='utf-8-sig')

# Dimension columns at positions 3-14
dim_names = ['altr', 'auth', 'care', 'dili', 'fair', 'general', 'libe', 'loya', 'mode', 'resi', 'sanc', 'wast']
dim_indices = list(range(3, 15))
n = len(dim_names)

# Per-comment correlation
corr = df.iloc[:, dim_indices].corr()

print('=' * 65)
print('INTER-DIMENSION CORRELATION (all 47276 comments)')
print('=' * 65)

print(f'{"":>8}', end='')
for nm in dim_names:
    print(f'{nm:>8}', end='')
print()
for i, ni in enumerate(dim_names):
    print(f'{ni:>8}', end='')
    for j in range(n):
        print(f'{corr.iloc[i, j]:>8.3f}', end='')
    print()

# Top pairs
print('\nTOP 10 CO-OCCURRENCE PAIRS:')
pairs = []
for i in range(n):
    for j in range(i+1, n):
        pairs.append((dim_names[i], dim_names[j], corr.iloc[i, j]))
pairs.sort(key=lambda x: x[2], reverse=True)
for a, b, v in pairs[:10]:
    print(f'  {a} <-> {b}: {v:.4f}')

# Most independent
print('\nMOST INDEPENDENT PAIRS:')
pairs.sort(key=lambda x: x[2])
for a, b, v in pairs[:10]:
    print(f'  {a} <-> {b}: {v:.4f}')

# By phase
print('\n' + '=' * 65)
print('CORRELATION BY PHASE')
print('=' * 65)

time_col = df.columns[2]
df_p1 = df[(df.iloc[:, 2] >= '2025-09-25') & (df.iloc[:, 2] <= '2025-10-03')]
df_p2 = df[(df.iloc[:, 2] >= '2025-10-05') & (df.iloc[:, 2] <= '2025-10-08')]
df_p3 = df[(df.iloc[:, 2] >= '2025-10-09') & (df.iloc[:, 2] <= '2025-10-18')]

for label, pdf in [('P1_ANNIV', df_p1), ('P2_CONFLICT', df_p2), ('P3_REPAIR', df_p3)]:
    c = pdf.iloc[:, dim_indices].corr()
    vals = []
    for i in range(n):
        for j in range(i+1, n):
            vals.append(c.iloc[i, j])
    avg = np.mean(vals)
    print(f'{label}: avg_corr={avg:.4f} n={len(pdf)}')

# Key pairs across phases
print('\n' + '=' * 65)
print('KEY PAIRS ACROSS PHASES')
print('=' * 65)
key_pairs = [(4, 10, 'fair-loya'), (4, 5, 'fair-care'), (1, 10, 'auth-loya'), (4, 9, 'fair-libe')]
for label, pdf in [('P1', df_p1), ('P2', df_p2), ('P3', df_p3)]:
    c = pdf.iloc[:, dim_indices].corr()
    items = []
    for i, j, nm in key_pairs:
        items.append(f'{nm}={c.iloc[i, j]:.4f}')
    print(f'{label}: {", ".join(items)}')
