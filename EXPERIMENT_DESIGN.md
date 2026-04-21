# Skill Routing 对比实验设计

## 研究问题

本实验旨在系统性地探究以下核心问题：

1. **相似度是否是Skill选择的唯一标准？**
   - 高相似度Skill是否总是表现最好？
   - 是否存在其他有效的选择标准？
   - 暴力尝试所有Skill的效果如何？

2. **多Skill组合的效果如何？**
   - 是否所有Skill都需要与Query高相似度？
   - 不同领域Skill组合是否有协同效应？
   - 最优的Skill组合策略是什么？

3. **Skill数量的影响？**
   - 更多Skill是否总是更好？（参考GraSP的发现）
   - 最佳的Skill数量阈值是多少？

## 数据集

### 1. Skill Pool来源

| 数据集 | 数量 | 领域 | 下载链接 |
|--------|------|------|----------|
| **Majiayu Registry** | 154,583 | 28分类 | 已本地可用 |
| **Unified Skills** | 118 | 多领域 | 已本地可用 |
| **ToolBench** | 16,464 APIs | 49类别 | https://github.com/OpenBMB/ToolBench |
| **Gorilla APIBench** | ~1,645 | ML/AI APIs | https://huggingface.co/datasets/gorilla-llm/APIBench |
| **SkillRouter Eval** | ~80,000 | easy/hard | 已本地可用 |

### 2. Query数据集

| 数据集 | 任务数 | 特点 |
|--------|--------|------|
| **SkillRouter Eval Core** | 87 (75 scored) | 24单Skill, 51多Skill |
| **SkillsBench** | 84 | 复杂多步骤任务 |
| **自定义Query** | TBD | 覆盖各领域的合成Query |

### 3. 领域分类体系

基于Majiayu Registry的28个分类，归纳为8大领域：

```
1. Development (开发) - 19,706 skills
   - Code generation, debugging, testing
   
2. Data (数据) - 46,573 skills
   - Database, data processing, analytics
   
3. DevOps (运维) - 5,330 skills
   - CI/CD, deployment, monitoring
   
4. Testing (测试) - 6,746 skills
   - Unit test, integration test, QA
   
5. Design (设计) - 9,510 skills
   - UI/UX, graphics, visualization
   
6. AI/ML (人工智能) - ~500 skills
   - Model selection, training, inference
   
7. Security (安全) - 1,284 skills
   - Threat detection, compliance, audit
   
8. Business (业务) - ~2,500 skills
   - Marketing, productivity, analysis
```

## 实验方法

### 阶段一：单Skill选择对比 (Single Skill Selection)

#### 1.1 Baseline方法

| 方法 | 描述 | 特点 |
|------|------|------|
| **Random** | 随机选择Skill | 基准下线 |
| **TF-IDF** | 基于词频相似度 | 传统方法 |
| **BM25** | 改进的TF-IDF | 考虑文档长度 |
| **Embedding Cosine** | 向量嵌入余弦相似度 | 主流方法 |
| **Fine-tuned Bi-encoder** | 微调的双编码器 | SkillRouter方法 |
| **LLM Ranker** | 直接用LLM判断相关性 | 暴力方法 |
| **Oracle** | 使用Ground Truth | 基准上线 |

#### 1.2 对比维度

- **Top-1 准确率**：第一个选择的Skill是否正确
- **Recall@K**：前K个中是否包含正确答案
- **MRR (Mean Reciprocal Rank)**：平均倒数排名
- **nDCG@K**：归一化折损累积增益

### 阶段二：多Skill组合对比 (Multi-Skill Composition)

#### 2.1 组合策略

| 策略 | 描述 |
|------|------|
| **Top-K Similar** | 选择K个最相似的Skill |
| **Diverse Top-K** | 选择K个不同领域的相似Skill（MMR） |
| **Greedy Addition** | 贪心添加，每次选择带来最大增益的Skill |
| **Domain-Mixed** | 混合不同领域的Skill（实验组） |
| **All Same Domain** | 全部同一领域（对照组） |
| **Cross-Domain** | 跨领域组合（探究协同效应） |

#### 2.2 探究问题

1. **相似度 vs 多样性权衡**
   - 固定K=3，对比：Top-3相似 vs 3个不同领域各选1个最相似
   
2. **领域协同效应**
   - Data + DevOps (数据运维)
   - Development + Testing (开发测试)
   - AI/ML + Data (智能数据)
   - Security + DevOps (DevSecOps)

3. **Skill数量影响**
   - K=1, 2, 3, 5, 10的效果曲线

### 阶段三：消融实验 (Ablation Study)

#### 3.1 信息组件分析

移除Skill描述的不同部分，测试影响：
- 仅使用Skill名称
- 名称 + 描述
- 名称 + 描述 + 参数
- 完整Skill文档

#### 3.2 相似度计算方法

- Cosine similarity
- Dot product
- Euclidean distance
- Learned similarity (cross-encoder)

#### 3.3 训练数据影响

- 零样本 (Zero-shot)
- 少样本 (Few-shot: 1, 5, 10 examples)
- 全量微调

## 评测模型

### 1. 评估模型选择

