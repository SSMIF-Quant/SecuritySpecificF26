from pathlib import Path
import csv

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter


build = Path(__file__).resolve().parent
root = build.parents[2]
with (root / 'outputs/presentation/charts/model_r2_means.csv').open(newline='') as file:
    rows = list(csv.DictReader(file))
values = [float(row['mean_stock_r2']) for row in rows]
labels = [row[''] for row in rows]

plt.rcParams.update({'font.family': 'Times New Roman', 'font.size': 11})
fig, ax = plt.subplots(figsize=(6.5, 2.42))
colors = ['#58616c'] + ['#909bab'] * 7 + ['#304e70', '#597a9b']
bars = ax.bar(labels, values, color=colors, width=.66, zorder=3)
ax.bar_label(bars, labels=[f'{x:.1%}' for x in values], padding=3, fontsize=10)
ax.set_ylim(0, .79)
ax.set_yticks([0, .2, .4, .6])
ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
ax.set_ylabel('Mean stock-level R²')
ax.grid(axis='y', color='#e2e6ea', linewidth=.6, zorder=0)
ax.tick_params(length=0)
for side in ('top', 'right', 'left'):
    ax.spines[side].set_visible(False)
ax.spines['bottom'].set_color('#b1b7bd')
fig.subplots_adjust(left=.13, right=.99, bottom=.16, top=.97)
fig.savefig(build / 'mean_r2_report.png', dpi=320, facecolor='white')
