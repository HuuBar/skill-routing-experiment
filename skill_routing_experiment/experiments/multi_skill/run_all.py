"""
多Skill组合实验主脚本
探究多Skill组合的策略和协同效应
"""

import json
import sys
from pathlib import Path
from typing import Dict, List
import time

project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.data_loader import SkillDataLoader
from src.baselines.retrievers import EmbeddingRetriever
from src.composition.strategies import (
    TopKStrategy, DiverseTopKStrategy, DomainMixedStrategy,
    CrossDomainStrategy, GreedyAdditionStrategy, OracleMultiSkillStrategy
)
from src.evaluation.metrics import compute_all_metrics, MetricsTracker


def run_multi_skill_experiment(
    skills,
    queries,
    relevance,
    strategy,
    k_values,
    output_dir
):
    """运行多Skill组合实验"""
    print(f"\nRunning experiment with {strategy.name}")
    print("-" * 60)

    tracker = MetricsTracker()
    predictions = {}

    start_time = time.time()

    for i, query in enumerate(queries):
        if (i + 1) % 10 == 0:
            print(f"  Processing query {i+1}/{len(queries)}")

        # 使用策略选择skills
        try:
            if isinstance(strategy, OracleMultiSkillStrategy):
                results = strategy.compose(
                    query.instruction, skills, k=max(k_values), query_id=query.query_id
                )
            else:
                results = strategy.compose(query.instruction, skills, k=max(k_values))
        except Exception as e:
            print(f"Error for query {query.query_id}: {e}")
            results = []

        ranked_ids = [r[0] for r in results]
        predictions[query.query_id] = ranked_ids

        # 获取ground truth
        rel_entry = relevance.get(query.query_id, {})
        gt_ids = set(rel_entry.get('gt_skill_ids', []))

        if not gt_ids:
            continue

        relevance_map = rel_entry.get('relevance', {})
        metrics = compute_all_metrics(ranked_ids, gt_ids, relevance_map, k_values)

        tracker.add_result(
            query.query_id, metrics,
            metadata={
                'difficulty': query.difficulty,
                'num_skills': query.num_skills,
                'domain': query.domain
            }
        )

    elapsed_time = time.time() - start_time

    summary = tracker.get_summary()
    stratified = tracker.get_stratified_summary()

    results = {
        'strategy': strategy.name,
        'num_queries': len(queries),
        'elapsed_time': elapsed_time,
        'overall': summary,
        'stratified': stratified,
        'predictions': predictions
    }

    # 保存结果
    if output_dir:
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        safe_name = strategy.name.replace(' ', '_').replace('(', '').replace(')', '')

        pred_file = output_dir / f"{safe_name}_predictions.json"
        with open(pred_file, 'w') as f:
            json.dump(predictions, f, indent=2)

        result_file = output_dir / f"{safe_name}_results.json"
        with open(result_file, 'w') as f:
            json.dump({k: v for k, v in results.items() if k != 'predictions'}, f, indent=2)

    print(f"\nResults for {strategy.name}:")
    print(f"  Time: {elapsed_time:.2f}s")
    for metric, value in summary.items():
        if metric != 'count':
            print(f"    {metric}: {value:.4f}")

    return results


def run_k_analysis(
    skills, queries, relevance, base_retriever, output_dir
):
    """分析不同K值的影响"""
    print("\n" + "=" * 80)
    print("K-Value Analysis")
    print("=" * 80)

    k_values_to_test = [1, 2, 3, 5, 10]
    strategy = TopKStrategy(base_retriever)

    results_by_k = {}

    for k in k_values_to_test:
        print(f"\nTesting K={k}")

        tracker = MetricsTracker()

        for query in queries:
            results = strategy.compose(query.instruction, skills, k=k)
            ranked_ids = [r[0] for r in results]

            rel_entry = relevance.get(query.query_id, {})
            gt_ids = set(rel_entry.get('gt_skill_ids', []))

            if not gt_ids:
                continue

            relevance_map = rel_entry.get('relevance', {})
            metrics = compute_all_metrics(ranked_ids, gt_ids, relevance_map)

            tracker.add_result(
                query.query_id, metrics,
                metadata={'num_skills': query.num_skills}
            )

        summary = tracker.get_summary()
        results_by_k[k] = summary

        print(f"  K={k}: nDCG@3={summary.get('nDCG@3', 0):.4f}, "
              f"FullCoverage@5={summary.get('FullCoverage@5', 0):.4f}")

    # 保存K值分析结果
    k_analysis_file = output_dir / "k_value_analysis.json"
    with open(k_analysis_file, 'w') as f:
        json.dump(results_by_k, f, indent=2)

    return results_by_k


