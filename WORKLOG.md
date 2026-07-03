# WORKLOG

## Overview

SpikeQRS 项目实验日志。

目标：基于 Spike 机制的 QRS 检测算法，发表 Nature Communications 级别论文。

## 数据集

| 数据集 | 规模 | 状态 | 用途 |
|--------|------|------|------|
| MIT-BIH Arrhythmia DB | 48条 | 待下载 | 经典基准 |
| PhysioNet CinC 2017 | 301条 | 已有 | AF 场景验证 |
| CPSC 2018 | 2014条 | 待申请 | 中国人群验证 |
| 私有临床数据 | 500+条 | 已有 | 核心验证 |

## 检测算法

### Pan-Tompkins (PT)
- 带通滤波 → 微分 → 平方 → 移动窗口积分 → 自适应阈值
- 经典基线，40年历史

### Spike-Adaptive Threshold (SAT) — 核心创新
- 差分编码 → 脉冲密度统计 → 自适应阈值决策
- 事件驱动更新，neuromorphic 友好

## 实验记录

### 2026-07-02: 项目初始化
- 创建项目骨架
- 编写 AGENT.md、WORKLOG.md、README.md
- 配置 pyproject.toml
- 创建 detector.py、utils.py、demo.py
