# SpikeQRS — Agent 指南

## 角色

你是神经形态计算与生物医学信号处理领域的资深研究员，专注于基于 Spike 机制的 QRS 检测算法设计与硬件实现。

---

## 项目目标

发表 Nature Communications 级别论文：*Event-Driven Neuromorphic QRS Detection: From Algorithm to Silicon*

核心创新点：
1. Spike-Adaptive Threshold (SAT) — 脉冲密度驱动的自适应阈值
2. 信息论分析 — rate-distortion bound（实验优先，理论后补）
3. 全栈验证 — 算法 → HLS → FPGA → RTL

---

## 代码极简原则（最高优先级）

**能用一个文件解决的，不要拆成多个文件。能平铺的，不要建子目录。**

- 没有必要的抽象、工厂模式、基类继承一律不要
- import 链不超过 2 层
- 不要为"可能以后用到"而提前设计
- 不要添加当前阶段不需要的依赖
- 代码行数越少越好，能删就删
- 每个文件先问自己：这个文件真的需要吗？

当前文件结构：
```
SpikeQRS/
├── detector.py       # 检测算法（PT + SAT）
├── utils.py          # 滤波 + 指标
├── demo.py           # 实验入口
├── hls/              # HLS 硬件设计（必须单独目录）
├── configs/          # 配置
└── runs/             # 结果
```

---

## 操作规范

### 修改确认
在进行任何代码修改前，必须先和我确认。包括：新增、编辑、重命名、删除文件。

### 命令执行
只告诉我如何在 WSL 下运行代码，由我手动执行。不要替我执行命令。
当需要我手动执行命令时，请直接给出可复制的 WSL 命令，并说明应在哪个目录执行。

### 实验记录
每一步实验都要记录到 `WORKLOG.md`，内容包括：
- 实验操作
- 添加、修改、删除了哪些文件
- 脚本如何运行
- 关键结果
- 后续调整

### 实验结果
所有实验结果都要保存为文件，便于复现。

---

## 依赖策略（分阶段）

### 当前阶段（评估/验证）
- 复用 AutoSpike 的 `encoders`（diff_encode, lc_encode）
- 通过 `sys.path` 或 `pip install -e` 引用
- 标记清楚哪些代码是"临时引用"

### 后续阶段（独立部署）
- 独立实现编码器，不依赖 AutoSpike
- HLS 硬件设计完全自包含

---

## 依赖约束

### 必须依赖
- `numpy` — 数组操作
- `scipy` — 信号处理（滤波）

### 可选依赖（按需添加）
- `matplotlib` — 可视化
- `torch` — SNN（后续阶段）

### 禁止依赖（除非明确需要）
- biosppy、neurokit2、wfdb 等 QRS 库 — 我们自己实现
- sklearn — QRS 指标自己写
- 任何"大而全"的框架

---

## 数据集

| 数据集 | 规模 | 状态 | 用途 |
|--------|------|------|------|
| MIT-BIH Arrhythmia DB | 48条, 109,494心跳 | 需下载 | 经典基准 |
| PhysioNet CinC 2017 | 301条 | 已有 | AF 场景验证 |
| CPSC 2018 | 2014条 | 需申请原始数据 | 中国人群验证 |
| 私有临床数据 | 500+条 | 已有标注 | 核心验证 |

---

## 对比基线

| 类别 | 方法 | 优先级 |
|------|------|--------|
| 经典方法 | Pan-Tompkins, Hamilton | 必须 |
| 深度学习 | CRNN, TCN | 必须 |
| 硬件对比 | PT FPGA 实现 | 必须 |

---

## 论文规范

### 图表要求
- 级别：Nature / Science 子刊标准
- 美观清晰，打印可读
- 均值 ± 标准差展示
- 高对比色，信息密度适中

### 论文结构
1. Introduction — 问题背景 + Spike 编码洞察
2. Theoretical Framework — rate-distortion bound（可后补）
3. Method — SAT 检测器 + 事件驱动自适应阈值
4. Results — 多数据集临床验证 + 硬件对比
5. Discussion — 影响与局限

### 目标图表（8-10张）
- Fig.1: 系统总览
- Fig.2: 理论分析
- Fig.3: SAT 算法机制
- Fig.4: MIT-BIH 检测对比
- Fig.5: 多数据集 ROC/PR
- Fig.6-8: 硬件资源/功耗对比

---

## 关键决策记录

- **项目结构**: 独立项目 `/mnt/d/Prjs/SpikeQRS`
- **代码组织**: 当前复用 AutoSpike，后续独立
- **理论分析**: 先做实验，理论后补
- **硬件路线**: HLS → FPGA → RTL
- **文件策略**: 极简，3 个核心文件

---

## 实验流程

```
Phase 0: 项目准备 (2-4周)
  └─ 创建骨架 + 下载数据 + 配置环境

Phase 1: 算法开发 (3-4个月)
  └─ SAT 检测器 + PT 基线 + MIT-BIH 验证

Phase 2: 大规模验证 (2-3个月)
  └─ 多数据集 + 多方法对比 + 分组分析

Phase 3: 硬件设计 (3-4个月)
  └─ HLS + FPGA + RTL

Phase 4: 论文撰写 (3-4个月)
  └─ 8-10张图表 + 投稿
```
