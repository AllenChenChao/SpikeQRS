"""
QRS 检测算法：Pan-Tompkins 基线 + Spike-Adaptive Threshold (SAT)
"""
import numpy as np
from scipy.signal import butter, filtfilt, iirnotch
from scipy.ndimage import gaussian_filter1d


# ── 带通滤波 ──────────────────────────────────────────────────────────────────

def bandpass_filter(signal, fs, low=5.0, high=15.0, order=2):
    """带通滤波（Pan-Tompkins 5-15Hz）"""
    nyq = fs / 2.0
    b, a = butter(order, [low / nyq, high / nyq], btype="band")
    return filtfilt(b, a, signal)


def notch_filter(signal, fs, freq=50.0, Q=30.0):
    """工频陷波（可选）"""
    b, a = iirnotch(freq, Q, fs)
    return filtfilt(b, a, signal)


# ── Pan-Tompkins ──────────────────────────────────────────────────────────────

def pan_tompkins(signal, fs=360.0):
    """
    Pan-Tompkins QRS 检测。

    流程：带通 → 微分 → 平方 → 移动窗口积分 → 自适应阈值

    返回：R-peak 位置索引数组
    """
    filtered = bandpass_filter(signal, fs, low=5.0, high=15.0)
    diff = np.diff(filtered, prepend=filtered[0])
    squared = diff ** 2
    win = int(0.150 * fs)
    kernel = np.ones(win) / win
    mwi = np.convolve(squared, kernel, mode="same")
    peaks = _adaptive_threshold_detect(mwi, fs)
    return peaks


def _adaptive_threshold_detect(signal, fs, init_ratio=0.25, spk_decay=0.125, npk_decay=0.125, min_rr_ms=200):
    """
    自适应阈值检测（Pan-Tompkins 风格）。
    """
    N = len(signal)
    spk = np.max(signal) * init_ratio
    npk = np.mean(signal) * 0.5
    threshold = npk + 0.25 * (spk - npk)

    peaks = []
    min_rr = int(min_rr_ms * fs / 1000)
    last_peak = -min_rr

    for i in range(1, N - 1):
        if signal[i] > signal[i - 1] and signal[i] > signal[i + 1]:
            if signal[i] > threshold and (i - last_peak) >= min_rr:
                peaks.append(i)
                spk = (1 - spk_decay) * spk + spk_decay * signal[i]
                last_peak = i
            else:
                npk = (1 - npk_decay) * npk + npk_decay * signal[i]
            threshold = npk + 0.25 * (spk - npk)

    return np.array(peaks, dtype=np.int64)


# ── Spike-Adaptive Threshold (SAT) ────────────────────────────────────────────

def spike_adaptive_threshold(signal, fs=360.0, diff_thr=0.3, reset_mode="soft",
                              alpha=0.25, win_ms=150, spk_decay=0.125, npk_decay=0.125,
                              min_rr_ms=200):
    """
    基于 Spike 机制的 QRS 检测。

    流程：差分编码 → 高斯脉冲密度 → 自适应阈值决策

    参数：
        signal: 原始 ECG 信号
        fs: 采样率
        diff_thr: 差分编码阈值
        reset_mode: "soft" 或 "full"
        alpha: 自适应阈值系数
        win_ms: 脉冲密度统计窗口（ms）
        spk_decay: 信号峰更新系数
        npk_decay: 噪声峰更新系数
        min_rr_ms: 最小 RR 间期（ms）

    返回：R-peak 位置索引数组
    """
    spikes = _diff_encode(signal, thr=diff_thr, reset_mode=reset_mode)

    # 高斯脉冲密度（避免矩形窗口的平坦平台问题）
    win = max(1, int(win_ms * fs / 1000))
    sigma = win / 4.0  # 高斯标准差
    density = gaussian_filter1d(np.abs(spikes).astype(np.float64), sigma=sigma)

    peaks = _adaptive_threshold_detect(density, fs,
                                        init_ratio=0.25,
                                        spk_decay=spk_decay,
                                        npk_decay=npk_decay,
                                        min_rr_ms=min_rr_ms)

    return peaks


def _diff_encode(x, thr=0.3, reset_mode="soft"):
    """
    差分编码（简化版，来自 AutoSpike）。
    返回脉冲序列：{-1, 0, +1}
    """
    x = np.asarray(x, dtype=np.float64).reshape(-1)
    T = len(x)
    spikes = np.zeros(T, dtype=np.int8)
    acc = 0.0

    for t in range(1, T):
        acc += x[t] - x[t - 1]
        if acc >= thr:
            spikes[t] = 1
            if reset_mode == "full":
                acc = 0.0
            else:
                acc -= thr
        elif acc <= -thr:
            spikes[t] = -1
            if reset_mode == "full":
                acc = 0.0
            else:
                acc += thr

    return spikes


def _spike_density(spikes_abs, win):
    """
    计算脉冲密度：滑动窗口内脉冲数 / 窗口长度。
    """
    kernel = np.ones(win, dtype=np.float64) / win
    return np.convolve(spikes_abs.astype(np.float64), kernel, mode="same")


# ── 工具函数 ──────────────────────────────────────────────────────────────────

def diff_encode(signal, thr=0.3, reset_mode="soft"):
    """公开接口：差分编码"""
    return _diff_encode(signal, thr=thr, reset_mode=reset_mode)


def diff_decode(spikes, init, thr=0.3):
    """公开接口：差分解码"""
    spikes = np.asarray(spikes, dtype=np.float64)
    return init + np.cumsum(spikes * thr)
