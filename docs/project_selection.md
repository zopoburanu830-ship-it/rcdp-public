# RCDP-UCB 选题核验

核验日为 2026-12-17。项目暂定，尚缺本届及历届选题查重。

| 要求 | 证据 | 判断 |
|---|---|---|
| 论文及作者 | Youngmin Oh. [Robust Linear Dueling Bandits with Post-serving Context under Unknown Delays and Adversarial Corruptions](https://proceedings.mlr.press/v306/oh26a.html). ICML 2026, PMLR 306, pp. 94256–94289. [预印本](https://arxiv.org/abs/2605.01752) | PMLR 摘要直接给出作者仓库地址，正式卷页已公布 |
| CCF-A | [CCF 人工智能目录](https://www.ccf.org.cn/Academic_Evaluation/AI/) 的推荐国际学术会议 A 类第 6 项 ICML | 符合 |
| 源码在近 12 个月内发布 | [上游仓库元数据](https://api.github.com/repos/youngmin0oh/rcdp-public) 创建于 2026-05-29 11:24:19 UTC，核验时 pushed_at 为 2026-06-03 11:42:05 UTC。[根提交 3ed73c6](https://github.com/youngmin0oh/rcdp-public/commit/3ed73c6f43d039a54ffc0a6ddc0f65885e92bc22) 含可运行入口及核心算法，作者日期 2026-05-30，提交时间 2026-06-03 07:37:49 UTC | 时间证据在核验日前 12 个月内。未见单独的 GitHub Release，首次转为公开的精确时刻无法从提交时间确定 |
| 仓库与许可 | [youngmin0oh/rcdp-public](https://github.com/youngmin0oh/rcdp-public) 可克隆，[MIT](../LICENSE) © 2026 Youngmin Oh | 保留上游历史、署名及许可 |
| 本届和历届均无人选过 | 登记表需学校 SSO，会话未能读到登记数据 | **尚未查重**。只读检索完整题名、RCDP-UCB、rcdp-public、youngmin0oh、2605.01752 和标题片段，覆盖全部届次及工作表。若命中，先核对是否同一项目，再请教师确认 |

在仓库根目录用 `git show -s --format="%H %aI %cI" 3ed73c6` 复核作者时间与提交时间，用 `git ls-tree --name-only 3ed73c6` 确认当时已有源码。仓库创建、提交、公开及论文出版是不同事件。

研究问题来自 PMLR 摘要。学习者要根据成对偏好选择动作，部分上下文在服务后才揭示，反馈还可能延迟或被篡改。后续检索分别检查偏好学习、延迟、污染和服务后上下文，区分各自的覆盖证据。
