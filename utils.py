"""
工具函数：滤波 + QRS 评估指标
"""
import os
import numpy as np
from scipy.signal import butter, filtfilt
from pathlib import Path

try:
    import wfdb
    HAS_WFDB = True
except ImportError:
    HAS_WFDB = False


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


# ── 数据加载函数 ──────────────────────────────────────────────────────────────

# 标准 WFDB 心跳标注符号
BEAT_SYMBOLS = {
    "N", "L", "R", "B", "A", "a", "J", "S", "V", "r", "F",
    "e", "j", "n", "E", "/", "f", "Q", "?",
}


def load_afdb_beat_annotations(record_path, use_corrected=True):
    """
    加载 MITAFDB 标注。

    参数：
        record_path: 记录路径（不含扩展名），如 datasets/afdb/04015
        use_corrected: 是否优先使用 .qrsc（手工校正）

    返回：R-peak 位置索引数组
    """
    if not HAS_WFDB:
        raise ImportError("wfdb 未安装")

    path = Path(record_path)
    if use_corrected and path.parent.exists():
        qrsc = path.parent / f"{path.name}.qrsc"
        if qrsc.exists():
            ann = wfdb.rdann(str(path), extension="qrsc")
            return ann.sample

    ann = wfdb.rdann(str(path), extension="qrs")
    return ann.sample


def load_cpsc2021_annotations(record_path):
    """
    加载 CPSC2021 标注。

    参数：
        record_path: 记录路径（不含扩展名）

    返回：R-peak 位置索引数组（仅心跳标注）
    """
    if not HAS_WFDB:
        raise ImportError("wfdb 未安装")

    ann = wfdb.rdann(str(record_path), "atr")
    beat_mask = np.isin(ann.symbol, list(BEAT_SYMBOLS))
    return ann.sample[beat_mask]


def load_afdb_record(data_dir, record_id, max_samples=None):
    """
    加载 MITAFDB 记录。

    参数：
        data_dir: 数据目录
        record_id: 记录 ID（如 '04015'）
        max_samples: 最大采样点数（None=全部）

    返回：(signal, reference, fs)
    """
    if not HAS_WFDB:
        return None, None, None

    path = os.path.join(data_dir, record_id)
    record = wfdb.rdrecord(path, sampto=max_samples)
    fs = record.fs
    signal = record.p_signal[:, 0]
    reference = load_afdb_beat_annotations(path, use_corrected=True)
    if max_samples is not None:
        reference = reference[reference < max_samples]
    return signal, reference, fs


def load_cpsc2021_record(data_dir, record_id, max_samples=None):
    """
    加载 CPSC2021 记录。

    参数：
        data_dir: 数据目录
        record_id: 记录 ID（如 'data_101_1'）
        max_samples: 最大采样点数（None=全部）

    返回：(signal, reference, fs)
    """
    if not HAS_WFDB:
        return None, None, None

    path = os.path.join(data_dir, record_id)
    record = wfdb.rdrecord(path, sampto=max_samples)
    fs = record.fs
    signal = record.p_signal[:, 0]
    reference = load_cpsc2021_annotations(path)
    if max_samples is not None:
        reference = reference[reference < max_samples]
    return signal, reference, fs
