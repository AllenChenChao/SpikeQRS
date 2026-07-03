"""画 PT vs SAT vs SAT+DualThr 对比图"""
import json
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import rcParams

rcParams['font.size'] = 11
rcParams['axes.spines.top'] = False
rcParams['axes.spines.right'] = False

COLORS = {'PT': '#D95F59', 'SAT': '#4C78A8', 'SAT+DualThr': '#2F6F73'}
LABELS = {'PT': 'Pan-Tompkins', 'SAT': 'SAT (original)', 'SAT+DualThr': 'SAT+DualThr (best)'}

def plot_comparison(results, out_path):
    methods = ['PT', 'SAT', 'SAT+DualThr']
    metrics = ['se', 'pp', 'f1']
    metric_names = ['Sensitivity', 'PPV', 'F1 Score']
    datasets = list(results.keys())
    ds_names = {'mitbih': 'MIT-BIH (48 records)', 'qt': 'QT Database (81 records)'}

    fig, axes = plt.subplots(1, 3, figsize=(14, 4.5))

    for ax_idx, (metric, metric_name) in enumerate(zip(metrics, metric_names)):
        ax = axes[ax_idx]
        x = np.arange(len(datasets))
        width = 0.25

        for i, method in enumerate(methods):
            vals = [results[ds][method][metric] for ds in datasets]
            bars = ax.bar(x + i * width, vals, width, label=LABELS[method],
                         color=COLORS[method], edgecolor='white', linewidth=0.5)
            for bar, val in zip(bars, vals):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.005,
                       f'{val:.3f}', ha='center', va='bottom', fontsize=8)

        ax.set_ylabel(metric_name)
        ax.set_xticks(x + width)
        ax.set_xticklabels([ds_names[d] for d in datasets], fontsize=9)
        ax.set_ylim(0.82, 1.01)
        ax.grid(axis='y', alpha=0.3)
        if ax_idx == 0:
            ax.legend(loc='lower left', fontsize=8, framealpha=0.9)

    plt.suptitle('QRS Detection: PT vs SAT vs SAT+DualThr', fontsize=14, y=1.02)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[SAVED] {out_path}')


def plot_error(results, out_path):
    methods = ['PT', 'SAT', 'SAT+DualThr']
    datasets = list(results.keys())
    ds_names = {'mitbih': 'MIT-BIH', 'qt': 'QT Database'}

    fig, ax = plt.subplots(figsize=(6, 4))
    x = np.arange(len(datasets))
    width = 0.25

    for i, method in enumerate(methods):
        vals = [results[ds][method]['error_ms'] for ds in datasets]
        bars = ax.bar(x + i * width, vals, width, label=LABELS[method],
                     color=COLORS[method], edgecolor='white', linewidth=0.5)
        for bar, val in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                   f'{val:.1f}', ha='center', va='bottom', fontsize=9)

    ax.set_ylabel('Mean Error (ms)')
    ax.set_xticks(x + width)
    ax.set_xticklabels([ds_names[d] for d in datasets])
    ax.grid(axis='y', alpha=0.3)
    ax.legend(fontsize=8, framealpha=0.9)
    plt.title('Localization Error', fontsize=13)
    plt.tight_layout()
    plt.savefig(out_path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'[SAVED] {out_path}')


if __name__ == '__main__':
    import sys
    base = os.path.dirname(os.path.abspath(__file__))
    project = os.path.dirname(base)

    with open(os.path.join(base, 'results.json')) as f:
        results = json.load(f)

    ts = __import__('datetime').datetime.now().strftime('%Y%m%d_%H%M%S')

    out_dir = os.path.join(project, 'runs')
    os.makedirs(out_dir, exist_ok=True)

    plot_comparison(results, os.path.join(out_dir, f'benchmark_comparison_{ts}.png'))
    plot_error(results, os.path.join(out_dir, f'benchmark_error_{ts}.png'))
