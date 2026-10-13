# 《三角洲行动》“共享家园”事件舆情与用户诉求研究

本项目围绕《三角洲行动》“共享家园”机制调整引发的社区争议，对 B 站相关评论进行采集、清洗与分阶段分析，观察玩家情绪、道德诉求及官方回应前后的舆情变化。

## 项目概览

- **研究对象：** “共享家园”事件相关 B 站评论
- **数据规模：** 47,276 条评论
- **时间跨度：** 2025-09-25 至 2026-05-04，共 172 天
- **分析阶段：** 周年庆和谐期、冲突爆发期、官方回应后的修复期
- **研究方法：** BGE 中文文本向量、C-MFD 2.0 道德基础词典、情感分析、显著性检验与阶段比较

## 核心发现

- 冲突期评论量明显上升，公平、自由与忠诚相关诉求同步增强。
- 官方回应后，负面情绪有所回落，但部分敏感度并未恢复至事件前水平。
- 公平与关爱诉求持续绑定，玩家讨论由共同庆祝逐步转向权利主张与信任修复。
- 道德维度间相关性随事件推进下降，说明玩家诉求从笼统情绪表达转向更细分的价值判断。

## 仓库内容

仓库包含 B 站评论采集、数据合并与清洗、情感分析、道德基础分析、阶段比较及可视化脚本。原始账号信息和研究数据不纳入公开仓库。

## 项目结构

```
├── src/
│   ├── crawlers/
│   │   ├── bilibili_comment_crawler.py   # 评论爬虫（基础版）
│   │   └── bilibili_post_crawler.py      # 评论+帖文正文爬虫（增强版）
│   ├── analysis/
│   │   ├── sentiment_analysis.py         # 基于 BGE embedding 的情感分析
│   │   ├── simple_sentiment.py           # 基于词典的情感分析（NTUSD）
│   │   ├── moral_foundation_analysis.py  # 道德基础分析（CMFD 2.0，12维度）
│   │   ├── correlation_analysis.py       # 道德基础维度相关性分析
│   │   ├── phase_analysis.py             # 三阶段对比分析
│   │   └── stats_and_viz.py              # 统计描述与可视化
│   └── utils/
│       └── merge_csv.py                  # CSV 合并工具
├── dict/
│   ├── NTUSD_positive_simplified.txt     # 正向情感词典
│   └── NTUSD_negative_simplified.txt     # 负向情感词典
├── data/                                 # 爬取与处理结果（.csv）
├── figures/                              # 可视化图表
├── logs/                                 # 爬取日志
├── notebooks/                            # Jupyter notebooks
└── tests/                                # 测试
```

## 功能

### 爬虫

- 爬取 B站动态（opus）评论区评论，保存为 CSV
- 自动提取帖文正文（标题、内容、作者、发布时间）
- 支持批量爬取（从 URL 列表文件读取）
- 内置去重机制（自动跳过已爬取 URL）
- 支持仅爬帖文 / 仅爬评论 / 两者一起爬

### 分析

- **情感分析**：基于 BAAI/bge-base-zh-v1.5 深度学习的细粒度情感打分
- **词典情感分析**：基于 NTUSD 中文情感词典的快速情感评估
- **道德基础分析**：基于 CMFD 2.0 框架，12 个道德维度（利他、权威、关爱、勤勉、公平、自由、忠诚、中庸、坚韧、圣洁、浪费），通过向量相似度计算评论在各维度的得分
- **三阶段对比**：自动按时间区间划分阶段，对比各阶段道德基础变化
- **可视化**：生成统计图表

## 安装

```bash
# 1. 克隆项目
git clone <repo-url>
cd bilibili_crawl

# 2. 创建虚拟环境（推荐 Python 3.9+）
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

# 3. 安装依赖
pip install requests numpy pandas matplotlib scipy
pip install torch transformers onnxruntime
```

> **注意**：情感分析和道德基础分析需要 `torch` 和 `transformers` 来加载 BGE 模型。如仅使用爬虫功能，只需 `requests` 即可。

## 使用说明

### 1. 配置 Cookie（必做）

在 `bilibili_post_crawler.py`（或 `bilibili_comment_crawler.py`）中找到 `cookies` 字典，替换为**你自己 B站账号**的登录 Cookie。**必须设置正确的 Cookie**，否则 B站 API 会返回错误。

> ⚠️ **重要**：仓库中自带的 Cookie 是已经过期的示例数据，无法直接使用。运行爬虫前务必替换为你自己的 Cookie。

关键字段：`SESSDATA`、`bili_jct`、`DedeUserID`。

### 2. 准备 URL 列表

在 `logs/urls_to_crawl.txt` 中写入待爬取的 B站动态链接，每行一个：

```
https://www.bilibili.com/opus/1120159292268216339
https://www.bilibili.com/opus/...
```

### 3. 运行爬虫

```bash
cd src/crawlers
python bilibili_post_crawler.py
```

交互式菜单：
- `1` — 仅爬取评论
- `2` — 仅爬取帖文正文
- `3` — 评论 + 帖文一起爬

### 4. 合并数据

```bash
python src/utils/merge_csv.py
```

### 5. 运行分析

```bash
# 情感分析（BGE embedding）
python src/analysis/sentiment_analysis.py

# 词典情感分析
python src/analysis/simple_sentiment.py

# 道德基础分析
python src/analysis/moral_foundation_analysis.py

# 统计与可视化
python src/analysis/stats_and_viz.py
```

## 输出格式

爬虫输出 CSV 字段：

| 字段 | 说明 |
|------|------|
| 用户ID | B站用户 mid |
| 用户评论 | 评论文本 |
| 评论时间 | 评论日期（YYYY-MM-DD） |

帖文输出 CSV 字段：

| 字段 | 说明 |
|------|------|
| 动态ID | opus ID |
| URL | 原始链接 |
| 帖文标题 | 动态标题 |
| 帖文正文 | 动态正文 |
| 发布时间 | 发布时间 |
| 作者 | 作者昵称 |

## 注意事项

- **Cookie 时效**：B站登录 Cookie 会过期，需要定期更新
- **爬取间隔**：代码内置了 1-2 秒的请求间隔，避免触发反爬
- **API 限制**：B站评论 API 单次最多翻 100 页（约 2000 条评论）
- **虚拟环境**：请务必在虚拟环境中运行，避免污染全局 Python 环境

## License

MIT
