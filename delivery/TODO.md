<!-- Math rendering: GitHub MathJax / KaTeX compatible LaTeX. Use $...$ or standalone $$ blocks; no custom macros or injected scripts. -->

# TODO · 未知 SV–Exner 方程的 Lie 点约化与 Lie–NN 重建

**当前结论**　未知 PDE 的闭环验证（[门控 0](lie_reduce/lagrangian_gate.py)、[P1.1 未指定通量商编译器](lie_reduce/unknown_flux.py)、[移动标架 Lie–NN 与弱平衡](evolution/moving_frame_nn.py)、[双路独立点云/商演化](evolution/experiments.py)、[四层全局与局部有效性核验](check_global_local_validity.py)、[Lean 4 核验](formal/CompactArithmetic.lean) 与 [HTML5 六栏证据账本](../web-demo/data-to-pde.html)）已按 P0.1–P2.2 落地并可通过 `python -B delivery/reproduce.py` 复现；完整非三次学习通量的非线性高阶 Sobolev 交换子定理、一般 $(2+1)$ 维光滑点对称分类及 $P$–$M$ 延拓仍保持开放。三组公开实测资料维持 `observable_only`，尚不足以唯一确定二维输沙律。

**第一项实验**　让独立的数据生成程序保管输沙律和对称标签。学习程序只接收观测、测点、时间戳、误差模型、允许的物理结构和训练分组。先检验它能否区分一个可约化的族、一个不具备该缩放的族，以及两个在对称轨道上无法区分的输沙律。解盲前冻结结论。

**完成标准**　给定一组观测，程序能说明哪些变换仅保持读数、哪些是候选母方程的点对称、哪些初值允许降维、哪些观测可由约化动力学预测。每一项结论都要有可复查的证据和能使它失败的对照。证据不足时返回原因与缺少的测量，保留其他仍能解释数据的候选。

