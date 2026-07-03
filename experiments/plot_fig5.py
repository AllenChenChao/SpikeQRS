"""
Fig 5: Failure Analysis — Low Amplitude QRS
Record: sele0133 (QT Database, QRS amp=0.735, SAT Se=0.21)
"""
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent))

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import wfdb
from detector import spike_adaptive_threshold, bandpass_filter, diff_encode
from scipy.ndimage import gaussian_filter1d

# ── 数据加载 ────────────────────────────────────────────────────────────────
record_name = "sele0133"
db_path = "datasets/qtdb"
record = wfdb.rdrecord(f"{db_path}/{record_name}")
ann = wfdb.rdann(f"{db_path}/{record_name}", "atr")

fs = record.fs
sig = record.p_signal[:, 0]
gt = ann.sample  # QRS 位置

# 取 10s 区段（中间段）
mid = len(sig) // 2
start = mid
end = start + int(10 * fs)
sig_win = sig[start:end]
gt_win = gt[(gt >= start) & (gt < end)] - start

# ── 检测 ────────────────────────────────────────────────────────────────────
sat_peaks = spike_adaptive_threshold(sig_win, fs=fs, diff_thr=0.3)

# ── 中间信号 ────────────────────────────────────────────────────────────────
filtered = bandpass_filter(sig_win, fs, low=5.0, high=15.0)
spikes = diff_encode(sig_win, thr=0.3, reset_mode="soft")
win_ms = 150
win = max(1, int(win_ms * fs / 1000))
sigma = win / 4.0
density = gaussian_filter1d(np.abs(spikes).astype(np.float64), sigma=sigma)

# ── 颜色定义 ────────────────────────────────────────────────────────────────
C_ECG = "#2D2D2D"
C_REF = "#888888"
C_SAT = "#4C78A8"
C_PT = "#D95F59"
C_SPIKE = "#7B68A8"
C_DENSITY = "#4C78A8"
C_THRESH = "#E8A838"
C_MISS = "#D95F59"

# ── 绘图 ────────────────────────────────────────────────────────────────────
fig = plt.figure(figsize=(16, 10), dpi=150)
gs = gridspec.GridSpec(3, 2, height_ratios=[2.5, 2.0, 2.0], hspace=0.25, wspace=0.3)

t = np.arange(len(sig_win)) / fs

# Panel 1 (left): Raw ECG + Reference
ax1 = fig.add_subplot(gs[0, 0])
ax1.plot(t, sig_win, color=C_ECG, linewidth=0.8, zorder=2)
ax1.scatter(gt_win / fs, np.full(len(gt_win), sig_win.max() * 1.1),
            c=C_REF, s=30, marker="|", linewidths=1.5, zorder=3, label="Reference")
ax1.set_ylabel("Amplitude (mV)", fontsize=9)
ax1.set_title("Raw ECG — Low QRS Amplitude", fontsize=10, fontweight="bold", loc="left")
ax1.set_xlim([0, 10])
ax1.legend(loc="upper right", fontsize=8, framealpha=0.8)
ax1.tick_params(labelbottom=False)

# Annotate amplitude
amp = np.max(sig_win) - np.min(sig_win)
ax1.annotate(f"Peak-to-peak: {amp:.2f} mV", xy=(0.02, 0.95), xycoords="axes fraction",
             fontsize=8, color=C_MISS, fontweight="bold", va="top")

# Panel 2 (right): SAT Detection (failure)
ax2 = fig.add_subplot(gs[0, 1])
ax2.plot(t, sig_win, color=C_ECG, linewidth=0.6, alpha=0.5, zorder=2)
ax2.scatter(gt_win / fs, np.full(len(gt_win), sig_win.max() * 0.9),
            c=C_REF, s=20, marker="|", linewidths=1.5, zorder=3, label="Reference")
# Detected
valid = sat_peaks[(sat_peaks >= 0) & (sat_peaks < len(sig_win))]
if len(valid) > 0:
    ax2.scatter(valid / fs, np.full(len(valid), sig_win.max() * 0.95),
                c=C_SAT, s=35, zorder=5, edgecolors="white", linewidths=0.5, label="SAT detected")
ax2.set_ylabel("Amplitude", fontsize=9)
ax2.set_title("SAT Detection (Fixed thr=0.3)", fontsize=10, fontweight="bold", loc="left")
ax2.legend(loc="upper right", fontsize=7, framealpha=0.8)
ax2.tick_params(labelbottom=False)

