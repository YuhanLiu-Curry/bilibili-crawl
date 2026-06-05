# -*- coding: utf-8 -*-
"""
基于深度学习（BGE 向量模型）的评论道德基础分析
与 sentiment_analysis.py 方法一致：
  1. 使用 BAAI/bge-base-zh-v1.5 计算文本向量
  2. 对 CMFD 2.0 每个维度的词表取平均作为原型向量
  3. 计算每条评论与各道德基础原型的余弦相似度

输入: merged_comments.csv (需包含 用户ID, 用户评论, 评论时间)
输出: moral_foundation_result.csv (逐条) + moral_foundation_daily_stats.csv (按日汇总)
"""
import os
import sys
import json
import time

import pandas as pd
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModel

os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

import cmfd

DIMENSIONS = [
    'altr',  # 利他
    'auth',  # 权威
    'care',  # 关爱
    'dili',  # 勤勉
    'fair',  # 公平
    'general',  # 通用道德
    'libe',  # 自由
    'loya',  # 忠诚
    'mode',  # 中庸
    'resi',  # 坚韧
    'sanc',  # 圣洁
    'wast',  # 浪费
]

CHECKPOINT_FILE = 'moral_deep_checkpoint.json'


def get_mean_vector(texts, tokenizer, model, max_length=128):
    encoded = tokenizer(
        texts, padding=True, truncation=True,
        max_length=max_length, return_tensors='pt'
    )
    device = next(model.parameters()).device
    encoded = {k: v.to(device) for k, v in encoded.items()}

    with torch.no_grad():
        output = model(**encoded)

    # 使用 [CLS] token 向量
    return output.last_hidden_state[:, 0, :].cpu().numpy()


def cosine_similarity(vec1, vec2):
    if len(vec1.shape) == 1:
        vec1 = vec1.reshape(1, -1)
    if len(vec2.shape) == 1:
        vec2 = vec2.reshape(1, -1)

    dot = np.dot(vec1, vec2.T)
    norm1 = np.linalg.norm(vec1, axis=1, keepdims=True)
    norm2 = np.linalg.norm(vec2, axis=1, keepdims=True)
    return (dot / (norm1 * norm2.T)).flatten()


def load_cmfd_words():
    """从 cmfd 包中提取每个道德基础维度的词表"""
    raw = cmfd.get_moral_dict()
    # raw 的 key 是 ('care',) 这种元组格式
    word_dict = {}
    for tuple_key, words in raw.items():
        label = tuple_key[0]
        word_dict[label] = words
    return word_dict


def build_prototypes(word_dict, tokenizer, model):
    """为每个道德基础维度计算原型向量（词表平均向量）"""
    print("计算道德基础原型向量...")
    prototypes = {}
    for dim in DIMENSIONS:
        words = word_dict.get(dim, [])
        if not words:
            print(f"  警告: {dim} 词表为空")
            prototypes[dim] = np.zeros(model.config.hidden_size)
            continue

        # 分批编码，避免超长
        batch_size = 256
        all_vecs = []
        for i in range(0, len(words), batch_size):
            batch = words[i:i + batch_size]
            vecs = get_mean_vector(batch, tokenizer, model)
            all_vecs.append(vecs)

        proto = np.mean(np.vstack(all_vecs), axis=0)
        prototypes[dim] = proto
        print(f"  {dim}: {len(words)} 词 → 原型向量")

    return prototypes


def save_checkpoint(start_idx, scores_dict, checkpoint_file=CHECKPOINT_FILE):
    serializable = {k: [float(x) for x in v] for k, v in scores_dict.items()}
    checkpoint = {
        'start_idx': start_idx,
        'scores': serializable,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }
    with open(checkpoint_file, 'w', encoding='utf-8') as f:
        json.dump(checkpoint, f, ensure_ascii=False, indent=2)


def load_checkpoint(checkpoint_file=CHECKPOINT_FILE):
    if os.path.exists(checkpoint_file):
        with open(checkpoint_file, 'r', encoding='utf-8') as f:
            ckpt = json.load(f)
        scores_dict = ckpt['scores']
        result = {k: [float(x) for x in v] for k, v in scores_dict.items()}
        return ckpt['start_idx'], result
    return 0, {d: [] for d in DIMENSIONS}


