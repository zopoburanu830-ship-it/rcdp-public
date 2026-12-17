<!-- course-report -->
# 人工智能开源软件开发与管理 · RCDP-UCB

**[打开课程报告 report.md](report.md)**　·　[下载 Word 报告](course/RCDP-UCB-report.docx)　·　[下载答辩 PPT](course/RCDP-UCB-slides.pptx)　·　[文献检索 Agent](research_agent/README.md)　·　[复现实验数据](course/data)　·　[公式核验](course/verify.py)

复现图 2(e)、2(f) 后，第 2,000 轮的平均累计遗憾相对最佳对照 ColSTIM+PS 在策略性延迟和随机延迟下分别降低 46.54% 和 45.96%。

<details>
<summary>在首页展开课程报告全文（含流程图、公式行号、运行命令和结果截图）</summary>

# RCDP-UCB 论文解读与实验复现

[下载 Word 报告](course/RCDP-UCB-report.docx)　·　[下载答辩 PPT](course/RCDP-UCB-slides.pptx)

《人工智能开源软件开发与管理》课程报告 · [正式论文](https://proceedings.mlr.press/v306/oh26a.html) · [作者代码](https://github.com/youngmin0oh/rcdp-public) · [实验数据](course/data) · [文献检索 Agent](research_agent/README.md)

**摘要**　复现图 2(e)、2(f) 后，第 2,000 轮的平均累计遗憾相对最佳对照 ColSTIM+PS 在策略性延迟和随机延迟下分别降低 46.54% 和 45.96%。 这两组实验均采用绝对值映射，五种方法都学习服务后特征。

## 1　问题与方法

比较配送方案时，系统在下单前只知道距离和时段，送达后才知道实际耗时。用户评价可能晚几天才到，甚至被恶意翻转。等待期间，系统能先学什么？

论文把每个方案称为一条“臂”。每轮选两条臂，系统只能看到胜负。目标是让两臂的平均真实效用尽可能接近当轮最优。

![RCDP-UCB 方法流程与三个关键设计](course/assets/timing.png)

图 1　根据 [PDF 第 5–6 页的公式与算法 1](https://raw.githubusercontent.com/mlresearch/v306/main/assets/oh26a/oh26a.pdf#page=5) 及公开实现绘制。图中标明原论文的三个关键设计。

**① 先预测，再比较**　选臂时看不到服务后的信息。预测器先补出这部分特征，再选出预测效用最高的首臂，以及兼顾效用和不确定性的挑战臂。

**② 特征到达就更新**　服务结束后，用两个真实样本训练预测器。按真实特征差确定权重，立刻更新矩阵 V。对当前估计影响可能较大的比较，限制它的权重。

**③ 偏好到达才估计**　队列保存比较发生时的特征差和权重。只把到期的标签计入矩阵 W 和偏好估计，未到期的评价不会被当成差评。

## 2　从偏好反馈到参数估计

用 $z=(x,y)$ 拼接服务前与服务后特征，真实效用为 $u=\langle\Theta^*,z\rangle$。按 Bradley–Terry–Luce 模型采样，翻转前方案 $a$ 获胜的概率为 $\sigma(u_a-u_b)$，其中 $\sigma(v)=1/(1+e^{-v})$。真实效用用于仿真评估，学习器只能利用决策时已知的信息。

$$r_t=u^*_t-\frac{u_{t,a}+u_{t,b}}{2}, \qquad R_T=\sum_{t=1}^T r_t.$$

最优效用为 10、两臂效用为 8 和 6 时，本轮遗憾为 3。累计遗憾越低越好。

先用预测特征选出效用最高的首臂，再用效用与探索奖励之和选出挑战臂。服务后，用真实特征差 $\Delta z_t=z_{t,a}-z_{t,b}$ 计算权重。以下用 $V,W$ 简记论文的两种带权矩阵，$A_s$ 为第 $s$ 次比较的增量。

$$q_t=\sqrt{\Delta z_t^\top V_{t-1}^{-1}\Delta z_t},\qquad \omega_t=\min(1,\alpha/q_t),\qquad A_s=\kappa\omega_s\Delta z_s\Delta z_s^\top.$$

$$V_t=\lambda I+\sum_{s\le t} A_s,\qquad W_t=\lambda I+\sum_{s+\tau_s\le t} A_s.$$

设 $H$ 为已到达标签集合，$o_s$ 为收到的二值偏好。式 (3) 的估计方程为

$$\lambda\Theta+\sum_{s\in H}\omega_s\left[\sigma(\Theta^\top\Delta z_s)-o_s\right]\Delta z_s=0.$$

原论文第 5 页损失写作使用 $H_{t-1}$。代码在本轮决策后处理新到达反馈，更新结果供下一轮使用。W 与牛顿迭代的 Hessian 分开计算。

**手算与程序对照**　令特征差为 (0.3, 0.4)，初始 V = W = I，单独测试时设 α = 0.2、κ = 0.25。范数为 0.5，故权重为 0.4。矩阵左上角增加 0.25 × 0.4 × 0.3² = 0.009。 只有特征时 V 的左上角是 1.009，W 的左上角仍为 1。偏好到达后 W 才变成 1.009。见 [check_update](course/verify.py)。

## 3　公式、文件和行号对照

主文件为 [contextual_dueling_bandit.py](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py)。以下链接固定在 [中文注释提交](https://github.com/zopoburanu830-ship-it/rcdp-public/commit/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a)，不随之后的代码移动。

| 论文位置 | 含义 | 实现 | 文件与行号 |
| --- | --- | --- | --- |
| §3 | 效用与胜负 | get_utility 计算真实效用，get_feedback 采样胜负。 | contextual_dueling_bandit.py<br>[90–93](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L90-L93)、[106–107](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L106-L107) |
| §3 | 延迟反馈集合 | 按 s + τₛ ≤ t 从队列取出标签，恢复当时的特征差和权重。 | contextual_dueling_bandit.py<br>[536–566](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L536-L566) |
| §3 | 累计遗憾 | 用全部候选的真实效用计算评估值，选臂时不可见。 | contextual_dueling_bandit.py<br>[571–577](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L571-L577) |
| 式 (1) | 完整历史 V | 初始化为 λI，观察真实特征后累加带权外积并更新逆矩阵。 | contextual_dueling_bandit.py<br>[250–251](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L250-L251)、[353–367](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L353-L367) |
| 式 (2) | 已到达历史 W | 只在收到偏好后累加同一外积。 | contextual_dueling_bandit.py<br>[254–255](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L254-L255)、[424–429](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L424-L429) |
| 式 (3) | 偏好参数 Θ | 将到达样本加入历史，按加权梯度和 Hessian 做牛顿迭代。 | contextual_dueling_bandit.py<br>[280–305](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L280-L305)、[434–437](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L434-L437) |
| 式 (4) | 截断权重 ω | 用更新前的 V 计算范数，极小范数直接取权重 1。 | contextual_dueling_bandit.py<br>[339–344](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L339-L344)、[353–359](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L353-L359) |
| 式 (5) | 首臂 a | 拼接预测特征，最大化预测效用。 | contextual_dueling_bandit.py<br>[325–337](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L325-L337)、[378–383](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L378-L383) |
| 式 (6) | 挑战臂 b | 效用差加探索项。减去首臂的同一个分数不改变最大值位置。 | contextual_dueling_bandit.py<br>[385–391](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L385-L391) |
| 式 (7) | 置信界 | 引理 5.1 的概率保证，无直接可执行语句。 | 无对应行 |
| 式 (8) | 权重参数 α | 按总维度及污染、延迟预算设置，分母另加 10⁻⁶。 | contextual_dueling_bandit.py<br>[245–247](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L245-L247) |
| 算法 1 | 预测器训练 | 两个隐藏层各 64 个单元。每轮用已服务样本训练两遍。 | contextual_dueling_bandit.py<br>[214–226](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L214-L226)、[261–263](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L261-L263)、[307–323](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L307-L323)、[397–410](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L397-L410) |

式 (8) 的 α 决定限权强度。总维度为 20，D = max(√Λ, μτ) = 100，α ≈ √20 / 125 ≈ 0.03578。式 (6) 的探索系数控制挑战臂选择。定理 5.2 用 2βₜ，公开代码固定为 0.1。参见 [experiments.py 第 30–33 行](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/experiments.py#L30-L33) 和 [第 55–57 行](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/experiments.py#L55-L57)。

## 4　安装、数据准备与运行

使用 Windows、AMD Ryzen 9 8940HX、Python 3.11.17 和单线程 CPU。主要依赖为 NumPy 2.4.6、PyTorch 2.15.0、pandas 3.1.2、Matplotlib 3.11.2。 复现使用独立环境。以下命令在 Windows PowerShell 中执行，要求已安装 Git 与 Python 3.11。已有仓库时直接在仓库根目录开始，确保 venv 是未使用的目录名。

~~~powershell
git clone https://github.com/zopoburanu830-ship-it/rcdp-public.git
Set-Location rcdp-public
python --version
~~~

先安装 [实测版本](course/requirements-win311.txt) 并核验归档结果。核验步骤读取已有 CSV，同时运行手算测试。

~~~powershell
python -m venv venv
$p = (Resolve-Path .\venv\Scripts\python.exe).Path
& $p -m pip install -r course/requirements-win311.txt
& $p -X utf8 course/verify.py
~~~

程序在本地逐轮生成数据，无需下载数据集。每轮生成 10 条臂，各有 10 维服务前特征 x，分量均匀采自 [−π, π]。令 y = |x|，按分量取绝对值。五种方法都要学习这个映射。 参见 [数据生成代码](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L30-L67)。两层隐藏层各有 64 个 ReLU 单元，Adam 学习率为 0.001，每轮在已服务样本上以均方误差训练两遍。

翻转预算 C = 25。若真实胜负与较高效用一致且预算未耗尽，程序翻转标签并立即送达。其余反馈按下列规则延迟。

**策略性延迟**　两臂较大效用为正时，延迟最多 100 轮，总延迟预算为 10,000。

**随机延迟**　从均值 100、标准差 100 的高斯分布采样，四舍五入并截为非负整数。

在同一窗口中重新训练。每次建立独立目录，避免覆盖其他实验。

~~~powershell
$main = (Resolve-Path .\main.py).Path
$env:CUDA_VISIBLE_DEVICES = '-1'
$env:OMP_NUM_THREADS = '1'
$env:MKL_NUM_THREADS = '1'
$env:OPENBLAS_NUM_THREADS = '1'
$opt = 'run','post-serving','--phi','abs','--T','2000',
       '--n_runs','10','--d','10','--K','10',
       '--corruption_budget','25','--delay_mag','10000',
       '--mean','100','--std','100'
$dir = 'results/' + [guid]::NewGuid().ToString('N')
Push-Location (New-Item -ItemType Directory -Path $dir)
& $p -X utf8 $main @opt --delay strategic
& $p -X utf8 $main @opt --delay stochastic
Pop-Location
~~~

在新建的目录下找到 results/post-serving。每组都有 PDF 和 CSV。CSV 包含 round（轮次）、regret（截至该轮的累计遗憾）、method（方法）和 run（重复编号）。用以下命令重新计算新实验的终点统计。

~~~powershell
$base = "$dir/results/post-serving"
$e = (Get-Item "$base/abs_strategic*.csv").FullName
$f = (Get-Item "$base/abs_stochastic*.csv").FullName
& $p -X utf8 course/verify.py --strategic $e --stochastic $f
~~~

## 5　结果与对照分析

![两种延迟下五种方法的平均累计遗憾](course/assets/curves.png)

图 2　本机逐轮实测均值。每种方法在每组运行 10 次，每次 2,000 轮。下表为第 2,000 轮累计遗憾的均值 ± 样本标准差，分母为 n − 1。只取每条轨迹最后一个值。

| 方法 | 策略性延迟，图 2(e) | 随机延迟，图 2(f) |
| --- | --- | --- |
| RCDP-UCB | 8,470.61 ± 1,029.77 | 9,518.07 ± 1,358.34 |
| ColSTIM+PS | 15,844.08 ± 2,933.52 | 17,613.44 ± 2,650.19 |
| RCDB+PS | 16,430.88 ± 1,873.27 | 18,746.35 ± 2,280.51 |
| MaxPairUCB+PS | 18,465.65 ± 2,818.65 | 19,813.84 ± 2,444.12 |
| MaxInP+PS | 30,244.78 ± 3,500.87 | 31,831.81 ± 4,472.98 |

相对降幅按 1 − RCDP-UCB 均值 / 最优对照均值计算。复现图 2(e)、2(f) 后，第 2,000 轮的平均累计遗憾相对最佳对照 ColSTIM+PS 在策略性延迟和随机延迟下分别降低 46.54% 和 45.96%。 按重复编号逐一比较，两组各有 10 次低于 ColSTIM+PS。

独立的 80 轮、2 次短测中，策略性延迟下 RCDP-UCB 为 2,041.61，排名第五。正式实验中截取第 80 轮，两种延迟下均排第四。早期排序不能代替终点比较。 见 [短测日志](course/data/smoke.json) 和 [逐轮数据](course/data/smoke.csv.gz)。

## 6　运行截图与结论边界

![核验命令在本机的实际输出和退出码](course/assets/check.png)

图 3　[核验脚本](course/verify.py) 的实际输出。两次训练采用 [运行版本](https://github.com/zopoburanu830-ship-it/rcdp-public/tree/2fd544889067da5d88e0413d2f32770bda974e06)，分别耗时 491.531 秒和 493.282 秒。每个归档含命令、软件版本、控制台日志和未压缩 CSV 的 SHA-256。

| 组别 | 实验记录 | 原始数据 |
| --- | --- | --- |
| 策略性延迟 | [fig2e.json](course/data/fig2e.json) | [100,000 行](course/data/fig2e.csv.gz) |
| 随机延迟 | [fig2f.json](course/data/fig2f.json) | [100,000 行](course/data/fig2f.csv.gz) |

注释前后 Python 语法树及位置一致。两次 80 轮短测的 CSV 逐字节相同，SHA-256 为 `73826b7f88567320c9c439073f6f8266d2e69863f8041ef975f838d5c8b7a170`。

**延迟参数**　图 2 图注写作 N(100, 10²)，附录表 D.1 与正文给出标准差 100。本次按附录和运行参数取 100。截断后实际延迟的均值可能不同。

**效用尺度**　附录 D.1 描述了归一化。公开脚本将两组标准正态样本分别乘 0.1 和 5.0。保留原代码，因此只比较排序和趋势。

**随机性**　NumPy 按 2041 + 100 × i 重置种子，i 从 0 到 9。PyTorch 在模块加载时设种子 42。不同方法可能消耗不同数量的随机数，同编号不保证逐轮样本完全相同。

以上两组实验支持论文在对应设置下的终点排序。本次未覆盖其他映射和消融实验，无法把差异单独归因于某个模块，也无法从两组实验推断所有环境都取得相同降幅。

## 参考资料

1. Youngmin Oh. [Robust Linear Dueling Bandits with Post-serving Context under Unknown Delays and Adversarial Corruptions](https://proceedings.mlr.press/v306/oh26a.html). ICML 2026, PMLR 306, 94256–94289. PDF 第 4–8 页及第 22 页附录 D.1。
2. [上游项目](https://github.com/youngmin0oh/rcdp-public) 与 [本次实验参数和种子](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/experiments.py#L85-L128)。
3. [课程项目的文献检索过程与相关工作对照](research_agent/examples/README.md)。

</details>

---

# RCDP-UCB — Robust Linear Dueling Bandits with Post-serving Context under Unknown Delays and Adversarial Corruptions

<p align="center">
  <a href="https://arxiv.org/abs/2605.01752"><img src="https://img.shields.io/badge/arXiv-2605.01752-b31b1b.svg" alt="arXiv"></a>
  <img src="https://img.shields.io/badge/ICML-2026%20(Poster)-8a2be2.svg" alt="ICML 2026">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License: MIT">
  <img src="https://img.shields.io/badge/python-3.8%2B-blue.svg" alt="Python 3.8+">
</p>

Official reference implementation of the **ICML 2026** (Poster) paper by Youngmin Oh · [arXiv:2605.01752](https://arxiv.org/abs/2605.01752).

**RCDP-UCB** (Robust to **C**orruption, **D**elay, and **P**ost-serving) is the first contextual
dueling-bandit algorithm that simultaneously handles three obstacles that arise together in
real preference-based systems (e.g. RLHF, recommendation, ride-hailing):

1. **Post-serving context** — features revealed only *after* an action is served (delivery time, food temperature, …), which the learner must predict from pre-serving context.
2. **Unknown feedback delays** — stochastic *or* adversarial, with the regime hidden from the learner.
3. **Adversarial corruption** — a budget-limited adversary that flips preference outcomes.

The algorithm pairs a learned post-serving predictor with an **adaptive, uncertainty-aware
re-weighting** of observations, and provably achieves

$$R_T = \widetilde{\mathcal{O}}\big(d(\sqrt{T} + \mathcal{C} + \mathcal{D})\big), \qquad \mathcal{D} = \max(\sqrt{\Lambda},\, \mu_\tau),$$

which matches the lower bound up to a $\sqrt{d}$ factor in the adversarial-delay regime — and is
**agnostic to the delay regime** (no need to know whether delays are stochastic or adversarial).

---

## ✨ Highlights

- **One unified mechanism** for corruption *and* delay: clip / down-weight observations whose
  complete feature vector has high statistical leverage on the full-information geometry $\overline{V}_t$.
- **Delay-regime-agnostic**: the weights are anchored to the *full* sequence of contexts (revealed
  instantly), decoupling parameter estimation from the realized delay schedule.
- **Strong empirics**: across a broad range of synthetic settings (varying mappings, dimensions,
  arm counts, and corruption/delay budgets), RCDP-UCB **consistently achieves the lowest regret**,
  with empirically sub-$\sqrt T$ growth.

---

## 📊 Results at a glance

Across the synthetic experiments, **RCDP-UCB consistently achieves the lowest cumulative regret**.
Error bars show ±1 std over 10 runs; every panel is plotted from `results/<experiment>/`. Regenerate
all three figures below in one command with **`python main.py figures`**.

**1 · Linear setting — no post-serving context** *(paper Fig. 1)*

<p align="center">
  <img src="assets/teaser_linear.png" alt="Linear setting" width="80%">
</p>

**2 · Only RCDP-UCB uses the post-serving context** — baselines see pre-serving features only *(paper Fig. 3)*

<p align="center">
  <img src="assets/teaser_representative.png" alt="Only RCDP-UCB uses post-serving context" width="100%">
</p>

**3 · All methods use the post-serving context** — a level playing field, and RCDP-UCB still leads *(paper Fig. 2)*

<p align="center">
  <img src="assets/teaser_postserving.png" alt="All methods use post-serving context" width="100%">
</p>

---

## 🚀 Quickstart

```bash
pip install -r requirements.txt          # numpy, torch, matplotlib, pandas (no GPU needed)

python main.py list                      # see every experiment
python main.py run post-serving --phi abs --delay strategic --n_runs 10  # one quick config
```

Everything runs through a **single entry point, `main.py`**, with three commands:

```bash
python main.py list                                  # list experiments + which paper figure they map to
python main.py run  <experiment> [options]           # run a single configuration
python main.py reproduce <experiment> [--n_runs 10]  # run that experiment's full paper sweep
python main.py reproduce --all                        # reproduce everything
python main.py figures                                # regenerate the README figures into assets/
```

| Experiment | Paper | What it shows |
|------------|-------|---------------|
| `linear`         | Fig. 1 | linear dueling, **no** post-serving context |
| `post-serving`   | Fig. 2 | all methods learn the post-serving mapping |
| `representative` | Fig. 3 | **only** RCDP-UCB exploits post-serving context |
| `std-ablation`   | Appendix | RCDP-UCB vs. stochastic-delay variance |

Common `run` options (see `python main.py run -h`): `--phi {polynomial,abs,sinusoidal,…}`,
`--d`, `--K`, `--delay {stochastic,strategic}`, `--mean`, `--std`, `--delay_mag`,
`--corruption_budget`, `--T`, `--n_runs`. Outputs (regret plot + tidy CSV) are written to
`results/<experiment>/`.

---

## 📦 Repository layout

| File | Description |
|------|-------------|
| `main.py` | **Single entry point** — `list` / `run` / `reproduce`. |
| `experiments.py` | Declarative experiment **registry** + the one unified driver (env + learner construction, seeding, plotting, CSV). |
| `contextual_dueling_bandit.py` | Core library: environment, **RCDP-UCB**, all baselines, delay/corruption models, and the `run_simulation` driver. |
| `requirements.txt` | Python dependencies (CPU-only is fine). |

`run_simulation(env, learner, T, name=...)` runs one learner for `T` rounds and returns its
cumulative-regret trajectory; every learner implements the same `select_arms / observe_context /
update` interface. To add an experiment, register one entry in `experiments.py` — no new script.

## 🧠 Algorithm & baselines

| Display name | Class | Source |
|--------------|-------|--------|
| **RCDP-UCB (Ours)** | `DuelingGLMLearner` | this work |
| RCDB | `RCDBLearner` | Di et al., 2025 |
| ColSTIM | `ColSTIMLearner` | Bengs et al., 2022 |
| MaxInP | `MaxInPLearner` | Saha, 2021 |
| MaxPairUCB | `MaxPairUCBLearner` | Di et al., 2024 |

For the `post-serving` experiments, each baseline is augmented with the same neural
post-serving predictor (the `…PostServingLearner` variants) so the comparison isolates the
weighting/selection strategy. Pre→post-serving mappings include `sinusoidal`, `polynomial`,
`abs`, `cosine`, `piecewise`, `linear`, and `interaction`.

---

## 📈 Empirical behavior

- **RCDP-UCB consistently attains the lowest cumulative regret** across the synthetic settings, with
  regret growing noticeably slower than the strongest baseline.
- Regret grows mildly with dimension `d`, arm count `K`, and corruption budget `C`, and stays
  **nearly flat as the adversarial delay budget increases** — the delay-robustness the theory predicts.

Each run writes a regret plot (`.pdf`) and the raw per-run curves (`.csv`) to
`results/<experiment>/`; filenames encode the full setting.

---

## 📝 Citation

```bibtex
@inproceedings{oh2026robust,
  title     = {Robust Linear Dueling Bandits with Post-serving Context under
               Unknown Delays and Adversarial Corruptions},
  author    = {Oh, Youngmin},
  booktitle = {Proceedings of the 43rd International Conference on Machine Learning},
  series    = {Proceedings of Machine Learning Research},
  publisher = {PMLR},
  year      = {2026},
  note      = {To appear. arXiv:2605.01752}
}
```

> Once the official PMLR proceedings are published, add the final `volume`, `pages`, and `editor`.

## 📄 License

Released under the MIT License — see [`LICENSE`](LICENSE).

---

<p align="center">
  ⭐ <b>If this code or paper is useful to your research, please consider starring the repo and citing the paper.</b> ⭐
</p>

---

## 课程扩展 · Research Agent

[运行说明](research_agent/README.md) · [选题核验](docs/project_selection.md) · [设计与反馈](docs/agent_design.md) · [真实检索记录和文献对照](research_agent/examples/README.md) · [开发记录](docs/development_log.md)

在项目根目录运行 `python -m research_agent --demo`。配置本地 Qwen 后加 `--local`。独立的检索工具不会执行上游实验。