| 模型 | 用途 | 原因 |
|------|------|------|
| **GPT-4o** | 主评估器 | 强大的理解和判断能力 |
| **Claude 3.5 Sonnet** | 对比评估 | Anthropic技能生态原生 |
| **Claude 3.7 Sonnet** | 对比评估 | 最新版本 |
| **DeepSeek-V3** | 开源对比 | 开源SOTA |
| **Qwen2.5-72B** | 中文支持 | 中文场景 |

### 2. 评估维度

#### 2.1 自动指标

```python
# 基于SkillRouter的评估指标
metrics = {
    "nDCG@1": 归一化折损累积增益,
    "nDCG@3": "",
    "nDCG@10": "",
    "Hit@1": 命中率,
    "Precision@3": 精确率,
    "MRR@10": 平均倒数排名,
    "Recall@10/20/50": 召回率,
    "FullCoverage@3/5/10": 全覆盖率（多Skill任务）
}
```

#### 2.2 人工/LLM评估

- **Task Success Rate**：任务完成成功率
- **Efficiency**：完成任务所需的步骤数
- **Quality Score**：输出质量评分 (1-5)
- **Hallucination Rate**：幻觉/错误率

## 实验流程

```
Phase 1: 数据准备
├── 1.1 下载和整理开源Skill数据集
├── 1.2 构建统一的Skill格式 (SKILL.md标准)
├── 1.3 领域分类标注
├── 1.4 Query数据集准备
└── 1.5 划分Train/Val/Test

Phase 2: 单Skill选择实验
├── 2.1 实现所有Baseline方法
├── 2.2 在SkillRouter Eval上评测
├── 2.3 在SkillsBench上评测
├── 2.4 结果分析和可视化
└── 2.5 得出单Skill选择结论

Phase 3: 多Skill组合实验
├── 3.1 实现组合策略
├── 3.2 多Skill效果评测
├── 3.3 领域协同效应分析
├── 3.4 Skill数量影响分析
└── 3.5 得出多Skill组合结论

Phase 4: 消融实验
├── 4.1 信息组件消融
├── 4.2 相似度方法消融
├── 4.3 训练数据消融
└── 4.4 综合分析

Phase 5: 结果整合与报告
├── 5.1 量化结果汇总
├── 5.2 案例研究
├── 5.3 可视化图表
└── 5.4 结论与建议
```

## 预期结果

### 假设1：相似度不是唯一标准
- 预期：Embedding方法 > TF-IDF/BM25，但差距有限
- 探索：可能存在其他信号（如Skill使用频率、成功率）

### 假设2：跨领域组合有协同效应
- 预期：特定领域组合（如Dev+Testing）优于单一领域
- 探索：某些"不搭边"组合可能有意外效果

### 假设3：更多Skill ≠ 更好效果
- 预期：GraSP论文的发现得到验证，K=2-3是 sweet spot
- 探索：过多的Skill可能引入噪声

## 项目结构

```
skill-routing-experiment/
├── data/
│   ├── skills/
│   │   ├── majiayu/           # 154K skills
│   │   ├── unified/           # 118 skills
│   │   └── toolbench/         # 16K APIs
│   ├── queries/
│   │   ├── skillrouter_eval/  # 87 tasks
│   │   ├── skillsbench/       # 84 tasks
│   │   └── synthetic/         # 自定义Query
│   └── processed/
│       ├── skill_embeddings/  # 预计算嵌入
│       ├── skill_categories/  # 领域分类
│       └── evaluation_sets/   # 评测集
├── src/
│   ├── baselines/
│   │   ├── random_selector.py
│   │   ├── tfidf_retriever.py
│   │   ├── bm25_retriever.py
│   │   ├── embedding_retriever.py
│   │   └── llm_ranker.py
│   ├── composition/
│   │   ├── top_k_strategy.py
│   │   ├── diverse_strategy.py
│   │   ├── greedy_strategy.py
│   │   └── domain_mixed_strategy.py
│   ├── evaluation/
│   │   ├── metrics.py
│   │   ├── auto_evaluator.py
│   │   └── llm_evaluator.py
│   └── utils/
│       ├── data_loader.py
│       ├── embedding_utils.py
│       └── category_mapper.py
├── experiments/
│   ├── single_skill/          # 阶段二实验
│   ├── multi_skill/           # 阶段三实验
│   └── ablation/              # 阶段四实验
├── results/
│   ├── single_skill_results.json
│   ├── multi_skill_results.json
│   ├── ablation_results.json
│   └── figures/
├── notebooks/
│   ├── data_exploration.ipynb
│   ├── results_analysis.ipynb
│   └── visualization.ipynb
├── scripts/
│   ├── download_datasets.sh
│   ├── run_single_skill_exp.sh
│   ├── run_multi_skill_exp.sh
│   └── run_ablation.sh
├── README.md
├── REQUIREMENTS.md
└── config.yaml
```

## 时间规划

| 阶段 | 任务 | 预计时间 |
|------|------|----------|
| Week 1 | 数据准备、环境搭建、Baseline实现 | 5天 |
| Week 2 | 单Skill选择实验 | 5天 |
| Week 3 | 多Skill组合实验 | 5天 |
| Week 4 | 消融实验、结果分析、报告撰写 | 5天 |

## 关键参考文献

1. **SkillRouter** (2025) - 大规模Skill Routing
2. **GraSP** (2025) - 技能图架构与组合
3. **ToolBench** (2024) - 大规模工具学习基准
4. **Gorilla** (2024) - API调用与检索
5. **StableToolBench** (2024) - 稳定工具评估
