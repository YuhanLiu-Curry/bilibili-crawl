import pandas as pd
import numpy as np
from scipy import stats
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
import os

# ============ 中文字体配置 ============
# Windows 系统使用微软雅黑
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

output_dir = os.path.join(os.path.dirname(__file__), '..', '..', 'figures')
os.makedirs(output_dir, exist_ok=True)

# ============ 加载数据 ============
df_raw = pd.read_csv('../data/moral_foundation_result.csv', encoding='utf-8-sig')
df_daily = pd.read_csv('../data/moral_foundation_result_daily_stats.csv', encoding='utf-8-sig')

dim_positions = list(range(3, 15))
dim_names_en = ['altr', 'auth', 'care', 'dili', 'fair', 'general', 'libe', 'loya', 'mode', 'resi', 'sanc', 'wast']
dim_names_cn = ['利他', '权威', '关爱', '勤勉', '公平', '通用道德', '自由', '忠诚', '中庸', '坚韧', '圣洁', '浪费']

# 阶段掩码
mask1 = df_raw.iloc[:, 2].between('2025-09-25', '2025-10-03')
mask2 = df_raw.iloc[:, 2].between('2025-10-05', '2025-10-08')
mask3 = df_raw.iloc[:, 2].between('2025-10-09', '2025-10-18')

p1 = df_raw.loc[mask1]
p2 = df_raw.loc[mask2]
p3 = df_raw.loc[mask3]
print(f"P1 n={len(p1)}, P2 n={len(p2)}, P3 n={len(p3)}")

# ============ 1. 统计检验 ============
print("\n" + "="*65)
print("统计检验：三阶段对比")
print("="*65)

for i, dim in enumerate(dim_names_en):
    col = dim_positions[i]
    s1 = p1.iloc[:, col]
    s2 = p2.iloc[:, col]
    s3 = p3.iloc[:, col]

    m1, m2, m3 = s1.mean(), s2.mean(), s3.mean()
    f_stat, p_val = stats.f_oneway(s1, s2, s3)

    t21, p21 = stats.ttest_ind(s2, s1, equal_var=False)
    t31, p31 = stats.ttest_ind(s3, s1, equal_var=False)
    t32, p32 = stats.ttest_ind(s3, s2, equal_var=False)

    n1, n2 = len(s1), len(s2)
    pooled_std = np.sqrt(((n1-1)*s1.var() + (n2-1)*s2.var()) / (n1+n2-2))
    d21 = (m2 - m1) / pooled_std

    sig = '***' if p_val<0.001 else '**' if p_val<0.01 else '*' if p_val<0.05 else 'n.s.'
    print(f"\n{dim:>8} ({dim_names_cn[i]}):")
    print(f"  均值:  P1={m1:.4f}  P2={m2:.4f}  P3={m3:.4f}")
    print(f"  ANOVA:  F={f_stat:.1f}  p={p_val:.2e}  {sig}")
    print(f"  P2-P1:  t={t21:.2f}  p={p21:.2e}  d={d21:.3f}")
    print(f"  P3-P1:  t={t31:.2f}  p={p31:.2e}")
    print(f"  P3-P2:  t={t32:.2f}  p={p32:.2e}")

# ============ 2. 可视化 ============

# ---- 2a. 三阶段柱状图 ----
fig, ax = plt.subplots(figsize=(14, 6))
x = np.arange(len(dim_names_cn))
w = 0.25

means_p1 = [p1.iloc[:, col].mean() for col in dim_positions]
means_p2 = [p2.iloc[:, col].mean() for col in dim_positions]
means_p3 = [p3.iloc[:, col].mean() for col in dim_positions]

ax.bar(x - w, means_p1, w, label='P1 周年庆', color='#4ECDC4', alpha=0.85)
ax.bar(x, means_p2, w, label='P2 冲突期', color='#FF6B6B', alpha=0.85)
ax.bar(x + w, means_p3, w, label='P3 修复期', color='#FFB347', alpha=0.85)

