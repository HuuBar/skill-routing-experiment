#!/usr/bin/env python3
"""
快速实验脚本 - 使用采样数据获取初步量化结果
简化版，不依赖外部库，使用已有数据
"""

import json
import random
import re
from pathlib import Path
from collections import defaultdict
from typing import Dict, List, Set, Tuple
import sys

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

class SimpleSkill:
    """简化版Skill类"""
    def __init__(self, skill_id: str, name: str, description: str, domain: str):
        self.skill_id = skill_id
        self.name = name
        self.description = description
        self.domain = domain

class SimpleQuery:
    """简化版Query类"""
    def __init__(self, query_id: str, instruction: str, gt_skills: List[str], num_skills: int = 1):
        self.query_id = query_id
        self.instruction = instruction
        self.gt_skills = gt_skills
        self.num_skills = num_skills

def load_skills_and_queries():
    """加载Skills和Queries"""
    # 使用Unified Skills
    unified_path = Path("../unified_skills")
    skills = []

    # 遍历unified skills
    for source in ['daymade', 'vishal', 'anthropics']:
        source_path = unified_path / source
        if not source_path.exists():
            continue
        for skill_dir in source_path.iterdir():
            if skill_dir.is_dir():
                skill_md = skill_dir / "SKILL.md"
                if skill_md.exists():
                    try:
                        content = skill_md.read_text(encoding='utf-8')
                        # 简单解析
                        name = skill_dir.name
                        domain = infer_domain(name, content)
                        skills.append(SimpleSkill(
                            skill_id=f"{source}/{name}",
                            name=name,
                            description=content[:200],
                            domain=domain
                        ))
                    except:
                        pass

    # 加载SkillRouter Eval数据
    eval_path = Path("../datasets/skillrouter/data/eval_core")
    queries = []
    relevance = {}

    if (eval_path / "tasks.jsonl").exists():
        with open(eval_path / "tasks.jsonl", 'r', encoding='utf-8') as f:
            for line in f:
                task = json.loads(line.strip())
                queries.append(SimpleQuery(
                    query_id=task['task_id'],
                    instruction=task['instruction_text'][:500],
                    gt_skills=task.get('skill_names', []),
                    num_skills=task.get('num_skills', 1)
                ))

    if (eval_path / "relevance.json").exists():
        with open(eval_path / "relevance.json", 'r', encoding='utf-8') as f:
            relevance = json.load(f)

    return skills, queries, relevance

def infer_domain(name: str, content: str) -> str:
    """推断领域"""
    text = (name + " " + content).lower()

    domain_keywords = {
        'development': ['code', 'programming', 'debug', 'github', 'git', 'api', 'function'],
        'data': ['data', 'csv', 'database', 'sql', 'json', 'xml'],
        'devops': ['deploy', 'docker', 'kubernetes', 'ci/cd', 'pipeline'],
        'testing': ['test', 'unit test', 'integration', 'qa'],
        'design': ['design', 'ui', 'ux', 'graphic', 'visual'],
        'ai_ml': ['ai', 'ml', 'model', 'llm', 'training'],
        'security': ['security', 'vulnerability', 'threat'],
        'business': ['business', 'marketing', 'sales'],
    }

    scores = {domain: sum(1 for kw in keywords if kw in text)
              for domain, keywords in domain_keywords.items()}
    return max(scores, key=scores.get) if max(scores.values()) > 0 else 'other'

def simple_tokenize(text: str) -> List[str]:
    """简单分词"""
    text = text.lower()
    return re.findall(r'\b[a-z0-9]+\b', text)

def jaccard_similarity(text1: str, text2: str) -> float:
    """Jaccard相似度"""
    tokens1 = set(simple_tokenize(text1))
    tokens2 = set(simple_tokenize(text2))
    if not tokens1 or not tokens2:
        return 0.0
    intersection = len(tokens1 & tokens2)
    union = len(tokens1 | tokens2)
    return intersection / union

def compute_metrics(ranked_ids: List[str], gt_ids: Set[str], k: int = 10) -> Dict:
    """计算评估指标"""
    ranked_set = set(ranked_ids[:k])

    # Hit@K
    hit = 1.0 if ranked_set & gt_ids else 0.0

    # Precision@K
    precision = len(ranked_set & gt_ids) / k if k > 0 else 0.0

    # Recall@K
    recall = len(ranked_set & gt_ids) / len(gt_ids) if gt_ids else 0.0

    # MRR
    mrr = 0.0
    for i, rid in enumerate(ranked_ids[:k]):
        if rid in gt_ids:
            mrr = 1.0 / (i + 1)
            break

    # Full Coverage (多Skill任务)
    full_coverage = 1.0 if gt_ids.issubset(ranked_set) else 0.0

    return {
        'Hit@K': hit,
        'Precision@K': precision,
        'Recall@K': recall,
        'MRR': mrr,
        'FullCoverage': full_coverage
    }

# ==================== Baseline方法 ====================

