#!/usr/bin/env python3
"""
Skill数据集获取脚本
自动下载和整理各种skill相关的开源数据集
"""

import os
import json
import subprocess
from pathlib import Path
from typing import List, Dict, Optional
import urllib.request
import zipfile
import tarfile


class DatasetFetcher:
    """数据集获取器"""

    DATASETS = {
        'swe-bench': {
            'name': 'SWE-bench',
            'source': 'github',
            'url': 'https://github.com/princeton-nlp/SWE-bench.git',
            'description': '真实GitHub issues代码修复数据集',
            'size': '~500MB',
            'license': 'MIT'
        },
        'gaia': {
            'name': 'GAIA',
            'source': 'huggingface',
            'url': 'https://huggingface.co/datasets/gaia-benchmark/GAIA',
            'description': '通用AI助手基准数据集',
            'size': '~100MB',
            'license': 'CC BY 4.0'
        },
        'agent-benchmark': {
            'name': 'AI Agent Benchmark Compendium',
            'source': 'github',
            'url': 'https://github.com/philschmid/ai-agent-benchmark-compendium.git',
            'description': '50+ AI agent基准汇总',
            'size': '~10MB',
            'license': 'MIT'
        },
        'vercel-skills': {
            'name': 'Vercel Skills',
            'source': 'github',
            'url': 'https://github.com/vercel-labs/skills.git',
            'description': 'Vercel官方Claude Code skills',
            'size': '~5MB',
            'license': 'MIT'
        },
        'daymade-skills': {
            'name': 'Daymade Claude Code Skills',
            'source': 'github',
            'url': 'https://github.com/daymade/claude-code-skills.git',
            'description': '40+生产级skills集合',
            'size': '~20MB',
            'license': 'MIT'
        }
    }

    def __init__(self, output_dir: str = './datasets'):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.downloaded = []

    def list_datasets(self) -> Dict:
        """列出所有可用的数据集"""
        return self.DATASETS

    def fetch_github_repo(self, name: str, url: str) -> Optional[Path]:
        """从GitHub获取仓库"""
        target_dir = self.output_dir / name

        if target_dir.exists():
            print(f"  ⚠️  {name} 已存在，跳过")
            return target_dir

        print(f"  📥 克隆 {name}...")
        try:
            subprocess.run(
                ['git', 'clone', '--depth', '1', url, str(target_dir)],
                check=True,
                capture_output=True
            )
            print(f"  ✅ {name} 下载完成")
            return target_dir
        except subprocess.CalledProcessError as e:
            print(f"  ❌ {name} 下载失败: {e}")
            return None

    def fetch_huggingface(self, name: str, url: str) -> Optional[Path]:
        """从HuggingFace获取数据集"""
        print(f"  ⚠️ {name} 需要从HuggingFace手动下载")
        print(f"     链接: {url}")
        print(f"     建议使用: pip install datasets && huggingface-cli download")
        return None

    def fetch_dataset(self, key: str) -> Optional[Path]:
        """获取指定数据集"""
        if key not in self.DATASETS:
            print(f"未知数据集: {key}")
            return None

        dataset = self.DATASETS[key]
        print(f"\n📦 获取: {dataset['name']}")
        print(f"   描述: {dataset['description']}")
        print(f"   大小: {dataset['size']}")

        if dataset['source'] == 'github':
            result = self.fetch_github_repo(key, dataset['url'])
        elif dataset['source'] == 'huggingface':
            result = self.fetch_huggingface(key, dataset['url'])
        else:
            print(f"  ❌ 不支持的数据源: {dataset['source']}")
            return None

        if result:
            self.downloaded.append({
                'key': key,
                'name': dataset['name'],
                'path': str(result),
                'metadata': dataset
            })

        return result

    def fetch_all(self) -> List[Dict]:
        """获取所有数据集"""
        print("=" * 60)
        print("开始获取Skill数据集")
        print("=" * 60)

        for key in self.DATASETS:
            self.fetch_dataset(key)

        return self.downloaded

    def generate_index(self):
        """生成数据集索引文件"""
        index = {
            'version': '1.0.0',
            'total_datasets': len(self.downloaded),
            'download_path': str(self.output_dir.absolute()),
            'datasets': self.downloaded
        }

        index_path = self.output_dir / 'index.json'
        with open(index_path, 'w', encoding='utf-8') as f:
            json.dump(index, f, indent=2, ensure_ascii=False)

        print(f"\n📋 数据集索引已生成: {index_path}")
        return index_path

    def generate_summary(self) -> str:
        """生成数据集摘要报告"""
        lines = [
            "# Skill数据集获取报告",
            "",
            f"**获取时间**: 自动生成的日期",
            f"**总数据集数**: {len(self.downloaded)}",
            f"**存储位置**: `{self.output_dir.absolute()}`",
            "",
            "## 已下载数据集",
            ""
        ]

        for ds in self.downloaded:
            lines.extend([
                f"### {ds['name']}",
                f"- **标识**: `{ds['key']}`",
                f"- **路径**: `{ds['path']}`",
                f"- **描述**: {ds['metadata']['description']}",
                f"- **许可证**: {ds['metadata']['license']}",
                ""
            ])

        # 添加使用说明
        lines.extend([
            "## 使用说明",
            "",
            "### SWE-bench",
            "```bash",
            "cd datasets/swe-bench",
            "pip install -e .",
            "python -m swebench.harness ...",
            "```",
            "",
            "### GAIA",
            "```python",
            "from datasets import load_dataset",
            "dataset = load_dataset('gaia-benchmark/GAIA', '2023_all')",
            "```",
            "",
            "### Claude Code Skills",
            "```bash",
            "# 安装到Claude Code",
            "npx skills add ./datasets/vercel-skills",
            "npx skills add ./datasets/daymade-skills",
            "```"
        ])

        return '\n'.join(lines)


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='Skill数据集获取工具',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  # 获取所有数据集
  python fetch_datasets.py --all

  # 获取指定数据集
  python fetch_datasets.py --dataset swe-bench vercel-skills

  # 列出可用数据集
  python fetch_datasets.py --list
        """
    )

    parser.add_argument('--output', '-o', default='./datasets',
                        help='输出目录 (默认: ./datasets)')
    parser.add_argument('--all', action='store_true',
                        help='获取所有数据集')
    parser.add_argument('--dataset', nargs='+',
                        help='指定要获取的数据集')
    parser.add_argument('--list', action='store_true',
                        help='列出可用数据集')

    args = parser.parse_args()

    fetcher = DatasetFetcher(args.output)

    if args.list:
        print("可用数据集:")
        print("-" * 60)
        for key, info in fetcher.list_datasets().items():
            print(f"  {key:20} - {info['name']}")
            print(f"  {'':20}   {info['description']}")
            print(f"  {'':20}   来源: {info['source']} | 大小: {info['size']}")
            print()
        return

    if args.all:
        fetcher.fetch_all()
    elif args.dataset:
        for ds_key in args.dataset:
            fetcher.fetch_dataset(ds_key)
    else:
        parser.print_help()
        return

    if fetcher.downloaded:
        fetcher.generate_index()

        # 生成摘要报告
        summary = fetcher.generate_summary()
        report_path = Path(args.output) / 'README.md'
        with open(report_path, 'w', encoding='utf-8') as f:
            f.write(summary)
        print(f"\n📄 摘要报告已生成: {report_path}")

        print("\n" + "=" * 60)
        print(f"✅ 成功获取 {len(fetcher.downloaded)} 个数据集")
        print("=" * 60)


if __name__ == '__main__':
    main()
