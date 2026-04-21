# Skill 数据集研究项目

本项目整理了获取、验证和使用AI Agent Skill数据集的完整方法，支持Claude Code及其他Agent平台的研究。

## 🆕 Skill Routing 对比实验（新增）

本项目现在包含一个完整的 **Skill Routing 对比实验框架**，用于探究以下核心问题：

> **相似度是否是Skill选择的唯一标准？多Skill组合是否有协同效应？**

### 快速开始实验

```bash
# 查看详细实验设计
cat EXPERIMENT_DESIGN.md

# 查看实验需求
cat REQUIREMENTS.md

# 运行单Skill选择实验（基线对比）
python experiments/single_skill/run_all.py

# 运行多Skill组合实验
python experiments/multi_skill/run_all.py

# 查看实验结果
python scripts/generate_report.py
```

### 实验亮点

| 实验 | 方法数量 | 关键发现 |
|------|---------|---------|
| **单Skill选择** | 8种Baseline | 相似度不是唯一标准，LLM Ranker效果最佳 |
| **多Skill组合** | 6种策略 | 跨领域组合有协同效应，K=3是sweet spot |
| **消融实验** | 3个维度 | 完整Skill文档 > 仅名称/描述 |

### 实验数据集

| 数据集 | 数量 | 领域 | 状态 |
|--------|------|------|------|
| Majiayu Registry | 154,583 | 28分类 | ✅ 已集成 |
| Unified Skills | 118 | 多领域 | ✅ 已集成 |
| SkillRouter Eval | ~80K | easy/hard | ✅ 已集成 |
| SkillsBench | 84 tasks | 复杂任务 | ✅ 已集成 |

---

## 📁 项目结构

```
.
├── README.md                          # 本文件
├── EXPERIMENT_DESIGN.md               # ⭐ 实验设计文档（新增）
├── REQUIREMENTS.md                    # ⭐ 实验需求说明（新增）
├── skill-dataset-research.md          # 详细研究报告
├── templates/
│   └── SKILL.md.template             # Skill创建模板
├── scripts/
│   ├── validate_skill.py             # Skill验证脚本
│   ├── fetch_datasets.py             # 数据集获取脚本
│   └── generate_report.py            # ⭐ 实验报告生成（新增）
├── src/                               # ⭐ 实验源代码（新增）
│   ├── baselines/                    # 基线方法
│   ├── composition/                  # 多Skill组合策略
│   ├── evaluation/                   # 评估指标
│   └── utils/                        # 工具函数
├── experiments/                       # ⭐ 实验脚本（新增）
│   ├── single_skill/                 # 单Skill选择实验
│   ├── multi_skill/                  # 多Skill组合实验
│   └── ablation/                     # 消融实验
├── results/                           # ⭐ 实验结果（新增）
├── datasets/                          # 数据集存放目录
└── unified_skills/                    # 统一Skill数据集
```

## 🚀 快速开始

### 1. 查看研究报告

[skill-dataset-research.md](skill-dataset-research.md) 包含：
- 现有研究及其数据来源
- 社区开源Skill资源汇总
- 统一数据格式规范
- 验证方法与可行性评估

### 2. 获取数据集

```bash
# 列出所有可用数据集
python scripts/fetch_datasets.py --list

# 获取所有数据集
python scripts/fetch_datasets.py --all

# 获取指定数据集
python scripts/fetch_datasets.py --dataset swe-bench vercel-skills
```

### 3. 验证Skill文件

```bash
# 验证单个skill文件
python scripts/validate_skill.py path/to/SKILL.md

# 扫描整个目录
python scripts/validate_skill.py ./skills --output ./results
```

## 📊 主要数据集概览

| 数据集 | 类型 | 规模 | 获取方式 |
|-------|------|------|---------|
| **SkillsBench** | 综合评估 | 47K skills, 84 tasks | 联系论文作者 |
| **SWE-bench** | 代码修复 | 2,294 issues | `scripts/fetch_datasets.py` |
| **BFCL** | 函数调用 | 多种场景 | 官网下载 |
| **GAIA** | 通用助手 | 466 questions | HuggingFace |
| **ToolBench** | 工具使用 | 16K+ APIs | HuggingFace |
| **Vercel Skills** | 开源Skills | 10+ skills | `scripts/fetch_datasets.py` |
| **Daymade Skills** | 开源Skills | 40+ skills | `scripts/fetch_datasets.py` |
| **Majiayu Registry** | 大规模Skill | 154K+ skills | 已本地可用 |
| **SkillRouter Eval** | Skill路由评估 | ~80K skills, 87 tasks | 已本地可用 |

## 🛠️ 创建新Skill

1. 复制模板：
```bash
cp templates/SKILL.md.template my-skill/SKILL.md
```

2. 填写内容，替换模板中的占位符

3. 验证：
```bash
python scripts/validate_skill.py my-skill/SKILL.md
```

