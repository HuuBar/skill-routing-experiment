"""
单Skill选择实验主脚本
对比各种Baseline方法在Skill选择任务上的效果
"""

import json
import sys
from pathlib import Path
from typing import Dict, List
import time

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.utils.data_loader import SkillDataLoader, Skill
from src.baselines.retrievers import (
    RandomRetriever, TFIDFRetriever, BM25Retriever,
    EmbeddingRetriever, OracleRetriever
)
from src.evaluation.metrics import compute_all_metrics, aggregate_metrics, MetricsTracker


def run_single_skill_experiment(
    skills: List[Skill],
    queries,
    relevance: Dict,
    retriever,
    k_values: List[int] = [1, 3, 5, 10, 20],
    output_dir: Path = None
) -> Dict:
    """
    运行单Skill选择实验

    Args:
        skills: Skill pool
        queries: Query列表
        relevance: 相关性标注
        retriever: 检索器
        k_values: 评估的K值
        output_dir: 输出目录

    Returns:
        Dict: 实验结果
    """
    print(f"\nRunning experiment with {retriever.name}")
    print("-" * 60)

    tracker = MetricsTracker()
    predictions = {}

    # 预处理（如果需要）
    start_time = time.time()

    if hasattr(retriever, 'fit'):
        print(f"Fitting {retriever.name}...")
        retriever.fit(skills)

    # 对每个query进行检索
    for i, query in enumerate(queries):
        if (i + 1) % 10 == 0:
            print(f"  Processing query {i+1}/{len(queries)}")

        # 检索top-k skills
        try:
            if isinstance(retriever, OracleRetriever):
                results = retriever.retrieve(
                    query.instruction, skills, k=max(k_values), query_id=query.query_id
                )
            else:
                results = retriever.retrieve(query.instruction, skills, k=max(k_values))
        except Exception as e:
            print(f"Error retrieving for query {query.query_id}: {e}")
            results = []

        ranked_ids = [r[0] for r in results]
        predictions[query.query_id] = ranked_ids

        # 获取ground truth
        rel_entry = relevance.get(query.query_id, {})
        gt_ids = set(rel_entry.get('gt_skill_ids', []))

        if not gt_ids:
            continue

        # 相关性映射
        relevance_map = rel_entry.get('relevance', {})

        # 计算指标
        metrics = compute_all_metrics(ranked_ids, gt_ids, relevance_map, k_values)

        # 记录结果
        tracker.add_result(
            query.query_id,
            metrics,
            metadata={
                'difficulty': query.difficulty,
                'num_skills': query.num_skills,
                'domain': query.domain
            }
        )

    elapsed_time = time.time() - start_time

    # 汇总结果
    summary = tracker.get_summary()
    stratified = tracker.get_stratified_summary()

    results = {
        'retriever': retriever.name,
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

        # 保存预测
        pred_file = output_dir / f"{retriever.name.replace(' ', '_').replace('(', '').replace(')', '')}_predictions.json"
        with open(pred_file, 'w', encoding='utf-8') as f:
            json.dump(predictions, f, indent=2)

        # 保存结果摘要
        result_file = output_dir / f"{retriever.name.replace(' ', '_').replace('(', '').replace(')', '')}_results.json"
        with open(result_file, 'w', encoding='utf-8') as f:
            json.dump({k: v for k, v in results.items() if k != 'predictions'}, f, indent=2)

    # 打印结果
    print(f"\nResults for {retriever.name}:")
    print(f"  Elapsed time: {elapsed_time:.2f}s")
    print(f"  Overall metrics:")
    for metric, value in summary.items():
        if metric != 'count':
            print(f"    {metric}: {value:.4f}")

    return results


def main():
    """主函数 - 运行所有Baseline实验"""
    print("=" * 80)
    print("Single Skill Selection Experiment")
    print("=" * 80)

    # 加载数据
    print("\nLoading data...")
    loader = SkillDataLoader(data_root=str(project_root / ".." / "datasets"))

    # 加载Unified Skills作为skill pool
    print("Loading Unified Skills...")
    skills = loader.load_unified_skills()
    print(f"Loaded {len(skills)} skills")

    # 显示领域分布
    distribution = loader.get_domain_distribution(skills)
    print("\nDomain distribution:")
    for domain, count in sorted(distribution.items(), key=lambda x: -x[1]):
        print(f"  {domain}: {count}")

    # 加载SkillRouter Eval queries
    print("\nLoading SkillRouter Eval queries...")
    queries, relevance = loader.load_skillrouter_eval()

    # 过滤只保留有ground truth的queries
    valid_queries = [q for q in queries if q.query_id in relevance]
    print(f"Loaded {len(valid_queries)} valid queries")

    # 创建输出目录
    output_dir = project_root / "results" / "single_skill"
    output_dir.mkdir(parents=True, exist_ok=True)

    # 定义要测试的retrievers
    retrievers = [
        RandomRetriever(seed=42),
        TFIDFRetriever(),
        BM25Retriever(),
        EmbeddingRetriever(device="cpu"),
    ]

    # 添加Oracle（需要ground truth）
    ground_truth_map = {qid: rel.get('gt_skill_ids', []) for qid, rel in relevance.items()}
    retrievers.append(OracleRetriever(ground_truth_map))

    # 运行实验
    all_results = []

    for retriever in retrievers:
        try:
            result = run_single_skill_experiment(
                skills=skills,
                queries=valid_queries,
                relevance=relevance,
                retriever=retriever,
                k_values=[1, 3, 5, 10, 20],
                output_dir=output_dir
            )
            all_results.append(result)
        except Exception as e:
            print(f"Error running {retriever.name}: {e}")
            import traceback
            traceback.print_exc()

    # 生成对比报告
    print("\n" + "=" * 80)
    print("Comparison Summary")
    print("=" * 80)

    # 创建对比表格
    metrics_to_compare = ['nDCG@3', 'MRR@10', 'Recall@10', 'FullCoverage@5']

    print("\n{:<25}".format("Retriever"), end="")
    for metric in metrics_to_compare:
        print(f"{metric:>15}", end="")
    print()
    print("-" * 85)

    for result in all_results:
        name = result['retriever']
        print(f"{name:<25}", end="")
        for metric in metrics_to_compare:
            value = result['overall'].get(metric, 0.0)
            print(f"{value:>15.4f}", end="")
        print()

    # 保存对比报告
    comparison_file = output_dir / "comparison_summary.json"
    with open(comparison_file, 'w', encoding='utf-8') as f:
        json.dump(all_results, f, indent=2)

    print(f"\nResults saved to {output_dir}")

    return all_results


if __name__ == "__main__":
    main()
