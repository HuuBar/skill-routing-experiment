#!/usr/bin/env python3
"""
Skill格式统一工具
将不同来源的skill转换为统一格式
"""

import os
import re
import yaml
import json
import shutil
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
import argparse


@dataclass
class SkillMetadata:
    """Skill元数据结构"""
    name: str
    description: str
    type: str = "skill"
    version: str = "1.0.0"
    author: str = ""
    tags: List[str] = None
    source: str = ""
    source_url: str = ""

    def __post_init__(self):
        if self.tags is None:
            self.tags = []


class SkillNormalizer:
    """Skill格式统一器"""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.normalized_skills = []

    def parse_skill(self, skill_path: str) -> Tuple[Optional[Dict], Optional[str], Optional[str]]:
        """解析skill文件"""
        try:
            with open(skill_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 匹配YAML frontmatter
            pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
            match = re.match(pattern, content, re.DOTALL)

            if not match:
                return None, None, None

            frontmatter_text = match.group(1)
            markdown_body = match.group(2)

            try:
                frontmatter = yaml.safe_load(frontmatter_text)
            except yaml.YAMLError as e:
                print(f"  ⚠️  YAML解析错误: {e}")
                return None, None, None

            return frontmatter, markdown_body, content

        except Exception as e:
            print(f"  ⚠️  读取文件错误: {e}")
            return None, None, None

    def normalize_daymade_skill(self, skill_dir: str) -> Optional[Dict]:
        """处理Daymade格式的skill"""
        skill_path = Path(skill_dir)
        skill_name = skill_path.name
        skill_file = skill_path / "SKILL.md"

        if not skill_file.exists():
            return None

        frontmatter, body, original = self.parse_skill(str(skill_file))
        if not frontmatter:
            return None

        # 检查是否有references目录
        references_dir = skill_path / "references"
        has_references = references_dir.exists() and any(references_dir.iterdir())

        return {
            'name': frontmatter.get('name', skill_name),
            'description': frontmatter.get('description', ''),
            'type': frontmatter.get('type', 'skill'),
            'version': frontmatter.get('version', '1.0.0'),
            'author': frontmatter.get('author', 'daymade'),
            'tags': frontmatter.get('tags', []),
            'source': 'daymade',
            'source_url': f"https://github.com/daymade/claude-code-skills/tree/main/{skill_name}",
            'has_references': has_references,
            'content': original,
            'original_path': str(skill_file)
        }

    def normalize_vercel_skill(self, skill_dir: str) -> Optional[Dict]:
        """处理Vercel格式的skill"""
        skill_path = Path(skill_dir)
        skill_name = skill_path.name
        skill_file = skill_path / "SKILL.md"

        if not skill_file.exists():
            return None

        frontmatter, body, original = self.parse_skill(str(skill_file))
        if not frontmatter:
            return None

        return {
            'name': frontmatter.get('name', skill_name),
            'description': frontmatter.get('description', ''),
            'type': frontmatter.get('type', 'skill'),
            'version': frontmatter.get('version', '1.0.0'),
            'author': frontmatter.get('author', 'vercel-labs'),
            'tags': frontmatter.get('tags', []),
            'source': 'vercel-labs',
            'source_url': f"https://github.com/vercel-labs/skills/tree/main/skills/{skill_name}",
            'has_references': False,
            'content': original,
            'original_path': str(skill_file)
        }

    def create_unified_structure(self, skill_data: Dict, target_dir: Path):
        """创建统一格式的skill结构"""
        skill_name = skill_data['name']
        skill_dir = target_dir / skill_name
        skill_dir.mkdir(parents=True, exist_ok=True)

        # 创建统一格式的SKILL.md
        unified_content = self._generate_unified_skill_md(skill_data)
        skill_file = skill_dir / "SKILL.md"
        with open(skill_file, 'w', encoding='utf-8') as f:
            f.write(unified_content)

        # 创建metadata.json
        metadata = {
            'name': skill_data['name'],
            'description': skill_data['description'],
            'type': skill_data['type'],
            'version': skill_data['version'],
            'author': skill_data['author'],
            'tags': skill_data['tags'],
            'source': skill_data['source'],
            'source_url': skill_data['source_url'],
            'has_references': skill_data['has_references'],
            'normalized_at': '2026-04-18'
        }
        metadata_file = skill_dir / "metadata.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        # 如果有references，复制它们
        if skill_data['has_references'] and 'original_path' in skill_data:
            original_dir = Path(skill_data['original_path']).parent
            references_src = original_dir / "references"
            if references_src.exists():
                references_dst = skill_dir / "references"
                if references_dst.exists():
                    shutil.rmtree(references_dst)
                shutil.copytree(references_src, references_dst)

        return skill_dir

    def _generate_unified_skill_md(self, skill_data: Dict) -> str:
        """生成统一格式的SKILL.md"""
        lines = [
            "---",
            f"name: {skill_data['name']}",
            f"description: |",
        ]

        # 处理多行描述
        desc_lines = skill_data['description'].strip().split('\n')
        for line in desc_lines:
            lines.append(f"  {line}")

        lines.extend([
            f"type: {skill_data['type']}",
            f"version: {skill_data['version']}",
            f"author: {skill_data['author']}",
        ])

        if skill_data['tags']:
            tags_str = ', '.join(skill_data['tags'])
            lines.append(f"tags: [{tags_str}]")

        lines.extend([
            f"source: {skill_data['source']}",
            f"source_url: {skill_data['source_url']}",
            "---",
            "",
        ])

        # 解析原始内容中的body部分
        _, body, _ = self.parse_skill(skill_data['original_path'])
        if body:
            lines.append(body.strip())

        return '\n'.join(lines)

    def normalize_daymade_skills(self, daymade_dir: str) -> List[Dict]:
        """批量处理Daymade skills"""
        print("\n📦 处理 Daymade Skills...")
        daymade_path = Path(daymade_dir)
        skills = []

        for skill_dir in daymade_path.iterdir():
            if skill_dir.is_dir() and not skill_dir.name.startswith('.'):
                skill_file = skill_dir / "SKILL.md"
                if skill_file.exists():
                    skill_data = self.normalize_daymade_skill(str(skill_dir))
                    if skill_data:
                        skills.append(skill_data)
                        print(f"  ✓ {skill_data['name']}")

        print(f"  总计: {len(skills)} skills")
        return skills

    def normalize_vercel_skills(self, vercel_dir: str) -> List[Dict]:
        """批量处理Vercel skills"""
        print("\n📦 处理 Vercel Skills...")
        vercel_path = Path(vercel_dir)
        skills = []

        skills_dir = vercel_path / "skills"
        if not skills_dir.exists():
            print("  ⚠️  未找到skills目录")
            return skills

        for skill_dir in skills_dir.iterdir():
            if skill_dir.is_dir() and not skill_dir.name.startswith('.'):
                skill_file = skill_dir / "SKILL.md"
                if skill_file.exists():
                    skill_data = self.normalize_vercel_skill(str(skill_dir))
                    if skill_data:
                        skills.append(skill_data)
                        print(f"  ✓ {skill_data['name']}")

        print(f"  总计: {len(skills)} skills")
        return skills

    def normalize_all(self, datasets_dir: str):
        """统一所有skill格式"""
        datasets_path = Path(datasets_dir)
        unified_dir = self.output_dir / "unified_skills"
        unified_dir.mkdir(parents=True, exist_ok=True)

        all_skills = []

        # 处理Daymade skills
        daymade_dir = datasets_path / "daymade-skills"
        if daymade_dir.exists():
            daymade_skills = self.normalize_daymade_skills(str(daymade_dir))
            all_skills.extend(daymade_skills)

            # 创建统一结构
            daymade_unified = unified_dir / "daymade"
            for skill in daymade_skills:
                self.create_unified_structure(skill, daymade_unified)

        # 处理Vercel skills
        vercel_dir = datasets_path / "skills"
        if vercel_dir.exists():
            vercel_skills = self.normalize_vercel_skills(str(vercel_dir))
            all_skills.extend(vercel_skills)

            # 创建统一结构
            vercel_unified = unified_dir / "vercel"
            for skill in vercel_skills:
                self.create_unified_structure(skill, vercel_unified)

        # 生成总索引
        self._generate_master_index(all_skills, unified_dir)

        return all_skills

    def _generate_master_index(self, skills: List[Dict], output_dir: Path):
        """生成总索引文件"""
        index = {
            "version": "1.0.0",
            "total_skills": len(skills),
            "generated_at": "2026-04-18",
            "skills": []
        }

        for skill in skills:
            index["skills"].append({
                "name": skill['name'],
                "description": skill['description'][:100] + "..." if len(skill['description']) > 100 else skill['description'],
                "type": skill['type'],
                "source": skill['source'],
                "path": f"{skill['source']}/{skill['name']}"
            })

        index_file = output_dir / "index.json"
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False)

        print(f"\n📋 索引文件已生成: {index_file}")


def main():
    parser = argparse.ArgumentParser(description='统一Skill格式')
    parser.add_argument('--input', '-i', default='./datasets',
                        help='输入数据集目录 (默认: ./datasets)')
    parser.add_argument('--output', '-o', default='./unified_skills',
                        help='输出目录 (默认: ./unified_skills)')

    args = parser.parse_args()

    normalizer = SkillNormalizer(args.output)
    skills = normalizer.normalize_all(args.input)

    print(f"\n✅ 完成! 共统一 {len(skills)} 个skills")
    print(f"📁 输出目录: {args.output}/unified_skills/")


if __name__ == '__main__':
    main()
