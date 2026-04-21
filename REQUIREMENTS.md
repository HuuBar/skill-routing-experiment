# Skill Routing 实验 - 详细需求说明

本文档详细说明实验所需的软件环境、数据依赖、API密钥配置以及各组件的功能说明。

## 一、软件环境

### 1.1 Python 版本

- **要求**: Python 3.10+
- **推荐**: Python 3.11 (性能与兼容性最佳)

### 1.2 核心依赖包

```
# 数据处理
numpy>=1.24.0
pandas>=2.0.0
datasets>=2.14.0  # HuggingFace datasets

# 机器学习/深度学习
torch>=2.0.0
transformers>=4.35.0
sentence-transformers>=2.2.0
scikit-learn>=1.3.0

# NLP处理
nltk>=3.8.0
spacy>=3.7.0
jieba>=0.42.1  # 中文分词

# 向量检索
faiss-cpu>=1.7.4  # 或 faiss-gpu
annoy>=1.17.0

# API调用
openai>=1.0.0
anthropic>=0.8.0
httpx>=0.25.0
requests>=2.31.0

# 评估与可视化
matplotlib>=3.7.0
seaborn>=0.12.0
plotly>=5.17.0
tqdm>=4.66.0

# 开发工具
jupyter>=1.0.0
pytest>=7.4.0
black>=23.0.0
pylint>=3.0.0

# 其他工具
pyyaml>=6.0.1
toml>=0.10.2
python-dotenv>=1.0.0
click>=8.1.0
rich>=13.0.0
```

### 1.3 安装命令

```bash
# 基础安装
pip install -r requirements.txt

# 安装spaCy中文模型（如需要处理中文）
python -m spacy download zh_core_web_sm
python -m spacy download en_core_web_sm

# 验证安装
python -c "import torch; print(torch.__version__)"
python -c "import transformers; print(transformers.__version__)"
```

## 二、数据依赖

### 2.1 本地已有数据集

以下数据集已在 `datasets/` 目录中可用：

| 数据集 | 路径 | 大小 | 说明 |
|--------|------|------|------|
| Majiayu Registry | `datasets/majiayu-skills/` | ~200MB | 154K skills，28分类 |
| Unified Skills | `datasets/unified_skills/` | ~5MB | 118 skills，多来源 |
| SkillRouter Eval | `datasets/skillrouter/` | ~50MB | 87 tasks，easy/hard |
| SkillsBench | `datasets/skillsbench/` | ~100MB | 84 tasks，复杂任务 |

### 2.2 需要下载的外部数据集

#### ToolBench

```bash
# 方式1：直接下载（推荐）
python scripts/download_toolbench.py

# 方式2：手动下载
# 访问 https://github.com/OpenBMB/ToolBench 获取下载链接
# 解压到 data/skills/toolbench/
```

**数据结构要求**：
```
data/skills/toolbench/
├── tool_data/
│   ├── {tool_name}/
│   │   ├── api_info.json
│   │   └── example_queries.json
```

#### Gorilla APIBench

```bash
# 使用HuggingFace datasets
python scripts/download_gorilla.py

# 或手动下载
# https://huggingface.co/datasets/gorilla-llm/APIBench
```

### 2.3 预训练模型

实验将自动下载以下模型（首次运行时需要联网）：

| 模型 | 用途 | 大小 |
|------|------|------|
| `sentence-transformers/all-MiniLM-L6-v2` | Embedding基线 | ~80MB |
| `sentence-transformers/all-mpnet-base-v2` | 高质量Embedding | ~420MB |
| `BAAI/bge-large-en` | 中文优化Embedding | ~1.3GB |
| `cross-encoder/ms-marco-MiniLM-L-6-v2` | Reranking | ~80MB |
| `intfloat/e5-large-v2` | E5 Embedding | ~1.3GB |

### 2.4 磁盘空间需求

```
最小需求: 10GB
推荐配置: 50GB (包含所有数据集和缓存)
完整配置: 100GB (包含完整ToolBench和模型微调)
```

## 三、API密钥配置

### 3.1 必需API密钥

创建 `.env` 文件：

