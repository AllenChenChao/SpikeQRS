# WORKLOG

## Overview

SpikeQRS 项目实验日志。

目标：基于 Spike 机制的 QRS 检测算法，发表 Nature Communications 级别论文。

## 数据集

| 数据集 | 规模 | 状态 | 用途 |
|--------|------|------|------|
| MIT-BIH Arrhythmia DB | 48条 | ✅ 已下载 | 经典基准 |
| QT Database | 105条 | ✅ 已下载 | 泛化验证 |
| PhysioNet CinC 2017 | 301条 | ❌ 无 beat-level 标注 | AF 分类（不适用） |
| CPSC 2018 | 2014条 | ❌ 待申请 | 中国人群验证 |

## 检测算法

### Pan-Tompkins (PT)
- 带通滤波 → 微分 → 平方 → 移动窗口积分 → 自适应阈值
- 经典基线，40年历史

### Spike-Adaptive Threshold (SAT) — 核心创新
- 差分编码 → 脉冲密度统计 → 自适应阈值决策
- 事件驱动更新，neuromorphic 友好

### SAT 改进方案
- **SAT+Norm**: 信号归一化后差分编码
- **SAT+AdaptThr**: 自适应 diff_thr（基于局部 RMS）
- **SAT+DualThr**: 双阈值验证（低阈值生成候选，高阈值验证）

## 实验记录

### 2026-07-02: 项目初始化
- 创建项目骨架
- 编写 AGENT.md、WORKLOG.md、README.md
- 配置 pyproject.toml
- 创建 detector.py、utils.py、demo.py
- 初版 SAT 使用矩形窗口，失败（平坦平台无 local max）
- 改用高斯脉冲密度，成功

### 2026-07-03: Benchmark + 改进实验

#### MIT-BIH 48条全量 benchmark
```
python demo.py --max-records 48 --max-samples 36000
```
结果：
- PT: Se=0.8943, PP=0.9370, F1=0.9039, Error=39.4ms
- SAT: Se=0.9586, PP=0.9783, F1=0.9678, Error=8.0ms

#### QT Database 105条下载
```
curl -s https://physionet.org/files/qtdb/1.0.0/{rec}.{ext} -o datasets/qtdb/{rec}.{ext}
```
成功下载 105 条记录（.dat, .hea, .atr）

#### QT Database benchmark
```
python experiments/benchmark_all.py
```
结果：
- PT: Se=0.8984, PP=0.9204, F1=0.9026, Error=27.0ms
- SAT: Se=0.9076, PP=0.9666, F1=0.9321, Error=26.2ms
- SAT+DualThr: Se=0.9274, PP=0.9491, F1=0.9332, Error=27.7ms

#### 三个改进方案对比
- SAT+Norm: 整体变差（误检增加）
- SAT+AdaptThr: QT 上崩溃
- **SAT+DualThr: 最优，整体 F1 最高**

#### 论文图表生成
- benchmark_comparison_*.png: Se/PP/F1 柱状图
- benchmark_error_*.png: 定位误差柱状图
- benchmark_report_*.md: 完整报告

#### 失败分析
- 模式 A（低振幅）: sele0133, sele0129 — QRS 振幅 < 1mV，diff_thr=0.3 太高
- 模式 B（高噪声）: MIT-BIH 113, 119 — 非QRS 区段 spike 干扰

#### 可复现性基础设施
- configs/default.yaml: 统一参数管理
- requirements.txt: 依赖版本锁定
- experiments/run_all.sh: 一键复现脚本
