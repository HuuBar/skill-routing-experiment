"""
数据加载工具模块
负责加载和预处理Skill数据集、Query数据集
"""

import json
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass


@dataclass
class Skill:
    """Skill数据结构"""
    skill_id: str
    name: str
    description: str
    content: str  # 完整的SKILL.md内容
    category: str
    domain: str  # 映射后的8大领域
    source: str  # 数据来源
    metadata: Dict


@dataclass
class Query:
    """Query数据结构"""
    query_id: str
    instruction: str
    domain: str
    difficulty: str
    gt_skill_ids: List[str]
    num_skills: int
    tags: List[str]


class SkillDataLoader:
    """Skill数据加载器"""

    def __init__(self, data_root: str = "../../datasets"):
        self.data_root = Path(data_root)
        self.category_mapping = self._load_category_mapping()

    def _load_category_mapping(self) -> Dict[str, str]:
        """加载领域分类映射"""
        # 28分类 -> 8大领域
        mapping = {
            # Development
            "development": "development",
            "development-code": "development",
            "development-tools": "development",
            "programming-languages": "development",
            # Data
            "data": "data",
            "data-access": "data",
            "documents": "data",
            # DevOps
            "devops": "devops",
            "api": "devops",
            "integration": "devops",
            "technical-integration": "devops",
            # Testing
            "testing": "testing",
            "testing-methodologies": "testing",
            "specialized-testing": "testing",
            # Design
            "design": "design",
            "design-principles": "design",
            "artifact-generation": "design",
            # AI/ML
            "ai-llm": "ai_ml",
            "ai-ml": "ai_ml",
            # Security
            "security": "security",
            "security-compliance": "security",
            "security-operations": "security",
            "forensics": "security",
            # Business
            "business": "business",
            "business-monetization": "business",
            "business-productivity": "business",
            "marketing": "business",
            "product": "business",
            # Other
            "other": "other",
            "utility": "other",
            "workflow": "other",
        }
        return mapping

    def load_majiayu_skills(self, limit: Optional[int] = None) -> List[Skill]:
        """
        加载Majiayu Registry的skills

        Args:
            limit: 限制加载数量（用于测试）

        Returns:
            List[Skill]: Skill对象列表
        """
        registry_path = self.data_root / "majiayu-skills" / "registry.json"

        if not registry_path.exists():
            print(f"Warning: {registry_path} not found")
            return []

        with open(registry_path, 'r', encoding='utf-8') as f:
            registry = json.load(f)

        skills = []
        count = 0

        for skill_data in registry.get('skills', []):
            if limit and count >= limit:
                break

            category = skill_data.get('category', 'other')
            domain = self.category_mapping.get(category, 'other')

            skill = Skill(
                skill_id=f"majiayu/{skill_data['name']}",
                name=skill_data['name'],
                description=skill_data.get('description', ''),
                content=skill_data.get('content', skill_data.get('description', '')),
                category=category,
                domain=domain,
                source='majiayu',
                metadata={
                    'repo': skill_data.get('repo', ''),
                    'stars': skill_data.get('stars', 0),
                    'path': skill_data.get('path', '')
                }
            )
            skills.append(skill)
            count += 1

        return skills

    def load_unified_skills(self) -> List[Skill]:
        """
        加载Unified Skills数据集

        Returns:
            List[Skill]: Skill对象列表
        """
        unified_path = self.data_root / "unified_skills"
        index_path = unified_path / "index.json"

        if not index_path.exists():
            print(f"Warning: {index_path} not found")
            return []

        with open(index_path, 'r', encoding='utf-8') as f:
            index = json.load(f)

        skills = []

        # 遍历各来源
        for source in ['daymade', 'vercel', 'vishal', 'anthropics', 'tddworks']:
            source_path = unified_path / source
            if not source_path.exists():
                continue

            # 遍历该来源下的所有skill
            for skill_dir in source_path.iterdir():
                if skill_dir.is_dir():
                    skill_md = skill_dir / "SKILL.md"
                    if skill_md.exists():
                        skill = self._parse_skill_md(skill_md, source)
                        if skill:
                            skills.append(skill)

        return skills

    def _parse_skill_md(self, skill_md_path: Path, source: str) -> Optional[Skill]:
        """解析SKILL.md文件"""
        try:
            with open(skill_md_path, 'r', encoding='utf-8') as f:
                content = f.read()

            # 解析YAML frontmatter
            if content.startswith('---'):
                parts = content.split('---', 2)
                if len(parts) >= 3:
                    metadata = yaml.safe_load(parts[1])
                    body = parts[2]
                else:
                    metadata = {}
                    body = content
            else:
                metadata = {}
                body = content

            name = metadata.get('name', skill_md_path.parent.name)
            description = metadata.get('description', '')

            # 推断领域
            domain = self._infer_domain(name, description, body)

            return Skill(
                skill_id=f"{source}/{name}",
                name=name,
                description=description,
                content=content,
                category=source,
                domain=domain,
                source=source,
                metadata=metadata
            )
        except Exception as e:
            print(f"Error parsing {skill_md_path}: {e}")
            return None

    def _infer_domain(self, name: str, description: str, content: str) -> str:
        """根据内容推断领域"""
        text = f"{name} {description} {content}".lower()

        # 关键词映射
        domain_keywords = {
            'development': ['code', 'programming', 'debug', 'github', 'git', 'api', 'function'],
            'data': ['data', 'csv', 'database', 'sql', 'json', 'xml', 'parse'],
            'devops': ['deploy', 'docker', 'kubernetes', 'ci/cd', 'pipeline', 'server'],
            'testing': ['test', 'unit test', 'integration', 'qa', 'verify'],
            'design': ['design', 'ui', 'ux', 'graphic', 'visual', 'image', 'draw'],
            'ai_ml': ['ai', 'ml', 'model', 'llm', 'training', 'inference', 'embedding'],
            'security': ['security', 'vulnerability', 'threat', 'attack', 'encrypt'],
            'business': ['business', 'marketing', 'sales', 'customer', 'analytics'],
        }

        scores = {}
        for domain, keywords in domain_keywords.items():
            score = sum(1 for kw in keywords if kw in text)
            scores[domain] = score

        return max(scores, key=scores.get) if max(scores.values()) > 0 else 'other'

    def load_skillrouter_eval(self, tier: str = "easy") -> Tuple[List[Query], Dict]:
        """
        加载SkillRouter评估数据集

        Args:
            tier: "easy" 或 "hard"

        Returns:
            Tuple[List[Query], Dict]: Query列表和相关性标注
        """
        eval_path = self.data_root / "skillrouter" / "data" / "eval_core"

        # 加载tasks
        tasks_path = eval_path / "tasks.jsonl"
        queries = []

        with open(tasks_path, 'r', encoding='utf-8') as f:
            for line in f:
                task = json.loads(line.strip())
                query = Query(
                    query_id=task['task_id'],
                    instruction=task['instruction_text'],
                    domain=task.get('domain', 'unknown'),
                    difficulty=task.get('difficulty', 'medium'),
                    gt_skill_ids=task.get('skill_names', []),
                    num_skills=task.get('num_skills', 1),
                    tags=task.get('tags', [])
                )
                queries.append(query)

        # 加载相关性标注
        relevance_path = eval_path / "relevance.json"
        with open(relevance_path, 'r', encoding='utf-8') as f:
            relevance = json.load(f)

        return queries, relevance

    def load_skillsbench_tasks(self) -> List[Query]:
        """
        加载SkillsBench任务

        Returns:
            List[Query]: Query列表
        """
        tasks_path = self.data_root / "skillsbench" / "tasks"

        if not tasks_path.exists():
            print(f"Warning: {tasks_path} not found")
            return []

        queries = []

        for task_dir in tasks_path.iterdir():
            if task_dir.is_dir():
                instruction_path = task_dir / "instruction.md"
                task_toml = task_dir / "task.toml"

                if instruction_path.exists():
                    with open(instruction_path, 'r', encoding='utf-8') as f:
                        instruction = f.read()

                    # 尝试读取task.toml获取元数据
                    metadata = {}
                    if task_toml.exists():
                        try:
                            import toml
                            with open(task_toml, 'r', encoding='utf-8') as f:
                                metadata = toml.load(f)
                        except:
                            pass

                    query = Query(
                        query_id=task_dir.name,
                        instruction=instruction,
                        domain=metadata.get('metadata', {}).get('category', 'unknown'),
                        difficulty=metadata.get('metadata', {}).get('difficulty', 'medium'),
                        gt_skill_ids=[],  # SkillsBench需要手动标注
                        num_skills=1,
                        tags=metadata.get('metadata', {}).get('tags', [])
                    )
                    queries.append(query)

        return queries

    def get_domain_distribution(self, skills: List[Skill]) -> Dict[str, int]:
        """统计Skill的领域分布"""
        distribution = {}
        for skill in skills:
            domain = skill.domain
            distribution[domain] = distribution.get(domain, 0) + 1
        return distribution


def main():
    """测试数据加载器"""
    loader = SkillDataLoader()

    # 加载Unified Skills
    print("Loading unified skills...")
    unified_skills = loader.load_unified_skills()
    print(f"Loaded {len(unified_skills)} unified skills")

    # 显示领域分布
    distribution = loader.get_domain_distribution(unified_skills)
    print("\nDomain distribution:")
    for domain, count in sorted(distribution.items(), key=lambda x: -x[1]):
        print(f"  {domain}: {count}")

    # 加载SkillRouter Eval
    print("\nLoading SkillRouter eval queries...")
    queries, relevance = loader.load_skillrouter_eval()
    print(f"Loaded {len(queries)} queries")
    print(f"Loaded relevance for {len(relevance)} tasks")

    # 显示一个示例
    if queries:
        print("\nExample query:")
        print(f"  ID: {queries[0].query_id}")
        print(f"  Domain: {queries[0].domain}")
        print(f"  Difficulty: {queries[0].difficulty}")
        print(f"  GT Skills: {queries[0].gt_skill_ids}")


if __name__ == "__main__":
    main()
