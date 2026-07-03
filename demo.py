"""
SpikeQRS Demo — 加载 MIT-BIH 数据 → 检测 → 评估 → 画图

用法：
    python demo.py --data-dir datasets/mit-bih-arrhythmia-database-1.0.0 --max-records 1 --plot
"""
import argparse
import os
import numpy as np

from detector import pan_tompkins, spike_adaptive_threshold
from utils import qrs_metrics

try:
    import wfdb
    HAS_WFDB = True
except ImportError:
    HAS_WFDB = False
    print("[WARNING] wfdb 未安装，将使用合成数据")


def load_mit_bih_record(data_dir, record_id, max_samples=None):
    if not HAS_WFDB:
        return None, None, None
    record_path = os.path.join(data_dir, record_id)
    record = wfdb.rdrecord(record_path, sampto=max_samples)
    fs = record.fs
    signal = record.p_signal[:, 0]
    ann = wfdb.rdann(record_path, 'atr', sampto=max_samples)
    beat_mask = np.array([s != '+' for s in ann.symbol])
    reference = ann.sample[beat_mask]
    return signal, reference, fs


def evaluate_detector(name, detect_fn, signal, reference, fs):
    detected = detect_fn(signal, fs=fs)
    metrics = qrs_metrics(detected, reference, tolerance_ms=75.0, fs=fs)
    print(f"\n{'='*50}")
    print(f"  {name}")
    print(f"{'='*50}")
    print(f"  Se     = {metrics['se']:.4f}  ({metrics['tp']}/{metrics['tp']+metrics['fn']})")
    print(f"  PP     = {metrics['pp']:.4f}  ({metrics['tp']}/{metrics['tp']+metrics['fp']})")
    print(f"  F1     = {metrics['f1']:.4f}")
    print(f"  Error  = {metrics['mean_error_ms']:.1f} ms")
    print(f"  Detected / Reference = {len(detected)} / {len(reference)}")
    return metrics


def plot_results(t, signal, pt_peaks, sat_peaks, spikes, reference, fs, record_id):
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        print("[SKIP] matplotlib 未安装，跳过画图")
        return

    fig, axes = plt.subplots(5, 1, figsize=(14, 10), sharex=True)

    axes[0].plot(t, signal, color="#555", lw=0.8)
    axes[0].scatter(t[reference], signal[reference], color="#2F6F73", s=30, zorder=5, marker="x", label="Reference")
    axes[0].set_ylabel("Raw ECG")
    axes[0].set_title(f"SpikeQRS — Record {record_id}")
    axes[0].legend(loc="upper right")

    axes[1].plot(t, signal, color="#555", lw=0.8, alpha=0.5)
    axes[1].scatter(t[pt_peaks], signal[pt_peaks], color="#D95F59", s=20, zorder=5, label="PT detected")
    axes[1].set_ylabel("Pan-Tompkins")
    axes[1].legend(loc="upper right")

    axes[2].plot(t, signal, color="#555", lw=0.8, alpha=0.5)
    axes[2].scatter(t[sat_peaks], signal[sat_peaks], color="#4C78A8", s=20, zorder=5, label="SAT detected")
    axes[2].set_ylabel("SAT")
    axes[2].legend(loc="upper right")

    pos_mask = spikes > 0
    neg_mask = spikes < 0
    axes[3].vlines(t[pos_mask], 0, 1, color="#D95F59", lw=0.8, alpha=0.8, label="+ event")
    axes[3].vlines(t[neg_mask], 0, -1, color="#4C78A8", lw=0.8, alpha=0.8, label="- event")
    axes[3].axhline(0, color="#C9C9C9", lw=0.5)
    axes[3].set_ylabel("Spikes")
    axes[3].set_ylim(-1.5, 1.5)
    axes[3].legend(loc="upper right")

    win = int(0.150 * fs)
    density = np.convolve(np.abs(spikes).astype(np.float64), np.ones(win)/win, mode="same")
    axes[4].plot(t, density, color="#2F6F73", lw=1.0)
    axes[4].set_ylabel("Spike density")
    axes[4].set_xlabel("Time (s)")

    for ax in axes:
        ax.grid(True, alpha=0.3)

    plt.tight_layout()
    outpath = f"runs/demo_{record_id}.png"
    plt.savefig(outpath, dpi=150, bbox_inches="tight")
    print(f"\n[SAVED] {outpath}")
    plt.close()


