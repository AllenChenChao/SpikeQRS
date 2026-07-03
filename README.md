# SpikeQRS — Spike-Based QRS Detection

基于 Spike 机制的 QRS 检测算法，目标发表 Nature Communications。

## 特性

- Pan-Tompkins 基线实现
- Spike-Adaptive Threshold (SAT) 检测器
- MIT-BIH / CinC 2017 / CPSC 2018 多数据集验证
- HLS 硬件设计（后续）

## 安装

```bash
pip install -e .
```

## 依赖

- numpy
- scipy
- matplotlib（可选）

## 快速开始

```bash
python demo.py
```

## 项目结构

```
SpikeQRS/
├── detector.py       # 检测算法
├── utils.py          # 滤波 + 指标
├── demo.py           # 实验入口
├── hls/              # HLS 硬件设计
├── configs/          # 配置
└── runs/             # 结果
```

## 论文目标

*Event-Driven Neuromorphic QRS Detection: From Algorithm to Silicon*

目标期刊：Nature Communications (IF ~17)