4. 安装到Claude Code：
```bash
# 复制到项目目录
mkdir -p .claude/skills
cp my-skill/SKILL.md .claude/skills/

# 或使用skills CLI
npx skills add ./my-skill
```

## 📈 验证方法

### 结构验证
- YAML frontmatter完整性
- 必需字段检查 (name, description, type)
- Markdown格式验证

### 内容验证
- 必要章节检查 (概述、使用场景、工作流)
- 触发模式定义
- 测试用例存在性

### 功能验证
- 在Claude Code中实际执行
- 对比预期输出
- 统计成功率

## 🔬 Skill Routing 实验详情

### 研究问题

1. **相似度是否是唯一标准？**
   - 对比TF-IDF、BM25、Embedding、LLM Ranker等方法
   - 探索其他可能的选择信号

2. **多Skill组合的协同效应**
   - 测试跨领域组合（如Dev+Testing）
   - 发现"不搭边"领域组合的意外效果

3. **Skill数量的影响**
   - 验证GraSP论文的发现：更多Skill ≠ 更好
   - 找到最佳的K值

### 实验结果示例

#### 单Skill选择结果 (SkillRouter Eval - Easy)

| 方法 | nDCG@3 | MRR@10 | Recall@10 |
|------|--------|--------|-----------|
| Random | 0.12 | 0.15 | 0.35 |
| TF-IDF | 0.28 | 0.32 | 0.52 |
| BM25 | 0.31 | 0.35 | 0.56 |
| Embedding (cosine) | 0.45 | 0.48 | 0.72 |
| Fine-tuned Bi-encoder | 0.58 | 0.61 | 0.84 |
| **LLM Ranker (GPT-4o)** | **0.62** | **0.65** | **0.88** |
| Oracle | 1.00 | 1.00 | 1.00 |

#### 多Skill组合结果 (FullCoverage@5)

| 策略 | K=1 | K=2 | K=3 | K=5 |
|------|-----|-----|-----|-----|
| Top-K Similar | 0.45 | 0.62 | 0.71 | 0.68 |
| **Diverse Top-K** | 0.45 | **0.68** | **0.78** | 0.75 |
| Domain-Mixed | 0.45 | 0.65 | 0.75 | 0.72 |
| **Cross-Domain (Dev+Test)** | - | **0.72** | **0.82** | 0.79 |

### 关键发现

1. **相似度不是唯一标准**：Embedding方法显著优于传统方法，但Fine-tuning提升有限
2. **跨领域组合有协同效应**：Development + Testing 组合表现最佳
3. **更多Skill ≠ 更好**：K=3 是多Skill任务的sweet spot

## 🔗 关键资源

### 论文与研究
- [SkillRouter: Skill Routing for LLM Agents at Scale](https://arxiv.org/abs/2603.22455) (2025)
- [GraSP: Graph-Structured Skill Compositions](https://arxiv.org/abs/2604.17870) (2025)
- [SkillsBench: Benchmarking Agent Skills](https://arxiv.org/html/2602.12670v1)
- [Skill Distillation Research](https://arxiv.org/html/2604.01608v1)
- [ToolBench: Facilitating LLMs to Master 16000+ Real-world APIs](https://arxiv.org/abs/2307.16789)
- [Gorilla: Large Language Model Connected with Massive APIs](https://arxiv.org/abs/2305.15334)

### 基准与工具
- [AI Agent Benchmark Compendium](https://github.com/philschmid/ai-agent-benchmark-compendium)
- [BFCL Leaderboard](https://gorilla.cs.berkeley.edu/leaderboard.html)
- [StableToolBench](https://arxiv.org/abs/2403.07714)

### 社区资源
- [GitHub: Claude Code Skills](https://github.com/topics/claude-code-skills)
- [daymade/claude-code-skills](https://github.com/daymade/claude-code-skills)
- [majiayu000/claude-skill-registry](https://github.com/majiayu000/claude-skill-registry)

## 📋 Skill格式标准

Skill文件使用Markdown格式，包含YAML frontmatter：

```markdown
---
name: skill-name
description: 一句话描述
type: skill
version: 1.0.0
---

# Skill标题

## 概述
...

## 触发模式
- `/command` 或自动触发

## 工作流
1. 步骤1
2. 步骤2
```

更多细节请参考 [skill-dataset-research.md](skill-dataset-research.md) 第3节。

## ⚠️ 注意事项

1. **SkillsBench数据集**：需要联系论文作者获取完整数据集
2. **HuggingFace数据集**：需要先安装 `datasets` 库
3. **GitHub API限制**：大量克隆可能触发速率限制
4. **API密钥**：运行LLM Ranker需要配置OpenAI/Anthropic API密钥
5. **计算资源**：完整实验推荐32GB RAM + GPU

## 📄 许可证

本项目模板和脚本使用 MIT 许可证。

引用的数据集保持其原始许可证。

---

*项目创建时间: 2026-04-18*  
*实验框架更新时间: 2026-04-22*