```bash
# OpenAI API (用于GPT-4o评估)
OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx

# Anthropic API (用于Claude评估)
ANTHROPIC_API_KEY=sk-ant-xxxxxxxxxxxxxxxx
```

### 3.2 可选API密钥

```bash
# DeepSeek API (开源模型对比)
DEEPSEEK_API_KEY=sk-xxxxxxxxxxxxxxxx

# Azure OpenAI (如果使用Azure)
AZURE_OPENAI_API_KEY=xxxxxxxxxxxxxxxx
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/

# HuggingFace Token (用于下载部分模型)
HF_TOKEN=hf_xxxxxxxxxxxxxxxx
```

### 3.3 密钥验证

```bash
python scripts/verify_api_keys.py
```

## 四、计算资源需求

### 4.1 最小配置

- **CPU**: 4核
- **内存**: 16GB RAM
- **存储**: 10GB SSD
- **GPU**: 不需要 (CPU模式)

### 4.2 推荐配置

- **CPU**: 8核+
- **内存**: 32GB RAM
- **存储**: 50GB SSD
- **GPU**: NVIDIA GPU with 16GB+ VRAM (用于模型微调)

### 4.3 完整实验配置

- **CPU**: 16核+
- **内存**: 64GB RAM
- **存储**: 100GB SSD
- **GPU**: NVIDIA A100 40GB (用于大规模模型训练和推理)

## 五、实验配置

### 5.1 主配置文件 `config.yaml`

```yaml
# 实验配置
experiment:
  name: "skill_routing_v1"
  seed: 42
  output_dir: "./results"
  
# 数据集配置
data:
  skill_pool: "majiayu"  # 或 "unified", "toolbench"
  query_dataset: "skillrouter_eval"
  cache_dir: "./cache"
  
# 模型配置
models:
  embedding:
    name: "sentence-transformers/all-MiniLM-L6-v2"
    device: "cuda"  # 或 "cpu"
    batch_size: 32
  
  reranker:
    name: "cross-encoder/ms-marco-MiniLM-L-6-v2"
    device: "cuda"
    batch_size: 16
  
  llm:
    provider: "openai"  # 或 "anthropic"
    model: "gpt-4o"
    temperature: 0.0
    max_tokens: 1000

# 评估配置
evaluation:
  metrics:
    - "nDCG@1"
    - "nDCG@3"
    - "nDCG@10"
    - "MRR@10"
    - "Recall@10"
    - "Recall@20"
    - "FullCoverage@5"
  
  llm_eval:
    enabled: true
    sample_size: 100  # LLM评估的样本数

# 实验参数
experiments:
  single_skill:
    k_values: [1, 3, 5, 10, 20]
    baselines: ["random", "tfidf", "bm25", "embedding", "llm_ranker"]
  
  multi_skill:
    k_values: [1, 2, 3, 5, 10]
    strategies: ["top_k", "diverse", "greedy", "domain_mixed"]
  
  ablation:
    components: ["name", "description", "parameters", "full"]
```

### 5.2 环境变量

```bash
# 设置并行进程数
export NUM_WORKERS=8

# 设置CUDA设备
export CUDA_VISIBLE_DEVICES=0

# 设置缓存目录
export HF_HOME="./cache/huggingface"
export TRANSFORMERS_CACHE="./cache/transformers"
```

## 六、各组件详细说明

### 6.1 Baseline方法

#### Random Selector
- **功能**: 随机从Skill Pool中选择
- **用途**: 基准下线
- **复杂度**: O(1)

#### TF-IDF Retriever
- **功能**: 基于TF-IDF向量相似度
- **依赖**: `sklearn.feature_extraction.text.TfidfVectorizer`
- **参数**: `max_features=10000`, `ngram_range=(1,2)`

#### BM25 Retriever
- **功能**: 改进的TF-IDF，考虑文档长度
- **依赖**: `rank_bm25.BM25Okapi`
- **参数**: `k1=1.5`, `b=0.75`

#### Embedding Retriever
- **功能**: 基于预训练模型嵌入
- **默认模型**: `sentence-transformers/all-MiniLM-L6-v2`
- **相似度**: Cosine similarity