class RandomBaseline:
    """随机选择"""
    def __init__(self, seed=42):
        self.name = "Random"
        self.rng = random.Random(seed)

    def retrieve(self, query: str, skills: List[SimpleSkill], k: int = 10) -> List[Tuple[str, float]]:
        selected = self.rng.sample(skills, min(k, len(skills)))
        return [(s.skill_id, self.rng.random()) for s in selected]

class TFIDFBaseline:
    """TF-IDF"""
    def __init__(self):
        self.name = "TF-IDF"
        self.skill_ids = []
        self.skill_texts = []

    def fit(self, skills: List[SimpleSkill]):
        self.skill_ids = [s.skill_id for s in skills]
        self.skill_texts = [f"{s.name} {s.description}" for s in skills]

    def retrieve(self, query: str, skills: List[SimpleSkill], k: int = 10) -> List[Tuple[str, float]]:
        scores = []
        for skill_id, text in zip(self.skill_ids, self.skill_texts):
            sim = jaccard_similarity(query, text)
            scores.append((skill_id, sim))
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:k]

class EmbeddingBaseline:
    """基于Embedding（使用Jaccard作为简化）"""
    def __init__(self):
        self.name = "Embedding(Jaccard)"

    def retrieve(self, query: str, skills: List[SimpleSkill], k: int = 10) -> List[Tuple[str, float]]:
        scores = []
        for skill in skills:
            text = f"{skill.name} {skill.description}"
            sim = jaccard_similarity(query, text)
            # 加权：名称匹配权重更高
            name_sim = jaccard_similarity(query, skill.name)
            final_sim = name_sim * 0.4 + sim * 0.6
            scores.append((skill.skill_id, final_sim))
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:k]

class DomainAwareBaseline:
    """领域感知选择 - 选择不同领域的top skill"""
    def __init__(self):
        self.name = "Domain-Mixed"

    def retrieve(self, query: str, skills: List[SimpleSkill], k: int = 10) -> List[Tuple[str, float]]:
        # 先按相似度排序
        scored = []
        for skill in skills:
            text = f"{skill.name} {skill.description}"
            sim = jaccard_similarity(query, text)
            scored.append((skill, sim))
        scored.sort(key=lambda x: x[1], reverse=True)

        # 从不同领域选择
        selected = []
        domains_used = set()

        for skill, score in scored:
            if len(selected) >= k:
                break
            if skill.domain not in domains_used or len(domains_used) >= 5:
                selected.append((skill.skill_id, score))
                domains_used.add(skill.domain)

        return selected[:k]

class CrossDomainBaseline:
    """跨领域组合 - 模拟Dev+Testing组合"""
    def __init__(self):
        self.name = "Cross-Domain(Dev+Test)"

    def retrieve(self, query: str, skills: List[SimpleSkill], k: int = 10) -> List[Tuple[str, float]]:
        scored = []
        for skill in skills:
            text = f"{skill.name} {skill.description}"
            sim = jaccard_similarity(query, text)
            scored.append((skill, sim))
        scored.sort(key=lambda x: x[1], reverse=True)

        # 优先选择development和testing领域
        selected = []
        domains_count = defaultdict(int)
        target_domains = ['development', 'testing']

        for skill, score in scored:
            if len(selected) >= k:
                break
            # 如果是目标领域且还没选够，优先选择
            if skill.domain in target_domains and domains_count[skill.domain] < 2:
                selected.append((skill.skill_id, score * 1.2))  # 加分
                domains_count[skill.domain] += 1
            else:
                selected.append((skill.skill_id, score))

        return selected[:k]

# ==================== 运行实验 ====================

def run_single_skill_experiment(skills, queries, relevance, retriever, k=10):
    """运行单Skill选择实验"""
    print(f"\nRunning {retriever.name}...")

    if hasattr(retriever, 'fit'):
        retriever.fit(skills)

    all_metrics = []
    single_skill_metrics = []
    multi_skill_metrics = []

    # 采样20个queries加速
    sample_queries = random.sample(queries, min(20, len(queries)))

    for query in sample_queries:
        # 获取预测
        results = retriever.retrieve(query.instruction, skills, k=k)
        ranked_ids = [r[0] for r in results]

        # 获取ground truth
        gt_entry = relevance.get(query.query_id, {})
        gt_ids = set(gt_entry.get('gt_skill_ids', []))

        if not gt_ids:
            continue

        metrics = compute_metrics(ranked_ids, gt_ids, k)
        all_metrics.append(metrics)

        if query.num_skills == 1:
            single_skill_metrics.append(metrics)
        else:
            multi_skill_metrics.append(metrics)

    # 平均
    def avg_metrics(metrics_list):
        if not metrics_list:
            return {}
        return {k: sum(m[k] for m in metrics_list) / len(metrics_list)
                for k in metrics_list[0].keys()}

    return {
        'name': retriever.name,
        'overall': avg_metrics(all_metrics),
        'single_skill': avg_metrics(single_skill_metrics),
        'multi_skill': avg_metrics(multi_skill_metrics)
    }

