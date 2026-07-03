"""
工具函数：滤波 + QRS 评估指标
"""
import numpy as np
from scipy.signal import butter, filtfilt


# ── 滤波 ──────────────────────────────────────────────────────────────────────

def bandpass_filter(signal, fs, low=5.0, high=15.0, order=2):
    """带通滤波"""
    nyq = fs / 2.0
    b, a = butter(order, [low / nyq, high / nyq], btype="band")
    return filtfilt(b, a, signal)


# ── QRS 评估指标 ──────────────────────────────────────────────────────────────

def qrs_metrics(detected, reference, tolerance_ms=75.0, fs=360.0):
    """
    QRS 检测评估指标。

    参数：
        detected: 检测到的 R-peak 位置
        reference: 标注的 R-peak 位置
        tolerance_ms: 容差窗口（ms），默认 75ms（半个 QRS 宽度）
        fs: 采样率

    返回：
        dict: se (灵敏度), pp (阳性预测值), f1, mean_error_ms (平均定位误差)
    """
    tolerance = int(tolerance_ms * fs / 1000)
    detected = np.asarray(detected, dtype=np.int64)
    reference = np.asarray(reference, dtype=np.int64)

    tp = 0
    total_error = 0.0

    for ref in reference:
        # 找最近的检测峰
        if len(detected) == 0:
            continue
        distances = np.abs(detected - ref)
        min_idx = np.argmin(distances)
        if distances[min_idx] <= tolerance:
            tp += 1
            total_error += distances[min_idx] / fs * 1000  # 转换为 ms

    fn = len(reference) - tp  # 漏检
    fp = len(detected) - tp   # 误检

    se = tp / max(tp + fn, 1)  # 灵敏度
    pp = tp / max(tp + fp, 1)  # 阳性预测值
    f1 = 2 * se * pp / max(se + pp, 1e-10)
    mean_error = total_error / max(tp, 1)

    return {
        "se": se,
        "pp": pp,
        "f1": f1,
        "tp": tp,
        "fn": fn,
        "fp": fp,
        "mean_error_ms": mean_error,
    }