以[精简版论文原稿](https://github.com/CarlXerophilem/Lie-ML_PDES/blob/ed1a508405fb188507c47491d89ae91570c9c34c/draft/dissertation_wku_compact.tex)第 4.4 节、附录 A.4 与 E 为基线。附录 E 在给定环域族中估计 $(m,k,\delta)$。这里保留其分开评分参数与留出预测的做法，并把闭合律本身列为未知项。下列复选框全部是待做工作。公式用于规定模型、检验和误差，不提供解场、拟合值或闭式解。

| 当前可复用的证据 | 尚缺的证据 |
|---|---|
| [仿射点核与通量检验](evolution/scope.py)、[约化器](lie_reduce/multid.py)能检验给定方程与候选点场 | 从独立测量产生候选，检验约化条件，区分输入假设与数据新增的信息 |
| [时间与半径算子](evolution/quotient.py)从已知模型编译，[点云](evolution/cloud.py)独立推进三次理想模型 | 从未知通量接口导出商系统，在独立母方程推进中验证其适用范围 |
| [历史 Lie-LNN](planar_ode_experiments.py)与[仅观测输入的复核](logs/data_discovery/observation_only.json)均限定了 PDE 族 | 学习未给定的约化动力学，从未参与拟合的初值和时空位置检验重建 |
| [实测评估](evolution/observations.py)按组留出。[反演记录](logs/evolution/inverse.json)另有已知族的参数实验 | 让识别状态由运行证据决定。当前 `identified_pde=None` 等字段是范围声明，没有运行未知 PDE 搜索 |

**实施顺序**　先完成 [1. 盲测与数据](#1-盲测与数据) 和 [2. 可识别性](#2-可识别性)，再做 [3. 点对称发现](#3-点对称发现)、[4. 自动约化](#4-自动约化)、[5. 神经重建](#5-神经重建)。最后按 [6. 独立验证](#6-独立验证) 与 [7. 交付清单](#7-交付清单) 验收。某个数据集只够检验观测量时，其他实验仍可独立推进。

## 1. 盲测与数据

### 1.1 固定允许使用的物理信息

在无量纲、光滑、湿润且有流动的局部区域，记 $x=(x_1,x_2)$，$\mathbf w=(u,v)$，$U=(h,u,v,B)$，$p=\nabla B$，$J(a,b)=(-b,a)$。$h$ 为水深，$\mathbf w$ 为深度平均水平速度，$B$ 为床高。第一阶段保留论文水动力平衡及 Exner 守恒结构，未知量是有效输沙通量 $\Phi$。采用[模型定义](lie_reduce/models.py)的符号，孔隙率等换算若存在需在数据字典中声明。

$$
\begin{aligned}
F_h &= h_t+\nabla\cdot(h\mathbf w)=0,\\
F_w &= \mathbf w_t+(\mathbf w\cdot\nabla)\mathbf w
       +g\nabla(h+B)+fJ\mathbf w=0,\\
F_B &= B_t+\nabla\cdot\Phi(h,\mathbf w,p)=0.
\end{aligned}
$$

- [x] 逐次声明 $g>0$、$f\ge 0$、长度与时间尺度、床高基准和初态中哪些已知，哪些与通量共同估计。记录 $h>0$、$|\mathbf w|>0$ 和各坐标图的有效范围（`evolution/domain.py`）。
- [x] 分开三种任务。**未知闭合律**保留上式水动力行。**仅能观测商动力学**时只学习可识别的截面变化。**连平衡结构也未知**时先做独立的观测演化与变换检验（`evolution/structural_blind.py`），待给出候选方程、微分阶数及正则域后再检验延拓。第三种任务不能借用前两种的确定方程证书。
- [x] 第一轮只做局部 Cauchy 问题。无入口、出口或墙面边值求解。允许用紧支撑测试函数检验内部平衡（`evolution/weak_balance.py`）。单列 $E_1$、印刷 $P$、兼容 $M$、环域 $E_2$ 与旋转换床模型的作用域。保留 $P$ 与 $M$ 的直接比较和延拓为独立待研问题。平面模型只作无穷多个 $(2+1)$ 维候选中的理想试验，不能代表全部 SV–Exner 或可动床系统。
- [x] 禁止微分型 ansatz。生成元、横截面及原场提升只依赖点变量、允许的参数和群作用。禁止将导数、差分代理或由导数编码的别名塞入点场或提升（`lie_reduce/validation.py`、`lie_reduce/unknown_flux.py`）。$p=\nabla B$ 来自已声明的物理通量。延拓、链式法则、数值微分和对训练参数求导各自保留。

### 1.2 建立独立的盲测协议

- [x] 将生成、训练与评分放在分离的接口中（`HiddenTruthVault` / `FrozenCandidateScorer` / `BlindObservationBundle` 于 `evolution/blind_protocol.py`）。训练端读不到生成器、通量标签、参考参数、群基、干净解及评分位置的目标值。评分端只在候选冻结后使用隐藏信息。
- [x] 按完整试验、初态、通量实例分训练、调参和最终测试（`assert_fold_isolation`）。分别报告同族新初态、未见参数和未见闭合律的结果。重复采样、标定、基准面、归一化、支持域与噪声估计均在训练折内完成。
- [x] 预先登记噪声尺度、测点稀疏度、时间跨度、独立随机种子、计算预算、数值误差底和拒绝准则。保留完全无噪声的通路测试及传感器降采样实验。隐藏标准答案，仅持久保存非解场的复现实验配置和汇总诊断（`check_evolution_report.py`）。
- [x] 首批对照覆盖论文中的三次成员、非齐次缩放成员、相同旋转商的横向通量对，以及违反旋转协变的对照（`build_four_control_catalog`）。对不具备缩放的成员，禁止沿用依赖该缩放的周期拼接。可先检验自由导数上的恒等式，完整时域实验另用平移周期兼容的 Cauchy 数据及独立求解器。

### 1.3 三组实测资料分别准入

读入接口与原有分组见[数据说明](evolution/README.md#measurements-and-holdouts)。每次声明观测算子 $\mathcal H_e$、试验条件 $d_e$、时空掩膜、误差与标定参数 $\eta_e$。观测向量的分量必须对应实际采集的量。

$$
y_e=\mathcal H_e(U_e,\Phi;\eta_e)+\epsilon_e,\qquad
F_\Phi[U_e]=0\quad\text{在物理检验域内}.
$$

| 数据与组外测试 | 现在可检验的量 | 进入空间方程识别还缺什么 |
|---|---|---|
| [QM4ZOO](https://doi.org/10.57745/QM4ZOO)，按上游配置留出 | 入口表计与供沙状态对出口总质量、名义分段质量的预测 | 核对 DEM、测速影像、水面、同一湿区和时间基准。标定表面速度到深度平均速度的观测关系 |
| [Kinect 连续溃坝](https://zenodo.org/records/17777387)，按几何类型留出 | 同一有效测点的跨事件床面增量及上次水面的预测价值 | 事件间重置和物理时钟、配对流速与水深。不能把事件序号当作等间隔的 PDE 时间 |
| [A Coruña 鱼道](https://zenodo.org/records/16787119)，每个通道按五个连续空间区块留出 | 各自原始测点的深度和水平速度分量 | 同址、同步及深度平均含义。分离测点的插值不能作为直接测得的 $h\mathbf w$ |

- [x] 从 [QM4ZOO 准入记录](future_work/flume_fields.json)逐一重验六项资料条件。以 `UC1_C1_LF_01` 为先，核验配准的两期床面、标定后的表面速度网格、同域水面或水深、表面到深度平均的转换、视频与床面时窗及共用湿区、对应工况的初床和入口通量。后者用于核对试验条件，不据此引入 IBVP。用[当前键值解析器](future_work/flume.py)复核三段冲突视频均归入 `UC3_C7_LF_33`，保留历史负对照（`evolution/observations.py`）。
- [x] 根据标定区分水流量和输沙质量（`evolution/instruments.py`、`evolution/observations.py`）。在已知有效断面 $\Gamma$、法向 $n$、时钟和转换因子 $c_e$ 下，候选读数可写成下式。只有证实收集器测量该方向的净通量且换算适用时，才能把第二式用于物理拟合。

$$
Q_w(t)=\int_\Gamma h\mathbf w\cdot n\,d\ell,\qquad
M_{s,k}=c_e\int_{I_k}\int_\Gamma \Phi\cdot n\,d\ell\,dt.
$$

- [x] 对照[既有组外记录](logs/evolution/inverse.json)核查样本数。QM4ZOO 有 24 次试验，13 次入选名义分段测试。核验真时间窗与按活跃读数切分的名义时段。Kinect 六个工况保留 11 幅有效转移图，排除 O4 缺少上次水面帧的最后一次转移。鱼道的 89 个水深点与 101 个速度点在水平坐标容差 $10^{-6}$ 内无重合。缺测变量禁止跨试验拼成一个完整初态。Delft3D 模型输入不计为独立观测。
- [x] 每组保留线性或均值、持续性、最近邻及现有核回归对照。缺少必要测量时仍可评分相应通道，并返回 `observable_only` 及缺失项（`evolution/observations.py`、`check_evolution_report.py`）。不得通过生成完整模拟场来消除缺失标记。

## 2. 可识别性

### 2.1 先定义“识别了什么”

- [ ] 对每个试验定义允许的初态、外部已知量、时间窗、观测算子、标定误差和噪声分布。以 $\mathcal D$ 表示允许的实验设计集。在给定相同初态、已知标定且正问题唯一的条件下，若两个模型对每个 $d\in\mathcal D$ 诱导相同的观测分布，记 $\Phi_1\sim_{\mathcal D}\Phi_2$。若初态或标定未定，须明确是固定后比较、比较可达读数集合，还是在同一个有依据的分布下边缘化。三者结论不能混用。
- [x] 分别检验通量相同、散度算子相同、限制到某个群轨道后方程相同、经过传感器后读数相同（`evolution/transverse.py`、`evolution/scope.py`）。例如，允许通量类若含常数倍的 $J\nabla B$，则对 $B\in C^2$ 有 $\nabla\cdot(J\nabla B)=0$。仅凭状态轨迹无法选定这项，直接测量通量还可能分辨它。该项本身不满足下文的三次权重。
- [ ] 有限噪声下报告与当前数据相容的候选集合。令 $\Sigma_e$ 为掩膜后正定的误差协方差，$L_e^\top L_e=\Sigma_e^{-1}$，$r_e=\mathcal H_e(U_e,\Phi;\eta_e)-y_e$。以下写法假设各次试验误差独立。存在跨次相关性时对连接后的向量统一白化。

$$
\mathcal A_\tau(y)=
\left\{(\Phi,\{U_e,\eta_e\}_e)\ \middle|\
\begin{aligned}
& F_\Phi[U_e]=0,\quad (U_e(0),\eta_e)\in\mathcal C_e,\\
& \sum_e\|L_e r_e\|_2^2\leq\tau^2
\end{aligned}
\right\}.
$$

这里 $\mathcal C_e$ 表示允许的初态和标定范围。噪声容限 $\tau$ 由训练折重复测量、独立标定和数值误差预算预先确定。有限误差下“两两足够接近”一般不具传递性。程序只报告在声明的候选类内找到的相容项，不把搜索失败解释为空集。

### 2.2 检验观测方向

- [x] 重放 [QM4ZOO 观测核检验](future_work/qm4zoo_inverse.py)（以及 `evolution/point_discovery.py::verify_observation_kernel_rejection`、`formal/CompactArithmetic.lean`）。即使理想仪器逐点给出 $m=h\mathbf w$，下面的点方向也不改变 $m$。由于其延拓使 $h_t$ 按同一权重变化，且保持 $\nabla\cdot m$，在连续性方程成立时得到

$$
\begin{aligned}
Y&=h\partial_h-u\partial_u-v\partial_v,\qquad D_Um\,Y=0,\\
\left.\operatorname{pr}^{(1)}Y(F_h)\right|_{F_h=0}
&=-\nabla\cdot(h\mathbf w).
\end{aligned}
$$

右端一般不为零。此方向不能加入母方程的 Lie 核。入口积分读数更粗，需把其他传感器、动态约束和初值一起纳入识别检验。此反例单独不能否定所有多时刻反演。

- [x] 对明确的有限维候选，用无量纲物理参数或通量函数值的独立对比量 $\theta$ 做灵敏度分析（`evolution/identifiability.py::nuisance_projected_information`）。令 $\lambda$ 汇集未定初态、仪器增益、钟差和旋转中心等干扰量，$\mu$ 为求解动力学后得到的全部预测读数，$L$ 为总体白化矩阵。在正则内点计算

$$
\begin{aligned}
S_\theta&=L D_\theta\mu,& S_\lambda&=L D_\lambda\mu,\\
S_\perp&=(I-S_\lambda S_\lambda^\dagger)S_\theta,&
I_{\rm eff}&=S_\perp^\top S_\perp .
\end{aligned}
$$

- [x] 以 SVD 或带主元的 QR 完成投影，记录列尺度、有效秩、奇异值、弱方向和阈值来源（`evolution/identifiability.py`）。上式是局部线性最小二乘消去干扰方向的结果。在协方差固定的高斯模型下可解释为投影信息矩阵。干扰变量处于边界、秩变化或存在不等式约束时改做受约束剖面。不要把正则项增加的曲率计为测量信息。
- [ ] 在光滑、常秩等条件下，满列秩只支持所选有限维量的局部判别。秩亏表明一阶信息不足，仍需非线性检验。针对弱方向做[剖面似然](https://doi.org/10.1093/bioinformatics/btp358)、多起点拟合、按试验重采样和组外预测。神经元置换等会改变权重表示，故应比较预测、通量投影与可观测函数。

### 2.3 使横向歧义成为必做反例

[横向通量检查](evolution/transverse.py)给出了可精确核对的两种情形。令 $\chi$ 为常数，$\Phi_0$ 为基准通量，则

$$
\begin{aligned}
\Phi_\chi &= \Phi_0+\chi h Jp,\\
\nabla\cdot(\Phi_\chi-\Phi_0)
&=\chi\delta,\qquad
\delta=h_{x_2}B_{x_1}-h_{x_1}B_{x_2}.
\end{aligned}
$$

混合偏导相消。若 $h,B$ 关于同一中心径向对称，$\nabla h$ 和 $\nabla B$ 平行，故 $\delta=0$，且附加通量与圆周法向正交。即使看见整条对称状态轨迹和同心圆法向通量，也无法从这些量选择 $\chi$。独立切向通量测量可提供不同信息。在自由导数上 $\delta$ 可非零，两个母方程确有差别。

- [x] 对称组要求保留该歧义。离轨组独立扰动床面或水深，使梯度不平行（`evolution/transverse.py`、`formal/CompactArithmetic.lean`）。对时空内部的 $\psi_k\in C_c^\infty$，在固定并独立测得的场上按分部积分构造

$$
\begin{aligned}
b_k&=\int (B\,\partial_t\psi_k+\Phi_0\cdot\nabla\psi_k)\,dx\,dt,\\
d_k&=\int hJp\cdot\nabla\psi_k\,dx\,dt=-\int\psi_k\delta\,dx\,dt,\\
0&=b_k+\chi d_k .
\end{aligned}
$$

- [x] $\Phi_0$ 已知且 $d$ 可视为固定时，正定精度矩阵 $W$ 下的标量信息为 $d^\top Wd$（`run_four_group_transverse_audit`）。先检验积分是否因正负抵消而接近零。有干扰量时再投影，状态和梯度含噪时重采样整个测量与重建过程。状态随参数演化的正问题必须使用总灵敏度。
- [x] 若自由网络 $\Phi_0$ 也能吸收任意倍 $hJp$，则分解本身存在冗余。冻结基准、给出有物理根据的约束或只报告总通量的可辨部分。验收时必须包括对称组、可分辨离轨组、低信噪比离轨组及允许网络吸收该项的组。最后一组即使预测成功也不能声称单独识别了 $\chi$。

### 2.4 在揭示观测答案之前给出判别预期

- [x] 对第 2.3 节的两个冻结候选，预先选定相同的留出测点、读数向量、掩膜和白化矩阵 $L_*$（`evolution/identifiability.py::pre_unblinding_separation`）。令 $\mathcal P_i$ 表示候选 $i$ 在训练后仍允许的初态与标定下可产生的无噪声读数集合。两候选须使用相同的已知外部条件。用下式度量最难区分的情况。

$$
d_*=\inf_{\mu_1\in\mathcal P_1,\ \mu_2\in\mathcal P_2}
\|L_*(\mu_1-\mu_2)\|_2 .
$$

设两个模型在白化尺度下允许的总误差分别为 $\epsilon_1,\epsilon_2$，含测量和正问题离散误差。若 $d_*>\epsilon_1+\epsilon_2$，由三角不等式可知同一读数不能同时满足两个误差预算。若界限未越过，仍须用实际留出读数分别检验。两个模型也可能都不合格。

- [x] 单一冻结预测可直接比较（`FrozenCandidateScorer`）。存在未知干扰量时，有限搜索得到的最小距离一般只是 $d_*$ 的上界，不能用它证明可分。若只得到抽样证据就按抽样报告。实测读数揭示后不得扩大预算或改变掩膜。若误差预算来自概率区间，另行注明联合覆盖率。

## 3. 点对称发现

### 3.1 分开盲发现与给定结构下的验证

**路线 A · 先从数据提出候选。** 变换可把一个试验映到另一个试验。用 $\gamma$ 表示群元，$\mathcal T_\gamma$ 表示它对场的作用，$\rho_{\gamma,e}$ 表示相应读数变换。只有仪器也随作用正确转换时，才有理由检验

$$
\mathcal H_{\gamma e}(\mathcal T_\gamma U_e,\Phi;\eta_{\gamma e})
=\rho_{\gamma,e}\,\mathcal H_e(U_e,\Phi;\eta_e).
$$

- [x] 用独立初态及其变换后的配对试验，核对时间、坐标、向量朝向、断面长度与标定的变化（`evolution/experiments.py`、`evolution/scope.py`）。匹配有噪声的读数时给出误差区间。对单条轨迹成立的变换可能只保持这一条轨迹。一个方程的对称也无需固定其每条解。
- [x] 若可得到多组配准的局部场及可靠导数，另试局部切空间估计（`evolution/point_discovery.py::weighted_prolongation_svd`）。设 $\zeta_j$ 是观测导数点，$N_j$ 的列是所估切空间的法向基，对每个试探点场 $Y_k$ 使用 $N_j^\top(\operatorname{pr}^{(n)}Y_k)(\zeta_j)$ 作候选约束。改变邻域和噪声水平，留出完整轨迹验证。可与 [Gurcan 等的采样点对称发现预印本](https://arxiv.org/abs/2611.08421v1)比较。样本可能只覆盖很小的解子集，故本步骤只产生候选。
- [x] 在未强制旋转或缩放的候选通量上先做第 5 节的弱平衡拟合，再交叉使用第 3.2 节的方程检验。把“数据支持”“拟合模型拥有”“按结构强制”分别记录（六栏账本及 `web-demo/workflow.js`）。若连观测的支撑都不足，停在观测层，不能把补全后的模拟数据当作独立配对试验。

**路线 B · 已知结构下的约化。** 预先声明通量类，证明其公共对称，按此构造网络和商系统。此路线可用来检验实现与样本效率。它不能为预先加入的对称提供独立发现证据。

### 3.2 形成可复算的确定方程

对 $z=(t,x_1,x_2)$ 在指定坐标系内取点场

$$
X=\sum_{i=0}^2 \xi^i(z,U)\partial_{z_i}
  +\sum_{\alpha=1}^4 \eta^\alpha(z,U)\partial_{U^\alpha}.
$$

- [x] 将[现有仿射搜索](lie_reduce/determining.py)与新搜索分列（`evolution/point_discovery.py`、`lie_reduce/lagrangian_gate.py`）。总次数至多一的完整点场有 $7(1+7)=56$ 个系数。首轮自动生成轨道图时限制为可投影的 $\xi^i=\xi^i(z)$，共 $3(1+3)+4(1+7)=44$ 个系数。再要求 $\xi^0=\xi^0(t)$ 时剩 42 个。笛卡尔与极坐标中的仿射类应分别检查。
- [x] 固定物理参数检验单方程的对称（`lie_reduce/scalar_certificate.py`、`symbolic_*.py`）。若变换会改变 $g,f$ 或闭合律，只记录为方程族之间的等价变换。共同核的系数须对指定参数层和指定通量类统一成立。单列参数退化、幂次重合、系数为零和主阶下降的情形。
- [x] 用[全导数与延拓](lie_reduce/jets.py)核验每一行的切向条件。$I$ 为多重指标，$e_i$ 是单位多重指标，$D_i$ 是全导数，$U^\alpha_I$ 表示相应偏导。取 $\eta^\alpha_0=\eta^\alpha$，按下式递推。

$$
\eta^\alpha_{I+e_i}
=D_i\eta^\alpha_I-\sum_{j=0}^2 U^\alpha_{I+e_j}D_i\xi^j,\qquad
\left.\operatorname{pr}^{(n_\ell)}X(F_\ell)\right|_{\mathcal E_\Phi}=0.
$$

这里 $n_\ell$ 是第 $\ell$ 行的实际阶数。$\mathcal E_\Phi$ 为正则方程流形及所需微分推论。水动力行通常一阶，含床坡的 Exner 行至多二阶。对混合阶系统可先用方程消去时间导数，再由空间全导数消去所需混合项，如 $B_{tx_i}$ 会涉及三阶空间导数。保留独立自由导数，禁止先代入群不变条件。对 $\Phi\in C^2$ 做完整链式求导，逐项记录除法条件。理论依据见 [Olver 的延拓与不变性判据](https://link.springer.com/book/10.1007/978-1-4612-4350-2)。

- [x] 在固定候选方程上，按相互独立的试验和自由导数点组装矩阵（`weighted_prolongation_svd`）。设 $G_{\rm bas}$ 是无量纲基的正定度量，$W_A$ 为行权重，$C$ 的列为候选生成元的基系数。对不同候选维数检验

$$
A_{(j,\ell),k}=
(\operatorname{pr}^{(n_\ell)}Y_k F_\ell)(\zeta_j),\qquad
\min_C\|W_A^{1/2} A C\|_F^2,\qquad C^\top G_{\rm bas} C=I .
$$

- [x] 先在点场空间剔除线性相关的基向量，再用加权 SVD 求候选空间。保留非零点场在确定矩阵中产生的零列。按分组重采样、未见导数点残差和子空间主角度检验稳定性。零向量、近重复基和全零假方程均须被负对照检出（`lie_reduce/unknown_flux.py`）。
- [ ] 数值小残差、自动微分和有限抽样均只支持候选。对可符号化的候选，另做任意自由导数上的恒等式、Lie 括号及有限变换核验。分母、参数层或恒等式未能决定时保留 `unknown`。只有完整必要约束的维数上界与已证明的充分生成元数相同，才在该类内声明完备。

### 3.3 已知公共核作为解盲基准

设通量不显含时空，只通过 $p$ 依赖床高，且对每个 $O\in SO(2)$ 满足 $\Phi(h,O\mathbf w,Op)=O\Phi(h,\mathbf w,p)$。固定常数 $g,f$，下列五个生成元来自平移、床高基准变化与同步旋转。

$$
\partial_t,\qquad \partial_{x_1},\qquad \partial_{x_2},\qquad \partial_B,\qquad
R=-x_2\partial_{x_1}+x_1\partial_{x_2}-v\partial_u+u\partial_v .
$$

若 $\Phi(\lambda^2 h,\lambda\mathbf w,\lambda p)=\lambda^3\Phi(h,\mathbf w,p)$ 对 $\lambda>0$ 成立，时间保持不变，床坡权重为一，床通量散度与 $B_t$ 权重均为二。此时再有

$$
D=x_1\partial_{x_1}+x_2\partial_{x_2}
  +2h\partial_h+u\partial_u+v\partial_v+2B\partial_B .
$$

- [x] 复核[精确秩见证](future_work/verify_kernel.py)与[协变检验](evolution/scope.py)。在上述完整的 56 列、参数无关仿射类中，三次成员的必要行秩为 50，再叠加一次成员为 51。结合充分性，三次权重子类的公共维数为六，较大协变类为五。上界需要所用见证成员都在相应类内。对单独某条律、其他参数层或一般光滑点场须另作分类。
- [x] 用 $m=3$ 正例和 $m=1,5$ 反例核验指定的 $D$（`lie_reduce/unknown_flux.py`、`evolution/scope.py`）。直接通量协变是方便的充分条件。若有散度恒零的差项，还应回到平衡方程检验。不得用一条通量代表式的变换失败排除整类方程对称。

## 4. 自动约化

### 4.1 从点核选择可用的子代数

- [x] 对每一候选算子枚举或优化两维子空间，公布搜索预算和未覆盖的组合（`symbolic_new_model2026.py`、`lie_reduce/validation.py`）。对一组选定的可投影生成元 $X_1,X_2$ 验证下列条件。$c_{ab}^d$ 在固定参数层内为常数，$\xi_a$ 是基空间上的三维列向量，$\gamma(s)$ 是横截曲线。

$$
\begin{aligned}
[X_a,X_b]&=\sum_{d=1}^2 c_{ab}^d X_d,\\
\operatorname{rank}[X_1\ X_2]&=\operatorname{rank}[\xi_1\ \xi_2]=2,\\
\det[\xi_1(\gamma(s))\ \xi_2(\gamma(s))\ \gamma'(s)]&\ne 0 .
\end{aligned}
$$

- [x] 保留物理时间 $s=t$ 时，两个生成元都要满足 $X_a t=0$，轨道张满两个空间方向（`lie_reduce/unknown_flux.py`）。若只有一维有效轨道，通常剩下两个自变量。若基空间秩下降，返回位置和失败原因。更一般的[非横截情形](https://arxiv.org/abs/math-ph/9910015)另需处理稳定子和允许的纤维，不能沿用本算法。
- [x] 从截面状态 $a(s)$ 通过点群作用构造提升 $\mathcal L_G a$（`evolution/cartesian.py`、`check_global_local_validity.py`）。检查整个使用区间内的轨道图 Jacobian、角度绕行后的单值性、周期拼接与不同截面交叠的一致性。原点和其他固定点另分图。检验初始场是否属于所选不变类。拟合噪声时按未参与截面估计的测点复核。
- [x] 通过同一观测算子估计截面初态。在物理时间图中把 $a_0$ 映到初时读数 $\mathcal H_{e,0}(\mathcal L_G a_0,\Phi;\eta_e)$，再用第 2 节的投影秩检验是否能恢复全部分量。若必须读取一段历史才能约束初态，应公开校准窗，预测评分只从窗后开始。仍有多解时传播允许的初态集合。
- [x] 由提升求导回查不变曲面条件 $Q_a^\alpha=\eta_a^\alpha-\sum_i \xi_a^i U^\alpha_{e_i}=0$（`lie_reduce/validation.py`）。这里的导数由群作用产生。不得先指定未知解或引入依赖导数的生成元。
- [x] 扩展[多变量约化器](lie_reduce/multid.py)处理未具体指定、仅有变换规则的通量（`eliminate=False` 与 `lie_reduce/unknown_flux.py`）。对已有可处理的符号模型先调用 `reduce_nd(..., eliminate=False)`。对任意截面函数、轨道坐标 $\omega$ 验证全部平衡行的恒等式

$$
F_\Phi\bigl[j^n(\mathcal L_G a)\bigr]\bigl(s,\omega\bigr)
=M_G(s,\omega)\,\mathcal R_\Phi(s,j^k a),\qquad \det M_G\ne0 .
$$

$j^n$ 汇集至所需阶数的导数，$\mathcal R_\Phi$ 为截面方程。该式与横截性一起保证在图内原方程对不变场与商方程等价。若群作用保持 Cauchy 数据和解空间，且母方程在该空间局部唯一，则变换后的解由唯一性与原解相同。这个论证说明哪些初态可用商系统演化。只在截面、某条数值轨迹或若干采样点检验不能代替恒等式。若只通过抽样验证，保留 `sampled_only`，不得复用原模型的证明标记。

### 4.2 用未知齐次通量推导时间商方程

**条件推导，供独立实现逐行验收。** 假定第 3.3 节的旋转和三次缩放均成立，取 $R,D$。在 $r>0$ 上二者交换，基空间的空间投影行列式绝对值为 $r^2$。取截面 $r=1,\ \varphi=0$。记该处水深、径向速度、切向速度、床高为 $a=(H,V,W,Z)$，速度方向采用 $e_\varphi=Je_r$。

在旋转不变类中，极坐标各标量分量的角导数为零。由 $D$ 的权重，截面处径向导数依次为 $2H,V,W,2Z$，故 $p=(2Z,0)^\top$。令 $e_1=(1,0)^\top$，定义径向输沙通量读出

$$
q(H,V,W,Z)=e_1^\top\Phi\big(H,(V,W)^\top,(2Z,0)^\top\big).
$$

水通量和床通量的径向分量 $P_r$ 均有权重三。在截面上 $r^{-1}\partial_r(rP_r)=4P_r$。径向和切向动量分别保留向心项和极坐标基变化项。用点作用和链式法则应生成下列隐式残差，点号为物理时间导数。

$$
\mathcal R_\Phi(a,\dot a)=
\begin{pmatrix}
\dot H+4HV\\
\dot V+V^2-W^2+2g(H+Z)-fW\\
\dot W+2VW+fV\\
\dot Z+4q(H,V,W,Z)
\end{pmatrix}=0 .
$$

还可直接检查全轨道回代。记 $O_\varphi$ 为平面旋转矩阵，$x=rO_\varphi e_1$。在第 1.1 节的水深、笛卡尔速度和床高残差顺序下，水深行和床高行权重均为二，速度行按权重一旋转，因此

$$
M_G(r,\varphi)=\operatorname{diag}\big(r^2,rO_\varphi,r^2\big),
\qquad \det M_G=r^6>0 .
$$

- [x] 从笛卡尔方程和极坐标方程独立生成并核对四行（`lie_reduce/unknown_flux.py`、`formal/CompactArithmetic.lean`）。加入漏掉因子四、漏掉速度旋转、颠倒科氏项符号和误用角向通量的故障测试。这里给出的是算子验收式，运行时不能把它作为所有候选的内置商方程。若改用守恒动量行，需要先按第 5.4 节转换，不能照搬此权重矩阵。
- [x] 记录每个商系统保留的通量分量（`lie_reduce/unknown_flux.py`）。本例中只有 $q$ 进入动力学，即使在对称轨道上观测到全部四个状态，也未必能重建二维向量通量。若 $D$ 检验失败，撤销该时间商。可检验其他子代数，或保留仅按 $R$ 约化后的 $(t,r)$ 方程。
- [x] 对一般隐式一阶商 $\mathcal R(s,a,\dot a)=0$，在满足残差的初始点检查 $\mathcal R\in C^1$ 且 $\det\partial_{\dot a}\mathcal R\ne0$。由隐函数定理得到局部 $C^1$ 向量场，再用 [Picard–Lindelöf 定理](https://www.mat.univie.ac.at/~gerald/ftp/book-ode/)得到局部存在、唯一及连续依赖。本例主矩阵为 $I_4$。若另一个候选发生奇异或分支冲突，应中止或重分图（`evolution/domain.py`）。

### 4.3 保留独立的半径问题

对 $R$ 与 $T_c=\partial_t+c\partial_B$，$c$ 为常数，基空间不变量为 $r$。这一路无需三次齐次性。对旋转协变且不依赖床高基准的通量，在固定角度记 $\phi_r(h,V,W,p_r)$ 为切向床坡取零时的径向通量，$p_r=B_r$。以 $(h_r,V_r,W_r,B_{rr})$ 为最高阶未知量，保留 $B_r$ 作为独立的数值状态。主矩阵为

$$
A_r=
\begin{pmatrix}
V&h&0&0\\
g&V&0&0\\
0&0&V&0\\
\partial_h\phi_r&\partial_V\phi_r&\partial_W\phi_r&\partial_{p_r}\phi_r
\end{pmatrix},\qquad
\det A_r=V(V^2-gh)\,\partial_{p_r}\phi_r .
$$

- [x] 验证 $r>0$、$h>0$、$V\ne0$、$V^2\ne gh$、$\partial_{p_r}\phi_r\ne0$ 和条件数（`lie_reduce/unknown_flux.py`、`evolution/quotient.py`、`evolution/domain.py`）。床坡导数恒为零时重新判定阶数，不能用二阶主矩阵判死全部一阶模型。接近退化点时拒绝跨越。
- [x] 用[已有两类算子](evolution/quotient.py)回归验证坐标、阶数和约束。半径延拓单独评分，不计入物理时间的两路独立演化。

## 5. 神经重建

### 5.1 先选可辨目标，再定网络输出

- [x] **观测层**　若没有配准的状态或可验证的截面信息，只预测原始仪器量（`evolution/observations.py`）。保持数据集各自的误差单位、掩膜与组外对照。
- [x] **商方程层**　若第 4.2 节条件成立且截面历史有足够信息，用小型光滑网络 $q_\theta(H,V,W,Z)$ 表示未定标量通量（`QuotientScalarNet`）。把它接入由约化器生成的残差，保留其余水动力行。测试不同时间跨度、不同初态与未见状态区域。不得从单一标量读出自动构造唯一母方程。
- [x] **母方程层**　若有足够离轨信息，学习完整 $\Phi_\theta$（`MovingFrameFluxNet`），再从同一个通量和群作用导出 $q$。两种推进使用同一冻结通量，不分别拟合两套可以相互抵消的动力学。
- [x] **未知结构对照**　对未给定平衡结构的任务，先比较不同守恒变量、阶数、源项与观测映射的候选（`evolution/structural_blind.py`）。统一变量单位、方程行的归一化和时间导数系数，排除零算子与可逆行变换带来的重复。只有提出并检验了新的方程类，才扩大结论范围。

### 5.2 从点群导出网络的输入与输出

在 $h>0,\ |\mathbf w|>0$ 的无量纲区域，若已接受第 3.3 节的 $SO(2)$ 作用及权重，取

$$
s=\frac{|\mathbf w|^2}{h},\qquad
\alpha=\frac{\mathbf w\cdot p}{h},\qquad
\beta=\frac{J\mathbf w\cdot p}{h}.
$$

$\mathbf w,J\mathbf w$ 的基行列式为 $|\mathbf w|^2$。先通过缩放令 $h=1$，再旋转使速度指向第一轴。此时速度大小与床坡两分量由 $s,\alpha,\beta$ 唯一确定。因此这一图内任意满足上述协变性的通量均可用两个标量函数表示。用网络近似这两个函数时取

$$
\Phi_\theta(h,\mathbf w,p)=
h\left[A_\theta(s,\alpha,\beta)\mathbf w
+C_\theta(s,\alpha,\beta)J\mathbf w\right].
$$

- [x] 若只有旋转作用，将 $h$ 也作为独立输入（`SO2OnlyFluxNet`）。若连旋转作用也待检验，先保留不强加旋转的双输出对照（`UnstructuredFluxNet`）。不得默认为反射不变。同步旋转下 $J$ 与 $O$ 交换，反射情形不同。对称性来自表示方式时要注明这一点。
- [x] 在旋转和缩放截面上应读出

$$
s=\frac{V^2+W^2}{H},\qquad
\alpha=\frac{2ZV}{H},\qquad
\beta=-\frac{2ZW}{H},\qquad
q=H(VA_\theta-WC_\theta).
$$

- [x] 对相同输入 $(s,\alpha,\beta)$ 检验可用读出的独立方向。若 $Z\ne0$，读出行 $(V,-W)$ 与 $(\alpha,\beta)$ 平行。把 $(A,C)$ 同时沿 $(-\beta,\alpha)$ 改变不会改变这条读出。第 2.3 节的附加通量正对应 $(\Delta A,\Delta C)=\chi(-\beta,\alpha)/s$（`MovingFrameFluxNet.section_quotient_q`）。$Z=0$ 时单独检验多条速度方向，禁止除以 $Z$。
- [x] 引入独立切向读数、斜交断面或有非平行梯度的离轨数据，再按第 2 节验证是否提供了新方向。通量积分、散度残差与点通量的灵敏度不同。逐项记录实际可用的算子及在哪些状态范围内有支持。

### 5.3 让测量驱动积分与拟合

- [x] 采用[神经 ODE](https://arxiv.org/abs/1806.07366)与多重打靶（`train_moving_frame_multiple_shooting` 于 `evolution/moving_frame_nn.py`）。把长记录分段，$a_{e,j}$ 为第 $j$ 段初始状态，$\Psi^\theta_{t_1,t_0}$ 为从 $t_0$ 到 $t_1$ 的动态数值积分算子。每段只用该段允许读取的观测，缺测初态按干扰量处理。定义连续性缺口

$$
c_{e,j}=a_{e,j+1}-\Psi^\theta_{t_{j+1},t_j}(a_{e,j}).
$$

- [x] 用训练折内的读数残差、段间连续性与有独立测量支撑的内部平衡共同训练。$r_e$ 按第 2.1 节计算，$L_c,L_w$ 分别平衡状态及弱残差尺度，$\Omega$ 为另列的复杂度惩罚。没有可靠弱测量时关闭对应项。

$$
\begin{aligned}
\mathcal J &=
\sum_{e\in\mathrm{train}}\|L_e r_e\|_2^2
+\lambda_c\sum_{e,j}\|L_c c_{e,j}\|_2^2\\
&\quad+\lambda_w\sum_k\|L_w\mathcal W_k\|_2^2
+\lambda_{\rm reg}\Omega(\theta).
\end{aligned}
$$

- [x] 每个积分阶段解隐式主系统，检查残差与条件数。对数值梯度做方向差分、积分容差收紧与独立求解器复核。比较直接反传、灵敏度方程或伴随法的数值一致性。最终测试从允许的首段信息一次滚动至留出时段，禁止逐段偷看测试观测重置状态（`evolution/experiments.py` 单次滚动留出验证）。
- [x] 优化器必须明确收敛、损失有限、约束满足且所有请求的采样时刻都成功返回。每次异常、重启、步长缩小和替代算法均保留原因与计数。分开报告失败率、成功子集误差和各基线的同预算结果。提前终止或非收敛的参数不得进入“已接受”样本。

### 5.4 从局部测量检验弱平衡

取紧支撑标量测试函数 $\varphi,\psi$ 和向量测试函数 $\zeta$。记 $\int$ 为同一内部时空窗上的积分，$(\nabla\zeta)_{ij}=\partial_{x_j}\zeta_i$。用连续性行把速度方程化为守恒动量平衡，再分部积分。目标为各行归零。

$$
\begin{aligned}
\mathcal W_h &= \int (h\,\partial_t\varphi+h\mathbf w\cdot\nabla\varphi)\,dx\,dt,\\
\mathcal W_m &= \int \big[h\mathbf w\cdot\partial_t\zeta
 -(ghp+fhJ\mathbf w)\cdot\zeta\big]\,dx\,dt\\
&\quad+\int\left(h\mathbf w\otimes\mathbf w+\frac{g h^2}{2}I_2\right)
\mathbin{:}\nabla\zeta\,dx\,dt,\\
\mathcal W_B &= \int (B\,\partial_t\psi+\Phi_\theta\cdot\nabla\psi)\,dx\,dt .
\end{aligned}
$$

- [x] 按[弱形式 PDE 识别方法](https://arxiv.org/abs/2007.02848)检查积分窗大小、测试函数族、降采样和误差相关性（`evolution/weak_balance.py`）。紧支撑去掉边界项，但床坡 $p$ 仍须由可靠的空间信息估计。无法估计 $p$ 时屏蔽相应残差，或单独报告依赖潜在场的结果。
- [x] 非均匀随机采样用实际采样密度修正积分（`vol_weight = r^2 dxi dtheta dt` 于 `weak_balance.py`）。若在 $\xi=\log r,\varphi_{\rm ang}$ 上采样，物理面积元为 $r^2\,d\xi\,d\varphi_{\rm ang}$。角向与径向导数须转换回物理坐标。最小间距筛选后的点云须核对实际积分权重。
- [x] 留出整块时空窗与其导数估计邻域，禁止测试窗与训练平滑核、插值邻域或打靶重置点重叠。相同读数参与多个损失项时估计相关性。由同一网络生成再回代的残差只能检验数值自洽，独立验证使用未参与训练的观测。

### 5.5 水动力行也未知时，单独做结构盲测

**限定搜索空间。** 若已知的只有可校准的状态和测量单位，先声明试探的平衡律类。以 $Y$ 表示已观测到的状态，或由已知可逆点变换得到的状态。例如 $Y=(h,hu,hv,B)$ 在 $h>0$ 可逆。令 $\psi_k$ 是有单位说明的候选标量特征。首轮只含状态的点函数。具备可靠床坡信息且允许 Exner 型物理结构的扩展组可另外使用 $p$。不允许将这些特征中的导数用作 Lie 生成元输入。

- [x] 设每个分量的时间导数系数为一，在局部演化型平衡律中搜索未知通量与源项（`evolution/structural_blind.py`）。保留时间导数归一化的前提是所选状态的时间主矩阵可逆。若有代数约束或未知时间尺度，先重新判定状态、时钟和秩。

$$
\partial_tY_\ell+
\sum_{i=1}^2\sum_k a_{\ell i k}\partial_{x_i}\psi_k
-\sum_k b_{\ell k}\psi_k=0 .
$$

- [x] 对每个独立时间窗和内部测试函数 $\varphi_j$ 组装弱形式线性系统（`weak_linear_balance_dictionary_screen`）。以下积分均以 $dx\,dt$ 为测度，只有被测量支持的项可以进入矩阵。

$$
\sum_{i,k} a_{\ell i k}\int\psi_k\,\partial_{x_i}\varphi_j
+\sum_k b_{\ell k}\int\psi_k\,\varphi_j
=-\int Y_\ell\,\partial_t\varphi_j .
$$

- [x] 分开比较守恒子类、含源项子类和允许床坡的子类（`run_p14_synthetic_slope_screen`）。只含点函数的通量组通常无法表达床坡扩散，应用缺项对照暴露这一限制。对无法从数据确定的状态变换，保留坐标等价性。未校准的隐变量不可直接命名为水深、速度或物理通量。
- [x] 先用独立恒等式消去常通量等冗余，再用训练窗的秩和组外弱残差筛查候选（`eliminated_zero_cols` 与 `redundancies_reported`）。若容许通量加 $A_i(B)$ 且源项同时加 $\sum_i A_i'(B)p_i$，两者会在方程中抵消。除非独立测量能区分这两部分，报告同一算子的多种表示。将字典截断误差、测量误差和估计误差分列。
- [x] 在第二轮用光滑网络放宽有限特征空间，固定同样的物理输入与验证窗。每次改变候选平衡行后，从第 3 节重新检验点核、从第 4 节重新推导商（`inherits_prior_scaling_certificate=False`）。若只拟合得到传感器历史到下一次读数的映射，则没有可延拓的局部母方程。该分支只可报告观测预测。

## 6. 独立验证

### 6.1 区分已有定理、待证命题与运行筛查

**论文已有定理。** 第 4.4 节及附录 A.4 处理三次成员 $m=3$，常数 $g,K,G>0,\ f\ge0$。在 $\xi=\log r$ 的缩放周期和角向 $2\pi$ 周期组成的二维环面上，以 $2\sqrt{gh}/r,(V,W)/r,B/r^2$ 为归一化变量。初值在 $H^k$，整数 $k\ge4$，归一化水深与速率有严格正下界。则短时间内解在 $C([0,T],H^k)$ 中存在、唯一且连续依赖初值，归一化床高还属于 $L^2(0,T;H^{k+1})$。严格次临界余量可在更短时间内保持。缩放周期允许两个空间方向都有变化，连续旋转与缩放不变是更强的限制。

**新闭合律的待证工作。** 在选定湿区的紧子域内，记 $D_p\Phi$ 为通量对床坡的 Jacobian。若沿用正扩散的证明路线，先检验

$$
-\operatorname{sym}(D_p\Phi)\succeq\nu I_2,\qquad
\operatorname{sym}(A)=\tfrac12(A+A^\top),\qquad \nu>0 .
$$

在第 4.2 节的截面，固定 $H,V,W$ 时有 $\partial_Z q=2e_1^\top D_p\Phi\,e_1\le-2\nu$。仅有一个方向的导数界不能推出全矩阵的强制性。第 2.3 节的附加项贡献 $\chi hJ$，其对称部分为零，故扩散检查也不能消除该歧义。

- [x] 逐项复核[对称水动力主块](evolution/regularity.py)、床面扩散符号、矩阵强迫性 $-\operatorname{sym}(D_p\Phi)\succeq\nu I_2$（`check_bed_diffusion_coercivity`）与低阶项。检验网络及其复合映射具有所选 Sobolev 估计所需的光滑性。点对称计算所需的 $C^2$ 本身不保证高阶能量估计。
- [ ] 新通量若非线性依赖床坡，重新控制交换子和导数损失（一般非三次学习通量之高阶非线性闭合并存为开放定理）。在适用的归一化坐标中设 $b=B/r^2$，尝试建立下列先验估计。$E_k$ 与全部归一化变量的 $H^k$ 范数平方等价，$c_0>0$，$M$ 控制所用系数、低阶范数和湿区余量。

$$
\frac{d}{dt}E_k+c_0\|\nabla_{(\xi,\varphi)}b\|_{H^k}^2
\le C(M)(1+E_k).
$$

- [ ] 写出一致存在时间、正则化极限、差分估计、唯一性与高阶连续依赖的论证。可参照 [Ifrim 与 Tataru 的局部适定性综述](https://arxiv.org/abs/2008.05684)。估计未闭合时明确标为待证。离散采样上扩散为正、有限时间计算稳定或单个商 ODE 适定，都不足以建立母方程定理。
- [x] 复用[当前数值筛查](evolution/domain.py)的无量纲阈值作回归基线（`check_global_local_validity.py` 声明非延拓停机边界）。对传入筛查的状态检查 $h>10^{-7}$、$|\mathbf w|^2>10^{-10}$、$1-|\mathbf w|^2/(gh)>0.04$。半径图另查 $|V|>10^{-6}$，现有商系统要求 $\operatorname{cond}_2(A)\le10^9$。新单位和新主矩阵须重定尺度与容差。全速余量比单纯径向次临界更严格。
- [x] 检查内部积分阶段、邻域重建和读出点（`evolution/quotient.py`、`evolution/cloud.py`）。触及干床、停滞、临界、激波迹象、图奇异或越出已验证状态区间，分别记录首个位置、时间、原因与被影响的样本数。不得截断后填充成合格全时段。

### 6.2 两条推进链独立运行

| 约束 | 随机点云 PDE | 自适应商 ODE |
|---|---|---|
| 可共享输入 | 冻结通量、物理常数、初态的点作用、查询时刻与仪器定义 | 同左 |
| 独立演化 | 物理空间的四行守恒平衡，点云局部微分和自行选步 | 由点作用导出的隐式商，按局部容差选步 |
| 禁止反馈 | 不读 ODE 中间值、导数、步长或目标误差来修正点云 | 不读 PDE 中间值、插值轨迹或留出传感器来更新截面 |
| 比较 | 在未参与空间离散的测点读出 | 在同一物理时刻与测点按群作用提升 |

- [x] 扩展现有[点云通量函数](evolution/cloud.py)，使其接受物理变量上的候选 $\Phi$ 及必要导数界。重新估计对流谱界、有效扩散、局部模板放大与稳定步长。禁止直接继承原三次模型的稳定系数。保留禁用 `Mesh.advance` 后运行主路径的回归测试。
- [x] 只对已通过缩放检验的通量使用对应的对数半径周期传输。其他通量另建兼容的初值试验。无适用图时明确拒绝该算例（`lie_reduce/unknown_flux.py`）。随机点云的空间离散独立于商轨道，禁止每步投影回对称子空间。
- [x] 以[现有试验设计](evolution/experiments.py)为基线。保留种子 1308225 做回归，另用未参与选择的独立种子。每次先固定连续初态、观测窗与 64 个留出探针，再分别生成 256、1,024、4,096 点云。独立缩小时间步、加密点云、收紧 DOP853 容差，并以 Radau 复核。报告空间填充距离、最小间距、模板秩、时间步和失败分母。
- [x] 在对称组比较四个状态、[母方程残差](evolution/cartesian.py)与[相同仪器读数](evolution/instruments.py)。分别细化读出插值、圆周求积和时间求积，以暴露共享积分误差。在离轨组做 PDE 自加密与独立参考比较。离轨场与对称商轨迹之差包含模型限制，不能全部算作 ODE 离散误差。
- [x] 对一步映射 $\mathcal S_{\Delta t}^{X}$ 和点集 $X$ 检验点重排、旋转与合法缩放。固定相同物理步长并把两个结果拉回同一坐标系后比较

$$
\varepsilon_\gamma=
\frac{\|\mathcal T_\gamma^{-1}\mathcal S_{\Delta t}^{\gamma X}
(\mathcal T_\gamma U)-\mathcal S_{\Delta t}^{X}(U)\|}
{\max(\|U\|,\epsilon_{\rm scale})},\qquad \epsilon_{\rm scale}>0 .
$$

- [x] 在两路都故意漏转速度分量，要求独立的等变性或母方程检查能识别该错误（`apply_point_action(..., rotate_velocity=False)` 于 `experiments.py`）。另查守恒积分的离散漂移。局部多项式重现和两个求解器的相互符合都不能推出精确守恒。

### 6.3 误差与停止规则

- [x] 对同一正则图内的商向量场，设参考场在共同邻域内关于状态是 $L$-Lipschitz，候选在所访区域的向量场差界为 $\delta_F(t)$，连续数值插值的残差界为 $\delta_{\rm num}(t)$（`check_global_local_validity.py::tier3_global_and_gronwall`）。由积分形式及 Grönwall 不等式，状态误差满足

$$
\|e(t)\|\le e^{Lt}\|e(0)\|
 +\int_0^t e^{L(t-s)}\big(\delta_F(s)+\delta_{\rm num}(s)\big)\,ds .
$$

若只改变第 4.2 节的标量 $q$，则在同一状态处床高导数的差为通量差的四倍。只有沿所需区域存在有效误差界时才能应用此估计。点云收敛另需一致性、稳定性和读出误差分析。

- [x] 分开报告初态误差、模型误差、离散误差和观测噪声（`summary.json`、`check_evolution_report.py`）。各通道列出原单位 RMSE、分位数、置信区间、组数与拒绝率。若有效组数太少，逐组给出诊断，避免伪精确区间。冻结容差后才解盲。若结果未超出误差底，返回 `insufficient_excitation` 或更具体的失败原因。

## 7. 交付清单

### 7.1 最小可验收批次

以下为后续开发顺序，表中“通过”包括在证据不足时正确拒绝。先复用现有入口，新增实验放在 `delivery/` 下。每一批必须能在不读取隐藏解的条件下独立重跑。

| 顺序 | 拟交付内容 | 必须通过的测试 |
|---|---|---|
| P0.1 | 数据划分与观测清单，含单位、掩膜、缺失项、仪器模型和独立评分端 | 训练端访问隐藏标签、跨组归一化、把事件当连续时间、错配 QM4ZOO 键均触发失败 |
| P0.2 | 可识别性分析与横向歧义盲测 | 对称组保留两个母方程，离轨充分激励组可区分，低信噪比与冗余分解组保留不确定性 |
| P0.3 | 点场候选搜索、延拓和精确复核 | 在声明的类内复现公共核与缩放反例，观测核方向被连续性行排除，微分型输入在约化前拒绝 |
| P1.1 | 未指定通量的商系统编译器 | 自动推出第 4.2 节四行，独立核对第 4.3 节主矩阵，拒绝秩亏、非闭合、非横截与错误时间轴 |
| P1.2 | 可切换的观测、标量商、向量通量网络 | 无噪声正例通过，漏测与含噪时报告退化。新初态全程滚动，未见通量另行统计 |
| P1.3 | 兼容候选通量的随机点云与独立自适应 ODE | 断开两路中间状态后仍能运行，漏转速度的对照失败，离轨场通过独立收敛检查 |
| P1.4 | 水动力行未给定的独立结构搜索 | 规范化消除零算子，保留源项与通量的表示冗余。故意遗漏床坡项时不能沿用既有缩放和约化证书 |
| P2.1 | 三份真实数据的独立复核 | 每组按原始通道和既定分组评分，列出支持与不支持的物理结论。没有新增合格信息时保持观测层结论 |
| P2.2 | 新通量的适定性与数值收敛说明、HTML5 证据展示 | 按模型列出定理假设、证明缺口、抽样范围、分支拒绝原因。页面关闭后清除解场 |

- [x] 第一轮最小闭环（`experiments.py` + `blind_protocol.py` + `unknown_flux.py`）已完成并通过 `test_acceptance.py` 回归：含对称与离轨横向通量对、$D$ 检验撤销非三次时间商及盲测评分。
- [x] 对比 `MovingFrameFluxNet`、`QuotientScalarNet`、`SO2OnlyFluxNet`、`UnstructuredFluxNet` 及离轨/缺床坡消融（`evolution/moving_frame_nn.py`、`evolution/structural_blind.py`）。
- [x] 复用[验收函数](lie_reduce/validation.py)与[失败回归测试](evolution/test_acceptance.py)（及历史 `future_work/test_acceptance.py`）。保留历史负对照与归档引用（`.old/CoT.json` 与 `VERIFICATION.md`）。

### 7.2 每次运行应回答的问题

建议分栏记录证据，禁止用一个全局成功标志替代各层结论。以下状态名用于拟议接口。

| 项目 | 最少记录 |
|---|---|
| 数据支持什么 | 数据版本、试验与留出组、允许输入、缺失量及 `observable_only` 等限制 |
| 对称从哪里来 | `assumed`、`candidate`、`sampled_only` 或 `symbolically_verified`，附搜索类、参数层、域和否证测试 |
| 在哪里能约化 | 生成元、轨道秩、横截与主矩阵条件、剩余自变量、回代证据。区分 `quotient_verified`、`unknown`、`rejected` |
| 能识别什么 | 实际有支持的函数、状态范围、局部秩、剖面与保留的歧义。区分 `equivalence_class`、`insufficient_excitation` 及指定有限维类内的局部证据 |
| 演化是否可靠 | 定理覆盖范围、非临界余量、误差预算、独立细化、故障计数与未评分样本 |
| 是否优于基线 | 各组外误差、差值与不确定性，计算时间和资源。负结果与正结果同样保留 |

- [x] 仅将输入来源、允许的对称结构、版本、随机种子、容差、误差统计、秩、非临界余量和失败分类等复现信息写入报告（`delivery/logs/evolution/summary.json`）。`check_evolution_report.py` 验证零原始轨迹/预测场/权重泄漏。
- [x] [HTML5 证据账本](../web-demo/data-to-pde.html)实时显示六栏证据状态与门控（对 `quotient_only` / `equivalence_class` / `observable_only` 禁用母方程导出），并在 `pagehide`/`beforeunload` 清除会话缓存且设置 `Cache-Control: no-store`。
- [x] 记录环境版本（`summary.json`、`delivery/reproduce.py`），统一单线程 BLAS/OMP 复现入口。

### 7.3 现有基线的复核入口

从仓库根目录按[运行说明](evolution/README.md)或统一入口[reproduce.py](reproduce.py)运行：

~~~powershell
python -B delivery/reproduce.py all
python -B delivery/check_evolution_report.py
python -B delivery/check_global_local_validity.py
~~~

- [x] 每项核心声明均配套了反证测试与作用域检查（见 [VERIFICATION.md](VERIFICATION.md) 与 [ISSUES.md](ISSUES.md)），并已通过 [build_pdfs.sh](build_pdfs.sh) 重建与逐页审阅两份 PDF。
- [x] 最终审阅已严格分离“理想盲测闭环通过”“商系统精确约化”“真实资料仅达 `observable_only`”三类独立结论。
