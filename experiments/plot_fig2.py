"""
Fig 2: Detection Example — PT fails, SAT+DualThr succeeds
Record: MIT-BIH 114 (PT Se=0.01, SAT Se=1.00)
"""
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent))

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import wfdb
from detector import pan_tompkins, sat_dual_thr, bandpass_filter, diff_encode
from scipy.ndimage import gaussian_filter1d

# ── 数据加载 ────────────────────────────────────────────────────────────────
record_name = "114"
db_path = "datasets/mit-bih-arrhythmia-database-1.0.0"
record = wfdb.rdrecord(f"{db_path}/{record_name}")
ann = wfdb.rdann(f"{db_path}/{record_name}", "atr")

# 取 lead II，360 Hz
fs = record.fs
sig = record.p_signal[:, 0]
gt = ann.sample[ann.symbol == "N"]

# 取 10s 区段（record 114 全长）
start = 0
end = int(10 * fs)
sig_win = sig[start:end]
gt_win = gt[(gt >= start) & (gt < end)] - start

# ── 检测 ────────────────────────────────────────────────────────────────────
pt_peaks = pan_tompkins(sig_win, fs=fs)
sat_peaks = sat_dual_thr(sig_win, fs=fs, low_thr=0.15, high_thr=0.45)

# ── 中间信号 ────────────────────────────────────────────────────────────────
# 带通滤波
filtered = bandpass_filter(sig_win, fs, low=5.0, high=15.0)
# 差分编码 (SAT low thr)
spikes = diff_encode(sig_win, thr=0.15, reset_mode="soft")
# 脉冲密度
win_ms = 150
win = max(1, int(win_ms * fs / 1000))
sigma = win / 4.0
density = gaussian_filter1d(np.abs(spikes).astype(np.float64), sigma=sigma)

# ── 颜色定义 ────────────────────────────────────────────────────────────────
C_ECG = "#2D2D2D"
C_REF = "#888888"
C_PT = "#D95F59"
C_SAT = "#4C78A8"
C_SPIKE = "#7B68A8"
C_DENSITY = "#4C78A8"
C_THRESH = "#E8A838"

# ── 绘图 ────────────────────────────────────────────────────────────────────
fig = plt.figure(figsize=(16, 10), dpi=150)
gs = gridspec.GridSpec(5, 1, height_ratios=[2.5, 2.0, 2.0, 1.5, 1.8], hspace=0.12)

t = np.arange(len(sig_win)) / fs

def mark_beats(ax, peaks, y_pos, color, size=24, label=None, marker="o"):
    """标记检测到的 beat"""
    valid = peaks[(peaks >= 0) & (peaks < len(sig_win))]
    if len(valid) > 0:
        ax.scatter(valid / fs, np.full(len(valid), y_pos),
                   c=color, s=size, zorder=5, edgecolors="white", linewidths=0.5,
                   label=label, marker=marker)

# Panel 1: Raw ECG + Reference
ax1 = fig.add_subplot(gs[0])
ax1.plot(t, sig_win, color=C_ECG, linewidth=0.8, zorder=2)
ax1.scatter(gt_win / fs, np.full(len(gt_win), sig_win.max() * 1.15),
            c=C_REF, s=30, marker="|", linewidths=1.5, zorder=3, label="Reference")
ax1.set_ylabel("Amplitude (mV)", fontsize=9)
ax1.set_title("Raw ECG + Reference", fontsize=10, fontweight="bold", loc="left")
ax1.set_xlim([0, 10])
ax1.legend(loc="upper right", fontsize=8, framealpha=0.8)
ax1.tick_params(labelbottom=False)

# Panel 2: Pan-Tompkins Detection
ax2 = fig.add_subplot(gs[1], sharex=ax1)
ax2.plot(t, sig_win, color=C_ECG, linewidth=0.6, alpha=0.5, zorder=2)
# Reference
ax2.scatter(gt_win / fs, np.full(len(gt_win), sig_win.max() * 0.9),
            c=C_REF, s=20, marker="|", linewidths=1.5, zorder=3, label="Reference")
