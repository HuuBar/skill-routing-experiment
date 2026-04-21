# Unified Skills 数据集

**生成时间**: 2026-04-18

## 📊 统计概览

| 指标 | 数量 |
|-----|------|
| **总Skills数** | 118 |
| **数据来源** | 5个 |
| **已验证** | 118/118 (100%) |

## 📁 按来源分布

| 来源 | 数量 | 路径 |
|-----|------|------|
| **Vishal** | 55 | `./vishal/` |
| **Daymade** | 44 | `./daymade/` |
| **Anthropics** | 17 | `./anthropics/` |
| **Vercel** | 1 | `./vercel/` |
| **Tddworks** | 1 | `./tddworks/` |

## 🔍 热门Skills

### 开发工具类
- `code-issue-fix` (SWE-bench) - 代码修复
- `github-ops` (Daymade) - GitHub操作
- `terraform-skill` (Daymade) - Terraform管理
- `mcp-builder` (Anthropics) - MCP服务器构建

### 研究分析类
- `deep-research` (Daymade) - 深度研究
- `fact-checker` (Daymade) - 事实核查
- `competitors-analysis` (Daymade) - 竞品分析

### 生产力工具类
- `excel-automation` (Daymade) - Excel自动化
- `capture-screen` (Daymade) - 屏幕捕获
- `continue-claude-work` (Daymade) - 继续工作

### 设计创意类
- `ui-designer` (Daymade) - UI设计
- `algorithmic-art` (Anthropics) - 算法艺术
- `brand-guidelines` (Anthropics) - 品牌指南

## 📂 目录结构

```
unified_skills/
├── index.json                 # 总索引
├── README.md                  # 本文件
├── daymade/                   # 44 skills
│   ├── deep-research/
│   ├── excel-automation/
│   ├── github-ops/
│   └── ...
├── vercel/                    # 1 skill
│   └── find-skills/
├── vishal/                    # 55 skills
│   ├── advanced-text-search-matching/
│   ├── ai-model-cascade/
│   └── ...
├── anthropics/                # 17 skills
│   ├── algorithmic-art/
│   ├── brand-guidelines/
│   ├── mcp-builder/
│   └── ...
└── tddworks/                  # 1 skill
    └── claude-skill/
```

## 🚀 使用方法

### 查看Skill详情
```bash
cat unified_skills/daymade/deep-research/SKILL.md
```

### 安装到Claude Code
```bash
# 安装单个skill
cp -r unified_skills/daymade/deep-research ~/.claude/skills/

# 安装整个来源
cp -r unified_skills/daymade/* ~/.claude/skills/

# 或使用skills CLI
npx skills add daymade/claude-code-skills
```

### 按分类查找
```bash
# 查找所有研究类skills
grep -r "research\|analysis" unified_skills/*/ --include="SKILL.md" -l

# 查找所有开发类skills
grep -r "code\|dev\|github" unified_skills/*/ --include="SKILL.md" -l
```

## 📥 数据来源

| 来源 | 仓库URL |
|-----|---------|
| Daymade | https://github.com/daymade/claude-code-skills |
| Vercel | https://github.com/vercel-labs/skills |
| Vishal | https://github.com/vishalsachdev/claude-skills |
| Anthropic | https://github.com/anthropics/skills |
| Tddworks | https://github.com/tddworks/claude-skills |

## 🔄 更新方法

```bash
# 更新所有来源
cd datasets/daymade-skills && git pull
cd datasets/skills && git pull
cd datasets/vishal-skills && git pull
cd datasets/anthropics-skills && git pull
cd datasets/tddworks-skills && git pull

# 重新整理
bash scripts/organize_skills.sh
```

## 📝 格式说明

所有skills已统一为以下格式：

```
skill-name/
├── SKILL.md              # 主文件 (Markdown + YAML frontmatter)
├── metadata.json         # 元数据 (来源、作者等)
└── references/           # 参考文件 (可选)
    └── ...
```

### SKILL.md 结构
```markdown
---
name: skill-name
description: Skill description
type: skill
version: 1.0.0
---

# Skill Title

## When to Use
...

## Workflow
...
```

## ⚠️ 注意事项

1. 所有skills遵循相同的SKILL.md格式
2. metadata.json包含来源信息，便于追溯
3. references目录包含skill的辅助文件
4. 使用前请验证skill的功能和安全性

## 🔗 相关链接

- [详细研究报告](../skill-dataset-research.md)
- [数据集分类](../datasets/DATASET_CLASSIFICATION.md)
- [快速开始](../datasets/QUICK_START.md)

---

*数据集由 Claude Code 自动生成*
