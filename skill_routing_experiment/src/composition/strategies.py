"""
多Skill组合策略
实现各种Skill选择和组合策略
"""

from abc import ABC, abstractmethod
from typing import List, Tuple, Dict, Set
import numpy as np


class BaseCompositionStrategy(ABC):
    """组合策略基类"""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def compose(self, query: str, skills: List, k: int = 3) -> List[Tuple[str, float]]:
        """
        为query选择k个skills

        Args:
            query: 查询文本
            skills: 候选skill列表
            k: 选择数量

        Returns:
            List[Tuple[str, float]]: 选中的(skill_id, score)列表
        """
        pass


class TopKStrategy(BaseCompositionStrategy):
    """
    Top-K策略 - 选择相似度最高的K个Skill

    这是最简单的baseline策略
    """

    def __init__(self, retriever):
        super().__init__("Top-K")
        self.retriever = retriever

    def compose(self, query: str, skills: List, k: int = 3) -> List[Tuple[str, float]]:
        """选择top-k相似的skills"""
        return self.retriever.retrieve(query, skills, k=k)


class DiverseTopKStrategy(BaseCompositionStrategy):
    """
    多样化Top-K策略 (MMR - Maximal Marginal Relevance)

    平衡相关性和多样性
    """

    def __init__(self, retriever, lambda_param: float = 0.5):
        super().__init__("Diverse-TopK(MMR)")
        self.retriever = retriever
        self.lambda_param = lambda_param

    def _compute_similarity(self, skill1, skill2) -> float:
        """计算两个skill之间的相似度（简单实现）"""
        # 基于文本重叠的简单相似度
        text1 = f"{skill1.name} {skill1.description}".lower().split()
        text2 = f"{skill2.name} {skill2.description}".lower().split()

        if not text1 or not text2:
            return 0.0

        set1, set2 = set(text1), set(text2)
        intersection = len(set1 & set2)
        union = len(set1 | set2)

        return intersection / union if union > 0 else 0.0

    def compose(self, query: str, skills: List, k: int = 3) -> List[Tuple[str, float]]:
        """使用MMR选择多样化的skills"""
        # 先获取所有skills的相关性分数
        all_results = self.retriever.retrieve(query, skills, k=len(skills))

        # 创建skill查找字典
        skill_dict = {s.skill_id: s for s in skills}

        selected = []
        selected_ids = set()

        for _ in range(min(k, len(all_results))):
            best_score = -float('inf')
            best_skill_id = None

            for skill_id, relevance in all_results:
                if skill_id in selected_ids:
                    continue

                if skill_id not in skill_dict:
                    continue

                skill = skill_dict[skill_id]

                # 计算与已选skills的最大相似度
                max_sim = 0.0
                for selected_id, _ in selected:
                    if selected_id in skill_dict:
                        sim = self._compute_similarity(skill, skill_dict[selected_id])
                        max_sim = max(max_sim, sim)

                # MMR分数
                mmr_score = self.lambda_param * relevance - (1 - self.lambda_param) * max_sim

                if mmr_score > best_score:
                    best_score = mmr_score
                    best_skill_id = skill_id

            if best_skill_id:
                # 找到原始relevance分数
                original_relevance = next(r for sid, r in all_results if sid == best_skill_id)
                selected.append((best_skill_id, original_relevance))
                selected_ids.add(best_skill_id)

        return selected


class DomainMixedStrategy(BaseCompositionStrategy):
    """
    领域混合策略

    从不同领域各选择最相似的Skill
    """

    def __init__(self, retriever):
        super().__init__("Domain-Mixed")
        self.retriever = retriever

    def compose(self, query: str, skills: List, k: int = 3) -> List[Tuple[str, float]]:
        """从不同领域选择skills"""
        # 获取所有结果
        all_results = self.retriever.retrieve(query, skills, k=len(skills))

        # 按领域分组
        skill_dict = {s.skill_id: s for s in skills}
        domain_skills = {}

        for skill_id, score in all_results:
            if skill_id in skill_dict:
                domain = skill_dict[skill_id].domain
                if domain not in domain_skills:
                    domain_skills[domain] = []
                domain_skills[domain].append((skill_id, score))

        # 从每个领域选择最相似的skill
        selected = []
        domains_used = set()

        # 轮询选择，保证多样性
        while len(selected) < k and domains_used != set(domain_skills.keys()):
            for domain in domain_skills:
                if len(selected) >= k:
                    break

                # 找到该领域还未被选的最高分skill
                for skill_id, score in domain_skills[domain]:
                    if skill_id not in [s[0] for s in selected]:
                        selected.append((skill_id, score))
                        domains_used.add(domain)
                        break

        return selected[:k]


