"""
基线方法实现
包含各种Skill选择基线方法
"""

import random
import re
from abc import ABC, abstractmethod
from typing import List, Tuple, Dict, Optional
from collections import Counter
import numpy as np


class BaseRetriever(ABC):
    """检索器基类"""

    def __init__(self, name: str):
        self.name = name

    @abstractmethod
    def retrieve(self, query: str, skills: List, k: int = 10) -> List[Tuple[str, float]]:
        """
        检索top-k skills

        Args:
            query: 查询文本
            skills: Skill对象列表
            k: 返回数量

        Returns:
            List[Tuple[str, float]]: (skill_id, score) 列表
        """
        pass

    def batch_retrieve(self, queries: List[str], skills: List, k: int = 10) -> List[List[Tuple[str, float]]]:
        """批量检索"""
        return [self.retrieve(q, skills, k) for q in queries]


class RandomRetriever(BaseRetriever):
    """随机选择基线"""

    def __init__(self, seed: int = 42):
        super().__init__("Random")
        self.rng = random.Random(seed)

    def retrieve(self, query: str, skills: List, k: int = 10) -> List[Tuple[str, float]]:
        """随机选择k个skill"""
        selected = self.rng.sample(skills, min(k, len(skills)))
        # 随机分数
        scores = [self.rng.random() for _ in selected]
        return [(s.skill_id, score) for s, score in zip(selected, scores)]


class TFIDFRetriever(BaseRetriever):
    """TF-IDF检索器"""

    def __init__(self):
        super().__init__("TF-IDF")
        self.vectorizer = None
        self.skill_ids = []
        self.skill_vectors = None

    def fit(self, skills: List):
        """构建TF-IDF向量"""
        from sklearn.feature_extraction.text import TfidfVectorizer

        # 准备文档
        documents = []
        for skill in skills:
            # 组合名称和描述
            text = f"{skill.name} {skill.description}"
            documents.append(text)
            self.skill_ids.append(skill.skill_id)

        # 创建TF-IDF向量
        self.vectorizer = TfidfVectorizer(
            max_features=10000,
            ngram_range=(1, 2),
            stop_words='english',
            lowercase=True
        )
        self.skill_vectors = self.vectorizer.fit_transform(documents)

    def retrieve(self, query: str, skills: List = None, k: int = 10) -> List[Tuple[str, float]]:
        """基于TF-IDF相似度检索"""
        if self.vectorizer is None:
            raise ValueError("Must call fit() before retrieve()")

        # 向量化query
        query_vec = self.vectorizer.transform([query])

        # 计算相似度
        from sklearn.metrics.pairwise import cosine_similarity
        similarities = cosine_similarity(query_vec, self.skill_vectors).flatten()

        # 获取top-k
        top_indices = np.argsort(similarities)[::-1][:k]

        return [(self.skill_ids[i], float(similarities[i])) for i in top_indices]


class BM25Retriever(BaseRetriever):
    """BM25检索器"""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        super().__init__("BM25")
        self.k1 = k1
        self.b = b
        self.bm25 = None
        self.skill_ids = []
        self.tokenized_docs = []

    def _tokenize(self, text: str) -> List[str]:
        """简单分词"""
        # 小写化，移除非字母数字字符，分词
        text = text.lower()
        tokens = re.findall(r'\b[a-z0-9]+\b', text)
        return tokens

    def fit(self, skills: List):
        """构建BM25索引"""
        from rank_bm25 import BM25Okapi

        # 准备文档
        self.tokenized_docs = []
        for skill in skills:
            text = f"{skill.name} {skill.description}"
            tokens = self._tokenize(text)
            self.tokenized_docs.append(tokens)
            self.skill_ids.append(skill.skill_id)

        # 创建BM25
        self.bm25 = BM25Okapi(self.tokenized_docs, k1=self.k1, b=self.b)

    def retrieve(self, query: str, skills: List = None, k: int = 10) -> List[Tuple[str, float]]:
        """基于BM25分数检索"""
        if self.bm25 is None:
            raise ValueError("Must call fit() before retrieve()")

        # 分词query
        tokenized_query = self._tokenize(query)

        # 计算BM25分数
        scores = self.bm25.get_scores(tokenized_query)

        # 获取top-k
        top_indices = np.argsort(scores)[::-1][:k]

        return [(self.skill_ids[i], float(scores[i])) for i in top_indices]


