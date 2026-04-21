#!/bin/bash
# Skill格式统一脚本

DATASETS_DIR="${1:-./datasets}"
OUTPUT_DIR="${2:-./unified_skills}"

echo "🔄 Skill格式统一工具"
echo "====================="
echo "输入目录: $DATASETS_DIR"
echo "输出目录: $OUTPUT_DIR"
echo ""

# 创建输出目录
mkdir -p "$OUTPUT_DIR"/{daymade,vercel}

# 处理Daymade skills
echo "📦 处理 Daymade Skills..."
DAYMADE_COUNT=0
if [ -d "$DATASETS_DIR/daymade-skills" ]; then
    for skill_dir in "$DATASETS_DIR/daymade-skills"/*/; do
        if [ -f "$skill_dir/SKILL.md" ]; then
            skill_name=$(basename "$skill_dir")
            target_dir="$OUTPUT_DIR/daymade/$skill_name"
            mkdir -p "$target_dir"

            # 复制SKILL.md
            cp "$skill_dir/SKILL.md" "$target_dir/"

            # 复制references（如果存在）
            if [ -d "$skill_dir/references" ]; then
                cp -r "$skill_dir/references" "$target_dir/"
            fi

            # 创建metadata.json
            cat > "$target_dir/metadata.json" << EOF
{
  "name": "$skill_name",
  "source": "daymade",
  "source_url": "https://github.com/daymade/claude-code-skills/tree/main/$skill_name",
  "normalized_at": "2026-04-18"
}
EOF
            ((DAYMADE_COUNT++))
            echo "  ✓ $skill_name"
        fi
    done
fi
echo "  总计: $DAYMADE_COUNT skills"

# 处理Vercel skills
echo ""
echo "📦 处理 Vercel Skills..."
VERCEL_COUNT=0
if [ -d "$DATASETS_DIR/skills/skills" ]; then
    for skill_dir in "$DATASETS_DIR/skills/skills"/*/; do
        if [ -f "$skill_dir/SKILL.md" ]; then
            skill_name=$(basename "$skill_dir")
            target_dir="$OUTPUT_DIR/vercel/$skill_name"
            mkdir -p "$target_dir"

            # 复制SKILL.md
            cp "$skill_dir/SKILL.md" "$target_dir/"

            # 创建metadata.json
            cat > "$target_dir/metadata.json" << EOF
{
  "name": "$skill_name",
  "source": "vercel-labs",
  "source_url": "https://github.com/vercel-labs/skills/tree/main/skills/$skill_name",
  "normalized_at": "2026-04-18"
}
EOF
            ((VERCEL_COUNT++))
            echo "  ✓ $skill_name"
        fi
    done
fi
echo "  总计: $VERCEL_COUNT skills"

# 生成索引
echo ""
echo "📋 生成索引..."
cat > "$OUTPUT_DIR/index.json" << EOF
{
  "version": "1.0.0",
  "total_skills": $((DAYMADE_COUNT + VERCEL_COUNT)),
  "generated_at": "2026-04-18",
  "sources": {
    "daymade": $DAYMADE_COUNT,
    "vercel": $VERCEL_COUNT
  },
  "skills": [
$(find "$OUTPUT_DIR" -name "metadata.json" -exec cat {} \; | grep '"name"' | sed 's/^/    /' | sed 's/$/,/' | sed '$ s/,$//')
  ]
}
EOF

echo ""
echo "✅ 完成! 共统一 $((DAYMADE_COUNT + VERCEL_COUNT)) 个skills"
echo "📁 输出目录: $OUTPUT_DIR"
