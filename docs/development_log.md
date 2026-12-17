# 第一阶段开发与验证记录

核验日期为 2026-12-17。原作者基线为 [3ed73c6](https://github.com/youngmin0oh/rcdp-public/commit/3ed73c6f43d039a54ffc0a6ddc0f65885e92bc22)。在仓库根目录执行下列命令可查看包括本记录在内的实际提交、时间及差异。

```powershell
git log --reverse --format="%h %cI %s" 3ed73c6..HEAD
git diff --stat 3ed73c6..HEAD
git diff --exit-code 3ed73c6..HEAD -- LICENSE CITATION.cff main.py experiments.py contextual_dueling_bandit.py requirements.txt assets
```

| 提交 | 内容 |
|---|---|
| 15e7361 | 核验论文、等级、时间和许可证，标记课程查重缺口 |
| 4f2ea52 | 独立 Python 入口，隔离环境和本地结果 |
| 845c555 | OpenAlex 元数据和 PMLR 复核 |
| 00d0f7a | 本地模型规划与规则模式 |
| b41caeb | 动态再检索、去重、评分与停止条件 |
| 8ba1707 | Crossref、PMLR 分卷检索与缓存 |
| 9f58418 | 命令行、逐篇分析和三种导出 |
| ef8ed6f | 首批 16 个离线测试 |
| 27daa04 | 规划时核对并使用同名目标摘要，补充测试 |
| 8ac9a14 | 纠正摘要方法抽取误判，补充测试 |
| 02b13a4 | 保存两个真实主题的检索证据和摘要对照 |

## 开发时发现的问题

- llama.cpp 的日志开关会同时抑制当前构建中的标准输出。改为捕获进程输出，检查真实 JSON，不在失败时生成伪结果。
- OpenAlex 早期查询能找到指定论文，后续收到 HTTP 429 和 5201 秒的等待提示。程序尊重限流，实测改用其他独立来源。
- 单词重叠评分曾把普通线性赌博机论文排在偏好论文之前，指定论文跌出前 12。增加有序核心短语和独立查询命中的权重。随后在联合检索中命中第 7 位。由于数据源也改变了，不能单独归因于评分变化。
- 卷 306 的书目大小为 14,169,431 字节，最初超过统一的响应上限。为分卷书目单独设置 24 MB 上限，并保留原始缓存摘要值。
- 仅凭题名，模型无法可靠识别 RCDP-UCB。改用唯一匹配的 PMLR 目标摘要辅助规划后成功识别。抽取 Di 等人的方法时，泛指背景的 approach 曾被优先选中。改为优先查找作者提出方法的句子，重新对原记录抽取并验证 RCDB 的方法句。
- 本地 Qwen 模型文件约 1.12 GB。模型 SHA-256 为 `6a1a2eb6d15622bf3c96857206351ba97e1af16c30d7a74ee38970e434e9407e`，llama.cpp b13413 Windows CPU 压缩包为 `45d96dc05c6401bf543b2434da79616cd6bd4bfc51f573853abae9520df5641c`，均与下载时的官方仓库元数据匹配。

## 验收方式

1. 依照[运行说明](../research_agent/README.md)运行单测，18 项通过。离线测试用构造数据覆盖空结果、限流、退避、断网、已达标停止、输入变化、重复项、摘要和导出保护。
2. 查看[联合检索记录](../research_agent/examples/README.md)，对照两个主题不同的检索式与轮数。联合检索两轮后达标，仅用 PMLR 四卷时三轮仍有缺口。
3. 查看原始 JSON，核对指定论文的正式链接及目标论文排除记录。CSV 与 JSON 导出条数应一致，归一化题名和非空 DOI 均无重复。
4. 选题查重须另行核实。Git 提交为本地真实历史，远端是否同步需另查个人 Fork 的 main 分支。