class CrossDomainStrategy(BaseCompositionStrategy):
    """
    跨领域组合策略

    测试特定领域组合的协同效应
    """

    def __init__(self, retriever, domain_pairs: List[Tuple[str, str]] = None):
        super().__init__("Cross-Domain")
        self.retriever = retriever
        self.domain_pairs = domain_pairs or [
            ("development", "testing"),
            ("data", "devops"),
            ("ai_ml", "data"),
            ("security", "devops"),
        ]

    def compose(self, query: str, skills: List, k: int = 3) -> List[Tuple[str, float]]:
        """
        选择跨领域组合的skills

        策略：优先选择指定领域对中的skills
        """
        # 获取所有结果
        all_results = self.retriever.retrieve(query, skills, k=len(skills))

        # 按领域分组
        skill_dict = {s.skill_id: s for s in skills}
        domain_skills = {}

        for skill_id, score in all_results:
            if skill_id in skill_dict:
                domain = skill_dict[skill_id].domain
                if domain not in domain_skills:
                    domain_skills[domain] = []
                domain_skills[domain].append((skill_id, score))

        selected = []
        selected_domains = set()

        # 首先尝试从domain_pairs中选择
        for domain1, domain2 in self.domain_pairs:
            if len(selected) >= k:
                break

            # 从两个领域中各选一个
            for domain in [domain1, domain2]:
                if domain in domain_skills and len(selected) < k:
                    # 选择该领域最高分的未选skill
                    for skill_id, score in domain_skills[domain]:
                        if skill_id not in [s[0] for s in selected]:
                            selected.append((skill_id, score))
                            selected_domains.add(domain)
                            break

        # 如果还没选够，从其他领域补充
        if len(selected) < k:
            for skill_id, score in all_results:
                if len(selected) >= k:
                    break
                if skill_id not in [s[0] for s in selected]:
                    selected.append((skill_id, score))

        return selected[:k]


class GreedyAdditionStrategy(BaseCompositionStrategy):
    """
    贪心添加策略

    每次选择带来最大边际增益的Skill
    模拟真实的任务执行增益
    """

    def __init__(self, retriever, gain_threshold: float = 0.1):
        super().__init__("Greedy-Addition")
        self.retriever = retriever
        self.gain_threshold = gain_threshold

    def _estimate_marginal_gain(self, query: str, skill, selected_skills: List) -> float:
        """
        估计添加该skill的边际增益

        这是一个简化实现，实际应该基于任务执行结果
        """
        # 基础相关性
        base_results = self.retriever.retrieve(query, [skill], k=1)
        base_score = base_results[0][1] if base_results else 0.0

        # 如果已经选了相似的skill，增益降低
        redundancy_penalty = 0.0
        for selected_skill in selected_skills:
            # 简单文本相似度作为冗余度量
            text1 = f"{skill.name} {skill.description}".lower()
            text2 = f"{selected_skill.name} {selected_skill.description}".lower()

            words1 = set(text1.split())
            words2 = set(text2.split())

            if words1 and words2:
                overlap = len(words1 & words2) / len(words1 | words2)
                redundancy_penalty += overlap * 0.3  # 冗余惩罚

        return max(0.0, base_score - redundancy_penalty)

    def compose(self, query: str, skills: List, k: int = 3) -> List[Tuple[str, float]]:
        """贪心选择skills"""
        skill_dict = {s.skill_id: s for s in skills}
        selected = []
        selected_ids = set()

        for _ in range(k):
            best_gain = -float('inf')
            best_skill_id = None

            for skill in skills:
                if skill.skill_id in selected_ids:
                    continue

                gain = self._estimate_marginal_gain(
                    query, skill,
                    [skill_dict[sid] for sid in selected_ids if sid in skill_dict]
                )

                if gain > best_gain:
                    best_gain = gain
                    best_skill_id = skill.skill_id

            # 检查增益阈值
            if best_skill_id and best_gain >= self.gain_threshold:
                selected.append((best_skill_id, best_gain))
                selected_ids.add(best_skill_id)
            else:
                # 增益太低，停止添加
                break

        return selected