ax.set_ylabel('道德基础得分（余弦相似度）', fontsize=12)
ax.set_title('三阶段道德基础对比', fontsize=14, fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(dim_names_cn, fontsize=11)
ax.legend(fontsize=11)
ax.axhline(y=0.5, color='gray', linestyle='--', linewidth=0.5, alpha=0.5)
ax.set_ylim(0.38, 0.55)

# 显著性标记
for i in range(len(dim_names_en)):
    col = dim_positions[i]
    s1 = p1.iloc[:, col]
    s2 = p2.iloc[:, col]
    _, p = stats.ttest_ind(s2, s1, equal_var=False)
    top = max(means_p1[i], means_p2[i], means_p3[i])
    if p < 0.001:
        ax.text(i + w, top + 0.008, '***', ha='center', fontsize=10)
    elif p < 0.01:
        ax.text(i + w, top + 0.008, '**', ha='center', fontsize=10)
    elif p < 0.05:
        ax.text(i + w, top + 0.008, '*', ha='center', fontsize=10)

plt.tight_layout()
plt.savefig(os.path.join(output_dir, 'fig1_三阶段对比.png'), dpi=200)
plt.close()
print(f"\n已保存: fig1_三阶段对比.png")

# ---- 2b. 变化量热力图 ----
fig, ax = plt.subplots(figsize=(10, 5))
deltas = []
for i in range(len(dim_names_en)):
    col = dim_positions[i]
    m1 = p1.iloc[:, col].mean()
    m2 = p2.iloc[:, col].mean()
    m3 = p3.iloc[:, col].mean()
    deltas.append([m2 - m1, m3 - m2, m3 - m1])

delta_data = np.array(deltas)
im = ax.imshow(delta_data, cmap='RdBu_r', vmin=-0.015, vmax=0.015, aspect='auto')

ax.set_xticks(range(3))
ax.set_xticklabels(['P2-P1\n冲突冲击', 'P3-P2\n修复变化', 'P3-P1\n总体偏移'], fontsize=10)
ax.set_yticks(range(len(dim_names_cn)))
ax.set_yticklabels(dim_names_cn, fontsize=11)
ax.set_title('各道德基础维度阶段变化量', fontsize=14, fontweight='bold')

for i in range(len(dim_names_en)):
    for j in range(3):
        val = delta_data[i, j]
        color = 'white' if abs(val) > 0.008 else 'black'
        ax.text(j, i, f'{val:+.4f}', ha='center', va='center', fontsize=9, color=color)

plt.colorbar(im, label='余弦相似度变化量', shrink=0.7)
plt.tight_layout()
plt.savefig(os.path.join(output_dir, 'fig2_变化量热力图.png'), dpi=200)
plt.close()
print(f"已保存: fig2_变化量热力图.png")

# ---- 2c. 关键维度时序图 ----
max_show = min(50, len(df_daily))
dates_show = df_daily.iloc[:max_show, 0].tolist()
x_vals = list(range(max_show))

fig, axes = plt.subplots(2, 2, figsize=(16, 10))
key_dims = [('fair', 10, '公平'), ('libe', 14, '自由'), ('loya', 16, '忠诚'), ('care', 6, '关爱')]

for ax, (_, col_idx, label_cn) in zip(axes.flat, key_dims):
    values = df_daily.iloc[:max_show, col_idx].tolist()
    ax.plot(x_vals, values, color='#2C3E50', linewidth=1.5, marker='o', markersize=3)

    ax.axvspan(0, 8, alpha=0.1, color='green', label='P1 周年庆')
    ax.axvspan(10, 13, alpha=0.15, color='red', label='P2 冲突期')
    ax.axvspan(14, 23, alpha=0.1, color='orange', label='P3 修复期')

    ax.set_title(f'{label_cn} 维度每日得分', fontsize=13, fontweight='bold')
    ax.set_ylabel('日均得分', fontsize=11)
    ax.set_xticks(range(0, max_show, 5))
    ax.set_xticklabels([dates_show[i] for i in range(0, max_show, 5)], rotation=45, fontsize=8)
    ax.legend(fontsize=9, loc='lower right')

plt.suptitle('关键道德基础维度日变化趋势', fontsize=14, fontweight='bold')
plt.tight_layout()
plt.savefig(os.path.join(output_dir, 'fig3_时序图.png'), dpi=200)
plt.close()
print(f"已保存: fig3_时序图.png")

# ---- 2d. 维度相关矩阵热力图 ----
fig, ax = plt.subplots(figsize=(12, 10))
corr = df_raw.iloc[:, dim_positions].corr()
im = ax.imshow(corr.values, cmap='viridis', vmin=0.5, vmax=1.0, aspect='auto')

ax.set_xticks(range(len(dim_names_cn)))
ax.set_yticks(range(len(dim_names_cn)))
ax.set_xticklabels(dim_names_cn, fontsize=10)
ax.set_yticklabels(dim_names_cn, fontsize=10)
ax.set_title('道德基础维度相关矩阵', fontsize=14, fontweight='bold')

for i in range(len(dim_names_en)):
    for j in range(len(dim_names_en)):
        val = corr.iloc[i, j]
        color = 'white' if val > 0.85 else 'black'
        ax.text(j, i, f'{val:.3f}', ha='center', va='center', fontsize=8, color=color)

plt.colorbar(im, label='Pearson r', shrink=0.7)
plt.tight_layout()
plt.savefig(os.path.join(output_dir, 'fig4_相关矩阵.png'), dpi=200)
plt.close()
print(f"已保存: fig4_相关矩阵.png")

# ---- 2e. 评论量柱状图 ----
fig, ax = plt.subplots(figsize=(16, 5))
volumes = df_daily.iloc[:max_show, 1].tolist()

ax.bar(x_vals, volumes, color='#3498DB', alpha=0.7, width=0.8)
ax.axvspan(0, 8, alpha=0.1, color='green', label='P1 周年庆')
ax.axvspan(10, 13, alpha=0.15, color='red', label='P2 冲突期')
ax.axvspan(14, 23, alpha=0.1, color='orange', label='P3 修复期')

ax.set_title('每日评论数量变化', fontsize=14, fontweight='bold')
ax.set_ylabel('评论数/天', fontsize=12)
ax.set_xlabel('日期', fontsize=12)
ax.set_xticks(range(0, max_show, 5))
ax.set_xticklabels([dates_show[i] for i in range(0, max_show, 5)], rotation=45, fontsize=8)
ax.legend(fontsize=11)

# 标注峰值
peak_idx = int(np.argmax(volumes))
ax.annotate(f'峰值: {volumes[peak_idx]} 条\n({dates_show[peak_idx]})',
            xy=(peak_idx, volumes[peak_idx]),
            xytext=(peak_idx+5, volumes[peak_idx]*0.8),
            arrowprops=dict(arrowstyle='->', color='red'),
            fontsize=10, color='red')

plt.tight_layout()
plt.savefig(os.path.join(output_dir, 'fig5_评论量.png'), dpi=200)
plt.close()
print(f"已保存: fig5_评论量.png")

print("\n全部完成！")
