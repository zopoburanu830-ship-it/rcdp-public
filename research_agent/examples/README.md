# 两个主题的实测记录

2026-12-17 在 Windows 上使用 Qwen2.5-1.5B-Instruct Q4_K_M 本地规划。公开版只保留题录、查询、时间、数据源与决策。完整摘要和逐篇抽取可通过[运行命令](../README.md)在本地生成。在线索引会更新，不要求每次排序完全一致。

| 输入 | 运行证据 | 检索、筛选与停止 |
|---|---|---|
| [RCDP-UCB 完整题名](https://proceedings.mlr.press/v306/oh26a.html) | [逐轮 JSON](rcdp/trace.json) · [结果 CSV](rcdp/papers.csv) | 101 条返回记录中，目标论文出现 2 次，另有 39 条重复。剩下 60 篇，其中 45 篇通过词项筛选，导出 12 篇，8 篇有摘要 |
| Deep Reinforcement Learning for Data Center Energy Management | [逐轮 JSON](energy/trace.json) · [结果 CSV](energy/papers.csv) | Crossref 首轮 20 条，导出 12 篇，3 篇有摘要。可交叉核对[数据中心多智能体能效研究](https://www.mdpi.com/1996-1073/14/8/2071) |

## RCDP-UCB 的第二轮为何发生

第一轮检索 `linear dueling bandits`，已有 37 篇候选，数量超过目标 12。服务后上下文和延迟两组词仍各为 0 次，触发第二轮。

- 两篇候选题名出现了 `contextual dueling bandits`，控制器据此扩展。
- 从模型建议中选出 `linear dueling bandits post serving context`，补查未覆盖方向。
- 第二轮后，线性决斗赌博机、服务后上下文、延迟、对抗污染四组词分别在 5、1、1、1 篇候选的题名与摘要中命中。词项覆盖和数量均达标。各组可以重叠，不相加计算论文数。

**独立验收**　[Di、He 与 Gu 的 ICML 2025 论文](https://proceedings.mlr.press/v267/di25a.html) 出现在第 7 位。程序检索了完整会议卷，验收在输出之后按题名和链接进行。排名只用于阅读排序。

## 五篇优先阅读的相关工作

下表为对实测结果的人工式逐条核对，依据链接中的摘要整理。自动生成的逐篇对照另见本地 `survey.md`。

| 来源 | 摘要支持的主要内容 | 与目标论文对照时要检查的区别 |
|---|---|---|
| [Di 等，ICML 2025](https://proceedings.mlr.press/v267/di25a.html) | 对抗者可翻转偏好标签，RCDB 用不确定性加权的极大似然估计处理干扰 | 同为上下文偏好反馈。对照 RCDP-UCB 时还要检查延迟与服务后特征何时可用 |
| [Agarwal 等，ALT 2021](https://proceedings.mlr.press/v132/agarwal21a.html) | 研究随机决斗赌博机中的对抗污染，算法不需要预知污染量 | 对比污染预算的先验知识，不能直接将其随机模型的保证套用到带上下文的设定 |
| [Wang 等，2023](https://arxiv.org/abs/2309.13896) | poLinUCB 利用选择动作之后才出现的上下文信息 | 说明了信息揭示时点的重要性。核对时需区分单动作回报和成对偏好。该行额外查阅了预印本摘要，Crossref 题录本身缺摘要 |
| [Zhang 等，ICML 2025](https://proceedings.mlr.press/v267/zhang25ca.html) | 延迟与收益或损失相关，使用分阶段淘汰动作的方法 | 延迟可能携带收益信息，不能仅凭 delay 一词把它等同于偏好标签的未知到达时间 |
| [Wu 等，ICML 2024](https://proceedings.mlr.press/v235/wu24m.html) | 研究广义线性偏好模型，目标是降低 Borda 遗憾 | 比较理论界之前需对齐胜者定义、参照动作与遗憾定义 |

只用已缓存的 PMLR 四卷重跑时，到第 3 轮仍缺服务后上下文词组。这个结果反映检索范围有限。不能据此判断其他论文不存在，也不能证明专利新颖性。
