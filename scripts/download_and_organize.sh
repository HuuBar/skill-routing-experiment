#!/bin/bash
# 带实时进度条的Skill下载和整理脚本

set -e

DATASETS_DIR="${1:-./datasets}"
OUTPUT_DIR="${2:-./unified_skills}"
REPOS_FILE="${3:-./repos_to_download.txt}"

# 颜色定义
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# 进度条函数
progress_bar() {
    local current=$1
    local total=$2
    local width=50
    local percentage=$((current * 100 / total))
    local filled=$((current * width / total))
    local empty=$((width - filled))

    printf "\r["
    printf "%${filled}s" | tr ' ' '█'
    printf "%${empty}s" | tr ' ' '░'
    printf "] %3d%% (%d/%d)" "$percentage" "$current" "$total"
}

# 显示进度信息
show_progress() {
    local step=$1
    local total=$2
    local message=$3
    echo -e "${BLUE}[步骤 $step/$total]${NC} $message"
}

# 创建目录
mkdir -p "$DATASETS_DIR"
mkdir -p "$OUTPUT_DIR"

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  Skill数据集下载和整理工具${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "数据集目录: $DATASETS_DIR"
echo "输出目录: $OUTPUT_DIR"
echo ""

# 定义要下载的仓库
# 格式: "仓库URL|目标目录名|描述"
REPOS=(
    "https://github.com/anthropics/skills.git|anthropics-skills|Anthropic官方skills"
    "https://github.com/pirmax/claude-code-skills.git|pirmax-skills|社区skills集合"
    "https://github.com/vishalsachdev/claude-skills.git|vishal-skills|个人skills集合"
    "https://github.com/tddworks/claude-skills.git|tddworks-skills|TDD works skills"
    "https://github.com/asadm/claude-code-skills.git|asadm-skills|Asadm skills"
    "https://github.com/PaulRBerg/dot-agents.git|dot-agents|多平台agents"
    "https://github.com/s2005/claude-code-skill-template.git|skill-template|Skill模板"
    "https://github.com/WalletConnect/skills.git|walletconnect-skills|WalletConnect skills"
)

TOTAL_STEPS=4
CURRENT_STEP=0

# ============================================
# 步骤1: 下载GitHub仓库
# ============================================
CURRENT_STEP=$((CURRENT_STEP + 1))
show_progress $CURRENT_STEP $TOTAL_STEPS "下载GitHub仓库..."
echo ""

TOTAL_REPOS=${#REPOS[@]}
SUCCESS_COUNT=0
FAILED_REPOS=()

for i in "${!REPOS[@]}"; do
    IFS='|' read -r url dir_name description <<< "${REPOS[$i]}"

    progress_bar $((i + 1)) $TOTAL_REPOS
    echo -n "  $description"

    target_dir="$DATASETS_DIR/$dir_name"

    if [ -d "$target_dir" ]; then
        echo -e " ${YELLOW}[已存在]${NC}"
        ((SUCCESS_COUNT++))
    else
        if git clone --depth 1 "$url" "$target_dir" 2>/dev/null; then
            echo -e " ${GREEN}[成功]${NC}"
            ((SUCCESS_COUNT++))
        else
            echo -e " ${RED}[失败]${NC}"
            FAILED_REPOS+=("$description")
        fi
    fi
done

echo ""
echo -e "下载完成: ${GREEN}$SUCCESS_COUNT${NC}/${TOTAL_REPOS} 成功"
if [ ${#FAILED_REPOS[@]} -gt 0 ]; then
    echo -e "${RED}失败的仓库:${NC}"
    for repo in "${FAILED_REPOS[@]}"; do
        echo "  - $repo"
    done
fi
echo ""

# ============================================
# 步骤2: 统计所有skills
# ============================================
CURRENT_STEP=$((CURRENT_STEP + 1))
show_progress $CURRENT_STEP $TOTAL_STEPS "扫描所有skills..."
echo ""

TOTAL_SKILLS=0
SKILL_SOURCES=()

# 扫描每个下载的仓库
for dir in "$DATASETS_DIR"/*/; do
    if [ -d "$dir" ]; then
        dir_name=$(basename "$dir")
        skill_count=$(find "$dir" -name "SKILL.md" -type f 2>/dev/null | wc -l)

        if [ $skill_count -gt 0 ]; then
            echo -e "  ${BLUE}$dir_name${NC}: ${GREEN}$skill_count${NC} skills"
            TOTAL_SKILLS=$((TOTAL_SKILLS + skill_count))
            SKILL_SOURCES+=("$dir_name|$skill_count")
        fi
    fi
done

echo ""
echo -e "总计发现: ${GREEN}$TOTAL_SKILLS${NC} skills"
echo ""

# ============================================
# 步骤3: 统一格式整理
# ============================================
CURRENT_STEP=$((CURRENT_STEP + 1))
show_progress $CURRENT_STEP $TOTAL_STEPS "统一格式整理..."
echo ""

PROCESSED=0

# 处理每个仓库的skills
for entry in "${SKILL_SOURCES[@]}"; do
    IFS='|' read -r source_name count <<< "$entry"

    source_dir="$DATASETS_DIR/$source_name"
    target_dir="$OUTPUT_DIR/$source_name"
    mkdir -p "$target_dir"

    # 找到所有SKILL.md并复制
    find "$source_dir" -name "SKILL.md" -type f 2>/dev/null | while read skill_file; do
        skill_dir=$(dirname "$skill_file")
        skill_name=$(basename "$skill_dir")

        # 如果skill_name是skills或SKILL，取父目录名
        if [[ "$skill_name" =~ ^(skills|SKILL)$ ]]; then
            skill_name=$(basename "$(dirname "$skill_dir")")
        fi

        # 创建目标目录
        dest_dir="$target_dir/$skill_name"
        mkdir -p "$dest_dir"

        # 复制SKILL.md
        cp "$skill_file" "$dest_dir/"

        # 复制references目录（如果存在）
        if [ -d "$skill_dir/references" ]; then
            cp -r "$skill_dir/references" "$dest_dir/"
        fi

        # 创建metadata.json
        cat > "$dest_dir/metadata.json" << EOF
{
  "name": "$skill_name",
  "source": "$source_name",
  "source_url": "https://github.com/$source_name",
  "original_path": "$skill_file",
  "normalized_at": "$(date -u +%Y-%m-%d)"
}
EOF

        ((PROCESSED++))
        progress_bar $PROCESSED $TOTAL_SKILLS
    done

done

echo ""
echo -e "整理完成: ${GREEN}$PROCESSED${NC} skills"
echo ""

# ============================================
# 步骤4: 生成索引和报告
# ============================================
CURRENT_STEP=$((CURRENT_STEP + 1))
show_progress $CURRENT_STEP $TOTAL_STEPS "生成索引和报告..."
echo ""

# 生成索引文件
cat > "$OUTPUT_DIR/index.json" << EOF
{
  "version": "1.0.0",
  "generated_at": "$(date -u +%Y-%m-%dT%H:%M:%SZ)",
  "total_skills": $PROCESSED,
  "sources": [
$(for entry in "${SKILL_SOURCES[@]}"; do
    IFS='|' read -r name count <<< "$entry"
    echo "    {\"name\": \"$name\", \"count\": $count},"
done | sed '$ s/,$//')
  ],
  "skills_by_source": {
$(for entry in "${SKILL_SOURCES[@]}"; do
    IFS='|' read -r name count <<< "$entry"
    skills=$(find "$OUTPUT_DIR/$name" -name "metadata.json" -exec cat {} \; 2>/dev/null | grep '"name"' | sed 's/.*"name": "\([^"]*\)".*/"\1"/' | tr '\n' ',' | sed 's/,$//')
    echo "    \"$name\": [$skills],"
done | sed '$ s/,$//')
  }
}
EOF

echo -e "  ${GREEN}✓${NC} 索引文件: $OUTPUT_DIR/index.json"

# 生成分类报告
cat > "$OUTPUT_DIR/REPORT.md" << EOF
# Skill数据集整理报告

**生成时间**: $(date -u +"%Y-%m-%d %H:%M:%S UTC")

## 统计概览

- **总Skills数**: $PROCESSED
- **数据来源数**: ${#SKILL_SOURCES[@]}

## 按来源分布

| 来源 | Skills数量 |
|------|-----------|
$(for entry in "${SKILL_SOURCES[@]}"; do
    IFS='|' read -r name count <<< "$entry"
    echo "| $name | $count |"
done)

## 目录结构

\`\`\`
unified_skills/
$(for entry in "${SKILL_SOURCES[@]}"; do
    IFS='|' read -r name count <<< "$entry"
    echo "├── $name/"
    find "$OUTPUT_DIR/$name" -maxdepth 1 -type d 2>/dev/null | tail -n +2 | head -5 | while read dir; do
        skill=$(basename "$dir")
        echo "│   ├── $skill/"
    done
    if [ $count -gt 5 ]; then
        echo "│   └── ... ($((count - 5)) more)"
    fi
done)
\`\`\`

## 使用方法

### 查看特定skill
\`\`\`bash
cat unified_skills/[source]/[skill-name]/SKILL.md
\`\`\`

### 安装到Claude Code
\`\`\`bash
# 单个skill
cp -r unified_skills/[source]/[skill-name] ~/.claude/skills/

# 或整个来源
cp -r unified_skills/[source]/* ~/.claude/skills/
\`\`\`

## 注意事项

1. 所有skills已统一为相同格式
2. 每个skill包含metadata.json记录来源信息
3. references目录（如果存在）已一并复制

---
*由 download_and_organize.sh 自动生成*
EOF

echo -e "  ${GREEN}✓${NC} 报告文件: $OUTPUT_DIR/REPORT.md"

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  全部完成!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "总Skills数: ${GREEN}$PROCESSED${NC}"
echo -e "输出目录: ${BLUE}$OUTPUT_DIR${NC}"
echo ""
echo "下一步:"
echo "  1. 查看报告: cat $OUTPUT_DIR/REPORT.md"
echo "  2. 查看索引: cat $OUTPUT_DIR/index.json"
echo "  3. 安装skill: cp -r $OUTPUT_DIR/[source]/[skill] ~/.claude/skills/"
echo ""
