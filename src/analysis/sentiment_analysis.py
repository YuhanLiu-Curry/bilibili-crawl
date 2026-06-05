# -*- coding: utf-8 -*-
import os
import sys
import json
import time

# 添加项目的 lib 目录到 sys.path
project_lib = os.path.join(os.path.dirname(__file__), '..', '..', 'lib')
project_lib = os.path.abspath(project_lib)
if os.path.exists(project_lib) and project_lib not in sys.path:
    sys.path.insert(0, project_lib)
    print(f"Added project lib: {project_lib}")

import pandas as pd
import numpy as np

# 设置 HuggingFace 镜像
os.environ['HF_ENDPOINT'] = 'https://hf-mirror.com'

from transformers import AutoTokenizer, AutoModel
import torch

# 断点续传临时文件
CHECKPOINT_FILE = 'sentiment_checkpoint.json'

def load_sentiment_dict(filepath):
    """加载情感词典"""
    words = []
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            word = line.strip()
            if word:
                words.append(word)
    return words

def get_mean_vector(texts, tokenizer, model, max_length=512):
    """获取文本的平均向量表示（支持GPU加速）"""
    encoded_input = tokenizer(
        texts,
        padding=True,
        truncation=True,
        max_length=max_length,
        return_tensors='pt'
    )
    
    # 将输入移到模型所在设备
    device = next(model.parameters()).device
    encoded_input = {k: v.to(device) for k, v in encoded_input.items()}
    
    with torch.no_grad():
        model_output = model(**encoded_input)
    
    # 使用 [CLS] token 的向量
    cls_vector = model_output.last_hidden_state[:, 0, :]
    return cls_vector.cpu().numpy()

def cosine_similarity(vec1, vec2):
    """计算余弦相似度"""
    if len(vec1.shape) == 1:
        vec1 = vec1.reshape(1, -1)
    if len(vec2.shape) == 1:
        vec2 = vec2.reshape(1, -1)
    
    dot_product = np.dot(vec1, vec2.T)
    norm1 = np.linalg.norm(vec1, axis=1, keepdims=True)
    norm2 = np.linalg.norm(vec2, axis=1, keepdims=True)
    
    return (dot_product / (norm1 * norm2.T)).flatten()

def save_checkpoint(start_idx, positive_scores, negative_scores, checkpoint_file=CHECKPOINT_FILE):
    """保存断点续传信息"""
    checkpoint = {
        'start_idx': start_idx,
        'positive_scores': [float(s) for s in positive_scores],
        'negative_scores': [float(s) for s in negative_scores],
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }
    with open(checkpoint_file, 'w', encoding='utf-8') as f:
        json.dump(checkpoint, f, ensure_ascii=False, indent=2)

def load_checkpoint(checkpoint_file=CHECKPOINT_FILE):
    """加载断点续传信息"""
    if os.path.exists(checkpoint_file):
        with open(checkpoint_file, 'r', encoding='utf-8') as f:
            checkpoint = json.load(f)
        return checkpoint['start_idx'], checkpoint['positive_scores'], checkpoint['negative_scores']
    return 0, [], []

def delete_checkpoint(checkpoint_file=CHECKPOINT_FILE):
    """删除断点续传文件"""
    if os.path.exists(checkpoint_file):
        os.remove(checkpoint_file)

def compute_sentiment_prototype(words, tokenizer, model):
    """计算情感原型向量（词典中所有词的平均向量）"""
    vectors = get_mean_vector(words, tokenizer, model)
    prototype = np.mean(vectors, axis=0)
    return prototype

