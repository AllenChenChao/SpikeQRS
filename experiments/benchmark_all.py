"""
Benchmark: SAT 原始 vs 三个改进方案
在 MIT-BIH (48条)、QT Database (105条)、MITAFDB (20条) 和 CPSC2021 (73条) 上对比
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


def load_afdb(data_dir, max_samples=25000):
    """加载 MITAFDB（20条记录，250Hz，10小时）"""
    records = sorted(set(f.split('.')[0] for f in os.listdir(data_dir) if f.endswith('.dat')))
    dataset = []
    for rec_id in records:
        try:
            path = os.path.join(data_dir, rec_id)
            record = wfdb.rdrecord(path, sampto=max_samples)
            signal = record.p_signal[:, 0]
            fs = record.fs
            # 优先用 .qrsc（手工校正），否则用 .qrs
            qrsc_path = os.path.join(data_dir, f"{rec_id}.qrsc")
            qrs_path = os.path.join(data_dir, f"{rec_id}.qrs")
            if os.path.exists(qrsc_path):
                ann = wfdb.rdann(path, 'qrsc')
            else:
                ann = wfdb.rdann(path, 'qrs')
            reference = ann.sample
            if max_samples is not None:
                reference = reference[reference < max_samples]
            if len(reference) >= 10:
                dataset.append((rec_id, signal, reference, fs))
        except Exception as e:
            pass
    return dataset


def load_cpsc2021(data_dir, max_samples=20000):
    """加载 CPSC2021（73条记录，200Hz）"""
    records = sorted(set(f.split('.')[0] for f in os.listdir(data_dir) if f.endswith('.dat')))
    dataset = []
    beat_symbols = {'N', 'L', 'R', 'B', 'A', 'a', 'J', 'S', 'V', 'r', 'F', 'e', 'j', 'n', 'E', '/', 'f', 'Q', '?'}
    for rec_id in records:
        try:
            path = os.path.join(data_dir, rec_id)
            record = wfdb.rdrecord(path, sampto=max_samples)
            signal = record.p_signal[:, 0]
            fs = record.fs
            ann = wfdb.rdann(path, 'atr')
            beat_mask = np.isin(ann.symbol, list(beat_symbols))
            reference = ann.sample[beat_mask]
            if max_samples is not None:
                reference = reference[reference < max_samples]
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

    all_results = {}

    # MIT-BIH
    print('Loading MIT-BIH...')
    mitbih = load_mit_bih(os.path.join(project, 'datasets', 'mit-bih-arrhythmia-database-1.0.0'))
    print(f'  {len(mitbih)} records loaded')
    mit_results = run_benchmark(mitbih, detectors)
    mit_summary = summarize(mit_results)
    print_table('MIT-BIH Benchmark (48 records, 100s each)', mit_summary)
    all_results['mitbih'] = mit_summary

    # QT Database
    print('\nLoading QT Database...')
    qt = load_qt(os.path.join(project, 'datasets', 'qtdb'))
    print(f'  {len(qt)} records loaded')
    qt_results = run_benchmark(qt, detectors)
    qt_summary = summarize(qt_results)
    print_table('QT Database Benchmark (105 records, 15 min each)', qt_summary)
    all_results['qt'] = qt_summary

    # MITAFDB
    afdb_path = os.path.join(project, 'datasets', 'afdb')
    if os.path.exists(afdb_path):
        print('\nLoading MITAFDB...')
        afdb = load_afdb(afdb_path, max_samples=25000)  # 100s × 250Hz
        print(f'  {len(afdb)} records loaded')
        afdb_results = run_benchmark(afdb, detectors)
        afdb_summary = summarize(afdb_results)
        print_table('MITAFDB Benchmark (20 records, 100s each)', afdb_summary)
        all_results['afdb'] = afdb_summary

    # CPSC2021
    cpsc_path = os.path.join(project, 'datasets', 'cpsc2021', 'Training_set_I')
    if os.path.exists(cpsc_path):
        print('\nLoading CPSC2021...')
        cpsc = load_cpsc2021(cpsc_path, max_samples=20000)  # 100s × 200Hz
        print(f'  {len(cpsc)} records loaded')
        cpsc_results = run_benchmark(cpsc, detectors)
        cpsc_summary = summarize(cpsc_results)
        print_table('CPSC2021 Benchmark (73 records, 100s each)', cpsc_summary)
        all_results['cpsc2021'] = cpsc_summary

    # Save results
    out_dir = os.path.join(base)
    os.makedirs(out_dir, exist_ok=True)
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