class EmbeddingRetriever(BaseRetriever):
    """基于Embedding的检索器"""

    def __init__(self, model_name: str = "sentence-transformers/all-MiniLM-L6-v2", device: str = "cpu"):
        super().__init__(f"Embedding({model_name.split('/')[-1]})")
        self.model_name = model_name
        self.device = device
        self.model = None
        self.skill_ids = []
        self.skill_embeddings = None

    def load_model(self):
        """加载embedding模型"""
        from sentence_transformers import SentenceTransformer
        self.model = SentenceTransformer(self.model_name, device=self.device)

    def fit(self, skills: List, batch_size: int = 32):
        """计算skill embeddings"""
        if self.model is None:
            self.load_model()

        # 准备文本
        texts = []
        for skill in skills:
            # 组合多个字段
            text = f"{skill.name}. {skill.description}"
            texts.append(text)
            self.skill_ids.append(skill.skill_id)

        # 计算embeddings
        self.skill_embeddings = self.model.encode(
            texts,
            batch_size=batch_size,
            show_progress_bar=True,
            convert_to_numpy=True
        )

    def retrieve(self, query: str, skills: List = None, k: int = 10) -> List[Tuple[str, float]]:
        """基于向量相似度检索"""
        if self.model is None or self.skill_embeddings is None:
            raise ValueError("Must call fit() before retrieve()")

        # 计算query embedding
        query_embedding = self.model.encode([query], convert_to_numpy=True)

        # 计算余弦相似度
        from sklearn.metrics.pairwise import cosine_similarity
        similarities = cosine_similarity(query_embedding, self.skill_embeddings).flatten()

        # 获取top-k
        top_indices = np.argsort(similarities)[::-1][:k]

        return [(self.skill_ids[i], float(similarities[i])) for i in top_indices]


class LLMRanker(BaseRetriever):
    """使用LLM直接判断相关性的检索器（成本高但效果好）"""

    def __init__(self, provider: str = "openai", model: str = "gpt-4o-mini"):
        super().__init__(f"LLM({provider}/{model})")
        self.provider = provider
        self.model = model
        self.client = None

    def load_client(self):
        """加载API客户端"""
        if self.provider == "openai":
            from openai import OpenAI
            import os
            self.client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
        elif self.provider == "anthropic":
            from anthropic import Anthropic
            import os
            self.client = Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

    def _create_prompt(self, query: str, skill) -> str:
        """创建ranking prompt"""
        prompt = f"""You are evaluating whether a skill is relevant to a user query.

User Query:
{query}

Skill Information:
Name: {skill.name}
Description: {skill.description}

Rate the relevance of this skill to the query on a scale of 0-10:
- 0-3: Not relevant
- 4-6: Somewhat relevant
- 7-8: Relevant
- 9-10: Highly relevant

Respond with ONLY a number from 0 to 10."""
        return prompt

    def _get_score(self, prompt: str) -> float:
        """调用LLM获取分数"""
        if self.client is None:
            self.load_client()

        try:
            if self.provider == "openai":
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[{"role": "user", "content": prompt}],
                    temperature=0.0,
                    max_tokens=10
                )
                text = response.choices[0].message.content.strip()
            elif self.provider == "anthropic":
                response = self.client.messages.create(
                    model=self.model,
                    max_tokens=10,
                    messages=[{"role": "user", "content": prompt}]
                )
                text = response.content[0].text.strip()

            # 解析分数
            import re
            match = re.search(r'\d+', text)
            if match:
                score = float(match.group()) / 10.0  # 归一化到0-1
                return min(max(score, 0.0), 1.0)
            return 0.0
        except Exception as e:
            print(f"Error calling LLM: {e}")
            return 0.0

    def retrieve(self, query: str, skills: List, k: int = 10) -> List[Tuple[str, float]]:
        """
        使用LLM评估所有skills的相关性

        注意：这个方法成本很高，只适用于小规模的skill pool
        """
        print(f"Warning: LLM ranking {len(skills)} skills can be expensive!")

        scores = []
        for i, skill in enumerate(skills):
            prompt = self._create_prompt(query, skill)
            score = self._get_score(prompt)
            scores.append((skill.skill_id, score))

            # 简单的进度显示
            if (i + 1) % 10 == 0:
                print(f"  Ranked {i+1}/{len(skills)} skills")

        # 排序并返回top-k
        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:k]