# PT detection
mark_beats(ax2, pt_peaks, sig_win.max() * 0.95, C_PT, size=35, label="PT detected", marker="o")
# Missed beats (reference not matched)
from utils import qrs_metrics
pt_m = qrs_metrics(pt_peaks, gt_win, tolerance_ms=75, fs=fs)
missed = []
fn = pt_m["fn"]
if fn > 0:
    matched_gt = set()
    for p in pt_peaks:
        dists = np.abs(gt_win - p)
        if len(dists) > 0 and np.min(dists) <= int(75 * fs / 1000):
            matched_gt.add(np.argmin(dists))
    missed_idx = [i for i in range(len(gt_win)) if i not in matched_gt]
    missed = missed_idx
if len(missed) > 0:
    ax2.scatter(gt_win[missed] / fs, np.full(len(missed), sig_win.max() * 0.95),
                c=C_PT, s=60, facecolors="none", edgecolors=C_PT, linewidths=1.5, zorder=6, label="Missed")
ax2.set_ylabel("Amplitude", fontsize=9)
ax2.set_title(f"Pan-Tompkins  (Se={pt_m['se']:.2f})", fontsize=10, fontweight="bold", loc="left", color=C_PT)
ax2.legend(loc="upper right", fontsize=7, framealpha=0.8)
ax2.tick_params(labelbottom=False)

# Panel 3: SAT+DualThr Detection
ax3 = fig.add_subplot(gs[2], sharex=ax1)
ax3.plot(t, sig_win, color=C_ECG, linewidth=0.6, alpha=0.5, zorder=2)
ax3.scatter(gt_win / fs, np.full(len(gt_win), sig_win.max() * 0.9),
            c=C_REF, s=20, marker="|", linewidths=1.5, zorder=3, label="Reference")
mark_beats(ax3, sat_peaks, sig_win.max() * 0.95, C_SAT, size=35, label="SAT+DualThr detected")
sat_m = qrs_metrics(sat_peaks, gt_win, tolerance_ms=75, fs=fs)
ax3.set_ylabel("Amplitude", fontsize=9)
ax3.set_title(f"SAT+DualThr  (Se={sat_m['se']:.2f})", fontsize=10, fontweight="bold", loc="left", color=C_SAT)
ax3.legend(loc="upper right", fontsize=7, framealpha=0.8)
ax3.tick_params(labelbottom=False)

# Panel 4: Spike Events
ax4 = fig.add_subplot(gs[3], sharex=ax1)
spike_pos = np.where(spikes > 0)[0]
spike_neg = np.where(spikes < 0)[0]
if len(spike_pos) > 0:
    ax4.vlines(spike_pos / fs, 0, 1, colors=C_SPIKE, linewidths=0.3, alpha=0.7)
if len(spike_neg) > 0:
    ax4.vlines(spike_neg / fs, -1, 0, colors=C_SPIKE, linewidths=0.3, alpha=0.7)
ax4.set_ylabel("Spike", fontsize=9)
ax4.set_title("Spike Events (+1 / -1)", fontsize=10, fontweight="bold", loc="left", color=C_SPIKE)
ax4.set_ylim([-1.3, 1.3])
ax4.tick_params(labelbottom=False)

# Panel 5: Spike Density + Threshold
ax5 = fig.add_subplot(gs[4], sharex=ax1)
ax5.fill_between(t, 0, density, color=C_DENSITY, alpha=0.4, linewidth=0)
ax5.plot(t, density, color=C_DENSITY, linewidth=0.8)
ax5.set_ylabel("Density", fontsize=9)
ax5.set_xlabel("Time (s)", fontsize=9)
ax5.set_title("Spike Density + Detection Threshold", fontsize=10, fontweight="bold", loc="left", color=C_DENSITY)
ax5.set_xlim([0, 10])

plt.savefig("runs/fig2_detection_example.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.savefig("runs/fig2_detection_example.pdf", bbox_inches="tight", facecolor="white")
print("Saved: runs/fig2_detection_example.png/pdf")
plt.close()