def main():
    parser = argparse.ArgumentParser(description="SpikeQRS Demo")
    parser.add_argument("--data-dir", type=str, default="datasets/mit-bih-arrhythmia-database-1.0.0")
    parser.add_argument("--max-records", type=int, default=1)
    parser.add_argument("--max-samples", type=int, default=3600)
    parser.add_argument("--diff-thr", type=float, default=0.3)
    parser.add_argument("--plot", action="store_true")
    args = parser.parse_args()

    data_dir = args.data_dir

    if not os.path.exists(data_dir) or not HAS_WFDB:
        print("[INFO] 使用合成数据演示...")
        _run_demo_with_synthetic(args.diff_thr)
        return

    records = sorted(set(f.split(".")[0] for f in os.listdir(data_dir) if f.endswith(".dat")))
    if not records:
        print(f"[WARNING] 未找到 .dat 文件: {data_dir}")
        _run_demo_with_synthetic(args.diff_thr)
        return

    print(f"找到 {len(records)} 条记录，评估前 {args.max_records} 条")
    print(f"每条记录最多 {args.max_samples} 采样点 ({args.max_samples/360:.1f} 秒)")

    all_metrics = {"pt": [], "sat": []}

    for record_id in records[:args.max_records]:
        print(f"\n--- 记录: {record_id} ---")
        signal, reference, fs = load_mit_bih_record(data_dir, record_id, args.max_samples)
        if signal is None:
            print(f"  [SKIP] 加载失败")
            continue

        print(f"  信号长度: {len(signal)} ({len(signal)/fs:.1f} 秒)")
        print(f"  标注数量: {len(reference)}")

        pt_metrics = evaluate_detector(
            "Pan-Tompkins",
            lambda sig, fs: pan_tompkins(sig, fs=fs),
            signal, reference, fs
        )

        sat_metrics = evaluate_detector(
            "Spike-Adaptive Threshold (SAT)",
            lambda sig, fs: spike_adaptive_threshold(sig, fs=fs, diff_thr=args.diff_thr),
            signal, reference, fs
        )

        all_metrics["pt"].append(pt_metrics)
        all_metrics["sat"].append(sat_metrics)

        if args.plot:
            t = np.arange(len(signal)) / fs
            pt_peaks = pan_tompkins(signal, fs=fs)
            sat_peaks = spike_adaptive_threshold(signal, fs=fs, diff_thr=args.diff_thr)
            from detector import diff_encode
            spikes = diff_encode(signal, thr=args.diff_thr)
            plot_results(t, signal, pt_peaks, sat_peaks, spikes, reference, fs, record_id)

    _print_summary(all_metrics)


def _run_demo_with_synthetic(diff_thr=0.3):
    print("\n" + "="*60)
    print("  合成数据 Demo")
    print("="*60)
    fs = 360.0
    t = np.arange(0, 10, 1/fs)
    signal = np.sin(2 * np.pi * 1.2 * t) * 0.3
    rr_interval = int(0.8 * fs)
    for i in range(0, len(signal), rr_interval):
        if i + 20 < len(signal):
            signal[i:i+20] += np.exp(-0.5 * np.arange(20) / 3) * 1.5
    signal += np.random.randn(len(signal)) * 0.1
    reference = np.arange(0, len(signal), rr_interval)

    evaluate_detector("Pan-Tompkins", lambda sig, fs: pan_tompkins(sig, fs=fs), signal, reference, fs)
    evaluate_detector("Spike-Adaptive Threshold (SAT)", lambda sig, fs: spike_adaptive_threshold(sig, fs=fs, diff_thr=diff_thr), signal, reference, fs)


def _print_summary(all_metrics):
    print("\n" + "="*60)
    print("  汇总结果")
    print("="*60)
    for name, metrics_list in all_metrics.items():
        if not metrics_list:
            continue
        se_mean = np.mean([m["se"] for m in metrics_list])
        pp_mean = np.mean([m["pp"] for m in metrics_list])
        f1_mean = np.mean([m["f1"] for m in metrics_list])
        err_mean = np.mean([m["mean_error_ms"] for m in metrics_list])
        print(f"\n  {name}:")
        print(f"    Se    = {se_mean:.4f}")
        print(f"    PP    = {pp_mean:.4f}")
        print(f"    F1    = {f1_mean:.4f}")
        print(f"    Error = {err_mean:.1f} ms")


if __name__ == "__main__":
    main()
