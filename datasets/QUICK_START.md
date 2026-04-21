# Skill 数据集快速使用指南

本指南帮助您快速开始使用已下载的数据集。

## 环境要求

```bash
# Python 3.8+
python --version

# 推荐安装的包
pip install datasets huggingface_hub swebench
```

---

## 1. SWE-bench (代码修复数据集)

### 1.1 安装

```bash
cd SWE-bench
pip install -e .
```

### 1.2 查看数据结构

```python
import json

# 查看数据集元数据
with open('swebench/harness/constants/python.py', 'r') as f:
    content = f.read()
    print(content[:1000])
```

### 1.3 运行示例评估

```bash
# 查看帮助
python -m swebench.harness --help

# 下载示例预测文件进行测试
# 注意: 完整评估需要Docker环境
```

### 1.4 数据集格式

```json
{
  "repo": "django/django",
  "instance_id": "django-1234",
  "base_commit": "abc123...",
  "patch": "diff content...",
  "test_patch": "test diff content...",
  "problem_statement": "Issue description..."
}
```

---

## 2. AI Agent Benchmark Compendium

### 2.1 查看文档

```bash
cat ai-agent-benchmark-compendium/README.md
```

### 2.2 获取数据集链接

该仓库主要是文档汇总，需要单独下载各个数据集：

```bash
# 示例: 下载GAIA
python -c "
from datasets import load_dataset
ds = load_dataset('gaia-benchmark/GAIA', '2023_all')
print(ds)
"
```

### 2.3 主要数据集快速下载

```bash
# 创建下载脚本
cat > download_hf_datasets.py << 'EOF'
from datasets import load_dataset
import sys

datasets_to_download = [
    ('gaia-benchmark/GAIA', '2023_all'),
    ('gorilla-llm/Berkeley-Function-Calling-Leaderboard', None),
    ('Maurus/ToolBench', None),
]

for dataset_name, config in datasets_to_download:
    try:
        print(f"Downloading {dataset_name}...")
        if config:
            ds = load_dataset(dataset_name, config)
        else:
            ds = load_dataset(dataset_name)
        print(f"✓ {dataset_name} downloaded successfully")
        print(f"  Size: {ds}")
    except Exception as e:
        print(f"✗ {dataset_name} failed: {e}")
EOF

python download_hf_datasets.py
```

---

## 3. Vercel Skills

### 3.1 安装到Claude Code

```bash
# 全局安装
npx skills add vercel-labs/skills

# 或安装特定skill
npx skills add vercel-labs/skills --skill find-skills --agent claude-code
```

### 3.2 本地查看

```bash
# 查看skill内容
cat skills/skills/find-skills/SKILL.md
```

### 3.3 验证格式

```bash
# 使用我们的验证脚本
python ../scripts/validate_skill.py skills/skills/find-skills/SKILL.md
```

---

## 4. Daymade Skills

### 4.1 等待下载完成

检查下载状态：
```bash
ls -la daymade-skills/
```

### 4.2 安装使用

```bash
# 安装所有skills
npx skills add daymade/claude-code-skills

# 或安装特定skill
npx skills add daymade/claude-code-skills --skill deep-research
```

---

## 5. 构建统一数据集

### 5.1 使用我们的数据集构建器

```bash
# 运行数据集构建脚本
python ../scripts/fetch_datasets.py --dataset vercel-skills daymade-skills

# 或使用验证器扫描目录
python ../scripts/validate_skill.py ./skills --output ./verified_dataset
```

### 5.2 手动构建

```bash
# 创建统一目录结构
mkdir -p unified_dataset/{benchmarks,skills,docs}

# 复制数据
cp -r SWE-bench/swebench unified_dataset/benchmarks/
cp -r skills/skills/* unified_dataset/skills/

# 生成索引
cat > unified_dataset/index.json << 'EOF'
{
  "version": "1.0.0",
  "created_at": "2026-04-18",
  "datasets": {
    "benchmarks": ["SWE-bench"],
    "skills": ["vercel-skills"],
    "docs": ["ai-agent-benchmark-compendium"]
  }
}
EOF
```

---

## 6. 验证检查清单

### 6.1 结构验证

```bash
# 检查所有下载的数据集
echo "=== Checking downloaded datasets ==="
for dir in SWE-bench ai-agent-benchmark-compendium skills daymade-skills; do
    if [ -d "$dir" ]; then
        echo "✓ $dir exists"
        count=$(find $dir -type f 2>/dev/null | wc -l)
        echo "  Files: $count"
    else
        echo "✗ $dir not found"
    fi
done
```

### 6.2 内容验证

```bash
# 验证Vercel skills
echo "=== Verifying Vercel Skills ==="
for skill in skills/skills/*/; do
    if [ -f "$skill/SKILL.md" ]; then
        name=$(grep "^name:" "$skill/SKILL.md" | head -1)
        echo "✓ $(basename $skill): $name"
    fi
done
```

---

## 7. 常见问题

### Q: SWE-bench评估需要Docker?
A: 是的，完整评估需要在Docker环境中运行以确保隔离性。

### Q: HuggingFace数据集下载慢?
A: 可以使用镜像或设置HF_ENDPOINT:
```bash
export HF_ENDPOINT=https://hf-mirror.com
```

### Q: Skills安装失败?
A: 确保Node.js版本 >= 16:
```bash
node --version
```

---

## 8. 下一步

1. **SkillsBench**: 发送邮件联系作者获取数据集
2. **更多HuggingFace数据集**: 运行download_hf_datasets.py
3. **验证所有skills**: 使用validate_skill.py扫描所有下载的skills
4. **构建评估pipeline**: 基于SWE-bench框架

---

## 相关文档

- [数据集分类报告](./DATASET_CLASSIFICATION.md)
- [联系SkillsBench作者](../contact-skillsbench-authors.md)
- [详细研究报告](../skill-dataset-research.md)

---

*生成时间: 2026-04-18*
