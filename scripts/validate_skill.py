#!/usr/bin/env python3
"""
Skill验证脚本
用于验证skill文件的格式、结构和功能
"""

import os
import re
import sys
import yaml
from pathlib import Path
from dataclasses import dataclass
from typing import List, Dict, Optional, Tuple
import json


@dataclass
class ValidationResult:
    """验证结果"""
    valid: bool
    errors: List[str]
    warnings: List[str]
    metadata: Dict


class SkillValidator:
    """Skill文件验证器"""

    REQUIRED_FIELDS = ['name', 'description', 'type']
    OPTIONAL_FIELDS = ['version', 'author', 'tags']
    VALID_TYPES = ['skill', 'agent', 'tool']

    def __init__(self, skill_path: str):
        self.skill_path = Path(skill_path)
        self.content = None
        self.frontmatter = None
        self.markdown_body = None

    def parse_skill_file(self) -> Tuple[Optional[Dict], Optional[str]]:
        """解析skill文件，提取frontmatter和markdown内容"""
        try:
            with open(self.skill_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 匹配YAML frontmatter
            pattern = r'^---\s*\n(.*?)\n---\s*\n(.*)$'
            match = re.match(pattern, content, re.DOTALL)

            if not match:
                return None, None

            frontmatter_text = match.group(1)
            markdown_body = match.group(2)

            try:
                frontmatter = yaml.safe_load(frontmatter_text)
            except yaml.YAMLError as e:
                return None, None

            return frontmatter, markdown_body

        except Exception as e:
            return None, None

    def validate_structure(self) -> List[str]:
        """验证文件结构"""
        errors = []

        if not self.skill_path.exists():
            errors.append(f"文件不存在: {self.skill_path}")
            return errors

        if not self.skill_path.suffix == '.md':
            errors.append(f"文件必须是Markdown格式: {self.skill_path}")

        frontmatter, body = self.parse_skill_file()

        if frontmatter is None:
            errors.append("无法解析YAML frontmatter，请确保格式正确")
            return errors

        self.frontmatter = frontmatter
        self.markdown_body = body

        # 验证必需字段
        for field in self.REQUIRED_FIELDS:
            if field not in frontmatter:
                errors.append(f"缺少必需字段: {field}")

        # 验证type字段
        if 'type' in frontmatter:
            if frontmatter['type'] not in self.VALID_TYPES:
                errors.append(f"无效的类型: {frontmatter['type']}，必须是 {self.VALID_TYPES}")

        return errors

    def validate_content(self) -> Tuple[List[str], List[str]]:
        """验证内容质量，返回(errors, warnings)"""
        errors = []
        warnings = []

        if not self.markdown_body:
            errors.append("Markdown内容为空")
            return errors, warnings

        # 检查必要的章节
        required_sections = ['概述', '使用场景']
        for section in required_sections:
            if section not in self.markdown_body:
                warnings.append(f"建议添加章节: {section}")

        # 检查触发模式
        if '触发模式' not in self.markdown_body and 'trigger' not in self.markdown_body.lower():
            warnings.append("建议明确说明触发模式")

        # 检查工作流
        if '工作流' not in self.markdown_body and 'workflow' not in self.markdown_body.lower():
            warnings.append("建议添加工作流说明")

        # 检查代码块格式
        code_blocks = re.findall(r'```(\w+)?', self.markdown_body)
        if not code_blocks:
            warnings.append("建议添加代码示例")

        # 检查测试用例
        if '测试用例' not in self.markdown_body and 'test' not in self.markdown_body.lower():
            warnings.append("建议添加测试用例")

        return errors, warnings

    def validate(self) -> ValidationResult:
        """执行完整验证"""
        errors = self.validate_structure()

        if errors:
            return ValidationResult(
                valid=False,
                errors=errors,
                warnings=[],
                metadata={}
            )

        content_errors, warnings = self.validate_content()
        errors.extend(content_errors)

        return ValidationResult(
            valid=len(errors) == 0,
            errors=errors,
            warnings=warnings,
            metadata=self.frontmatter or {}
        )


class SkillDatasetBuilder:
    """Skill数据集构建器"""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.skills = []

    def add_skill(self, skill_path: str) -> ValidationResult:
        """添加并验证skill"""
        validator = SkillValidator(skill_path)
        result = validator.validate()

        if result.valid:
            self.skills.append({
                'path': skill_path,
                'metadata': result.metadata
            })

        return result

    def scan_directory(self, directory: str) -> Dict[str, ValidationResult]:
        """扫描目录中的所有skill文件"""
        results = {}
        dir_path = Path(directory)

        for md_file in dir_path.rglob('*.md'):
            # 检查是否是skill文件
            validator = SkillValidator(str(md_file))
            frontmatter, _ = validator.parse_skill_file()

            if frontmatter and 'type' in frontmatter:
                result = self.add_skill(str(md_file))
                results[str(md_file)] = result

        return results

    def export_json(self, filename: str = 'skill_dataset.json'):
        """导出为统一JSON格式"""
        dataset = {
            'version': '1.0.0',
            'total_skills': len(self.skills),
            'skills': []
        }

        for skill in self.skills:
            dataset['skills'].append({
                'skill_id': f"skill_{len(dataset['skills'])}",
                'source_path': skill['path'],
                'metadata': skill['metadata']
            })

        output_path = self.output_dir / filename
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(dataset, f, indent=2, ensure_ascii=False)

        return output_path

    def generate_report(self) -> str:
        """生成验证报告"""
        lines = [
            "# Skill数据集验证报告",
            "",
            f"总技能数: {len(self.skills)}",
            "",
            "## 分类统计",
            ""
        ]

        # 按类型统计
        types = {}
        domains = {}

        for skill in self.skills:
            skill_type = skill['metadata'].get('type', 'unknown')
            types[skill_type] = types.get(skill_type, 0) + 1

        lines.append("### 按类型")
        for t, count in sorted(types.items()):
            lines.append(f"- {t}: {count}")

        lines.append("")
        return '\n'.join(lines)


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(description='Skill验证工具')
    parser.add_argument('path', help='Skill文件或目录路径')
    parser.add_argument('--output', '-o', default='./skill_dataset',
                        help='输出目录')
    parser.add_argument('--format', choices=['json', 'yaml'], default='json',
                        help='输出格式')

    args = parser.parse_args()

    builder = SkillDatasetBuilder(args.output)

    if os.path.isfile(args.path):
        result = builder.add_skill(args.path)
        print(f"验证文件: {args.path}")
        print(f"结果: {'✅ 通过' if result.valid else '❌ 失败'}")

        if result.errors:
            print("\n错误:")
            for error in result.errors:
                print(f"  - {error}")

        if result.warnings:
            print("\n警告:")
            for warning in result.warnings:
                print(f"  - {warning}")

    elif os.path.isdir(args.path):
        results = builder.scan_directory(args.path)

        valid_count = sum(1 for r in results.values() if r.valid)
        total_count = len(results)

        print(f"扫描完成!")
        print(f"总文件数: {total_count}")
        print(f"有效skills: {valid_count}")
        print(f"无效: {total_count - valid_count}")

        # 导出数据集
        output_file = builder.export_json()
        print(f"\n数据集已导出: {output_file}")

        # 生成报告
        report = builder.generate_report()
        report_path = Path(args.output) / 'report.md'
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"报告已生成: {report_path}")

    else:
        print(f"路径不存在: {args.path}")
        sys.exit(1)


if __name__ == '__main__':
    main()
