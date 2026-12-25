"""00 · 注意力机制数学直觉：点积、缩放因子 sqrt(d_k)、Softmax 与因果掩码

用法：
    python learning/04_llm_basics/00_attention_intuition/scaled_dot_product_attention.py
"""

from __future__ import annotations

import numpy as np


def softmax(x: np.ndarray, axis: int = -1) -> np.ndarray:
    """数值稳定 Softmax：减去每行最大值，防止 exp(大数) 上溢为 inf。"""
    shifted = x - np.max(x, axis=axis, keepdims=True)
    exp_x = np.exp(shifted)
    return exp_x / np.sum(exp_x, axis=axis, keepdims=True)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    return float((a @ b) / (np.linalg.norm(a) * np.linalg.norm(b)))


def demo_vector_similarity() -> None:
    print("1) 点积与余弦相似度（衡量两个向量方向的一致性）：")
    q = np.array([1.0, 2.0, 3.0])
    k = np.array([4.0, 5.0, 6.0])
    print(f"  q @ k = {float(q @ k):.2f}, cosine(q, k) = {cosine_similarity(q, k):.4f}")


def demo_scaling_effect(rng: np.random.Generator) -> None:
    """对比不同维度 d_k 下，除以 sqrt(d_k) 对分数方差与 Softmax 饱和度的影响。"""
    print("\n2) 为什么要除以 sqrt(d_k)：")
    # ★ 重点：若 q、k 各分量独立同分布（均值 0、方差 1），点积 q @ k 的方差为 d_k；
    # 当 d_k 很大时，点积绝对值极大，Softmax 会把绝大部分概率压到单一位置（接近 one-hot），导致反向传播梯度趋近于 0
    for d_k in (4, 512):
        q = rng.standard_normal((1, d_k))
        k = rng.standard_normal((5, d_k))
        raw_scores = q @ k.T
        scaled_scores = raw_scores / np.sqrt(d_k)
        raw_probs = softmax(raw_scores)
        scaled_probs = softmax(scaled_scores)
        print(
            f"  d_k={d_k:<3} | 未缩放 max_prob={raw_probs.max():.4f} (std={raw_scores.std():.2f})"
            f" | 缩放后 max_prob={scaled_probs.max():.4f} (std={scaled_scores.std():.2f})"
        )


def scaled_dot_product_attention(
    q: np.ndarray,
    k: np.ndarray,
    v: np.ndarray,
    causal_mask: bool = False,
) -> tuple[np.ndarray, np.ndarray]:
    """计算标准缩放点积注意力：Attention(Q, K, V) = softmax(Q K^T / sqrt(d_k) + M) V。"""
    d_k = q.shape[-1]
    # ★ 重点：scores[i, j] 表示第 i 个 Query token 对第 j 个 Key token 的原始相关性得分，形状为 (seq_len, seq_len)
    scores = (q @ k.T) / np.sqrt(d_k)

    if causal_mask:
        seq_len = q.shape[0]
        # 解码器自回归生成时，位置 i 只能关注 <= i 的历史 token；上三角置 -inf 使 Softmax 权重为 0
        mask = np.triu(np.ones((seq_len, seq_len), dtype=bool), k=1)
        scores = np.where(mask, -1e9, scores)

    weights = softmax(scores, axis=-1)
    output = weights @ v
    return output, weights


def demo_attention_matrix(rng: np.random.Generator) -> None:
    print("\n3) 缩放点积注意力（Q @ K.T -> Softmax -> 加权求和 V）：")
    seq_len, d_k, d_v = 4, 8, 6
    q = rng.standard_normal((seq_len, d_k))
    k = rng.standard_normal((seq_len, d_k))
    v = rng.standard_normal((seq_len, d_v))

    output, weights = scaled_dot_product_attention(q, k, v, causal_mask=False)
    print(f"  权重矩阵形状: {weights.shape}, 输出形状: {output.shape}")
    print("  无掩码注意力权重（每行之和为 1）：\n", np.round(weights, 3))

    _, causal_weights = scaled_dot_product_attention(q, k, v, causal_mask=True)
    print("  因果掩码注意力权重（上三角严格为 0）：\n", np.round(causal_weights, 3))


def main() -> None:
    rng = np.random.default_rng(42)
    demo_vector_similarity()
    demo_scaling_effect(rng)
    demo_attention_matrix(rng)


if __name__ == "__main__":
    main()