class OracleMultiSkillStrategy(BaseCompositionStrategy):
    """
    Oracle多Skill策略 - 使用ground truth

    仅用于评估多Skill任务的上限
    """

    def __init__(self, ground_truth_map: Dict[str, List[str]]):
        super().__init__("Oracle-MultiSkill")
        self.ground_truth_map = ground_truth_map

    def compose(self, query: str, skills: List, k: int = 3, query_id: str = None) -> List[Tuple[str, float]]:
        """返回ground truth skills"""
        if query_id is None:
            raise ValueError("OracleMultiSkillStrategy requires query_id")

        gt_ids = self.ground_truth_map.get(query_id, [])

        results = []
        for skill_id in gt_ids[:k]:
            results.append((skill_id, 1.0))

        return results


def get_composition_strategy(name: str, retriever=None, **kwargs) -> BaseCompositionStrategy:
    """
    工厂函数，创建组合策略

    Args:
        name: 策略名称
        retriever: 基础检索器
        **kwargs: 额外参数

    Returns:
        BaseCompositionStrategy: 组合策略实例
    """
    strategies = {
        "top_k": TopKStrategy,
        "diverse_mmr": DiverseTopKStrategy,
        "domain_mixed": DomainMixedStrategy,
        "cross_domain": CrossDomainStrategy,
        "greedy": GreedyAdditionStrategy,
    }

    if name not in strategies:
        raise ValueError(f"Unknown strategy: {name}. Available: {list(strategies.keys())}")

    return strategies[name](retriever, **kwargs)


def main():
    """测试组合策略"""
    from dataclasses import dataclass

    @dataclass
    class MockSkill:
        skill_id: str
        name: str
        description: str
        domain: str

    # 创建测试数据
    skills = [
        MockSkill("s1", "Python Coding", "Write Python code", "development"),
        MockSkill("s2", "SQL Query", "Write SQL queries", "data"),
        MockSkill("s3", "Docker Deploy", "Deploy with Docker", "devops"),
        MockSkill("s4", "Unit Testing", "Write unit tests", "testing"),
        MockSkill("s5", "PyTest", "Use PyTest framework", "testing"),
        MockSkill("s6", "Pandas", "Data manipulation", "data"),
    ]

    # 模拟检索器
    class MockRetriever:
        def retrieve(self, query, skills, k=10):
            # 简单模拟：按domain匹配度返回
            query_lower = query.lower()
            results = []
            for skill in skills:
                score = 0.5  # 基础分
                if skill.domain in query_lower:
                    score += 0.3
                if any(word in skill.name.lower() for word in query_lower.split()):
                    score += 0.2
                results.append((skill.skill_id, score))
            return sorted(results, key=lambda x: x[1], reverse=True)[:k]

    retriever = MockRetriever()
    query = "process data with python and test"

    print("Testing Composition Strategies")
    print("-" * 50)
    print(f"Query: {query}\n")

    # 测试不同策略
    strategies_to_test = [
        TopKStrategy(retriever),
        DiverseTopKStrategy(retriever, lambda_param=0.5),
        DomainMixedStrategy(retriever),
    ]

    for strategy in strategies_to_test:
        results = strategy.compose(query, skills, k=3)
        print(f"\n{strategy.name}:")
        for skill_id, score in results:
            skill = next(s for s in skills if s.skill_id == skill_id)
            print(f"  {skill_id} ({skill.domain}): {score:.4f}")


if __name__ == "__main__":
    main()
