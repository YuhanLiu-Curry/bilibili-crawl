# -*- coding: utf-8 -*-
import os
import sys
import pandas as pd
import numpy as np

def load_sentiment_dict(filepath):
    """加载情感词典"""
    words = set()
    with open(filepath, 'r', encoding='utf-8') as f:
        for line in f:
            word = line.strip()
            if word:
                words.add(word)
    return words

def calculate_sentiment_score(text, positive_words, negative_words):
    """计算文本的情感分数"""
    positive_count = 0
    negative_count = 0
    
    # 检查每个词是否在词典中
    for word in positive_words:
        if word in text:
            positive_count += 1
    
    for word in negative_words:
        if word in text:
            negative_count += 1
    
    total = positive_count + negative_count
    if total == 0:
        return 0.0, 0.0  # 没有匹配到任何情感词
    
    positive_score = positive_count / total
    negative_score = negative_count / total
    
    return positive_score, negative_score

def analyze_sentiment(input_csv, positive_dict_path, negative_dict_path, output_csv):
    """
    基于 NTUSD 词典分析评论情感（简单词匹配方法）
    :param input_csv: 输入评论文件路径
    :param positive_dict_path: 正面情感词典路径
    :param negative_dict_path: 负面情感词典路径
    :param output_csv: 输出结果文件路径
    """
    print("加载情感词典...")
    positive_words = load_sentiment_dict(positive_dict_path)
    negative_words = load_sentiment_dict(negative_dict_path)
    
    print(f"正面词数: {len(positive_words)}")
    print(f"负面词数: {len(negative_words)}")
    
    print("\n加载评论数据...")
    df = pd.read_csv(input_csv, encoding='utf-8')
    print(f"评论总数: {len(df)}")
    
    print("\n计算每条评论的情感分数...")
    positive_scores = []
    negative_scores = []
    
    for idx, row in df.iterrows():
        comment = str(row['用户评论'])
        pos_score, neg_score = calculate_sentiment_score(comment, positive_words, negative_words)
        positive_scores.append(pos_score)
        negative_scores.append(neg_score)
        
        if (idx + 1) % 1000 == 0:
            print(f"已处理 {idx + 1}/{len(df)} 条评论")
    
    # 添加结果到DataFrame
    df['正面情感分数'] = positive_scores
    df['负面情感分数'] = negative_scores
    df['情感倾向'] = df.apply(lambda row: '正面' if row['正面情感分数'] > row['负面情感分数'] else '负面', axis=1)
    
    # 保存结果
    df.to_csv(output_csv, index=False, encoding='utf-8-sig')
    print(f"\n结果已保存到 {output_csv}")
    
    # 按日期统计
    date_stats = df.groupby('评论时间').agg({
        '用户ID': 'count',
        '正面情感分数': ['mean', 'std'],
        '负面情感分数': ['mean', 'std']
    }).reset_index()
    
    date_stats.columns = ['日期', '评论数', '正面分数均值', '正面分数标准差', '负面分数均值', '负面分数标准差']
    date_stats['正面倾向比例'] = df.groupby('评论时间').apply(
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
    output_csv = os.path.join(project_dir, 'data', 'sentiment_analysis_result_simple.csv')
    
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
    print(f"\n平均正面分数: {df['正面情感分数'].mean():.4f}")
    print(f"平均负面分数: {df['负面情感分数'].mean():.4f}")
    
    print("\n=== 日期统计 ===")
    print(date_stats.to_string(index=False))
