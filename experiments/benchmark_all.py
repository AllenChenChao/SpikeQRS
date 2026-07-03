"""
Benchmark: SAT 原始 vs 三个改进方案
在 MIT-BIH (48条) 和 QT Database (105条) 上对比
"""
import os
import sys
import numpy as np
import wfdb
import json
from collections import defaultdict

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from detector import (
    pan_tompkins, spike_adaptive_threshold,
    sat_normalized, sat_adaptive_thr, sat_dual_thr,
)
from utils import qrs_metrics


def load_mit_bih(data_dir, max_samples=36000):
    records = sorted(set(f.split('.')[0] for f in os.listdir(data_dir) if f.endswith('.dat')))
    dataset = []
    for rec_id in records:
        try:
            path = os.path.join(data_dir, rec_id)
            record = wfdb.rdrecord(path, sampto=max_samples)
            signal = record.p_signal[:, 0]
            fs = record.fs
            ann = wfdb.rdann(path, 'atr', sampto=max_samples)
            beat_mask = np.array([s != '+' for s in ann.symbol])
            reference = ann.sample[beat_mask]
            if len(reference) >= 10:
                dataset.append((rec_id, signal, reference, fs))
        except Exception as e:
            pass
    return dataset


def load_qt(data_dir):
    records = sorted(set(f.split('.')[0] for f in os.listdir(data_dir) if f.endswith('.dat')))
    dataset = []
    for rec_id in records:
        try:
            path = os.path.join(data_dir, rec_id)
            record = wfdb.rdrecord(path)
            signal = record.p_signal[:, 0]
            fs = record.fs
            ann = wfdb.rdann(path, 'atr')
            reference = ann.sample
            if len(reference) >= 10:
                dataset.append((rec_id, signal, reference, fs))
        except Exception as e:
            pass
    return dataset


def run_benchmark(dataset, detectors):
    results = defaultdict(list)
    for rec_id, signal, reference, fs in dataset:
        for name, fn in detectors.items():
            try:
                peaks = fn(signal, fs=fs)
                m = qrs_metrics(peaks, reference, tolerance_ms=75.0, fs=fs)
                results[name].append(m)
            except Exception as e:
                pass
    return results


def summarize(results):
    summary = {}
    for name, mlist in results.items():
        if not mlist:
            continue
        summary[name] = {
            'n': len(mlist),
            'se': float(np.mean([m['se'] for m in mlist])),
            'pp': float(np.mean([m['pp'] for m in mlist])),
            'f1': float(np.mean([m['f1'] for m in mlist])),
            'error_ms': float(np.mean([m['mean_error_ms'] for m in mlist])),
        }
    return summary


def print_table(title, summary):
    print(f'\n{"="*80}')
    print(f'  {title}')
    print(f'{"="*80}')
    print(f'  {"Method":<25s} {"Se":>8s} {"PP":>8s} {"F1":>8s} {"Error(ms)":>10s} {"N":>5s}')
    print(f'  {"-"*65}')
    for name in ['PT', 'SAT', 'SAT+Norm', 'SAT+AdaptThr', 'SAT+DualThr']:
        if name in summary:
            s = summary[name]
            marker = ' <--' if name == 'SAT+Norm' or name == 'SAT+AdaptThr' or name == 'SAT+DualThr' else ''
            print(f'  {name:<25s} {s["se"]:>8.4f} {s["pp"]:>8.4f} {s["f1"]:>8.4f} {s["error_ms"]:>10.1f} {s["n"]:>5d}{marker}')


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    project = os.path.dirname(base)

    detectors = {
        'PT': lambda sig, fs: pan_tompkins(sig, fs=fs),
        'SAT': lambda sig, fs: spike_adaptive_threshold(sig, fs=fs, diff_thr=0.3),
        'SAT+Norm': lambda sig, fs: sat_normalized(sig, fs=fs, diff_thr=0.3),
        'SAT+AdaptThr': lambda sig, fs: sat_adaptive_thr(sig, fs=fs, thr_scale=0.3),
        'SAT+DualThr': lambda sig, fs: sat_dual_thr(sig, fs=fs, low_thr=0.15, high_thr=0.45),
    }

    # MIT-BIH
    print('Loading MIT-BIH...')
    mitbih = load_mit_bih(os.path.join(project, 'datasets', 'mit-bih-arrhythmia-database-1.0.0'))
    print(f'  {len(mitbih)} records loaded')
    mit_results = run_benchmark(mitbih, detectors)
    mit_summary = summarize(mit_results)
    print_table('MIT-BIH Benchmark (48 records, 100s each)', mit_summary)

    # QT Database
    print('\nLoading QT Database...')
    qt = load_qt(os.path.join(project, 'datasets', 'qtdb'))
    print(f'  {len(qt)} records loaded')
    qt_results = run_benchmark(qt, detectors)
    qt_summary = summarize(qt_results)
    print_table('QT Database Benchmark (105 records, 15 min each)', qt_summary)

    # Save results
    out_dir = os.path.join(base)
    os.makedirs(out_dir, exist_ok=True)
    all_results = {
        'mitbih': mit_summary,
        'qt': qt_summary,
    }
    with open(os.path.join(out_dir, 'results.json'), 'w') as f:
        json.dump(all_results, f, indent=2)
    print(f'\n[SAVED] {os.path.join(out_dir, "results.json")}')

    # Per-record detail for worst records
    print(f'\n{"="*80}')
    print(f'  Detail: Worst QT records (where original SAT fails)')
    print(f'{"="*80}')
    worst_qt = ['sele0133', 'sele0129', 'sele0106', 'sel821', 'sele0210']
    for rec_id, signal, reference, fs in qt:
        if rec_id in worst_qt:
            print(f'\n  {rec_id}:')
            for name, fn in detectors.items():
                try:
                    peaks = fn(signal, fs=fs)
                    m = qrs_metrics(peaks, reference, tolerance_ms=75.0, fs=fs)
                    print(f'    {name:<20s} Se={m["se"]:.3f} PP={m["pp"]:.3f} F1={m["f1"]:.3f}')
                except Exception as e:
                    print(f'    {name:<20s} ERROR: {e}')


if __name__ == '__main__':
    main()