def delete_checkpoint(checkpoint_file=CHECKPOINT_FILE):
    if os.path.exists(checkpoint_file):
        os.remove(checkpoint_file)


def analyze_moral_foundations(input_csv, output_csv):
    start_time = time.time()

    print("加载评论数据...")
    df = pd.read_csv(input_csv, encoding='utf-8')
    total = len(df)
    print(f"评论总数: {total}")

    print("\n加载 CMFD 2.0 词表...")
    word_dict = load_cmfd_words()
    for dim in DIMENSIONS:
        print(f"  {dim}: {len(word_dict.get(dim, []))} 词")

    print("\n加载预训练模型 BAAI/bge-base-zh-v1.5 ...")
    tokenizer = AutoTokenizer.from_pretrained('BAAI/bge-base-zh-v1.5')
    model = AutoModel.from_pretrained('BAAI/bge-base-zh-v1.5')
    model.eval()

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = model.to(device)
    print(f"使用设备: {device}")

    prototypes = build_prototypes(word_dict, tokenizer, model)

    print("\n检查断点续传...")
    start_idx, all_scores = load_checkpoint()
    if start_idx > 0:
        print(f"发现断点，从第 {start_idx} 条继续...")

    print("\n计算每条评论的道德基础相似度...")
    comments = df['用户评论'].tolist()

    batch_size = 64
    processed = start_idx

    for i in range(start_idx, total, batch_size):
        batch = comments[i:i + batch_size]
        comment_vecs = get_mean_vector(batch, tokenizer, model)

        for dim in DIMENSIONS:
            sims = cosine_similarity(comment_vecs, prototypes[dim].reshape(1, -1))
            all_scores[dim].extend(sims.tolist())

        processed += len(batch)

        if (i // batch_size) % 10 == 0 or processed >= total:
            save_checkpoint(processed, all_scores)

        if processed > start_idx:
            elapsed = time.time() - start_time
            speed = (processed - start_idx) / elapsed if elapsed > 0 else 0
            remaining = (total - processed) / speed if speed > 0 else 0
            print(f"\r已处理 {processed}/{total} ({processed/total*100:.1f}%) "
                  f"- {speed:.0f} 条/秒 - 剩余 {remaining:.0f} 秒", end='')

    print()

    # 写入结果
    for dim in DIMENSIONS:
        df[f'{dim}_相似度'] = all_scores[dim]

    delete_checkpoint()

    df.to_csv(output_csv, index=False, encoding='utf-8-sig')
    print(f"\n详细结果已保存到 {output_csv}")

    # 按日汇总
    print("生成按日汇总...")
    agg_dict = {'评论数': ('用户ID', 'count')}
    for dim in DIMENSIONS:
        agg_dict[f'{dim}_均值'] = (f'{dim}_相似度', 'mean')
        agg_dict[f'{dim}_标准差'] = (f'{dim}_相似度', 'std')

    daily = df.groupby('评论时间').agg(**agg_dict).reset_index()

    daily_output = output_csv.replace('.csv', '_daily_stats.csv')
    daily.to_csv(daily_output, index=False, encoding='utf-8-sig')
    print(f"日汇总已保存到 {daily_output}")

    total_time = time.time() - start_time
    print(f"\n总耗时: {total_time:.2f} 秒")

    return df, daily


def print_summary(df):
    print("\n=== 道德基础深度学习分析摘要 ===")
    print(f"总评论数: {len(df)}")

    for dim in DIMENSIONS:
        col = f'{dim}_相似度'
        scores = df[col]
        print(f"\n{dim.upper():>8} | 均值: {scores.mean():.4f} | "
              f"标准差: {scores.std():.4f} | "
              f"最大值: {scores.max():.4f} | "
              f"最小值: {scores.min():.4f}")


if __name__ == '__main__':
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)

    input_csv = os.path.join(project_dir, 'data', 'merged_comments.csv')
    output_csv = os.path.join(project_dir, 'data', 'moral_foundation_result.csv')

    if not os.path.exists(input_csv):
        print(f"错误：输入文件不存在 {input_csv}")
        sys.exit(1)

    df, daily = analyze_moral_foundations(input_csv, output_csv)
    print_summary(df)