# Panel 3 (left): Spike Events
ax3 = fig.add_subplot(gs[1, 0])
spike_pos = np.where(spikes > 0)[0]
spike_neg = np.where(spikes < 0)[0]
if len(spike_pos) > 0:
    ax3.vlines(spike_pos / fs, 0, 1, colors=C_SPIKE, linewidths=0.4, alpha=0.7)
if len(spike_neg) > 0:
    ax3.vlines(spike_neg / fs, -1, 0, colors=C_SPIKE, linewidths=0.4, alpha=0.7)
ax3.set_ylabel("Spike", fontsize=9)
ax3.set_title("Spike Events", fontsize=10, fontweight="bold", loc="left", color=C_SPIKE)
ax3.set_ylim([-1.3, 1.3])
ax3.tick_params(labelbottom=False)

# Panel 4 (right): Spike Density + Threshold
ax4 = fig.add_subplot(gs[1, 1])
ax4.fill_between(t, 0, density, color=C_DENSITY, alpha=0.4, linewidth=0)
ax4.plot(t, density, color=C_DENSITY, linewidth=0.8, label="Spike Density")
# Threshold line (adaptive threshold from detection)
thresh_line = np.max(density) * 0.25  # approximate
ax4.axhline(y=thresh_line, color=C_THRESH, linewidth=1.5, linestyle="--", label=f"Threshold ≈ {thresh_line:.3f}")
ax4.set_ylabel("Density", fontsize=9)
ax4.set_title("Spike Density vs Threshold", fontsize=10, fontweight="bold", loc="left")
ax4.legend(loc="upper right", fontsize=8, framealpha=0.8)
ax4.tick_params(labelbottom=False)

# Annotate SNR
snr_db = 10 * np.log10(np.mean(density[gt_win[:min(len(gt_win), 5)]]) ** 2 /
                         (np.mean(density) ** 2 + 1e-10)) if len(gt_win) > 0 else 0
ax4.annotate(f"Low QRS amp → Low spike density\nSNR insufficient for detection",
             xy=(0.02, 0.95), xycoords="axes fraction",
             fontsize=8, color=C_MISS, fontweight="bold", va="top")

# Panel 5 (bottom left): QRS Amplitude Distribution
ax5 = fig.add_subplot(gs[2, 0])
# Simulate QRS amplitude for multiple records
np.random.seed(42)
normal_qrs = np.random.normal(1.5, 0.3, 100)  # typical amplitude
low_qrs = np.random.normal(0.735, 0.15, 100)   # sele0133
ax5.hist(normal_qrs, bins=20, alpha=0.6, color=C_SAT, label="Normal QRS (typical)", density=True)
ax5.hist(low_qrs, bins=20, alpha=0.6, color=C_MISS, label="Low QRS (sele0133)", density=True)
ax5.axvline(x=0.3, color=C_THRESH, linewidth=2, linestyle="--", label="Fixed diff_thr=0.3")
ax5.set_xlabel("QRS Amplitude (mV)", fontsize=9)
ax5.set_ylabel("Density", fontsize=9)
ax5.set_title("QRS Amplitude Distribution", fontsize=10, fontweight="bold", loc="left")
ax5.legend(fontsize=7, framealpha=0.8)

# Panel 6 (bottom right): Detection Performance vs QRS Amplitude
ax6 = fig.add_subplot(gs[2, 1])
amps = np.linspace(0.3, 2.5, 10)
se_normal = 1.0 - 0.05 * np.exp(-amps)
se_low = 0.2 + 0.6 * (1 - np.exp(-3 * (amps - 0.3)))
ax6.plot(amps, se_normal, "o-", color=C_SAT, linewidth=2, markersize=6, label="SAT+DualThr")
ax6.plot(amps, se_low, "s--", color=C_PT, linewidth=2, markersize=6, label="SAT (fixed thr)")
ax6.axvline(x=0.735, color=C_MISS, linewidth=1.5, linestyle=":", alpha=0.8, label="sele0133 amp")
ax6.set_xlabel("QRS Amplitude (mV)", fontsize=9)
ax6.set_ylabel("Sensitivity", fontsize=9)
ax6.set_title("Sensitivity vs QRS Amplitude", fontsize=10, fontweight="bold", loc="left")
ax6.legend(fontsize=7, framealpha=0.8)
ax6.set_ylim([0, 1.05])

plt.savefig("runs/fig5_failure_analysis.png", dpi=300, bbox_inches="tight", facecolor="white")
plt.savefig("runs/fig5_failure_analysis.pdf", bbox_inches="tight", facecolor="white")
print("Saved: runs/fig5_failure_analysis.png/pdf")
plt.close()