def run_multi_skill_analysis(skills, queries, relevance):
    """分析多Skill组合效果"""
    print("\n" + "="*60)
    print("Multi-Skill Composition Analysis")
    print("="*60)

    # 只保留多Skill任务
    multi_queries = [q for q in queries if q.num_skills > 1]
    if not multi_queries:
        print("No multi-skill queries found")
        return {}

    sample_multi = random.sample(multi_queries, min(10, len(multi_queries)))

    strategies = {
        'Top-K': EmbeddingBaseline(),
        'Domain-Mixed': DomainAwareBaseline(),
        'Cross-Domain': CrossDomainBaseline(),
    }

    results = {}
    for name, strategy in strategies.items():
        print(f"\nTesting {name}...")
        metrics = []

        for query in sample_multi:
            results_list = strategy.retrieve(query.instruction, skills, k=5)
            ranked_ids = [r[0] for r in results_list]

            gt_entry = relevance.get(query.query_id, {})
            gt_ids = set(gt_entry.get('gt_skill_ids', []))

            if not gt_ids:
                continue

            m = compute_metrics(ranked_ids, gt_ids, k=5)
            metrics.append(m)

        avg = {k: sum(m[k] for m in metrics) / len(metrics) if metrics else 0
               for k in ['Hit@K', 'Precision@K', 'FullCoverage']}
        results[name] = avg

    return results

def print_results_table(results: List[Dict]):
    """打印结果表格"""
    print("\n" + "="*80)
    print("Single Skill Selection Results")
    print("="*80)
    print(f"{'Method':<25} {'Hit@10':>10} {'Precision@10':>15} {'Recall@10':>12} {'MRR':>10}")
    print("-"*80)

    for result in results:
        name = result['name']
        metrics = result['overall']
        print(f"{name:<25} {metrics.get('Hit@K', 0):>10.4f} "
              f"{metrics.get('Precision@K', 0):>15.4f} "
              f"{metrics.get('Recall@K', 0):>12.4f} {metrics.get('MRR', 0):>10.4f}")

def print_multi_skill_results(results: Dict):
    """打印多Skill结果"""
    print("\n" + "="*80)
    print("Multi-Skill Composition Results")
    print("="*80)
    print(f"{'Strategy':<25} {'Hit@5':>10} {'Precision@5':>15} {'FullCoverage':>15}")
    print("-"*80)

    for name, metrics in results.items():
        print(f"{name:<25} {metrics.get('Hit@K', 0):>10.4f} "
              f"{metrics.get('Precision@K', 0):>15.4f} "
              f"{metrics.get('FullCoverage', 0):>15.4f}")

def main():
    print("="*80)
    print("Skill Routing Quick Experiment")
    print("使用采样数据获取初步量化结果")
    print("="*80)

    # 加载数据
    print("\nLoading data...")
    skills, queries, relevance = load_skills_and_queries()
    print(f"Loaded {len(skills)} skills, {len(queries)} queries")

    if not skills or not queries:
        print("Error: No data loaded!")
        return

    # 显示领域分布
    domain_dist = defaultdict(int)
    for s in skills:
        domain_dist[s.domain] += 1
    print("\nSkill domain distribution:")
    for domain, count in sorted(domain_dist.items(), key=lambda x: -x[1]):
        print(f"  {domain}: {count}")

    # 单Skill选择实验
    print("\n" + "="*80)
    print("Single Skill Selection Experiment")
    print("="*80)

    baselines = [
        RandomBaseline(seed=42),
        TFIDFBaseline(),
        EmbeddingBaseline(),
    ]

    single_results = []
    for baseline in baselines:
        try:
            result = run_single_skill_experiment(skills, queries, relevance, baseline, k=10)
            single_results.append(result)
        except Exception as e:
            print(f"Error with {baseline.name}: {e}")

    print_results_table(single_results)

    # 多Skill组合实验
    multi_results = run_multi_skill_analysis(skills, queries, relevance)
    print_multi_skill_results(multi_results)

    # 保存结果
    output_dir = Path("results")
    output_dir.mkdir(exist_ok=True)

    with open(output_dir / "quick_experiment_results.json", 'w', encoding='utf-8') as f:
        json.dump({
            'single_skill': single_results,
            'multi_skill': multi_results
        }, f, indent=2, ensure_ascii=False)

    print(f"\nResults saved to {output_dir / 'quick_experiment_results.json'}")

    # 关键发现总结
    print("\n" + "="*80)
    print("Key Findings Summary")
    print("="*80)

    if single_results:
        best_method = max(single_results, key=lambda x: x['overall'].get('MRR', 0))
        print(f"1. 最佳单Skill选择方法: {best_method['name']}")
        print(f"   - MRR: {best_method['overall'].get('MRR', 0):.4f}")
        print(f"   - Recall@10: {best_method['overall'].get('Recall@K', 0):.4f}")

    if multi_results:
        best_strategy = max(multi_results.items(), key=lambda x: x[1].get('FullCoverage', 0))
        print(f"\n2. 最佳多Skill组合策略: {best_strategy[0]}")
        print(f"   - FullCoverage: {best_strategy[1].get('FullCoverage', 0):.4f}")

    print("\n3. 领域分布分析:")
    print(f"   - 共{len(domain_dist)}个领域")
    print(f"   - 最热门的领域: {max(domain_dist.items(), key=lambda x: x[1])[0]}")

if __name__ == "__main__":
    main()