class OracleRetriever(BaseRetriever):
    """Oracle检索器 - 使用ground truth（仅用于评估上限）"""

    def __init__(self, ground_truth_map: Dict[str, List[str]]):
        super().__init__("Oracle")
        self.ground_truth_map = ground_truth_map

    def retrieve(self, query: str, skills: List, k: int = 10, query_id: str = None) -> List[Tuple[str, float]]:
        """
        返回ground truth skills作为top结果

        需要传入query_id来查找ground truth
        """
        if query_id is None:
            raise ValueError("OracleRetriever requires query_id")

        gt_ids = set(self.ground_truth_map.get(query_id, []))

        # GT skills排在前面
        results = []
        for skill in skills:
            if skill.skill_id in gt_ids:
                results.append((skill.skill_id, 1.0))
            else:
                results.append((skill.skill_id, 0.0))

        # 按分数排序
        results.sort(key=lambda x: x[1], reverse=True)
        return results[:k]


class HybridRetriever(BaseRetriever):
    """混合检索器 - 结合多种方法"""

    def __init__(self, retrievers: List[BaseRetriever], weights: Optional[List[float]] = None):
        super().__init__("Hybrid")
        self.retrievers = retrievers
        self.weights = weights or [1.0] * len(retrievers)

    def retrieve(self, query: str, skills: List, k: int = 10) -> List[Tuple[str, float]]:
        """组合多个检索器的结果"""
        all_scores = {}

        for retriever, weight in zip(self.retrievers, self.weights):
            results = retriever.retrieve(query, skills, k=len(skills))
            for skill_id, score in results:
                if skill_id not in all_scores:
                    all_scores[skill_id] = 0.0
                all_scores[skill_id] += weight * score

        # 排序
        sorted_results = sorted(all_scores.items(), key=lambda x: x[1], reverse=True)
        return sorted_results[:k]


def get_retriever(name: str, **kwargs) -> BaseRetriever:
    """
    工厂函数，根据名称创建检索器

    Args:
        name: 检索器名称
        **kwargs: 额外参数

    Returns:
        BaseRetriever: 检索器实例
    """
    retrievers = {
        "random": RandomRetriever,
        "tfidf": TFIDFRetriever,
        "bm25": BM25Retriever,
        "embedding": EmbeddingRetriever,
        "llm": LLMRanker,
    }

    if name not in retrievers:
        raise ValueError(f"Unknown retriever: {name}. Available: {list(retrievers.keys())}")

    return retrievers[name](**kwargs)


def main():
    """测试基线方法"""
    # 创建测试数据
    from dataclasses import dataclass

    @dataclass
    class MockSkill:
        skill_id: str
        name: str
        description: str

    skills = [
        MockSkill("s1", "Python Coding", "Write Python code for data processing"),
        MockSkill("s2", "SQL Query", "Write SQL queries for database"),
        MockSkill("s3", "Docker Deploy", "Deploy applications with Docker"),
        MockSkill("s4", "Unit Testing", "Write unit tests for Python code"),
    ]

    query = "How to process data with Python and store in database?"

    # 测试各种检索器
    print("Testing Baseline Retrievers")
    print("-" * 50)

    # Random
    random_ret = RandomRetriever()
    results = random_ret.retrieve(query, skills, k=3)
    print(f"\n{random_ret.name}:")
    for skill_id, score in results:
        print(f"  {skill_id}: {score:.4f}")

    # TF-IDF
    tfidf_ret = TFIDFRetriever()
    tfidf_ret.fit(skills)
    results = tfidf_ret.retrieve(query, k=3)
    print(f"\n{tfidf_ret.name}:")
    for skill_id, score in results:
        print(f"  {skill_id}: {score:.4f}")


if __name__ == "__main__":
    main()