def run_cross_domain_analysis(
    skills, queries, relevance, base_retriever, output_dir
):
    """分析跨领域组合的协同效应"""
    print("\n" + "=" * 80)
    print("Cross-Domain Combination Analysis")
    print("=" * 80)

    # 定义要测试的领域组合
    domain_combinations = [
        ("development", "testing"),
        ("data", "devops"),
        ("ai_ml", "data"),
        ("security", "devops"),
        ("design", "development"),
    ]

    results = {}

    for domain1, domain2 in domain_combinations:
        print(f"\nTesting combination: {domain1} + {domain2}")

        strategy = CrossDomainStrategy(
            base_retriever,
            domain_pairs=[(domain1, domain2)]
        )

        tracker = MetricsTracker()

        for query in queries:
            selected = strategy.compose(query.instruction, skills, k=3)
            ranked_ids = [s[0] for s in selected]

            rel_entry = relevance.get(query.query_id, {})
            gt_ids = set(rel_entry.get('gt_skill_ids', []))

            if not gt_ids:
                continue

            relevance_map = rel_entry.get('relevance', {})
            metrics = compute_all_metrics(ranked_ids, gt_ids, relevance_map)

            tracker.add_result(query.query_id, metrics)

        summary = tracker.get_summary()
        combo_name = f"{domain1}+{domain2}"
        results[combo_name] = summary

        print(f"  {combo_name}: nDCG@3={summary.get('nDCG@3', 0):.4f}, "
              f"FullCoverage@5={summary.get('FullCoverage@5', 0):.4f}")

    # 保存跨领域分析结果
    cross_domain_file = output_dir / "cross_domain_analysis.json"
    with open(cross_domain_file, 'w') as f:
        json.dump(results, f, indent=2)

    return results


def main():
    """主函数"""
    print("=" * 80)
    print("Multi-Skill Composition Experiment")
    print("=" * 80)

    # 加载数据
    print("\nLoading data...")
    loader = SkillDataLoader(data_root=str(project_root / ".." / "datasets"))

    skills = loader.load_unified_skills()
    print(f"Loaded {len(skills)} skills")

    queries, relevance = loader.load_skillrouter_eval()
    valid_queries = [q for q in queries if q.query_id in relevance]

    # 只保留多Skill任务
    multi_skill_queries = [q for q in valid_queries if q.num_skills > 1]
    print(f"Loaded {len(multi_skill_queries)} multi-skill queries")

    # 创建输出目录
    output_dir = project_root / "results" / "multi_skill"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 基础检索器
    print("\nInitializing base retriever...")
    base_retriever = EmbeddingRetriever(device="cpu")
    base_retriever.fit(skills)

    # 测试的组合策略
    strategies = [
        TopKStrategy(base_retriever),
        DiverseTopKStrategy(base_retriever, lambda_param=0.5),
        DomainMixedStrategy(base_retriever),
        CrossDomainStrategy(base_retriever),
        GreedyAdditionStrategy(base_retriever),
    ]

    # 添加Oracle
    ground_truth_map = {qid: rel.get('gt_skill_ids', []) for qid, rel in relevance.items()}
    strategies.append(OracleMultiSkillStrategy(ground_truth_map))

    # 运行组合实验
    all_results = []
    for strategy in strategies:
        try:
            result = run_multi_skill_experiment(
                skills=skills,
                queries=multi_skill_queries,
                relevance=relevance,
                strategy=strategy,
                k_values=[1, 2, 3, 5, 10],
                output_dir=output_dir
            )
            all_results.append(result)
        except Exception as e:
            print(f"Error with {strategy.name}: {e}")
            import traceback
            traceback.print_exc()

    # K值分析
    k_results = run_k_analysis(
        skills, multi_skill_queries, relevance, base_retriever, output_dir
    )

    # 跨领域分析
    cross_domain_results = run_cross_domain_analysis(
        skills, multi_skill_queries, relevance, base_retriever, output_dir
    )

    # 生成对比报告
    print("\n" + "=" * 80)
    print("Comparison Summary")
    print("=" * 80)

    metrics_to_compare = ['nDCG@3', 'FullCoverage@3', 'FullCoverage@5', 'Recall@10']

    print("\n{:<30}".format("Strategy"), end="")
    for metric in metrics_to_compare:
        print(f"{metric:>15}", end="")
    print()
    print("-" * 90)

    for result in all_results:
        name = result['strategy']
        print(f"{name:<30}", end="")
        for metric in metrics_to_compare:
            value = result['overall'].get(metric, 0.0)
            print(f"{value:>15.4f}", end="")
        print()

    # 保存完整结果
    comparison_file = output_dir / "comparison_summary.json"
    with open(comparison_file, 'w') as f:
        json.dump({
            'strategy_comparison': all_results,
            'k_analysis': k_results,
            'cross_domain_analysis': cross_domain_results
        }, f, indent=2)

    print(f"\nResults saved to {output_dir}")


if __name__ == "__main__":
    main()
