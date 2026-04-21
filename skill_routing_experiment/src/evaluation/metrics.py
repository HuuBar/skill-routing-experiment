"""
评估指标模块
实现了Skill Routing实验所需的各种评估指标
"""

import numpy as np
from typing import List, Dict, Set, Optional


def dcg_at_k(relevances: List[float], k: int) -> float:
    """
    计算DCG (Discounted Cumulative Gain)

    DCG = sum(rel_i / log2(i + 2)) for i in range(k)
    """
    if not relevances or k <= 0:
        return 0.0
    return sum(rel / np.log2(i + 2) for i, rel in enumerate(relevances[:k]))


def ndcg_at_k(relevances: List[float], ideal_relevances: List[float], k: int) -> float:
    """
    计算nDCG (Normalized DCG)

    nDCG = DCG / IDCG
    IDCG是理想排序下的DCG
    """
    dcg = dcg_at_k(relevances, k)
    ideal_dcg = dcg_at_k(sorted(ideal_relevances, reverse=True), k)
    return dcg / ideal_dcg if ideal_dcg > 0 else 0.0


def mrr_at_k(ranked_ids: List[str], relevant_ids: Set[str], k: int) -> float:
    """
    计算MRR (Mean Reciprocal Rank)

    MRR = 1 / rank_of_first_relevant
    """
    for i, rid in enumerate(ranked_ids[:k]):
        if rid in relevant_ids:
            return 1.0 / (i + 1)
    return 0.0


def hit_at_k(ranked_ids: List[str], relevant_ids: Set[str], k: int) -> float:
    """
    计算Hit Rate (命中率)

    前K个中是否有相关项
    """
    return 1.0 if any(rid in relevant_ids for rid in ranked_ids[:k]) else 0.0


def precision_at_k(ranked_ids: List[str], relevant_ids: Set[str], k: int) -> float:
    """
    计算Precision@K

    Precision = (# relevant in top K) / K
    """
    if k <= 0:
        return 0.0
    hits = sum(1 for rid in ranked_ids[:k] if rid in relevant_ids)
    return hits / k


def recall_at_k(ranked_ids: List[str], relevant_ids: Set[str], k: int) -> float:
    """
    计算Recall@K

    Recall = (# relevant in top K) / (# total relevant)
    """
    if not relevant_ids:
        return 0.0
    return len(set(ranked_ids[:k]) & relevant_ids) / len(relevant_ids)


def full_coverage_at_k(ranked_ids: List[str], required_ids: Set[str], k: int) -> float:
    """
    计算Full Coverage@K (适用于多Skill任务)

    检查前K个是否包含了所有必需的Skill
    """
    if not required_ids:
        return 1.0
    return 1.0 if required_ids.issubset(set(ranked_ids[:k])) else 0.0


def compute_all_metrics(
    ranked_ids: List[str],
    gt_skill_ids: Set[str],
    relevance_map: Optional[Dict[str, float]] = None,
    k_values: List[int] = [1, 3, 5, 10, 20, 50]
) -> Dict[str, float]:
    """
    计算所有评估指标

    Args:
        ranked_ids: 排序后的skill ID列表
        gt_skill_ids: Ground truth skill IDs
        relevance_map: 相关性分数映射 (可选，用于graded relevance)
        k_values: 计算指标的不同K值

    Returns:
        Dict[str, float]: 所有指标结果
    """
    if relevance_map:
        relevances = [float(relevance_map.get(rid, 0)) for rid in ranked_ids]
        all_relevance_values = list(relevance_map.values())
    else:
        # 二元相关性
        relevances = [1.0 if rid in gt_skill_ids else 0.0 for rid in ranked_ids]
        all_relevance_values = [1.0] * len(gt_skill_ids)

    metrics = {}

    # nDCG
    for k in k_values:
        if k <= 10:  # 只计算较小的K值
            metrics[f"nDCG@{k}"] = ndcg_at_k(relevances, all_relevance_values, k)

    # Hit Rate
    for k in [1, 3]:
        metrics[f"Hit@{k}"] = hit_at_k(ranked_ids, gt_skill_ids, k)

    # Precision
    for k in [3]:
        metrics[f"Precision@{k}"] = precision_at_k(ranked_ids, gt_skill_ids, k)

    # MRR
    metrics["MRR@10"] = mrr_at_k(ranked_ids, gt_skill_ids, 10)

    # Recall
    for k in [10, 20, 50]:
        metrics[f"Recall@{k}"] = recall_at_k(ranked_ids, gt_skill_ids, k)

    # Full Coverage (多Skill任务)
    for k in [3, 5, 10]:
        metrics[f"FullCoverage@{k}"] = full_coverage_at_k(ranked_ids, gt_skill_ids, k)

    return metrics


