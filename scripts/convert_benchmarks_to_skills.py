#!/usr/bin/env python3
"""
将基准测试(Benchmarks)转换为Skill格式
"""

import json
from pathlib import Path
from typing import List, Dict


class BenchmarkToSkillConverter:
    """基准测试转Skill转换器"""

    def __init__(self, output_dir: str):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def convert_swe_bench(self, swe_bench_dir: str) -> List[Dict]:
        """将SWE-bench转换为skills"""
        print("\n🔧 转换 SWE-bench...")

        skills = []

        # 创建代码修复skill
        skill_content = """---
name: code-issue-fix
description: |
  Fix code issues based on GitHub issue descriptions. This skill analyzes bug reports,
  identifies root causes, and generates patches to resolve issues in Python repositories.
  Triggers: "fix this bug", "resolve issue", "debug this", "patch this code".
type: skill
version: 1.0.0
author: SWE-bench
source: benchmark
---

# Code Issue Fix

Fix code bugs based on issue descriptions, similar to SWE-bench evaluation.

## When to Use

- When user describes a bug or issue
- When there's a failing test or error message
- When GitHub issue is referenced

## Workflow

1. **Understand the Issue**
   - Read issue description carefully
   - Identify affected files and functions
   - Understand expected vs actual behavior

2. **Locate Code**
   - Find relevant code files
   - Identify the buggy section
   - Understand code context

3. **Develop Fix**
   - Create minimal patch
   - Ensure fix addresses root cause
   - Don't break existing functionality

4. **Verify Fix**
   - Run affected tests
   - Check for regressions
   - Validate edge cases

## Reference

- SWE-bench: https://github.com/princeton-nlp/SWE-bench
- Dataset: 2,294 real GitHub issues
"""

        skill_info = {
            'name': 'code-issue-fix',
            'source': 'swe-bench',
            'description': 'Fix code issues based on GitHub issue descriptions',
            'benchmark_type': 'code_repair'
        }

        self._save_skill('code-issue-fix', skill_content, skill_info)
        skills.append(skill_info)

        # 创建测试生成skill
        skill_content2 = """---
name: test-case-generator
description: |
  Generate test cases for code based on function signatures and docstrings.
  Creates comprehensive unit tests covering normal cases, edge cases, and error conditions.
  Triggers: "write tests for", "generate test cases", "add unit tests".
type: skill
version: 1.0.0
author: SWE-bench
source: benchmark
---

# Test Case Generator

Generate comprehensive test cases for functions and classes.

## When to Use

- When new function needs tests
- When test coverage is low
- When edge cases need verification

## Test Categories

1. **Normal Cases**: Standard inputs with expected outputs
2. **Edge Cases**: Boundary values, empty inputs
3. **Error Cases**: Invalid inputs, exceptions
4. **Integration**: Multi-function workflows

## Output Format

```python
import unittest

class TestFunctionName(unittest.TestCase):
    def test_normal_case(self):
        # Arrange
        input_data = ...
        expected = ...

        # Act
        result = function_name(input_data)

        # Assert
        self.assertEqual(result, expected)
```

## Reference

- Based on SWE-bench test patterns
"""

        skill_info2 = {
            'name': 'test-case-generator',
            'source': 'swe-bench',
            'description': 'Generate comprehensive test cases',
            'benchmark_type': 'test_generation'
        }

        self._save_skill('test-case-generator', skill_content2, skill_info2)
        skills.append(skill_info2)

        print(f"  ✓ 生成 {len(skills)} 个skills")
        return skills

    def convert_benchmark_compendium(self) -> List[Dict]:
        """将Benchmark Compendium转换为skills"""
        print("\n🔧 转换 AI Agent Benchmark Compendium...")

        categories = {
            'function-calling': {
                'name': 'function-calling-expert',
                'description': 'Expert in function calling and tool use',
                'benchmarks': ['BFCL', 'ToolBench', 'HammerBench', 'Tau-Bench']
            },
            'web-navigation': {
                'name': 'web-navigation-agent',
                'description': 'Navigate and interact with web pages',
                'benchmarks': ['Mind2Web', 'WebArena', 'OSWorld']
            },
            'coding-assistant': {
                'name': 'coding-assistant',
                'description': 'Software engineering and code assistance',
                'benchmarks': ['SWE-bench', 'LiveCodeBench', 'SWE-PolyBench']
            },
            'general-reasoning': {
                'name': 'general-reasoning',
                'description': 'General assistant and reasoning tasks',
                'benchmarks': ['GAIA', 'AgentBench', 'AssistantBench']
            }
        }

        skills = []
        for cat_id, cat_info in categories.items():
            skill_content = f"""---
name: {cat_info['name']}
description: |
  {cat_info['description']}.
  Based on benchmarks: {', '.join(cat_info['benchmarks'])}.
type: skill
version: 1.0.0
author: AI Agent Benchmark Compendium
source: benchmark
---

# {cat_info['name'].replace('-', ' ').title()}

{cat_info['description']}

## Capabilities

- Parse and understand requirements
- Execute domain-specific tasks
- Follow best practices
- Handle edge cases

## Related Benchmarks

"""
            for benchmark in cat_info['benchmarks']:
                skill_content += f"- {benchmark}\n"

            skill_info = {
                'name': cat_info['name'],
                'source': 'benchmark-compendium',
                'description': cat_info['description'],
                'benchmark_type': cat_id,
                'related_benchmarks': cat_info['benchmarks']
            }

            self._save_skill(cat_info['name'], skill_content, skill_info)
            skills.append(skill_info)
            print(f"  ✓ {cat_info['name']}")

        print(f"  总计: {len(skills)} 个skills")
        return skills

    def _save_skill(self, name: str, content: str, metadata: Dict):
        """保存skill到文件"""
        skill_dir = self.output_dir / name
        skill_dir.mkdir(parents=True, exist_ok=True)

        skill_file = skill_dir / "SKILL.md"
        with open(skill_file, 'w', encoding='utf-8') as f:
            f.write(content)

        metadata_file = skill_dir / "metadata.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

    def convert_all(self, datasets_dir: str) -> List[Dict]:
        """转换所有基准测试"""
        print("=" * 60)
        print("基准测试转Skill工具")
        print("=" * 60)

        all_skills = []

        swe_bench_dir = Path(datasets_dir) / "SWE-bench"
        if swe_bench_dir.exists():
            skills = self.convert_swe_bench(str(swe_bench_dir))
            all_skills.extend(skills)

        compendium_dir = Path(datasets_dir) / "ai-agent-benchmark-compendium"
        if compendium_dir.exists():
            skills = self.convert_benchmark_compendium()
            all_skills.extend(skills)

        self._generate_index(all_skills)
        return all_skills

    def _generate_index(self, skills: List[Dict]):
        """生成索引文件"""
        index = {
            "version": "1.0.0",
            "total_skills": len(skills),
            "generated_at": "2026-04-18",
            "type": "benchmark_derived",
            "skills": skills
        }

        index_file = self.output_dir / "index.json"
        with open(index_file, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False)

        print(f"\n📋 索引已生成: {index_file}")


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--input', '-i', default='./datasets')
    parser.add_argument('--output', '-o', default='./benchmark_skills')
    args = parser.parse_args()

    converter = BenchmarkToSkillConverter(args.output)
    skills = converter.convert_all(args.input)
    print(f"\n✅ 完成! 共生成 {len(skills)} 个benchmark skills")
