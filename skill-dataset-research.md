# Skill 数据集研究：来源、格式与验证方法

## 一、现有研究及其数据来源

### 1.1 主要基准测试（Benchmarks）

| 基准名称 | 规模 | 任务类型 | 数据来源 | 链接 |
|---------|------|---------|---------|------|
| **SkillsBench** (2025) | 47,150 skills, 84 tasks | 多领域技能评估 | Claude Code生态(28,412) + 开源(12,847) + 企业(5,891) | [论文](https://arxiv.org/html/2602.12670v1) |
| **SWE-bench** | 2,294 issues | 代码修复 | 真实GitHub issues (12+ Python repos) | [GitHub](https://github.com/princeton-nlp/SWE-bench) |
| **BFCL** (Berkeley Function Calling) | 多种函数调用场景 | 函数调用评估 | 合成+真实API | [Leaderboard](https://gorilla.cs.berkeley.edu/leaderboard.html) |
| **GAIA** | 466 questions | 通用AI助手 | 人工设计+真实场景 | [Hugging Face](https://huggingface.co/datasets/gaia-benchmark/GAIA) |
| **AgentBench** | 8个环境 | 多维度Agent能力 | 合成环境 | [GitHub](https://github.com/THUDM/AgentBench) |
| **OSWorld** | 369 tasks | 计算机操作 | 真实操作系统交互 | [项目页](https://os-world.github.io/) |
| **MCPMark** | 127 tasks | MCP协议测试 | Notion/GitHub/PostgreSQL等 | [评测](https://www.klavis.ai/blog/function-calling-and-agentic-ai-in-2025) |

### 1.2 领域专用数据集

| 数据集 | 领域 | 规模 | 数据来源 |
|-------|------|------|---------|
| **ToolBench** | 工具使用 | 16,000+ APIs | 真实RESTful APIs |
| **Mind2Web** | 网页操作 | 2,000+ websites | 真实网站交互 |
| **WorkArena++** | 企业工作流 | 682 tasks | ServiceNow平台 |
| **WebArena** | 网页导航 | 812 tasks | 模拟Web环境 |
| **ADE-bench** | 数据工程 | 43 tasks | Airbnb/F1/Asana等项目 |
| **Terminal-Bench 2.0** | 终端操作 | 89 tasks | 命令行环境 |
| **VideoGUI** | GUI操作 | 86复杂任务, 2.7K actions | Photoshop/Stable Diffusion等 |
| **LeetCodeDataset** (2025) | 代码生成 | 2,869 Python题 | LeetCode平台 |

### 1.3 Claude Code 特定研究

| 研究 | 关键发现 | 数据来源 |
|-----|---------|---------|
| **SkillsBench (Li et al., 2025)** | Skills平均提升+16.2pp性能 | 47K skills大规模评估 |
| **ADE-bench 研究** | Model Creation +25pp, Debugging +15pp | 43个数据工程任务 |
| **Claude Code Skill Activation** | Forced-eval hooks达到100%激活 | 22个测试用例 |
| **Skill Creator Benchmark** | Pass rate +9.5%, 时间-9.9% | 21个skill测试 |

---

## 二、社区开源Skill资源

### 2.1 官方/半官方仓库

| 仓库 | 维护者 | 技能数量 | 特色 | 获取方式 |
|-----|-------|---------|------|---------|
| **anthropics/skills** | Anthropic | 基础技能集 | skill-creator等官方技能 | `claude skills add` |
| **vercel-labs/skills** | Vercel | 多领域 | find-skills, agent-browser | `npx skills add vercel-labs/skills` |
| **microsoft/playwright-cli** | Microsoft | 浏览器自动化 | Playwright集成 | `npx skills add microsoft/playwright-cli` |

### 2.2 社区热门仓库

| 仓库 | 维护者 | 技能亮点 | 许可证 |
|-----|-------|---------|-------|
| **daymade/claude-code-skills** | daymade | 40+生产级技能，含deep-research/prompt-optimizer | 开源 |
| **女娲.skill** | Huashu | 名人决策模型(Jobs/Musk/Munger) | MIT |
| **obra/superpowers** | obra | 头脑风暴与创意技能 | 开源 |
| **minimax-ai/skills** | minimax | 全栈开发技能集 | 开源 |

### 2.3 技能分类统计 (731+ 公开仓库)

```
├── 开发工具 (Development Tools)
│   ├── repomix-unmixer
│   ├── excel-automation
│   ├── macos-cleaner
│   └── capture-screen
├── AI/研究 (AI/Research)
│   ├── deep-research
│   ├── transcript-fixer
│   ├── prompt-optimizer (EARS方法论)
│   └── meeting-minutes-taker
├── 商业分析 (Business Analysis)
│   ├── competitors-analysis
│   ├── product-analysis
│   └── financial-data-collector
├── DevOps/安全
│   └── tunnel-doctor (Tailscale/VPN修复)
└── 其他
    └── statusline-generator
```

---

## 三、统一数据格式

### 3.1 Skill文件结构标准

Skills采用**Markdown格式**，遵循Agent Skills开放标准：

```markdown
---
name: skill-name
description: 一句话描述技能用途
type: skill  # skill, agent, tool
---

# Skill名称

## 概述
技能功能描述...

## 使用场景
- 场景1
- 场景2

## 触发模式
- `/command-name` - 命令触发
- 自动触发: 当检测到xxx模式时

## 工作流
1. 步骤1
2. 步骤2

## 参考文件
- [文件1](path/to/file1)
- [文件2](path/to/file2)
```

### 3.2 存储位置

| 位置 | 用途 | 加载优先级 |
|-----|------|----------|
| `~/.claude/skills/` | 用户全局skills | 低 |
| `./.claude/skills/` | 项目特定skills | 高 |
| 远程仓库 | 共享skills | 需安装 |

### 3.3 安装命令

```bash
# 通过skills CLI安装
npx skills add <owner/repo>
npx skills add <owner/repo> --skill <skill-name> --agent claude-code

# Claude Code插件安装
claude plugin install <skill-name>@<namespace>

# 示例
npx skills add https://github.com/microsoft/playwright-cli
npx skills add vercel-labs/skills --skill find-skills --agent claude-code
```

---

## 四、验证方法与可行性评估

### 4.1 数据来源验证矩阵

| 数据源 | 可验证性 | 获取难度 | 质量 | 推荐度 |
|-------|---------|---------|------|-------|
| **SkillsBench (47K skills)** | 高 - 论文公开数据集 | 中 - 需联系作者 | 极高 | ⭐⭐⭐⭐⭐ |
| **SWE-bench** | 高 - 完全开源 | 低 - GitHub直接下载 | 高 | ⭐⭐⭐⭐⭐ |
| **BFCL** | 高 - 公开leaderboard | 低 - 官网下载 | 高 | ⭐⭐⭐⭐⭐ |
| **Claude Code官方skills** | 高 - 官方维护 | 低 - 内置安装 | 极高 | ⭐⭐⭐⭐⭐ |
| **GitHub社区skills (731+)** | 中 - 需筛选 | 低 - 直接clone | 中-高 | ⭐⭐⭐⭐ |
| **ToolBench** | 高 - 开源 | 低 - HuggingFace | 高 | ⭐⭐⭐⭐ |
| **GAIA** | 高 - 开源 | 低 - HuggingFace | 高 | ⭐⭐⭐⭐ |
| **企业数据集** | 低 - 通常不公开 | 高 - 需合作 | 极高 | ⭐⭐⭐ |

### 4.2 验证方法

#### 方法1: 自动化测试验证

```python
# 示例验证框架
class SkillValidator:
    def __init__(self, skill_path):
        self.skill = load_skill(skill_path)

    def validate_structure(self):
        """验证文件结构是否符合规范"""
        assert 'name' in self.skill.frontmatter
        assert 'description' in self.skill.frontmatter
        assert self.skill.content is not None

    def validate_execution(self, test_cases):
        """在测试用例上执行验证"""
        results = []
        for case in test_cases:
            result = self.execute_skill(case.input)
            results.append({
                'input': case.input,
                'expected': case.expected,
                'actual': result,
                'pass': result == case.expected
            })
        return results
```

#### 方法2: 基准测试验证

| 基准 | 验证命令/方法 | 输出指标 |
|-----|-------------|---------|
| SkillsBench | 联系论文作者获取数据集 | 准确率, 覆盖率 |
| SWE-bench | `python -m swebench.harness` | Pass@1, Pass@k |
| BFCL | 提交到leaderboard | 函数调用准确率 |
| MCPMark | 参考[评测脚本](https://www.klavis.ai/blog) | pass@1, pass@4, 成本 |

#### 方法3: 社区验证

```bash
# 1. 获取社区skills
git clone https://github.com/daymade/claude-code-skills.git
cd claude-code-skills

# 2. 统计技能数量和分类
find . -name "*.md" | wc -l
find . -name "SKILL.md" -exec grep -l "name:" {} \;

# 3. 验证安装可行性
npx skills add ./local-path --dry-run
```

### 4.3 推荐数据获取路径

```
阶段1: 快速启动 (1-2天)
├── 下载SWE-bench数据集 (github.com/princeton-nlp/SWE-bench)
├── 下载GAIA数据集 (huggingface.co/datasets/gaia-benchmark/GAIA)
└── 安装vercel-labs/skills和daymade/claude-code-skills

阶段2: 深度研究 (1周)
├── 申请SkillsBench数据集 (邮件联系论文作者)
├── 爬取GitHub 731+ skills仓库元数据
└── 建立ToolBench子集 (按领域筛选)

阶段3: 构建自定义数据集 (2周+)
├── 基于Claude Code创建新skills
├── 使用skill-creator生成测试用例
└── 在SkillsBench框架下评估
```

---

## 五、关键资源链接

### 论文与研究
- [SkillsBench Paper](https://arxiv.org/html/2602.12670v1)
- [Skill Distillation Research](https://arxiv.org/html/2604.01608v1)
- [LeetCodeDataset Paper](https://arxiv.org/pdf/2504.14655)

### 基准与数据集
- [AI Agent Benchmark Compendium](https://github.com/philschmid/ai-agent-benchmark-compendium) - 50+基准汇总
- [BFCL Leaderboard](https://gorilla.cs.berkeley.edu/leaderboard.html)
- [MCPMark评测](https://www.klavis.ai/blog/function-calling-and-agentic-ai-in-2025)

### 社区资源
- [Claude Code Skills GitHub Topic](https://github.com/topics/claude-code-skills)
- [daymade/claude-code-skills](https://github.com/daymade/claude-code-skills)
- [AgentStudio Toolkit](https://skyworkai.github.io/agent-studio/)

### 工具
- [Skills CLI](https://github.com/anthropics/skills) - `npx skills`
- [Skill Creator Guide](https://www.nathanonn.com/claude-code-skill-creator-guide/)

---

## 六、数据格式转换建议

如需统一不同来源的数据格式，建议采用以下中间格式：

```json
{
  "skill_id": "unique-identifier",
  "name": "skill-name",
  "source": "repository-name",
  "source_url": "https://github.com/...",
  "type": "skill|agent|tool",
  "domain": ["software-engineering", "data-analysis"],
  "content": {
    "markdown": "...",
    "frontmatter": {...}
  },
  "test_cases": [
    {"input": "...", "expected_output": "...", "tags": [...]}
  ],
  "metadata": {
    "author": "...",
    "license": "MIT",
    "created_at": "2025-01-01",
    "verified": true
  }
}
```

---

*文档生成时间: 2026-04-18*
*数据来源: 公开论文、GitHub仓库、官方文档*