def aggregate_metrics(metrics_list: List[Dict[str, float]]) -> Dict[str, float]:
    """
    聚合多个query的指标结果

    Args:
        metrics_list: 每个query的指标结果列表

    Returns:
        Dict[str, float]: 平均指标
    """
    if not metrics_list:
        return {}

    aggregated = {}
    for key in metrics_list[0].keys():
        aggregated[key] = float(np.mean([m[key] for m in metrics_list]))

    aggregated["count"] = len(metrics_list)
    return aggregated


def compute_stratified_metrics(
    results_by_query: Dict[str, Dict[str, float]],
    query_metadata: Dict[str, Dict]
) -> Dict[str, Dict[str, float]]:
    """
    按query类型分层计算指标

    Args:
        results_by_query: query_id -> metrics
        query_metadata: query_id -> metadata (包含difficulty, num_skills等)

    Returns:
        Dict: 分层统计结果
    """
    stratified = {
        "all": [],
        "single_skill": [],
        "multi_skill": [],
        "easy": [],
        "hard": []
    }

    for query_id, metrics in results_by_query.items():
        metadata = query_metadata.get(query_id, {})

        stratified["all"].append(metrics)

        # 按skill数量分层
        if metadata.get("num_skills", 1) == 1:
            stratified["single_skill"].append(metrics)
        else:
            stratified["multi_skill"].append(metrics)

        # 按难度分层
        difficulty = metadata.get("difficulty", "medium")
        if difficulty in stratified:
            stratified[difficulty].append(metrics)

    # 聚合
    return {k: aggregate_metrics(v) for k, v in stratified.items() if v}


class MetricsTracker:
    """指标追踪器，用于累积和汇总实验结果"""

    def __init__(self):
        self.results = []
        self.query_metadata = {}

    def add_result(self, query_id: str, metrics: Dict[str, float], metadata: Dict = None):
        """添加单个query的结果"""
        self.results.append({
            "query_id": query_id,
            "metrics": metrics
        })
        if metadata:
            self.query_metadata[query_id] = metadata

    def get_summary(self) -> Dict[str, float]:
        """获取汇总结果"""
        metrics_list = [r["metrics"] for r in self.results]
        return aggregate_metrics(metrics_list)

    def get_stratified_summary(self) -> Dict[str, Dict[str, float]]:
        """获取分层汇总结果"""
        results_by_query = {r["query_id"]: r["metrics"] for r in self.results}
        return compute_stratified_metrics(results_by_query, self.query_metadata)

    def get_best_and_worst(self, metric: str = "nDCG@3", top_k: int = 5):
        """获取最好和最差的query"""
        sorted_results = sorted(
            self.results,
            key=lambda x: x["metrics"].get(metric, 0),
            reverse=True
        )
        return {
            "best": sorted_results[:top_k],
            "worst": sorted_results[-top_k:]
        }

    def to_dataframe(self):
        """转换为pandas DataFrame"""
        import pandas as pd
        data = []
        for r in self.results:
            row = {"query_id": r["query_id"]}
            row.update(r["metrics"])
            if r["query_id"] in self.query_metadata:
                row.update(self.query_metadata[r["query_id"]])
            data.append(row)
        return pd.DataFrame(data)


def main():
    """测试评估指标"""
    # 示例数据
    ranked_ids = ["skill_a", "skill_b", "skill_c", "skill_d", "skill_e"]
    gt_skill_ids = {"skill_b", "skill_c"}
    relevance_map = {
        "skill_a": 0,
        "skill_b": 3,
        "skill_c": 3,
        "skill_d": 1,
        "skill_e": 0
    }

    # 计算指标
    metrics = compute_all_metrics(ranked_ids, gt_skill_ids, relevance_map)

    print("Evaluation Metrics:")
    print("-" * 40)
    for metric, value in metrics.items():
        print(f"{metric:20s}: {value:.4f}")

    # 测试tracker
    tracker = MetricsTracker()
    tracker.add_result("query_1", metrics, {"difficulty": "easy", "num_skills": 2})
    tracker.add_result("query_2", metrics, {"difficulty": "hard", "num_skills": 1})

    print("\nTracker Summary:")
    print(tracker.get_summary())


if __name__ == "__main__":
    main()