#### Fine-tuned Bi-encoder
- **功能**: 微调的双编码器
- **训练**: 使用对比学习
- **参考**: SkillRouter论文

#### LLM Ranker
- **功能**: 使用LLM直接判断相关性
- **Prompt模板**: 见 `src/prompts/ranking_prompt.txt`
- **成本**: ~$0.01/query (GPT-4o)

### 6.2 多Skill组合策略

#### Top-K Similar
- **描述**: 选择相似度最高的K个Skill
- **参数**: `k`, `similarity_threshold`

#### Diverse Top-K (MMR)
- **描述**: 最大边际相关性，平衡相似度和多样性
- **公式**: `MMR = λ*Sim(query, skill) - (1-λ)*max Sim(skill, selected)`
- **参数**: `lambda=0.5`, `k`

#### Greedy Addition
- **描述**: 贪心添加，每次选择带来最大增益的Skill
- **停止条件**: 增益 < threshold 或 达到K个

#### Domain-Mixed
- **描述**: 从不同领域各选最相似的Skill
- **参数**: `domains`, `skills_per_domain`

#### Cross-Domain
- **描述**: 特定领域组合策略
- **示例**: `Development` + `Testing`, `Data` + `DevOps`

### 6.3 评估指标

| 指标 | 说明 | 适用场景 |
|------|------|----------|
| nDCG@K | 归一化折损累积增益 | 排序质量 |
| MRR@K | 平均倒数排名 | 首个正确位置 |
| Recall@K | 召回率 | 覆盖度 |
| Precision@K | 精确率 | 准确率 |
| Hit@K | 命中率 | 是否存在正确 |
| FullCoverage@K | 全覆盖率 | 多Skill任务 |

## 七、常见问题

### Q1: 如何减少API调用成本？

```python
# 使用缓存
export LLM_CACHE_ENABLED=true

# 减少LLM评估样本数
# 修改 config.yaml -> evaluation.llm_eval.sample_size
```

### Q2: 没有GPU如何运行？

```yaml
# 修改 config.yaml
models:
  embedding:
    device: "cpu"
  reranker:
    device: "cpu"
```

### Q3: 如何处理中文Query？

```python
# 使用中文优化的Embedding模型
models:
  embedding:
    name: "BAAI/bge-large-zh-v1.5"
```

### Q4: 实验运行时间？

| 实验 | CPU | GPU |
|------|-----|-----|
| 单Skill (所有Baseline) | ~2小时 | ~30分钟 |
| 多Skill组合 | ~4小时 | ~1小时 |
| 消融实验 | ~3小时 | ~45分钟 |

## 八、故障排除

### 问题: `CUDA out of memory`

**解决方案**:
```python
# 减小batch_size
# 修改 config.yaml
models:
  embedding:
    batch_size: 8  # 从32减小
```

### 问题: `ModuleNotFoundError: No module named 'faiss'`

**解决方案**:
```bash
# CPU版本
conda install -c pytorch faiss-cpu

# GPU版本
conda install -c pytorch faiss-gpu
```

### 问题: API rate limit

**解决方案**:
```python
# 添加延迟
# 修改 src/utils/api_utils.py
REQUEST_DELAY = 1.0  # 秒
```

## 九、扩展指南

### 添加新的Baseline方法

1. 在 `src/baselines/` 创建新文件
2. 继承 `BaseRetriever` 类
3. 实现 `retrieve(query, k)` 方法
4. 在 `experiments/single_skill/run_all.py` 注册

### 添加新的组合策略

1. 在 `src/composition/` 创建新文件
2. 继承 `BaseCompositionStrategy` 类
3. 实现 `compose(query, skills, k)` 方法
4. 在配置中启用

## 十、参考资源

- [Sentence Transformers文档](https://www.sbert.net/)
- [HuggingFace Transformers](https://huggingface.co/docs/transformers/)
- [FAISS Wiki](https://github.com/facebookresearch/faiss/wiki)
- [OpenAI API文档](https://platform.openai.com/docs/)
