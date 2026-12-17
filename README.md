<!-- course-report -->
# 人工智能开源软件开发与管理 · RCDP-UCB

**[打开课程报告 report.md](report.md)**　·　[下载 24 页 MathType 版 Word 报告](course/RCDP-UCB-report.docx)　·　[下载答辩 PPT](course/RCDP-UCB-slides.pptx)　·　[文献检索 Agent](research_agent/README.md)　·　[复现实验数据](course/data)　·　[公式核验](course/verify.py)

复现图 2(e)、2(f) 后，第 2,000 轮的平均累计遗憾相对最佳对照 ColSTIM+PS 在策略性延迟和随机延迟下分别降低 46.54% 和 45.96%。

<details>
<summary>在首页展开课程报告全文（含流程图、公式行号、运行命令和结果截图）</summary>

# RCDP-UCB 论文解读与实验复现

[下载 MathType 公式版 Word 报告](course/RCDP-UCB-report.docx)　·　[下载答辩 PPT](course/RCDP-UCB-slides.pptx)　·　[文献检索 Agent](research_agent/README.md)　·　[实测数据](course/data)

研究对象为 Youngmin Oh 发表于 ICML 2026 的论文 [Robust Linear Dueling Bandits with Post-serving Context under Unknown Delays and Adversarial Corruptions](https://proceedings.mlr.press/v306/oh26a.html)。

### 摘　要

用户可以在两种服务方案之间表达偏好，却未必给出分数。系统在选择时还不知道实际服务体验，等获得体验数据后，用户评价又可能迟到或被篡改。本文讨论如何利用已经到达的信息，同时避免让尚未到达的偏好影响参数估计。

RCDP-UCB 用服务前信息预测服务后的特征，并据此选择两个候选。服务完成后，算法用真实特征固定本次比较的权重，更新完整特征历史。偏好到达后，再把这次比较纳入偏好模型。本文从一组二维样本出发，核对两次更新的先后顺序，并将论文的主要公式定位到公开实现。

实验复现原论文图 2(e) 和 2(f)。五种方法分别在两种延迟下运行，每种设置重复 10 次，每次 2,000 轮。RCDP-UCB 的终点平均累计遗憾分别为 8,470.61 和 9,518.07，相对两组最强对照 ColSTIM+PS 分别降低 46.54% 和 45.96%。两组实验的前 80 轮均未显示同样的领先优势。

结果支持原论文在绝对值映射下的终点排序。对照方法还在选臂方式和偏好优化器上有所不同，因此仅凭这两组结果无法分离各项设计的独立贡献。

**关键词**　上下文决斗赌博机、服务后特征、延迟反馈、鲁棒学习、累计遗憾

## 1　研究问题与复现目标

### 1.1　从配送方案理解成对偏好

设想一个平台希望知道用户更喜欢哪种配送方案。下单时能看到路程和时段，送达后才记录到实际耗时和餐品温度。用户可能第二天才表达偏好。即便收到了评价，系统也不能保证标签没有被恶意翻转。配送只是理解问题的例子，本报告实验使用程序生成的合成数据。

论文把候选方案称为“臂”，把两个候选之间的一次胜负反馈称为一次比较。与直接观察每个方案的数值回报相比，胜负只给出相对信息。例如用户更喜欢甲，并不能说明甲离当前最优方案还有多远。学习器既要找到表现好的方案，也要尝试尚不确定的方向。[1]

### 1.2　三种困难对应三项设计

表 1　信息到达时点与对应设计

| 困难 | 直接处理会遇到的问题 | 原论文的处理方式 |
| --- | --- | --- |
| 特征在服务后才出现 | 选臂时读取真实耗时会泄露未来信息。 | 先预测服务后的特征，执行后用真实样本训练预测器。 |
| 偏好到达时间未知 | 若只记录已评价的比较，就可能重复探索已经服务过的方向。 | 特征先记入完整历史，偏好到达后再补充估计样本。 |
| 偏好可能被翻转 | 少量影响很大的错误标签可能显著改变拟合结果。 | 按方向的不确定性截断权重，使用带正则项的偏好估计。 |

### 1.3　复现要回答的问题

第一，能否直接从源码验证决策时使用预测值、服务后使用真实值、偏好到达才更新估计的顺序？第二，在所有方法都能学习服务后映射的情况下，终点差异是否仍然存在？第三，若只观察早期结果，是否会得出不同结论？

本次固定绝对值映射，仅改变延迟规则。这个选择使两种延迟的比较具有相同的维度、候选数与污染预算，结论范围也限定在该配置内。

## 2　相关工作与文献检索过程

### 2.1　为什么候选数量达标后还要检索

课程项目在 Fork 中新增独立的文献检索模块。输入目标论文完整题名后，本地 Qwen 提供检索词建议，控制器查询公开题录、去重、筛选并检查主题覆盖。2026 年 12 月 17 日的运行记录保留了每轮检索词和停止原因。[6]

第一轮以 linear dueling bandits 检索，已有 37 篇候选，超过计划导出的 12 篇。不过，服务后上下文和反馈延迟两个主题的命中数仍为零。控制器从两篇候选题名中识别出 contextual dueling bandits，又采纳包含 post serving context 的建议，触发第二轮。

表 2　从两轮检索记录到阅读清单

| 处理步骤 | 记录数 | 保留或排除的依据 |
| --- | --- | --- |
| 两轮返回 | 101 | 来自多个检索请求，存在重复记录。 |
| 去重并排除目标论文 | 60 | 剔除目标论文 2 条及其余重复记录 39 条。 |
| 通过词项筛选 | 45 | 依据题名、摘要和目标主题进行初筛。 |
| 按相关性导出 | 12 | 其中 8 篇带摘要，题录缺摘要的需另行复核。 |

### 2.2　研究设定的区别

Agarwal 等研究随机决斗赌博机中的对抗污染，讨论在不知道污染量时如何学习。Di 等把偏好翻转放入上下文决斗模型，提出 RCDB，用不确定性加权的估计减轻干扰。本次检索将 Di 等的论文列在第 7 位，回查正式会议页后确认了题名和研究问题。[3–4]

Wang 等讨论了选择动作后才能观测到的上下文。其出发点是单动作反馈，而本文同时需要处理成对偏好。将这条研究线与 RCDB 对照，关键差别落在决策时能看到什么，以及反馈迟到时仍能更新哪些量。[5]

### 2.3　检索证据的用途

两轮检索用于确定阅读顺序和对照问题。关键词命中不能证明两项工作的假设或目标等价，也无法据此断言某个想法从未被研究。本报告把原论文贡献、公开实现和本次复现实验分别说明。

## 3　问题建模与累计遗憾

### 3.1　观察特征与真实效用

第 t 轮系统面对 K 个候选。对候选 k，向量 x 在服务前可见，y 在服务后揭示。两者拼接得到完整特征 z。论文允许服务后特征偏离其条件均值，误差项的条件期望为零。[1，第 4 页]

$$
z_{t,k}=(x_{t,k},y_{t,k}),\quad y_{t,k}=\phi_{*}(x_{t,k})+\epsilon_{t,k},\quad d=d_x+d_y\tag{1}
$$

带星号的特征使用条件均值，真实参数决定完整特征的线性效用。绝对值映射实验没有另加特征噪声，因此观测到的完整特征与相应的条件均值特征一致。

$$
z_{t,k}^{*}=(x_{t,k},\phi_{*}(x_{t,k})),\qquad u_{t,k}=\langle\Theta_{*},z_{t,k}\rangle\tag{2}
$$

### 3.2　如何从效用得到胜负

记首臂为 a、挑战臂为 b。原始标签 l 取 1 表示首臂胜出。Bradley–Terry–Luce 模型用逻辑函数把两臂的效用差映射为胜率。概率越接近一半，单次胜负对排序的证明力越弱。

$$
P(l_t=1\mid a_t,b_t,z_{t,a_t},z_{t,b_t})=g(u_{t,a_t}-u_{t,b_t}),\qquad g(v)=\frac{1}{1+e^{-v}}\tag{3}
$$

当两者效用相同，胜率为一半。即使首臂效用更高，也可能在一次比较中落败。原始采样本身的不确定性与之后发生的恶意翻转是两个独立的概念。

### 3.3　为什么要评价两个候选

每轮将最优候选的真实效用与所选两臂的平均效用作差。用带星号的最优索引表示本轮真实最优方案。逐轮相加得到累计遗憾，数值越低越好。

$$
r_t=\frac{1}{2}\langle\Theta_{*},2z^{*}_{t,k_t^{*}}-z^{*}_{t,a_t}-z^{*}_{t,b_t}\rangle,\qquad R_T=\sum_{t=1}^{T}r_t\tag{4}
$$

设最优效用为 10，首臂和挑战臂的效用分别为 8、6。首臂虽有较大胜算，但两者平均效用仍落后于最优方案。

$$
r_t=10-\frac{8+6}{2}=3,\qquad g(8-6)=\frac{1}{1+e^{-2}}\approx0.881\tag{5}
$$

模拟器可以读取全体候选的真实效用来计分，学习器在选臂时无法读取这组答案。由此可以区分“赢了这一次比较”和“选到高质量的组合”。

## 4　偏好如何迟到或被翻转

### 4.1　哪些历史样本可以进入估计

用 H 表示截至本轮末已到达的比较编号，用 J 表示本轮新到达的部分。队列按到达时刻筛选，因此较晚产生的比较可以先进入模型。

$$
H_t=\{s\in\{1,\ldots,t\}:s+\tau_s\leq t\},\qquad J_t=H_t\setminus H_{t-1}\tag{6}
$$

表 3　反馈乱序到达的手工示例

| 比较发生轮次 | 延迟轮数 | 到达轮次 | 第 3 轮末的状态 |
| --- | --- | --- | --- |
| 1 | 3 | 4 | 特征已使用，偏好仍在等待 |
| 2 | 0 | 2 | 已经参与偏好估计 |
| 3 | 1 | 4 | 特征已使用，偏好仍在等待 |

第 4 轮处理队列时，第 1 和第 3 轮的偏好会同时到达。第 2 轮已处理的比较无需再次计入。模拟结束时仍未到期的偏好不能倒填到过去的决策中。

### 4.2　随机延迟和对抗延迟

随机情形假设延迟相互独立，均值已由参数刻画，偏离均值的尾部满足次高斯约束。下式的指数矩条件对任意实数 η 成立。

$$
E[\tau_t]=\mu_{\tau},\quad E[\exp(\eta(\tau_t-\mu_{\tau}))]\leq\exp(\eta^2\sigma^2/2)\tag{7}
$$

对抗情形限制总延迟预算。另一项独立的预算限制标签被翻转的次数。下式左侧的约束用于对抗延迟，右侧适用于两种延迟。本文用 o 表示实际收到的标签。

$$
\sum_{t=1}^{T}\tau_t\leq\Lambda,\qquad \sum_{t=1}^{T}|l_t-o_t|\leq C\tag{8}
$$

### 4.3　一个参数如何兼顾两类风险

算法无需知道当前延迟类型。原文式（8）用两种延迟尺度的较大值与污染预算之和设置权重系数，代码预设了两套预算。

$$
D=\max\{\sqrt{\Lambda},\mu_{\tau}\},\qquad \alpha=\frac{\sqrt{d}}{C+D}\tag{9}
$$

$$
d=10+10=20,\quad D=100,\quad \alpha_{\rm code}=\frac{\sqrt{20}}{25+100+10^{-6}}\approx0.03578\tag{10}
$$

分母的小量用于防止除零。该系数控制截断强度，与探索系数用途不同。

## 5　方法流程与原论文创新点

**同一条比较分两次提供信息。算法先使用已观察到的特征，再等待偏好。**

![图 1　RCDP-UCB 的一轮决策与反馈处理。① 至 ③ 对应原论文的关键设计。](course/assets/timing.png)

图 1　RCDP-UCB 的一轮决策与反馈处理。① 至 ③ 对应原论文的关键设计。

### 5.1　① 在信息不完整时选臂

所有候选只有服务前特征。预测器补出每个候选的服务后特征，偏好模型再据此评估效用。首臂代表当前预测下的最好选择，挑战臂兼顾预测效用与该方向的不确定性。

### 5.2　② 在等待期间利用已知特征

选中两个候选后，系统获得这两者的真实服务后特征。真实观测一方面给预测器提供训练样本，另一方面确定本次特征差和权重。完整历史矩阵 V 立即记录这个方向，后续探索可以据此调整。

### 5.3　③ 已到达的偏好才参与估计

队列保留比较发生时的真实特征差、权重和到达轮次。到期后，程序用保存的量更新已到达历史矩阵 W，并重新求解偏好参数。排队期间即使预测器发生变化，也不会重算旧样本的权重。

图 1 按公开实现绘制。论文算法 1 把预测器训练列入本轮末的模型更新，代码在服务完成后先训练。当前轮已经选好两臂，随后的权重计算又使用真实特征，因此这次训练不会回写当前轮的选择。[1–2]

## 6　预测器与两个候选的选择

### 6.1　服务前只能使用预测的特征

把上一轮得到的映射估计用于所有候选，拼接成预测特征。帽号表示当前估计。偏好参数也来自先前已经处理的反馈。

$$
\hat y_{t,k}=\hat\phi_{t-1}(x_{t,k}),\quad \hat z_{t,k}=(x_{t,k},\hat y_{t,k}),\quad \hat u_{t,k}=\langle\Theta_{t-1},\hat z_{t,k}\rangle\tag{11}
$$

### 6.2　首臂追求效用，挑战臂兼顾探索

原文式（5）选择预测效用最大的候选。式（6）给其余候选的评价增加探索奖励。程序实际对全体候选求最大值，因此并未强制排除首臂本身。

$$
a_t=\mathop{\mathrm{arg\,max}}_{k\in[K]}\langle\Theta_{t-1},\hat z_{t,k}\rangle\tag{12}
$$

$$
b_t=\mathop{\mathrm{arg\,max}}_{k\in[K]}\left(\hat u_{t,k}+c_t\|\hat z_{t,k}-\hat z_{t,a_t}\|_{\tilde V_{t-1}^{-1}}\right)\tag{13}
$$

奖励取决于两个预测向量之间的差。若历史上很少比较这个方向，它在逆矩阵下的长度可能较大。选择这样的挑战臂可以减少对当前估计的过早依赖。

实现中先减去首臂效用，再加上探索项。首臂一旦选定，被减去的量对所有候选都相同，故最大值所在位置保持不变。下式对应第 385 至 391 行。

$$
S_{t,k}=\hat u_{t,k}-\hat u_{t,a_t}+c_t\sqrt{(\hat z_{t,k}-\hat z_{t,a_t})^{\top}\tilde V_{t-1}^{-1}(\hat z_{t,k}-\hat z_{t,a_t})}\tag{14}
$$

### 6.3　服务后训练预测器

公开实现采用两个各含 64 个单元的隐藏层，以 ReLU 为激活函数。每轮把两条实际服务记录加入缓冲区。对缓冲区中的 n 个样本，训练目标是所有样本和输出维度上的平均平方误差。

$$
L_{\rm pred}(\phi)=\frac{1}{n d_y}\sum_{i=1}^{n}\|\phi(x_i)-y_i\|_2^2\tag{15}
$$

程序使用 Adam，学习率为 0.001，每轮在当前缓冲区训练两遍。训练目标包含真实服务后特征，无需等待偏好。因此，即使某一轮没有新的偏好到达，下一轮仍可使用更新后的预测器。

实现位置见 contextual_dueling_bandit.py 第 214–226、261–263、307–337、378–410 行。

## 7　自适应权重与两种历史矩阵

### 7.1　先定权重，再写入本次比较

服务完成后，计算真实完整特征之差。原文式（4）在本次样本加入前，用旧的完整历史矩阵计算其方向长度。新方向越长，截断生效时单次比较的权重越小。

$$
\Delta z_s=z_{s,a_s}-z_{s,b_s},\quad q_s=\sqrt{\Delta z_s^{\top}\tilde V_{s-1}^{-1}\Delta z_s},\quad \omega_s=\min\left(1,\frac{\alpha}{q_s}\right)\tag{16}
$$

这条规则不需要辨认某个标签是否造假。它限制了高不确定性方向上单条样本的影响。当特征差几乎为零时，程序直接取权重 1，从而避免用接近零的量作除数。

### 7.2　V 与 W 的差额有何含义

两矩阵都从正则化单位阵出发。原文式（1）记录全部已服务比较，式（2）只记录偏好已经到达的比较。两者对同一条记录使用相同的特征差和固定权重。

$$
\tilde V_t=\lambda I+\kappa\sum_{s=1}^t\omega_s\Delta z_s\Delta z_s^{\top}\tag{17}
$$

$$
\tilde W_t=\lambda I+\kappa\sum_{s\in H_t}\omega_s\Delta z_s\Delta z_s^{\top}\tag{18}
$$

从第一个矩阵减去第二个，已到达样本的贡献相消，剩下仍在等待偏好的比较。每项都是非负权重乘以向量外积，因而差矩阵为半正定。

$$
\tilde V_t-\tilde W_t=\kappa\sum_{s\leq t,\ s+\tau_s>t}\omega_s\Delta z_s\Delta z_s^{\top}\succeq 0\tag{19}
$$

如果所有偏好都立即到达，轮末两矩阵相等。如果某条迟到比较的特征差恰好为零，它对差矩阵也没有贡献，因此不能靠两个矩阵是否相同来精确统计等待数量。

### 7.3　怎样避免每轮求逆

程序维护逆矩阵。每次加入一个带权外积时，使用 Sherman–Morrison 公式完成秩一更新。下式的 A 表示更新前的任一历史矩阵。

$$
v_s=\sqrt{\kappa\omega_s}\Delta z_s,\qquad (A+v_sv_s^{\top})^{-1}=A^{-1}-\frac{A^{-1}v_sv_s^{\top}A^{-1}}{1+v_s^{\top}A^{-1}v_s}\tag{20}
$$

V 的更新见第 353–367 行，W 的更新见第 424–429 行。两处使用相同的代数规则，触发时间不同。

## 8　加权偏好估计与数值求解

### 8.1　从二值胜负写出损失

标签为 1 时，胜出概率取首臂与挑战臂效用差的逻辑函数值。标签为 0 时，交换效用差的符号。把两种情况合并后，对已到达样本的负对数似然加权，再加入平方范数正则项。下式与原论文第 5 页的二值写法等价。

$$
L_t(\Theta)=\frac{\lambda}{2}\|\Theta\|_2^2-\sum_{s\in H_{t-1}}\omega_s\log g\left((2o_s-1)\langle\Theta,\Delta z_s\rangle\right)\tag{21}
$$

$$
\Theta_t=\mathop{\mathrm{arg\,min}}_{\Theta\in{\mathbb R}^d}L_t(\Theta)\tag{22}
$$

原文式（3）附近的损失使用上一轮末的已到达集合。源码在本轮选臂结束后处理到期反馈，所得新估计供下一轮使用。理解时间下标时，关键是当前决策不能使用尚未收到的胜负。

### 8.2　对参数求导

下面用 H 表示求解时实际可用的样本集合，用 p 表示模型预测的首臂胜率。一阶导数由正则项与加权概率残差组成。二阶导数还要乘以每个样本的伯努利方差。

$$
\nabla L(\Theta)=\lambda\Theta+\sum_{s\in H}\omega_s(p_s-o_s)\Delta z_s,\qquad p_s=g(\Theta^{\top}\Delta z_s)\tag{23}
$$

$$
\nabla^2 L(\Theta)=\lambda I+\sum_{s\in H}\omega_s p_s(1-p_s)\Delta z_s\Delta z_s^{\top}\tag{24}
$$

W 保存已到达特征的几何信息，黑塞矩阵则随当前参数和预测概率变化。两者即使引用同一批样本也不能直接互换。代码第 299 行独立构造黑塞矩阵。

### 8.3　从上一次估计开始迭代

每次有偏好到达时，程序把相应特征差、标签和权重追加到历史，继而用全部已到达样本求解。程序先解线性方程得到本轮牛顿步，再从旧参数中扣除该步长。

$$
\nabla^2 L(\Theta^{(j)})h_j=\nabla L(\Theta^{(j)}),\qquad \Theta^{(j+1)}=\Theta^{(j)}-h_j\tag{25}
$$

求解器最多迭代 50 次，梯度范数小于千万分之一即停止。直接求解失败时使用最小二乘备用路径。同轮若有多条偏好到达，程序逐条调用更新函数。

实现位置见 _solve_mle 第 280–305 行、update 第 434–437 行与反馈队列第 552–565 行。

## 9　手算检验与源码断言

**只用一条二维比较就能检查三件事。权重是否用了更新前的矩阵，标签迟到时 W 是否保持原值，标签到达后 V 是否被重复写入。**

### 9.1　构造可手算的样本

选取服务前与服务后各一维的样本。为了便于检验截断分支，在该测试中单独设置权重系数为 0.2。正式实验仍使用第 4 节的配置。

$$
\tilde V_0=\tilde W_0=I_2,\quad\Delta z=(0.3,0.4)^{\top},\quad \kappa=0.25,\quad\alpha=0.2\tag{26}
$$

$$
q=\sqrt{0.3^2+0.4^2}=0.5,\qquad\omega=\min(1,0.2/0.5)=0.4\tag{27}
$$

初始逆矩阵是单位阵，方向长度就是普通欧氏长度。得到权重后，将特征差的外积乘以曲率系数和该权重，得到单次矩阵增量。

$$
A=0.25\times0.4\begin{pmatrix}0.09&0.12\\0.12&0.16\end{pmatrix}=\begin{pmatrix}0.009&0.012\\0.012&0.016\end{pmatrix}\tag{28}
$$

### 9.2　分两次调用程序

第一次调用 record_observed_features，程序已经观察到完整特征，但没有收到偏好。只有 V 加上了上述增量，W 和偏好参数保持初始状态。

$$
\tilde V_1=I_2+A=\begin{pmatrix}1.009&0.012\\0.012&1.016\end{pmatrix},\qquad\tilde W_1=I_2\tag{29}
$$

第二次把原特征差、权重和胜负标签传给 update。这里的下标 1、2 表示两个检查时点，中间没有其他比较。W 补入相同增量，V 保持不变。

$$
\tilde W_2=\tilde V_1,\qquad\|\nabla L(\hat\Theta)\|_2\approx3.10\times10^{-17}\tag{30}
$$

表 4　course/verify.py 第 17–41 行的手算检验

| 检查对象 | 手算预期 | 程序核验结果 |
| --- | --- | --- |
| 截断后的权重 | 0.4 | 与手算一致 |
| V 左上角 | 由 1 增至 1.009 | 第一次调用后通过 |
| W 左上角 | 先为 1，随后为 1.009 | 等待与到达两个时点均通过 |
| 偏好求解 | 梯度范数低于停止阈值 | 到达后通过 |

此测试隔离了权重、矩阵更新与估计步骤。多轮反馈排队由仿真程序处理，两种检查覆盖的范围不同。

## 10　估计误差与置信界

### 10.1　哪些条件支撑理论保证

论文假设在效用差所在区间内，链接函数导数有严格正下界，并假设真实参数及联合特征的范数有界。这里的 M 控制参数范围，曲率常数 κ 限制胜率对效用差变化的敏感度。[1，假设 4.1–4.5]

$$
g'(v)\geq\kappa>0,\quad\|\Theta_{*}\|_2\leq M,\quad\|z_{t,k}\|_2\leq\frac{1}{2}\tag{31}
$$

假设 4.3 进一步要求存在一个映射估计方法。在独立同分布样本及给定置信水平下，它的最大预测误差随样本数减小。指数 a 描述学习速度，值越小，预测误差衰减越慢。

$$
\sup_x\|\hat\phi_t(x)-\phi_{*}(x)\|_2\leq C_0\frac{\sqrt{d_x}}{t^a}\log(t/\delta),\qquad 0<a\leq\frac{1}{2}\tag{32}
$$

该条件刻画映射的可学习性。程序每轮选择性地收集两条样本，再在缓冲区训练神经网络。仅凭这个结构，不能认定实际得到的样本满足独立同分布条件，也不能认定网络已经达到上面的收敛速度。

### 10.2　为什么置信界里有两个矩阵

在相应假设下，原文引理 5.1 给出式（7），其失败概率不超过 δ。由于 V 比 W 多记录了尚未到达的比较，误差向量在 W 下的加权长度不超过在 V 下的长度。更关键的一步是控制后者的上界。

$$
\|\Theta_{t-1}-\Theta_{*}\|_{\tilde W_{t-1}}\leq\|\Theta_{t-1}-\Theta_{*}\|_{\tilde V_{t-1}}\leq\beta_t\tag{33}
$$

$$
\beta_t=\frac{1}{2}\sqrt{d\log\left(\frac{1+t/(d\lambda)}{\delta}\right)}+\sqrt{\lambda}M+\alpha C+\alpha D,\qquad c_t=2\beta_t\tag{34}
$$

置信半径的各项分别反映随机波动、正则化偏差、标签污染和反馈延迟。论文利用历史样本中已到达且干净、已到达且被污染、尚未到达三类信息，分别控制误差。将原文式（8）的系数代入，最后两项可以合并。

$$
\alpha C+\alpha D=\alpha(C+D)=\sqrt{d}\tag{35}
$$

### 10.3　理论设置与程序设置不能混用

理论采用两倍置信半径，公开代码的选臂系数固定为 0.1。逻辑函数导数只在零处达到最大值 0.25，因而代码所用的 0.25 不能作为非零效用差处的导数下界。

## 11　累计遗憾的上下界

### 11.1　上界由哪两类代价组成

原文定理 5.2 在给定条件和理论参数下，把主导项拆成两部分。下式沿用原文省略对数因子和次要项的记法。第一项刻画偏好学习的代价，第二项刻画预测服务后特征带来的附加代价。[1，第 6–7 页]

$$
R_T=\tilde O(A_T+B_T),\quad A_T=d(\sqrt{T}+C+D),\quad B_T=T^{1-a}d_x^a(1+\sqrt{d})\tag{36}
$$

第一项中，时间跨度通过平方根进入统计代价，污染预算和延迟尺度以相加形式出现。第二项中，映射越难学习，指数 a 越小，预测误差在时间上累积得越快。把服务后特征预测得更准，有助于缩小选择时使用的估计向量与理想特征之间的差距。

### 11.2　参数化情形与次线性增长

若映射可以达到平方根级的估计速度，原文备注 5.4 将上界化为以下形式。维度固定且预算、延迟尺度不随轮数增长时，累计遗憾的主导项随轮数的平方根增长。

$$
a=\frac{1}{2}\quad\Rightarrow\quad R_T=\tilde O\left(d\left(\sqrt{T}+C+\max\{\sqrt{\Lambda},\mu_{\tau}\}\right)\right)\tag{37}
$$

次线性增长允许累计遗憾继续上升，同时每轮平均损失逐渐减小。如果污染预算随轮数线性增长，或实际映射的学习误差不满足假设，就不能直接套用这条解释。

### 11.3　下界的适用范围

定理 5.3 讨论没有服务后特征的情形。在下面的时间和预算条件下，对任何算法都存在一个足够困难的实例，使期望累计遗憾至少达到所给数量级。

$$
T>\max\{4d^2/25,dC\},\quad\Lambda<T^2,\quad\mu_{\tau}<T\tag{38}
$$

$$
E[R_T]\geq\Omega\left(\frac{d\sqrt{T}+dC+D'}{\kappa}\right),\qquad D'=\max\{\sqrt{d\Lambda},d\mu_{\tau}\}\tag{39}
$$

论文指出，随机延迟下主要依赖关系在忽略对数因子后相符，对抗延迟项仍有维度平方根量级的差距。这个下界没有给出学习服务后映射所必需的额外代价，不能据此宣称所有映射下都已达到最优。

原文符号中的花体污染预算与延迟尺度，在本报告中分别简写为 C 和 D。上界与下界也不代表某一次运行的预测值。

## 12　论文公式与源文件行号对照

表 5 的主文件统一为 contextual_dueling_bandit.py。行号固定到含中文注释的版本 4fb434e，点击行号即可打开对应代码。原文编号按正式论文第 4–7 页标注，报告编号对应本文右侧的公式序号。[1–2]

表 5　原文公式、报告式号与算法实现的对应关系

| 原文位置 | 本文式号 | 变量、函数与检查内容 | 主文件行号 |
| --- | --- | --- | --- |
| 第 3 节 | 1–3 | get_utility 计算效用，get_feedback 生成原始胜负。 | [90–93](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L90-L93)<br>[106–107](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L106-L107) |
| 第 3 节 | 4–5 | run_simulation 计算当轮与累计遗憾。 | [571–577](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L571-L577) |
| 第 3 节 | 6–8 | 选择污染或延迟处理路径，队列按到达时间释放。 | [106–120](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L106-L120)<br>[536–566](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L536-L566) |
| 式（1） | 17、20 | V 记录全部真实特征差，逆矩阵按外积更新。 | [250–251](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L250-L251)<br>[353–367](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L353-L367) |
| 式（2） | 18–20 | W 只纳入到达偏好对应的记录。 | [254–255](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L254-L255)<br>[424–429](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L424-L429) |
| 式（3） | 21–25 | 缓存到达样本，_solve_mle 计算梯度、黑塞矩阵和牛顿步。 | [280–305](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L280-L305)<br>[434–437](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L434-L437) |
| 式（4） | 16 | get_observed_delta 生成真实差，计算范数并截断。 | [339–344](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L339-L344)<br>[353–359](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L353-L359) |
| 式（5） | 11–12 | get_features 拼接预测特征，select_arms 选择首臂。 | [325–337](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L325-L337)<br>[378–383](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L378-L383) |
| 式（6） | 13–14 | 效用差加上探索奖励，取最大值。 | [385–391](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L385-L391) |
| 式（7） | 33–34 | 置信界来自引理 5.1，源码未在线计算该概率界。 | 无直接语句 |
| 式（8） | 9–10、35 | 初始化统一延迟尺度和权重参数。 | [245–247](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L245-L247) |
| 算法 1 | 11、15 | 预测器定义、训练过程与新增样本。 | [214–226](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L214-L226)<br>[307–323](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L307-L323)<br>[397–410](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L397-L410) |
| 定理 5.2、5.3 | 36–39 | 上下界是理论结论，实验累计的是实际遗憾。 | 无直接语句 |

### 源代码注释与验证

共增加 20 处中文行尾说明，保留原有行号。对比原始版和注释版，包含位置信息的 Python 语法树一致。两次 80 轮短测导出的 CSV 也逐字节相同。该检查用于确认注释没有改变本次测试的执行结果。[2、7]

## 13　程序调用关系与对照方法

### 13.1　从命令进入仿真循环

运行入口 main.py 读取命令行选项，experiments.py 根据实验名构造环境和学习器。每次重复都为各方法重新创建对象。仿真循环依次选臂、观察服务后特征、处理到期标签并累计遗憾，最后由驱动程序导出数据。

表 6　实验入口与结果核验文件

| 文件 | 行号 | 核查内容 |
| --- | --- | --- |
| main.py | [22–29](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/main.py#L22-L29)<br>[66–82](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/main.py#L66-L82) | 解析特征维度、映射、延迟、预算及重复次数。 |
| experiments.py | [30–33](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/experiments.py#L30-L33)<br>[55–57](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/experiments.py#L55-L57) | 固定鲁棒参数，构造 RCDP-UCB。 |
| experiments.py | [71–82](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/experiments.py#L71-L82)<br>[85–105](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/experiments.py#L85-L105) | 构造能学习服务后特征的基线及延迟环境。 |
| experiments.py | [110–128](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/experiments.py#L110-L128)<br>[131–159](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/experiments.py#L131-L159) | 生成种子、调用仿真、保存逐轮 CSV 和 PDF。 |
| course/verify.py | [17–41](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/efbb92aa8254355efa73f0413242e8ae62500573/course/verify.py#L17-L41)<br>[44–63](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/efbb92aa8254355efa73f0413242e8ae62500573/course/verify.py#L44-L63)<br>[66–90](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/efbb92aa8254355efa73f0413242e8ae62500573/course/verify.py#L66-L90) | 验证手算例、轮次完整性和终点指标。 |

### 13.2　为什么只比较带服务后预测器的基线

原论文图 2 允许各方法都学习服务后映射。这样可以排除只有目标算法能获得服务后训练样本这一差异。它们仍然采用不同的候选选择、加权和参数更新策略。

表 7　公开实现中的算法差异，主文件同表 5

| 方法 | 主要区别 | 主文件行号 |
| --- | --- | --- |
| RCDP-UCB | 按完整历史定权，到达后重求加权估计。 | [353–367](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L353-L367)<br>[424–437](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L424-L437) |
| RCDB+PS | 联合选臂，用到达时的矩阵计算权重。 | [804–831](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L804-L831) |
| ColSTIM+PS | 用扰动选择候选，按在线规则更新。 | [849–869](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L849-L869) |
| MaxPairUCB+PS | 联合评价候选对，复用在线更新。 | [871–883](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L871-L883) |
| MaxInP+PS | 调用 maxinp_select，复用在线更新。 | [885–896](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a/contextual_dueling_bandit.py#L885-L896) |

后三个对照共享第 833–847 行的更新逻辑。这里描述的是本项目提供的基线版本。

## 14　安装环境与依赖核验

### 14.1　运行平台

正式实验在 Windows 上使用 AMD Ryzen 9 8940HX 处理器。两个训练进程各自限制常用数学库为单线程，禁用 CUDA。解释器和依赖安装在本项目专用环境中。程序在本地生成数据，运行论文仿真不需要大模型服务或付费 API。

表 8　本次运行的主要依赖，完整清单见 course/requirements-win311.txt

| 组件 | 实测版本 | 作用 |
| --- | --- | --- |
| Python | 3.11.17 | 运行入口、仿真与核验脚本 |
| NumPy | 2.4.6 | 随机采样、矩阵求解和秩一更新 |
| PyTorch | 2.15.0 | 训练服务后特征预测器 |
| pandas | 3.1.2 | 整理逐轮结果并写入 CSV |
| Matplotlib | 3.11.2 | 生成各组累计遗憾图 |

### 14.2　首次安装与快速核验

下面给出在新环境中复核的命令。使用 PowerShell，先确认 Git 与 Python 3.11 可用。已有本项目时直接在仓库根目录操作，跳过克隆和切换目录命令。新建环境时选用未被占用的目录名。

~~~powershell
git clone https://github.com/zopoburanu830-ship-it/rcdp-public.git
Set-Location rcdp-public
python --version
python -m venv venv
$p = (Resolve-Path .\venv\Scripts\python.exe).Path
& $p -m pip install -r course/requirements-win311.txt
& $p -X utf8 course/verify.py
~~~

变量 $p 保存解释器的绝对路径，无须手动激活虚拟环境。安装成功后，最后一条命令读取随项目提供的压缩数据，运行手算测试并重算 10 次终点值。执行过程不会重新训练预测器。

### 14.3　出现异常时如何定位

若提示找不到模块，先确认安装与核验使用同一个解释器。若找不到压缩数据，检查 course/data 下的 fig2e、fig2f 文件及同名 JSON。若报告摘要校验值不同，保留原文件，先核对数据来源和分组。

用于复核的环境固定清单保留了实测版本。上游 requirements.txt 只约束部分依赖的最低版本，其他平台的安装结果可能不同。

## 15　合成数据与实验参数

### 15.1　每轮的数据怎样生成

每轮生成 10 个候选，各有 10 维服务前特征。程序按分量均匀采样，再逐项取绝对值得到 10 维服务后特征。两个候选的完整特征由决策后获得的真实观测组成。外部数据集、缺失值填补和训练测试集划分均不适用于这一在线仿真。

$$
x_{t,k,j}\sim U[-\pi,\pi],\quad y_{t,k,j}=|x_{t,k,j}|,\quad j=1,\ldots,10\tag{40}
$$

绝对值映射会把正负相反但大小相同的分量映射到同一值。仅对原始特征线性打分难以表示这种对称性。学习器需从已服务的样本中学习这一关系，不能直接使用环境的真实映射函数作预测。

### 15.2　真实参数与随机性

每次重复开始时，公开驱动程序为两部分特征分别生成高斯参数。以下向量对应 experiments.py 中的 theta 与 zeta，种子编号按绝对值映射在注册表中的位置确定。

$$
\theta_{*}=0.1\,\xi,\quad\zeta_{*}=5\,\nu,\qquad \xi,\nu\sim N(0,I_{10})\tag{41}
$$

$$
s_i=2041+100i,\qquad i=0,1,\ldots,9\tag{42}
$$

每个方法开始前重设 NumPy 种子。PyTorch 在主文件加载时设种子 42。算法可能消耗不同数量的随机数，因此同编号表示使用对应的种子设置，不能认定它们在每一轮都面对完全相同的数据。

### 15.3　先判定污染，再决定是否延迟

翻转预算为 25。当采样胜者恰为效用更高的一方且预算未耗尽时，仿真器翻转标签并立即交付。未翻转的标签才进入下述延迟处理。

策略性延迟下，若两臂中的较大效用为正，程序累加最多 100 轮延迟，并受剩余预算限制。总延迟预算为 10,000 轮。随机延迟下则先从高斯分布采样，再四舍五入并截断为非负整数。

$$
G_t\sim N(100,100^2),\qquad \tau_t=\max\{0,{\rm round}(G_t)\}\tag{43}
$$

图 2 图注与附录 D.1 的标准差表述有出入。本次取附录和命令行中的 100。截断后的实际平均延迟未必等于高斯分布的输入均值。

## 16　运行命令与数据文件

### 16.1　按两种延迟分别运行

在第 14 节的同一个 PowerShell 窗口中执行下列命令。实验名 post-serving 为所有方法启用服务后预测器。显式指定 10 次重复，避免沿用入口的默认值 5。为每次重跑新建结果目录，防止覆盖已有文件。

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

### 16.2　核验刚生成的数据

回到仓库根目录后，将新生成的两份 CSV 路径传入脚本。此时脚本检查新轨迹及其统计量。省略参数时才会检查随仓库归档的原始文件摘要。

~~~powershell
$base = "$dir/results/post-serving"
$e = (Get-Item "$base/abs_strategic*.csv").FullName
$f = (Get-Item "$base/abs_stochastic*.csv").FullName
& $p -X utf8 course/verify.py --strategic $e --stochastic $f
~~~

表 9　每份 CSV 的字段和完整性检查

| 列名 | 含义 | 检查规则 |
| --- | --- | --- |
| method | 算法名称 | 每种延迟下应有五种方法 |
| run | 重复编号 | 每种方法包含编号 0 至 9 |
| round | 轮次 | 每条轨迹从 1 连续至 2,000 |
| regret | 截至本轮的累计遗憾 | 数值有限，随轮次不下降 |

每组输出位于新目录的 results/post-serving 子目录，CSV 保存逐轮轨迹，PDF 展示趋势。两份 CSV 分别有 100,000 条数据行。终点统计只提取每条轨迹的最后一行，重复累加整列会把早期遗憾计算多次。

## 17　终点结果与五种方法的比较

两个实验使用相同的评估指标。每次重复取最后一轮的累计遗憾，再求 10 次均值和样本标准差。下式中的上标表示重复编号。结果均由归档的逐轮 CSV 计算。[7]

$$
\bar R_T=\frac{1}{n}\sum_{i=1}^{n}R_T^{(i)},\quad s_T=\sqrt{\frac{1}{n-1}\sum_{i=1}^{n}(R_T^{(i)}-\bar R_T)^2},\quad n=10\tag{44}
$$

![图 2　五种方法的平均累计遗憾。两幅图共用纵轴，曲线越低越好。](course/assets/curves.png)

图 2　五种方法的平均累计遗憾。两幅图共用纵轴，曲线越低越好。

表 10　第 2,000 轮平均累计遗憾与样本标准差

| 方法 | 策略性延迟 | 随机延迟 |
| --- | --- | --- |
| RCDP-UCB | 8,470.61 ± 1,029.77 | 9,518.07 ± 1,358.34 |
| ColSTIM+PS | 15,844.08 ± 2,933.52 | 17,613.44 ± 2,650.19 |
| RCDB+PS | 16,430.88 ± 1,873.27 | 18,746.35 ± 2,280.51 |
| MaxPairUCB+PS | 18,465.65 ± 2,818.65 | 19,813.84 ± 2,444.12 |
| MaxInP+PS | 30,244.78 ± 3,500.87 | 31,831.81 ± 4,472.98 |

两组排名第二的都是 ColSTIM+PS。以该组对照均值为分母，计算 RCDP-UCB 相对降幅。下式用展示精度的均值说明代入过程，报告百分比由未舍入的数据计算。

$$
\rho=100\%\times\left(1-\frac{\bar R_T^{\rm RCDP}}{\bar R_T^{\rm base}}\right)\tag{45}
$$

$$
\rho_e\approx100\%\times\left(1-\frac{8470.61}{15844.08}\right)=46.54\%,\qquad\rho_f\approx45.96\%\tag{46}
$$

表中标准差描述重复之间的波动。原作者绘图脚本采用总体标准差。本表采用样本标准差，比较均值不受此选择影响。

## 18　早期排名与后期增量

独立的 80 轮、2 次短测中，策略性延迟下 RCDP-UCB 的终点均值为 2,041.61，在五种方法中排第五。该短测用来确认流程能跑通。以下改用正式实验的 10 次记录，在相同的轮次截取均值。

表 11　RCDP-UCB 与固定对照 ColSTIM+PS 的阶段均值

| 轮次 | 策略 · RCDP | 策略 · 对照 | 随机 · RCDP | 随机 · 对照 |
| --- | --- | --- | --- | --- |
| 80 | 2,158.72 | 2,085.00 | 2,163.24 | 2,175.90 |
| 200 | 4,950.34 | 4,639.57 | 5,154.51 | 5,018.61 |
| 400 | 6,595.81 | 6,768.41 | 7,383.34 | 7,876.98 |
| 500 | 6,960.14 | 7,553.97 | 7,873.76 | 8,809.70 |
| 1000 | 7,832.96 | 10,626.58 | 8,861.39 | 12,287.44 |
| 1500 | 8,231.86 | 13,306.65 | 9,260.58 | 15,039.27 |
| 2000 | 8,470.61 | 15,844.08 | 9,518.07 | 17,613.44 |

正式实验第 80 轮，RCDP-UCB 在两种延迟下均排第四。图 3 把每一轮四种对照的最低均值减去 RCDP-UCB 的均值。差值为正时，它领先当轮全部对照。

![图 3　前 500 轮的均值差。虚线标出此后一直领先至第 2,000 轮的起点。](course/assets/early-gap.png)

图 3　前 500 轮的均值差。虚线标出此后一直领先至第 2,000 轮的起点。

逐轮检查至实验结束，策略性延迟从第 352 轮起持续领先，随机延迟从第 253 轮起持续领先。两处交点来自这批轨迹，不代表算法在其他设置下也会按同一轮次领先。

$$
G_{m,i}=R_{2000}^{(m,i)}-R_{1000}^{(m,i)},\qquad\bar G_m=\frac{1}{10}\sum_{i=1}^{10}G_{m,i}\tag{47}
$$

后 1,000 轮，RCDP-UCB 的平均新增遗憾分别为 637.65 和 656.68，固定对照则为 5,217.50 和 5,326.00。终点差距主要在后续轮次扩大。

## 19　逐次结果与波动分析

为检查均值差异是否只来自个别运行，把两种方法的第 2,000 轮结果按重复编号列出。差值取 ColSTIM+PS 减去 RCDP-UCB，正数表示目标方法当次的累计遗憾较低。

$$
\Delta_i=R_{2000}^{({\rm base},i)}-R_{2000}^{({\rm RCDP},i)},\qquad i=1,\ldots,10\tag{48}
$$

表 12　两组共 20 次同编号对照，数值保留两位小数

| 编号 | 策略性<br>RCDP | 策略性<br>对照 | 策略性<br>差值 | 随机<br>RCDP | 随机<br>对照 | 随机<br>差值 |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | 8,136.59 | 14,327.95 | 6,191.36 | 8,061.92 | 16,491.75 | 8,429.83 |
| 1 | 9,475.77 | 16,121.02 | 6,645.26 | 10,191.41 | 17,072.66 | 6,881.25 |
| 2 | 8,361.93 | 15,835.24 | 7,473.31 | 9,097.80 | 17,190.22 | 8,092.42 |
| 3 | 7,487.98 | 18,155.58 | 10,667.59 | 10,005.35 | 20,737.12 | 10,731.77 |
| 4 | 7,654.66 | 11,671.97 | 4,017.30 | 7,867.35 | 14,111.43 | 6,244.08 |
| 5 | 8,944.36 | 21,130.85 | 12,186.49 | 10,297.63 | 22,008.65 | 11,711.03 |
| 6 | 8,847.49 | 14,423.17 | 5,575.68 | 9,693.48 | 15,553.08 | 5,859.60 |
| 7 | 7,719.11 | 13,704.78 | 5,985.67 | 8,696.98 | 14,467.68 | 5,770.70 |
| 8 | 10,651.72 | 19,435.48 | 8,783.76 | 12,516.95 | 19,816.08 | 7,299.13 |
| 9 | 7,426.44 | 13,634.77 | 6,208.33 | 8,751.79 | 18,685.77 | 9,933.98 |
| 均值 | 8,470.61 | 15,844.08 | 7,373.48 | 9,518.07 | 17,613.44 | 8,095.38 |

RCDP 表示 RCDP-UCB。差值由未舍入的数据计算，个别行与显示值直接相减可能相差 0.01。

### 19.1　差值的分布

策略性延迟的最小差值为 4,017.30，中位数为 6,426.79，最大差值为 12,186.49。随机延迟对应的三个数是 5,770.70、7,695.78 和 11,711.03。两组各有 10 个正差值，说明当前样本中的优势并非仅由一个极端值造成。

### 19.2　同编号比较的限制

同一编号对齐了环境参数和初始种子，但方法选择了不同的候选，后续污染与延迟也可能随所选候选而改变。这里给出描述性比较，未将这些差值解释为严格配对的因果效应，也未据此宣称统计显著。

## 20　实测截图与复核记录

图 4 是本机运行 course/verify.py 的实际输出。上部检查手算样本、两个 CSV 的摘要值及轨迹完整性，中部按方法给出终点统计，底部给出相对降幅和低于对照的次数。

![图 4　本次实验的核验窗口。退出码为 0，两个正式实验共 200,000 条记录。](course/assets/check.png)

图 4　本次实验的核验窗口。退出码为 0，两个正式实验共 200,000 条记录。

### 20.1　如何回查一条结果

以策略性延迟的 RCDP-UCB 为例。读取 fig2e.csv.gz，按方法名保留 RCDP-UCB (Ours)，再筛选第 2,000 轮。应得到 10 条记录。按 run 排序，与表 12 第二列逐行对比，再取均值得到表 10 的 8,470.61。

表 13　2026 年 12 月 17 日正式训练记录

| 归档记录 | 训练耗时 | 退出码 | 原始 CSV 的 SHA-256 前缀 |
| --- | --- | --- | --- |
| fig2e.json | 491.531 秒 | 0 | d7b5ef87f626380d |
| fig2f.json | 493.282 秒 | 0 | a6ae71634fdc0d63 |

### 20.2　核验范围

训练和核验是分开的过程。核验读取历史输出，不重新训练网络。两份归档解压后与本地原始 CSV 逐字节相同。每种方法的重复编号完整，每条轨迹均有 2,000 个有限且不下降的累计值。以上检查无法代替对实验设定是否符合理论假设的判断。

## 21　复现结论与适用边界

### 21.1　三项结论

第一，服务后特征和偏好标签提供不同的信息。真实特征到达后就能训练预测器并更新 V。只有拿到相应偏好，才将这次比较计入 W 并重估参数。二维手算例与第 362、425 行的执行顺序一致。

第二，在两组绝对值映射实验中，即便对照方法也能学习服务后特征，RCDP-UCB 仍取得最低的终点平均累计遗憾。独立短测和正式运行的早期数据都没有显示同样的排名，因此应同时报告时间跨度和观察轮次。

第三，终点排序与原论文图 2(e)、2(f) 的主要趋势相符。本文只重新运行这两个面板，既没有重跑其余映射和真实数据实验，也没有对论文图片数字化后逐点拟合。

### 21.2　论文条件与公开实现之间的差异

表 14　论文第 4–8 页、附录 D.1 与源码交叉核对

| 对照项 | 核对结果 | 对结论的影响 |
| --- | --- | --- |
| 效用尺度 | 附录 D.1 描述参数归一化，源码把两组高斯样本分别乘以 0.1 和 5.0。 | 效用和胜率受尺度影响，绝对遗憾值应按实际实现解释。 |
| 特征范围 | 假设 4.4 要求联合特征有界，当前采样未执行该假设要求的半径缩放。 | 不能把曲线当作定理成立的数值证明。 |
| 探索与曲率 | 理论上探索宽度随轮次改变，实验固定为 0.1，曲率参数固定为 0.25。 | 实验验证的是公开配置，未验证理论置信界的覆盖率。 |
| 延迟尺度 | 图注与附录存在差异。源码采用标准差 100，并对采样结果截断。 | 需保留分布参数和截断规则才能对照。 |

### 21.3　下一步可检验的问题

可在同一份实现中保持预测器、候选选择与求解器不变，仅把自适应权重替换为恒定权重，再按同一批随机种子比较早期和末轮差值。这样更有利于判断限权的独立作用。这项消融尚未执行，不能作为本次实验结论或个人创新证明。

## 参考文献与项目资料

### 原论文与实现

[1] Oh, Youngmin.  [Robust Linear Dueling Bandits with Post-serving Context under Unknown Delays and Adversarial Corruptions.](https://proceedings.mlr.press/v306/oh26a.html)  ICML 2026, Proceedings of Machine Learning Research, 306, 94256–94289. 模型与算法见 PDF 第 4–6 页，遗憾界见第 6–7 页，图 2 见第 8 页，表 D.1 见第 22 页。

[2] Oh, Youngmin.  [rcdp-public 公开参考实现。](https://github.com/youngmin0oh/rcdp-public)  主要文件为 contextual_dueling_bandit.py、experiments.py 和 main.py。课程版本保留原项目 MIT 许可和提交历史。

### 相关工作

[3] Agarwal, A., Agarwal, S., and Patil, P.  [Stochastic Dueling Bandits with Adversarial Corruption.](https://proceedings.mlr.press/v132/agarwal21a.html)  ALT 2021, PMLR 132, 217–248. 用于比较随机决斗与污染预算假设。

[4] Di, Q., He, J., and Gu, Q.  [Nearly Optimal Algorithms for Contextual Dueling Bandits from Adversarial Feedback.](https://proceedings.mlr.press/v267/di25a.html)  ICML 2025, PMLR 267, 13513–13545. 用于核查 RCDB 的反馈与估计设定。

[5] Wang, C., Ye, Z., Feng, Z., Badanidiyuru, A., and Xu, H.  [Follow-ups Also Matter: Improving Contextual Bandits via Post-serving Contexts.](https://arxiv.org/abs/2309.13896)  2023, arXiv 2309.13896. 用于核对服务后上下文的观察时点。

### 复现与开发记录

[6] 课程项目。  [文献检索 Agent 的逐轮查询与导出题录。](https://github.com/zopoburanu830-ship-it/rcdp-public/tree/main/research_agent/examples/rcdp)  trace.json 与 papers.csv，2026 年 12 月 17 日。

[7] 课程项目。  [图 2(e)、图 2(f) 的实测数据及运行元信息。](https://github.com/zopoburanu830-ship-it/rcdp-public/tree/efbb92aa8254355efa73f0413242e8ae62500573/course/data)  训练提交 2fd5448，注释提交 4fb434e，数据与核验脚本提交 efbb92a。

### 项目入口

[Fork 首页](https://github.com/zopoburanu830-ship-it/rcdp-public)　·　[课程报告](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/main/report.md)　·　[源码注释](https://github.com/zopoburanu830-ship-it/rcdp-public/commit/4fb434e7833e2d3c22fe79ab90eea746c4e8bd8a)　·　[核验脚本](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/efbb92aa8254355efa73f0413242e8ae62500573/course/verify.py)　·　[论文汇报 PPT](https://github.com/zopoburanu830-ship-it/rcdp-public/blob/main/course/RCDP-UCB-slides.pptx)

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
