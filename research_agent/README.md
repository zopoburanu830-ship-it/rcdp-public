# Research Agent · 科研文献检索

从仓库根目录运行。该目录独立于原作者实验，不导入 PyTorch，也不需要训练模型。默认模式只使用 Python 标准库。加 `--local` 后由本机 Qwen 规划，检索、合并、循环和停止由 Python 控制。可先看[两次真实检索及五篇文献对照](examples/README.md)。

## 第一次使用图形窗口

在已配置好本地 Qwen 的 Windows 电脑上，启动「科研文献助手」。窗口使用 Python 自带的 Tkinter，不需要浏览器登录或另行购买 API。快捷方式与安装路径相关，如在其他电脑使用，请先完成下方的新电脑安装及本地模型配置，然后从仓库根目录启动。

```powershell
.\.venv\Scripts\python.exe -B -X utf8 -m research_agent.desktop
```

1. 保留预填的课程论文题名，点击「开始检索」。如显示「上次联网检索」，下方为已保存的旧结果。完成后会切换为「本次检索」。
2. 单击左侧的论文，右侧会显示作者、摘要和命中的检索词。「打开论文页」跳转到论文来源。摘要缺失时需自行核对原文。
3. 选择「检索过程」，查看每一轮用了哪些词、还漏了哪些方向以及为什么继续或停止。选「论文详情」返回。
4. 选择「结果文件夹」查看本轮的调研报告、表格和检索记录。选择「历史结果」可打开所有运行目录。
5. 想换题时点「清空」，粘贴英文题名或研究问题，再点「开始检索」。点「填入课程论文」可恢复默认主题。使用「仅用本地书目」前需要已缓存的四卷 PMLR 目录，结果范围较小。

## 在已配置的 Windows 电脑上使用命令行

```powershell
.\.venv\Scripts\python.exe -X utf8 -m research_agent --demo --local
```

默认联合查询 Crossref 和 PMLR 公开书目。首次读取四卷书目需要网络。课堂网络不稳定时，已有缓存可运行第一条命令。第二条命令用不同主题联网检索。

```powershell
.\.venv\Scripts\python.exe -X utf8 -m research_agent --demo --local --source pmlr
.\.venv\Scripts\python.exe -X utf8 -m research_agent --local --topic "Deep Reinforcement Learning for Data Center Energy Management"
```

输出目录会打印在最后一行，默认在 `research_agent/runs/<UTC时间>/` 下。打开 `survey.md` 看检索词、停止原因和逐篇摘要证据，打开 `papers.csv` 筛选题录，打开 `trace.json` 看模型建议、每次检索、重复项及原始摘要。目录已存在时拒绝覆盖。

## 新电脑安装

需要 Python 3.10 或更高版本。仓库根目录的 requirements.txt 用于上游实验，Agent 无需安装其中的包。在新的仓库根目录执行下列命令即可先使用规则模式。

```powershell
python -m venv --without-pip .venv
.\.venv\Scripts\python.exe -X utf8 -m research_agent --demo
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s research_agent/tests -v
```

可选本地模型使用 [llama.cpp b13413 Windows CPU 构建](https://github.com/ggml-org/llama.cpp/releases/tag/b13413) 中的 `llama-completion.exe` 及其 DLL，配合 [Qwen2.5-1.5B-Instruct GGUF](https://huggingface.co/Qwen/Qwen2.5-1.5B-Instruct-GGUF/tree/main) 的 Q4_K_M 单文件。仅从可信发布页获取，按发布页校验 SHA-256。模型和运行时均不进 Git。可把二者放在仓库同级的 `local_models` 下，也可在当前 PowerShell 进程设定这两个路径。

```powershell
$env:RESEARCH_LLAMA_BIN = (Resolve-Path '..\local_models\llama-b13413\llama-completion.exe').Path
$env:RESEARCH_GGUF = (Resolve-Path '..\local_models\qwen2.5-1.5b-instruct-q4_k_m.gguf').Path
```

`.env.example` 只说明变量名。程序不自动加载 .env，无需付费服务或登录凭据。模型仅在本地执行，固定使用 Qwen 的 ChatML 提示格式。模型失败时会明确退出，去掉 `--local` 可单独使用规则模式。在线检索会把检索词发给所选服务，避免输入敏感信息。

## 更换输入和限制轮数

```powershell
.\.venv\Scripts\python.exe -X utf8 -m research_agent --title "Contextual Dueling Bandits" --abstract "We study online learning from pairwise comparisons with delayed feedback." --rounds 2 --limit 8
.\.venv\Scripts\python.exe -X utf8 -m research_agent --topic "How does delayed feedback affect contextual bandits?" --local --source openalex --verify-volume 267
```

- `--title` 与 `--topic` 同义。可只给 `--abstract`，英文输入最稳定。已知目标题名或 DOI 时建议同时提供，以便排除目标本身。仅有摘要时无法保证识别原论文。
- `--source crossref` 为一般主题默认值。`--demo` 使用 RCDP-UCB 全题名，默认 `mixed` 联查 Crossref 和 PMLR 第 132、235、267、306 卷。`--source pmlr --volumes 235 267` 可单独指定卷。缓存位置为 `research_agent/runs/cache`。单卷首次下载后复用，JSON 保留读取时间和 SHA-256。
- `--rounds` 上限 3，`--goal` 为提前停止所需相关篇数，默认 12。每轮最多两条查询，`--per-query` 默认每个来源 20 条，`--limit` 默认导出 12 篇。`--out` 可指定新的输出文件夹。
- 退出码 0 表示有结果，1 表示无匹配，2 表示参数、模型或检索出错。某个来源不可用且其他来源可用时，仍可能返回 0，须看报告提示。OpenAlex 共享匿名额度可能用尽，遇到 429 请尊重服务端等待时间，改用其他来源或已缓存书目。

## 如何判断结果可信

检查 JSON 中的 `plan.model_suggestions`、每轮 `actions`、`coverage`、`next` 和 `decision`。分数只反映词项匹配。若某篇摘要缺失，只保留题名线索。摘要抽取不评价研究质量，也不能推导某个问题从未有人研究。参见[设计与已知局限](../docs/agent_design.md)。
