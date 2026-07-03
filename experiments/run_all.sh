#!/bin/bash
# SpikeQRS 一键复现脚本
# 用法: bash experiments/run_all.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_DIR"

echo "=========================================="
echo "  SpikeQRS Benchmark Reproduction"
echo "=========================================="
echo ""

# 检查虚拟环境
if [ -z "$VIRTUAL_ENV" ]; then
    echo "[WARN] 未激活虚拟环境，尝试使用系统 Python"
fi

# 安装依赖
echo "[1/4] 安装依赖..."
pip install -r requirements.txt -q

# 检查数据集
echo "[2/4] 检查数据集..."
if [ -d "datasets/mit-bih-arrhythmia-database-1.0.0" ]; then
    echo "  MIT-BIH: OK ($(ls datasets/mit-bih-arrhythmia-database-1.0.0/*.dat | wc -l) records)"
else
    echo "  MIT-BIH: MISSING - 请下载到 datasets/mit-bih-arrhythmia-database-1.0.0/"
    exit 1
fi

if [ -d "datasets/qtdb" ]; then
    echo "  QT Database: OK ($(ls datasets/qtdb/*.dat 2>/dev/null | wc -l) records)"
else
    echo "  QT Database: MISSING - 请下载到 datasets/qtdb/"
    exit 1
fi

# 运行 benchmark
echo "[3/4] 运行 benchmark..."
python experiments/benchmark_all.py 2>&1 | tee experiments/results_full.log

# 生成图表
echo "[4/4] 生成图表..."
python experiments/plot_comparison.py

echo ""
echo "=========================================="
echo "  Done!"
echo "=========================================="
echo "结果文件:"
echo "  experiments/results.json"
echo "  runs/benchmark_comparison_*.png"
echo "  runs/benchmark_error_*.png"
echo "  runs/benchmark_report_*.md"