def analyze_sentiment(input_csv, positive_dict_path, negative_dict_path, output_csv):
    """
    基于 NTUSD 词典分析评论情感（支持断点续传）
    :param input_csv: 输入评论文件路径
    :param positive_dict_path: 正面情感词典路径
    :param negative_dict_path: 负面情感词典路径
    :param output_csv: 输出结果文件路径
    """
    start_time = time.time()
    
    print("加载情感词典...")
    positive_words = load_sentiment_dict(positive_dict_path)
    negative_words = load_sentiment_dict(negative_dict_path)
    
    print(f"正面词数: {len(positive_words)}")
    print(f"负面词数: {len(negative_words)}")
    
    print("\n加载预训练模型...")
    model_name = 'BAAI/bge-base-zh-v1.5'
    tokenizer = AutoTokenizer.from_pretrained(model_name)
    model = AutoModel.from_pretrained(model_name)
    model.eval()
    
    # 检查是否有可用的GPU
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = model.to(device)
    print(f"使用设备: {device}")
    
    print("\n计算情感原型向量...")
    positive_prototype = compute_sentiment_prototype(positive_words, tokenizer, model)
    negative_prototype = compute_sentiment_prototype(negative_words, tokenizer, model)
    
    print("\n加载评论数据...")
    df = pd.read_csv(input_csv, encoding='utf-8')
    print(f"评论总数: {len(df)}")
    
    print("\n检查断点续传...")
    start_idx, positive_scores, negative_scores = load_checkpoint()
    
    if start_idx > 0:
        print(f"发现断点，从第 {start_idx} 条评论继续处理...")
    
    print("\n计算每条评论的情感相似度...")
    comments = df['用户评论'].tolist()
    
    # 分批处理评论（增大批次提高效率）
    batch_size = 64
    total = len(comments)
    processed = start_idx
    
    # 从断点处开始处理
    for i in range(start_idx, total, batch_size):
        batch = comments[i:i+batch_size]
        comment_vectors = get_mean_vector(batch, tokenizer, model)
        
        # 计算与正面原型的相似度
        pos_sim = cosine_similarity(comment_vectors, positive_prototype)
        # 计算与负面原型的相似度
        neg_sim = cosine_similarity(comment_vectors, negative_prototype)
        
        positive_scores.extend(pos_sim)
        negative_scores.extend(neg_sim)
        
        processed += len(batch)
        
        # 每处理10个批次保存一次断点
        if (i // batch_size) % 10 == 0 or processed >= total:
            save_checkpoint(processed, positive_scores, negative_scores)
        
        # 显示进度和预估时间
        progress = processed / total * 100
        elapsed = time.time() - start_time if 'start_time' in dir() else 0
        if processed > start_idx:
            avg_time_per_batch = elapsed / ((processed - start_idx) / batch_size)
            remaining_batches = (total - processed) / batch_size
            remaining_time = avg_time_per_batch * remaining_batches
            print(f"\r已处理 {processed}/{total} ({progress:.1f}%) - 预计剩余 {remaining_time:.0f} 秒", end='')
        else:
            print(f"\r已处理 {processed}/{total} ({progress:.1f}%)", end='')
    
    print()  # 换行
    
    # 添加结果到DataFrame
    df['正面情感相似度'] = positive_scores
    df['负面情感相似度'] = negative_scores
    df['情感倾向'] = df.apply(lambda row: '正面' if row['正面情感相似度'] > row['负面情感相似度'] else '负面', axis=1)
    
    # 保存结果
    # 删除断点续传文件（任务完成）
    delete_checkpoint()
    
    df.to_csv(output_csv, index=False, encoding='utf-8-sig')
    print(f"\n结果已保存到 {output_csv}")
    
    # 计算总耗时
    total_time = time.time() - start_time
    print(f"总处理时间: {total_time:.2f} 秒")
    
    # 按日期统计
    date_stats = df.groupby('评论时间').agg({
        '用户ID': 'count',
        '正面情感相似度': ['mean', 'std'],
        '负面情感相似度': ['mean', 'std']
    }).reset_index()
    
    date_stats.columns = ['日期', '评论数', '正面相似度均值', '正面相似度标准差', '负面相似度均值', '负面相似度标准差']
    date_stats['情感倾向比例(正面)'] = df.groupby('评论时间').apply(
        lambda x: (x['情感倾向'] == '正面').mean()
    ).values
    
    date_stats_output = output_csv.replace('.csv', '_daily_stats.csv')
    date_stats.to_csv(date_stats_output, index=False, encoding='utf-8-sig')
    print(f"日期统计结果已保存到 {date_stats_output}")
    
    return df, date_stats

if __name__ == '__main__':
    # 获取脚本所在目录的绝对路径
    script_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(script_dir)
    
    input_csv = os.path.join(project_dir, 'data', 'merged_comments.csv')
    positive_dict = os.path.join(project_dir, 'dict', 'ntusd-positive.txt')
    negative_dict = os.path.join(project_dir, 'dict', 'ntusd-negative.txt')
    output_csv = os.path.join(project_dir, 'data', 'sentiment_analysis_result.csv')
    
    # 检查路径
    if not os.path.exists(input_csv):
        print(f"错误：输入文件不存在 {input_csv}")
        sys.exit(1)
    if not os.path.exists(positive_dict):
        print(f"错误：正面词典不存在 {positive_dict}")
        sys.exit(1)
    if not os.path.exists(negative_dict):
        print(f"错误：负面词典不存在 {negative_dict}")
        sys.exit(1)
    
    df, date_stats = analyze_sentiment(input_csv, positive_dict, negative_dict, output_csv)
    
    # 打印统计摘要
    print("\n=== 情感分析摘要 ===")
    print(f"总评论数: {len(df)}")
    print(f"正面倾向: {len(df[df['情感倾向'] == '正面'])} ({(df['情感倾向'] == '正面').mean()*100:.1f}%)")
    print(f"负面倾向: {len(df[df['情感倾向'] == '负面'])} ({(df['情感倾向'] == '负面').mean()*100:.1f}%)")
    print(f"\n平均正面相似度: {df['正面情感相似度'].mean():.4f}")
    print(f"平均负面相似度: {df['负面情感相似度'].mean():.4f}")
    
    print("\n=== 日期统计 ===")
    print(date_stats.to_string(index=False))
