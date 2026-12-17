# Research Agent 的规划、执行与反馈

参考 [李宏毅 2026 春课程](https://speech.ee.ntu.edu.tw/~hylee/ml/2026-spring.php) 和 [HW2 第 13 页](https://speech.ee.ntu.edu.tw/~hylee/ml/ml2026-course-data/hw2.pdf#page=13) 组织调研、计划、执行及分阶段验证。原作业关注 AI 工程任务，本项目将该工作方式用于文献检索。检索来源、轮数和评分均为本项目的实现选择。

| 阶段 | 实现 | 可核验证据 |
|---|---|---|
| 理解问题 | [planner.py](../research_agent/planner.py) 接受题名、摘要或问题。本地模型接收受约束的 JSON 格式，仅建议主题和检索词。若没有用户摘要且已加载目录中有唯一同名目标，可用其摘要 | plan、abstract_source、model_file |
| 检索 | [catalog.py](../research_agent/catalog.py) 检索整卷 PMLR 书目或调用 Crossref。[search.py](../research_agent/search.py) 支持 OpenAlex 及 PMLR 题名和第一作者复核 | catalogs、actions、pmlr |
| 观察 | [agent.py](../research_agent/agent.py) 规范化 DOI、题名、来源 ID，按已见标识合并，过滤目标和低相关结果。记录重复命中但不跨版本拼接 DOI | state、queries、score |
| 改写查询 | 统计候选题名中核心短语前的高频修饰词，并将缺失主题与现有模型建议配对。若缺失方向持续存在，缩短核心词组或使用未尝试的检索式 | coverage、gaps、next、reason |
| 停止 | 相关数量和关键词覆盖同时达到阈值，或已无新查询、达到轮次上限、检索失败。不会无限重试 | decision、errors |
| 输出 | [report.py](../research_agent/report.py) 生成 Markdown、CSV、JSON。研究问题、方法和贡献从原摘要抽取，题名词项差异单列 | results 和 analysis |

## 分数的含义与局限

核心词每在题名命中一个加 4 分，在题名或摘要中命中另加 1 分。核心末尾词组在题名按顺序相邻出现加 6 分。其他方向题名词和全部文本词每个各加 3、1 分，每个完整词组覆盖加 3 分，有摘要加 1 分，多次独立查询命中最多再加 3 分。导出时优先保留各方向最高分项，再按分数补足。

查询和打分采用英文分词与简化词干，可能漏掉同义表述，也可能将同词不同义的研究视为相关。不同版本可能因标题变化未合并，同名文章也可能被合并。词组覆盖只检查题名及摘要合计包含组内全部词干。判断是否真正解决某问题仍需读原文。多个题录可能来自预印本，索引 DOI 与会议页面分开记录。

## 服务与运行记录

- [OpenAlex 身份与限流](https://help.openalex.org/api/authentication/) 和[检索参数](https://help.openalex.org/api/searching/) 支持小量匿名检索。程序只请求首页，遇长时间 429 停止。开发阶段在此前成功查询后收到 429，剩余额度不足，改用其他独立来源。
- [Crossref 公共访问说明](https://www.crossref.org/documentation/retrieve-metadata/rest-api/access-and-authentication/) 允许匿名公共查询。程序串行请求 `/works` 的 `query.title`，最短请求间隔 1 秒，部分记录无摘要。
- [PMLR](https://proceedings.mlr.press/) 的分卷 BibTeX 按官网格式解析。演示缓存四卷共 12,539 条，逐卷为 47、2,610、3,330、6,552 条。全卷读入后在本地按词项查询，未将验收目标写入检索代码。
- 公开样例保留真实检索记录和导出题录，不附全文或完整摘要。本地所有运行单独存放，防止重复试验覆盖旧证据。
