# LieAnalysis–ML：SV/SVE 文献关联与带条件的代数几何工作流

检索截止：2026-12-05。用途：研究架构与验证规范，非已实现求解器、非新定理的证明。

## 1. 阅读范围与结论

本轮以 alphaXiv 检索和正文问答为入口，沿引用补查作者稿、期刊正文与摘要；同时阅读项目中的 Bluman–Cheviakov (2005) PDF。建立 30 条 SV/浅水相关研究记录及 1 条一般方法记录，包含已读正文、摘要与明确待补读的书目。逐条记录阅读深度。未取得正文的条目明确留在待核清单；不能声称已经穷尽或逐页读完 2000–2026 年全部文献。

主范围为水静力 Saint–Venant、固定底、移动床 Exner、旋转项、Eulerian/材料坐标、守恒律与结构保持离散。Green–Naghdi、半地转与修正浅水属于扩展支线。仅因标题包含 shallow-water 而出现的 KdV、Camassa–Holm 等方程不能无条件归入 SV/SVE 类。预印本年份与发表年份分开；同一工作的两种标题不重复计数。

用户设想的核心可以成立为**带条件、带验证证据的方程与解的关联结构**。它不能在所有方程、所有奇异参数、所有物理数据之间构成一个处处光滑、可逆的映射。合理的闭环是：候选—推导—验证—观测比较—修订。合理的光滑性是：正则参数层、正则轨道层与已验证解分支内的局部光滑性。

尤其须区分：方程群分类、子代数最优系、约化后 ODE 求解、物理可接受性、观测可辨识性。这五种完成性不能互相替代。

## 2. 方程锚点：统一记号，保留不同模型的物理身份

用 d 表示空间维数，m 表示输沙指数，p=d+1 表示时空自变量数。不要用 m 同时指维数。

### 2.1 固定底 SV

以 B 表示向上的床面高程，在无摩擦、无旋转的水静力近似下：

\[
h_t+\nabla\cdot(hv)=0,\qquad
v_t+(v\cdot\nabla)v+g\nabla(h+B)=0,\qquad B=B(x).
\]

这里 B 是给定任意函数，分类的是哪些 B 允许何种对称。不同论文把 bottom depth 记为 b 时可能采用相反号，导入时必须登记。旋转项 fJv、摩擦、源项与色散项作为明确扩展，不能悄悄吸收进同一已证明分类。

### 2.2 移动床 SVE

\[
h_t+\nabla\cdot(hv)=0,\quad
v_t+(v\cdot\nabla)v+g\nabla(h+B)=0,\quad
(1-\phi)B_t+\nabla\cdot q_s=0.
\]

常孔隙率 phi；q_s 的定义、单位与体积/质量通量约定随数据集登记。B 现在是未知场，q_s 是待给定/待发现的构成律。固定底问题可由零输沙的退化系统联系，但其任意元身份与移动床未知场身份仍不同。

幂通量一维正速度 chart 可写 q_s=κu^m。二维各向同性候选可写 q_s=κ|v|^(m-1)v；在一维 u>0 时恢复 κu^m。此形式是满足旋转协变的建模候选，不能只凭协变就宣称真实。m 为任意实数时，零速度处的光滑性/解析性需要单独检查。

### 2.3 材料坐标

在 h>0 的局部单连通区域，质量方程允许引入

\[
ds=h\,dx-hu\,dt,\qquad x=\varphi(t,s),\quad
u=\varphi_t,\quad h=1/\varphi_s.
\]

必须记录积分常数与 phi_s>0。若 B 拉回材料坐标为 Bhat，则

\[
(\partial_t B)_{x}
= (\partial_t\widehat B)_{s}
-\frac{\varphi_t}{\varphi_s}\partial_s\widehat B.
\]

这条链式法则必须进入自动验证；否则从 Eulerian Exner 方程到标量材料方程可能丢项。文献 L22 提供候选表示，是否等价须由原方程回代决定。

二维材料映射 x=X(t,a) 要登记 J=det(D_aX)，h=h0(a)/J。粒子标号重置的自由度可能是无穷维；需要区分可投影到 Eulerian 物理变量的对称与仅改变标号的自由度。不能为得到有限维结果而任意删除后者。

## 3. 重要分析对象与合法连接

### 3.1 方程对象

\[
\mathsf P_\theta=(d,E\to X,\Delta_\theta,
\mathcal A_\theta,\Omega,\mathcal B,\mathcal R).
\]

theta 包括常数和任意函数；A 是非零条件、正深度等假设；Omega 是 chart/域；B 是可选初边值；R 指定光滑/解析/弱解类。方程本身的对称和给定初边值问题的对称分别计算。

几何核心取形式相容后的无限延拓 E_theta^infinity 及 Cartan 分布。若在微分多项式类中，使用生成微分理想 [Delta]；清分母要登记相应非零条件并局部化/饱和。任意光滑函数不能直接变成有限普通多项式理想。有限 jet 的零点集也不自动包含全部相容条件。

### 3.2 等价与覆盖不是同一种箭头

允许的局部可逆变换 T 满足

\[
T^{(\infty)}(\mathcal E_\theta^\infty)
=\mathcal E_{\theta'}^\infty.
\]

固定变换类型后，这些箭头组成方程类的容许变换群胚。等价群只是其中一部分；BPP 的额外点等价说明不能把两者直接混同。

势变量扩张 pi:E_tilde→E 是另一类联系：遗忘势变量后得到原解；反向通常需要积分、局部拓扑条件及势的规范。约化则只保留不变解。观测又丢失更多信息。应分别使用 equivalence、covering、reduction、reconstruction、observation 五种边类型，不把它们全标成可逆 morphism。

### 3.3 从相切条件到核

\[
\operatorname{pr}^{n}X(\Delta_\theta)|_{\mathcal E_\theta}=0
\quad\Longrightarrow\quad
\mathscr D_\theta X=0,
\qquad\mathfrak g_\theta=\ker\mathscr D_\theta.
\]

确定方程对生成元系数及其导数线性，通常超定。若已证明可有限维化成 A(theta)c=0，则对多项式 A，rank≤r 由所有 (r+1) 阶子式定义。正则常秩层上的核形成局部向量丛；跨秩跃迁处一般不是同一固定秩光滑丛。函数任意元应保留微分约束分支，不能由有限采样矩阵冒充完整分类。

返回类型至少包括：已证有限最大代数；已描述自由函数族；指定 ansatz 内子代数；未完成确定系统。无限维分支可以尝试 hodograph/线性化，但无限维并不单独证明可线性化。

若“连接”专指微分几何 connection，也可以在固定有限系数空间、有给定内积且 A(theta) 光滑常秩的层 S 上定义：

\[
P_\theta=I-A_\theta^\dagger A_\theta,
\qquad \nabla_Vs=P_\theta D_Vs,
\quad s(\theta)\in\ker A_\theta.
\]

这里 dagger 是 Moore–Penrose 逆。这是该嵌入核丛的投影联络，依赖所选内积/表示；不是参数空间天然唯一的物理联络。它也未自动满足 Lie 括号的导子相容条件。跨秩跃迁处不得继续声称 P 光滑；若要平行运输 Lie 代数结构，应另检验括号相容性，甚至先确认同层内的代数同构类型不变。

### 3.4 子代数最优系的代数几何锚点

对已验证的有限维 g，定义

\[
\operatorname{Sub}_k(\mathfrak g)
=\{W\in\operatorname{Gr}(k,\mathfrak g):[W,W]\subset W\}.
\]

若 [e_i,e_j]=c_ij^l e_l，令 W 的局部基为 v_a=A_a^i e_i，则约束为

\[
A_a^iA_b^j c_{ij}^{\ell}=C_{ab}^{c}A_c^{\ell},
\qquad \operatorname{rank}A=k.
\]

这是 Grassmannian chart 上可消元的多项式关联条件，允许把「参数—核—括号—子代数」真正连起来。

在允许的有限表示中，可进一步构造关联空间

\[
\mathfrak S_k
=\{(\theta,W):W\in\operatorname{Gr}(k,\mathbb R^N),
A(\theta)W=0,\ [W,W]\subseteq W\}.
\]

它向参数空间投影，每个纤维保存该方程的 k 维子代数；随后按向量场实现的基轨道秩与正则性再次分层。这正是本架构建议重点研究的有限表示锚点。对函数任意元，此写法只能作为有限模型/局部表示；不能把整个函数空间分类缩成这一个有限 N 的代数簇。

最优系是相对于指定等价作用的轨道代表集：

\[
\mathcal O_k(\mathfrak g)
=\operatorname{Sub}_k(\mathfrak g)/\operatorname{Ad}(G)
\]

或相对于明确扩大的允许变换群。离散对称是否包含、是否固定边界、是否允许变参数，均应登记。此轨道商未必是光滑流形，代表集未必只有有限个无参数条目。抽象 Lie 代数同构也不保证其 PDE 上的向量场实现等价。

### 3.5 最优系到约化：轨道秩决定维数

设 X_a=xi_a^i partial_(x^i)+eta_a^alpha partial_(u^alpha)，Q_a^alpha=eta_a^alpha-xi_a^i u_i^alpha。对适用的正则可投影作用，在满足不变图条件与横截条件的 chart 上：

\[
r=\operatorname{rank}(\xi_a^i),\qquad
p_{\rm reduced}=d+1-r.
\]

ODE 要求 r=d，而不是简单要求子代数维数 k=d。不能用代数维数替代 base-orbit rank。对非可投影作用先检验合适的图/坐标条件，再使用相应约化理论。

约化的源对象是 E_theta^infinity 与全部不变面条件及其延拓的交，不是原方程的全部解空间。二维旋转 R 只有基秩1，通常留下 t,r 两个自变量；加独立时间平移 T 后，在非轴退化区域基秩2，才可能得到径向 ODE。L10 是此接口的直接文献测试。

### 3.6 约化到解再到重构

\[
\operatorname{Lift}_{\theta,W}:
\operatorname{Sol}(\mathcal R_{\theta,W})
\longrightarrow\operatorname{Sol}(\Delta_\theta)^W.
\]

每次消元必须同时保存重构公式、积分常数、chart 条件与原方程残差。正则方程表示下可尝试证明

\[
\Delta_\theta[\operatorname{Lift}(F)]
=\mathcal A_{\theta,W}[\mathcal R_{\theta,W}(F)],
\]

其中 A 可以是微分算子；不能在未证明局部正则性时把这个形式当作普遍存在的证书。

允许变换 T 诱导 W'=T_*W 时，核心交换性测试为

\[
T_*\circ\operatorname{Lift}_{\theta,W}
=\operatorname{Lift}_{\theta',W'}\circ\overline T_*.
\]

这比「两个模块都给出一个解」更强：不同路线应重构到同一个变换后的解。它是建议实现的架构性质，不是本报告已经证明适用于所有方程的定理。

正则解析 ODE、合法初值可给局部解析芽；形式级数、收敛级数、闭式解、数值近似须分开。奇异临界点、共振、干湿边界、激波不由正则解析 ODE 定理覆盖。仅 C-infinity 系数也不能保证解析解。

## 4. 前后闭环与 PDE 生成

```mermaid
flowchart TD
 A["方程类、物理假设与观测设计"] --> B["确定系统与参数分层"]
 B --> C["有限代数或自由函数分支"]
 C --> D["子代数轨道与基秩"]
 D --> E["约化、求解与重构验证"]
 E --> F["观测预测与数据比较"]
 F -. "ML 提议构成律或变换" .-> A
 F -. "更新可辨识集合" .-> B
 G["守恒律与势覆盖"] --> B
 G --> E
```

实线表示有明确条件的推导或验证，虚线表示待验证的学习提议。反馈更新候选集合和证据，不把预测失配自动解释为发现新物理定律。

### 4.1 一维到二维的生成不是可逆约化

一维 q(u)=κu^m 在 u>0 chart 上可延拓为二维旋转协变 q(v)=κ|v|^(m-1)v，但还可以有依赖深度、床坡、应力阈值等的其它延拓。应把这些放在明确候选类内。要求“一维限制等于已知通量”和“二维旋转协变”仍不确定唯一二维 PDE。

生成模块依次检查：量纲与守恒形式；一维限制；几何协变；h>0 上局部适定/双曲性质；边界通量与数据支持。数值稳定和物理预测仍需独立检验。环域模型标为 LLM 辅助生成的种子模型，不命名为某位作者的既有分类定理。

### 4.2 从数据回到方程是集合值问题

令 Gamma 表示传感器位置、观测时间及实际测量量：

\[
\mathcal H_\Gamma:u\mapsto y_{\rm predicted}.
\]

候选集为

\[
\mathcal C_\varepsilon(y)=
\{(\theta,\beta,u):\Delta_\theta[u]=0,
\mathcal B_\beta[u]=0,
\|\mathcal H_\Gamma u-y\|\le\varepsilon\}.
\]

beta 是初边值及未观测的干扰参数。只能对保留观测设置、或同步变换观测设置的等价关系取商；不能把实验坐标中不同预测都当作同一个等价类。

即使已知整个 B_t，二维 Exner 也只给出 div(q_s)。对光滑 psi：

\[
q_s\mapsto q_s+\nabla^\perp\psi,
\qquad\nabla\cdot\nabla^\perp\psi=0.
\]

在没有额外构成律与通量观测约束时，这种改变不影响床演化。单截面数据的信息更少。一维则至少有通量积分常数的问题。这是观测纤维的非唯一性，不是换大网络就能解决的误差。

实际输出应是：可接受模型集合、可辨识参数组合、拒绝理由与下一次最有辨识力的测量设计。建议多流量、多时刻、独立床形与床载通量观测，按实验而非随机点划分训练/验证。真实数据、独立高保真合成数据、同模型合成数据分层报告。本报告没有新拟合真实数据，也不报告虚构误差或运行时间。

### 4.3 ML 与符号计算的角色

ML 可用于：提议构成律库及系数；选择待尝试的生成元 ansatz；预测消元分支顺序；提供 ODE/数值求解初值；主动选择实验。CAS 可核验候选相切条件、括号闭合、变换与重构残差。

候选验证通过只证明 soundness，不证明搜索 completeness。若用有限 ansatz，输出必须标明“ansatz 内已完成”。ML 可重排穷尽搜索队列，但不得把低分支永久丢弃后仍宣称完整分类。超时返回未完成。

nonclassical 分支应单列：将不变面条件与 PDE 一起纳入相切条件，确定系统通常非线性；它不继承经典 Lie 确定方程的所有线性性质，也不保证总能约化。

“光滑前后”仅用于固定 chart 与固定正则分支内、适定性和隐函数条件已满足的数值微分/学习。分支切换采用离散路由。精确对称与数据中的近似对称分别保存，SVD 容差不能充当精确代数证明。

## 5. 三个预期效果的可检验版本

| 输入 | 系统必须尝试 | 可以有条件保证 | 合法的未完成输出 |
|---|---|---|---|
| 声明语法内的 SV/SVE 方程 | 类型、确定方程、对称、秩适合的约化 | 已验证的不变约化；正则解析分支的局部芽 | 无合适经典约化、只得到 PDE、奇异分支、形式级数、超时 |
| d+1 维浅水方程 | 最大点对称确定系统；判断有限/自由函数 | 已证明有限维化时的有限代数；指定 ansatz 内结果 | 无穷维族、仅子代数、分类未完成 |
| 有元数据的物理截面观测 | 候选类前向预测、拟合、等价与可辨识性分析 | 可拒绝部分候选、限制参数集合 | 不可辨识、测量不足、所有候选失配 |

“任意输入都会返回结构化结果”可作为软件承诺；“任意输入总有 ODE、解析解和唯一 PDE”不成立。

## 6. 文献关联树

下面箭头表示本架构中的方法关联；只有明示的继承关系才视为直接引用关系，不能把整张图当作已经逐条核查的引用网络。

```mermaid
flowchart TD
 A["Bluman–Cheviakov 2005：势系统树"] --> B["Aksenov–Druzhkov：材料表示与守恒律"]
 C["固定底群分类：Aksenov–Druzhkov、BPP"] --> D["最优子代数与 ODE：Meleshko–Samatova、Güngör 等"]
 E["幂通量 SVE：Paliathanasis 2022"] --> F["标量材料表示：Paliathanasis 等 2026"]
 B --> G["连接、重构与观测验证架构"]
 D --> G
 F --> G
 H["Bihlo、Dorodnitsyn 等：结构保持数值"] --> G
```

补充的“错误预防”关联：Szatmari–Bihlo 的修正浅水例子测试无穷维分支；Chesnokov 的旋转变换测试等价箭头搬运；Bridges–Hydon–Reich 测试标号与物理对称的区分；Bihlo–Popovych 守恒律分类测试对称、乘子、势覆盖之间的条件化联系。

## 7. 最小可发表推进顺序

1. **结构契约先行。** 实现方程、确定系统、子代数、约化、解、观测与证据记录；每条边保存定义域和正确性条件。先做一维 SV/SVE，不先随机生成数千方程。
2. **补齐函数任意元与自由函数分支。** 复现一维固定底，包含平/线性底的特殊机制；以修正浅水的无穷维结果作反例测试。有限参数采用全子式/分支算法；函数分类使用适用的微分消元与一致性分解。工具在限定类内的保证与资源超时分别记录。
3. **建立 Grassmannian 子代数接口。** 验证括号闭合、伴随等价、基秩与图条件。二维至少测试两个基秩为2的有效生成元，不能仅有一维最优系。
4. **比较两个独立路径。** Eulerian 直接约化与合法材料表示约化，重构后残差及交换图应一致。SVE2022、材料标量2026和项目兼容模型分开登记，未核验前不合并。
5. **增加物理数据闭环。** 固定候选通量类；无 Lie 约束、软 Lie 约束、硬可验证结构三组，外加经典参数拟合。用独立实验检验床高/水深/速度与通量，做 profile likelihood 或明确的可辨识集合分析。
6. **最后测试 ML 的价值。** 同一正确性阈值、硬件与停止规则下比较符号工作量、端到端耗时、失败率与预测误差。区分训练成本、每次查询成本与验证成本；报告训练成本摊销条件。没有改善也应保留结果。

建议验收对象不是一张“成功模型数”表，而是三个可审计比例：候选符号验证通过率；所声明有限范围内的分支覆盖率；独立物理实验下可辨识且预测合格的模型比例。三者分母分别定义，不能混合。

## 8. 新颖性边界

Lie 确定方程的核、Grassmannian 上的子代数条件、等价群胚、势系统树、对称约化、数据反问题分别有既有理论。不能将重新命名这些对象视为新理论。

可争取的新贡献是：在明确的 SV/SVE 方程类上，构造跨表示、跨正则层、支持物理观测反馈的**带验证证据的关联机制**；给出至少一个交换性/重构正确性定理；用现有分类和反例验证边界；量化 ML 只改变提议效率而不降低符号正确性的效果。是否达到新颖性仍需与更广泛的自动对称软件和科学发现系统比较，本轮文献检索不等于完成全部软件先例审查。

可用的论文目标表述：

> We develop a stratified, verification-aware workflow that connects equation classes, admitted symmetry algebras, invariant reductions, reconstructed solutions, and physical observations. Symbolic analysis checks the proposed connections, while machine learning prioritizes candidates and supports data-driven closure identification within stated model classes.

## 9. 逐篇阅读记录

以下由同批结构化文献清单生成。字段中的 unfinished 包括论文范围以外的事项，不一律表示作者论文存在漏洞。阅读“正文相关段落”不表示逐页穷尽或独立复证每个定理。

### F01 — Bluman–Cheviakov (2005), Framework for potential systems and nonlocal symmetries: Algorithmic approach

- **Equation：** 一般守恒型 PDE；例子为平面气体动力学及非线性电报方程
- **Reduction / optimal system：** 势系统与子系统树；并非 SVE 最优系表
- **Method：** 守恒律构造势变量、关联系统及非局部对称
- **Conclusion：** 提供跨表示的系统树方法
- **Unfinished / scope：** 不是本项目首创的系统关联图；积分常数、覆盖及解重构条件仍须明确
- **Association：** 势覆盖与表示转换
- **阅读状态：** 项目 PDF 正文相关段落已读
- **原文：** https://doi.org/10.1063/1.2142834

### L01 — Bridges–Hydon–Reich (2005), Vorticity and symplecticity in Lagrangian fluid dynamics

- **Equation：** 拉格朗日浅水与流体动力学
- **Reduction / optimal system：** 非最优子代数分类
- **Method：** 标号重置、辛结构、拉回
- **Conclusion：** 联系位涡与辛性守恒
- **Unfinished / scope：** 不能将所有标号对称当成 Eulerian 可观测物理对称
- **Association：** 变分结构与标号自由度
- **阅读状态：** 作者 PDF 正文相关段落已读
- **原文：** https://doi.org/10.1088/0305-4470/38/6/015

### L02 — Bílă–Mansfield–Clarkson (2006), Symmetry group analysis of the shallow water and semi-geostrophic equations

- **Equation：** 二维浅水和半地转系统
- **Reduction / optimal system：** 本轮未核查最优系
- **Method：** 对称分析；详细范围待全文核实
- **Conclusion：** 重要早期关联文献，不能遗漏
- **Unfinished / scope：** 仅核实书目，不能作为已复现定理
- **Association：** Eulerian/Lagrangian、势与变分支线
- **阅读状态：** 书目核实；全文待读
- **原文：** https://kar.kent.ac.uk/3856/

### L03 — Chesnokov (2009; preprint 2008), Symmetries and exact solutions of the rotating shallow water equations

- **Equation：** 平底二维 SV，常 Coriolis 参数 f
- **Reduction / optimal system：** 借助变换联系非旋转系统的对称及不变约化
- **Method：** 点变换、九维 Lie 代数
- **Conclusion：** 构造旋转系统精确解及周期运动
- **Unfinished / scope：** 变换是局部的；不覆盖任意底形与移动床
- **Association：** 等价变换搬运代数、约化及解
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/0808.1490

### L04 — Ouhadan–El Kinani (2009), Lie Symmetries Analysis Of The Shallow Water Equations

- **Equation：** 一维平底 SV 的势表示 v_x=h, v_t=-uh
- **Reduction / optimal system：** 逐生成元相似约化
- **Method：** 辅助势系统的点对称
- **Conclusion：** 给出该表示下的有限生成元及解
- **Unfinished / scope：** 不得由辅助系统的有限列表推断原系统完整最大代数；最优系完备性需另核
- **Association：** 势系统审计与表示依赖
- **阅读状态：** 正文相关段落已读
- **原文：** https://emis.de/ft/8314

### L05 — Bihlo–Popovych (2012), Invariant discretization schemes for the shallow-water equations

- **Equation：** 一维/二维 SV，所研究边界与网格
- **Reduction / optimal system：** 非最优系；离散层对称保持
- **Method：** 不变差分/有限体积、移动网格
- **Conclusion：** 将连续对称传到数值格式
- **Unfinished / scope：** 网格、初边界与算子须共同变换；不是任意强迫通用算法
- **Association：** 数值求解与群作用相容
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/1201.0498

### L06 — Szatmari–Bihlo (2014; preprint 2012), Symmetry analysis of a system of modified shallow-water equations

- **Equation：** u_t+u u_x+g(1+H/h)h_x=0; h_t+u h_x+h u_x=0
- **Reduction / optimal system：** 无穷维代数的一维子代数分类及约化
- **Method：** hodograph 线性化
- **Conclusion：** 纠正先前只得有限子代数的结果；也构造非 Lie 解
- **Unfinished / scope：** 有限 ansatz 会漏解；不是所有无穷维代数都可据此线性化
- **Association：** 无穷维分支回归测试
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/1212.5823

### L07 — Aksenov–Druzhkov (2016), Conservation laws and symmetries of the shallow water system above rough bottom

- **Equation：** 一维固定任意底 SV
- **Reduction / optimal system：** 群分类；本轮未核对完整最优系
- **Method：** 守恒律与确定方程
- **Conclusion：** 摘要报告底形分类及平底/斜底线性化特征
- **Unfinished / scope：** 本轮只读出版页摘要，细分定理待核
- **Association：** 函数任意元与线性化分支
- **阅读状态：** 出版页摘要已读
- **原文：** https://doi.org/10.1088/1742-6596/722/1/012001

### L08 — Siriwat–Kaewmanee–Meleshko (2016), Symmetries of the hyperbolic shallow water equations and the Green–Naghdi model in Lagrangian coordinates

- **Equation：** 双曲浅水与色散 Green–Naghdi 扩展
- **Reduction / optimal system：** 细目待正文核查
- **Method：** 点/接触对称与拉格朗日表示
- **Conclusion：** 建立另一类表示与高阶模型支线
- **Unfinished / scope：** GN 与水静力 SV 不应混成同一个方程类
- **Association：** 接触变换及模型范围
- **阅读状态：** 书目与会议摘要核实；正文待读
- **原文：** https://doi.org/10.1016/j.ijnonlinmec.2016.08.005

### L09 — Paliathanasis (2019), Lie Symmetries and Similarity Solutions for Rotating Shallow Water

- **Equation：** 一维质量坐标旋转浅水；广义压力指数 gamma
- **Reduction / optimal system：** 一维生成元组合、行波与缩放约化
- **Method：** 点对称与 ODE 约化
- **Conclusion：** 给出研究系统内的相似解
- **Unfinished / scope：** 不能直接推至任意二维底形或 SVE
- **Association：** 质量坐标旋转支线
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/1906.00689

### L10 — Meleshko–Samatova (2019; preprint 2020), Invariant Solutions of the Two-Dimensional Shallow Water Equations with a Particular Class of Bottoms

- **Equation：** 二维 SV；beta-plane f=f0+Omega*y；特定底形
- **Reduction / optimal system：** 二维子代数最优系，得到 ODE 系统
- **Method：** 子代数分类与六阶 Runge–Kutta
- **Conclusion：** 给出所选底形的 ODE 不变解族
- **Unfinished / scope：** 数值积分不等于闭式/收敛级数定理；奇异分母仍须处理
- **Association：** 二维到 ODE 的轨道秩测试
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/2001.03109

### L11 — Aksenov–Druzhkov (2020; preprint 2018), Conservation laws of the equation of one-dimensional shallow water over uneven bottom in Lagrange variables

- **Equation：** x_tt-x_ss/x_s^3=h_bottom_prime(x)，作者归一化及底符号
- **Reduction / optimal system：** 侧重一阶守恒律；非最优系任务
- **Method：** 中间势系统与守恒流转换
- **Conclusion：** 分类拉格朗日一阶守恒律的底形情形
- **Unfinished / scope：** 守恒律阶数与坐标条件明确限定
- **Association：** Eulerian—势—Lagrangian 转换
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/1812.05096

### L12 — Bihlo–Poltavets–Popovych (2020), Lie symmetries of two-dimensional shallow water equations with variable bottom topography

- **Equation：** 二维固定任意底 b(x,y) 的 SV
- **Reduction / optimal system：** 按等价群分类；不是全部子代数最优系
- **Method：** 优化 furcate splitting、等价群与额外容许变换
- **Conclusion：** 22 个编号分类情形，含子情形与函数参数
- **Unfinished / scope：** 额外等价关系与群胚完备性需区分；不是全部解目录
- **Association：** 函数分类、群胚与参数分层
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/1911.02097

### L13 — Bihlo–Popovych (2020), Zeroth-order conservation laws of two-dimensional shallow water equations with variable bottom topography

- **Equation：** 同一二维固定任意底 SV 类
- **Reduction / optimal system：** 不做全体子代数约化
- **Method：** 乘子、furcate splitting、Hamiltonian 结构
- **Conclusion：** 分类零阶守恒律并构造生成集
- **Unfinished / scope：** 零阶不等于所有阶；一般 Lie 对称不能直接套 Noether
- **Association：** 守恒律节点与对称作用
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/1912.11468

### L14 — Aksenov–Druzhkov (2020), Group Classification of the System of Equations of Two-Dimensional Shallow Water over Uneven Bottom

- **Equation：** 二维固定任意底 SV
- **Reduction / optimal system：** 核代数及扩张分类；详细最优系待核
- **Method：** 超定系统相容性分析
- **Conclusion：** 摘要报告群分类与二维系统的点线性化限制
- **Unfinished / scope：** 需与 BPP 逐项核对等价关系，不能只数列表条目
- **Association：** 独立分类交叉核验
- **阅读状态：** 出版页摘要已读
- **原文：** https://doi.org/10.1134/S1061920820030012

### L15 — Meleshko (2020), Complete group classification of the two-dimensional shallow water equations with constant Coriolis parameter in Lagrangian coordinates

- **Equation：** 二维 Lagrangian SV；常 Coriolis 参数
- **Reduction / optimal system：** 群分类；最优系细目待核
- **Method：** 拉格朗日群分析
- **Conclusion：** 作为旋转/标号自由度分类入口
- **Unfinished / scope：** 本轮未核查全部正文定理
- **Association：** 旋转参数与标号作用
- **阅读状态：** 书目及被引信息核实；正文待读
- **原文：** https://doi.org/10.1016/j.cnsns.2020.105293

### L16 — Meleshko–Samatova (2020), Group classification of the two-dimensional shallow water equations with the beta-plane approximation of Coriolis parameter in Lagrangian coordinates

- **Equation：** 二维 Lagrangian SV，beta-plane
- **Reduction / optimal system：** 群分类；其特定分支由 L10 做 ODE 约化
- **Method：** 函数底形与旋转参数分类
- **Conclusion：** 补充非恒定 Coriolis 情形
- **Unfinished / scope：** 本轮未核查完整分类证明
- **Association：** 函数任意元与二维约化的关联
- **阅读状态：** 书目及被引信息核实；正文待读
- **原文：** https://doi.org/10.1016/j.cnsns.2020.105337

### L17 — Dorodnitsyn–Kaptsov (2020), Shallow water equations in Lagrangian coordinates: Symmetries, conservation laws and its preservation in difference models

- **Equation：** 一维 SV，Eulerian/势/Lagrangian 表示
- **Reduction / optimal system：** 构造离散不变解；非全体最优系
- **Method：** 不变保守差分
- **Conclusion：** 按底形与格式保留若干守恒性质
- **Unfinished / scope：** 坐标、网格与守恒量须一起运输
- **Association：** 连续证明到离散验证
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/1912.13314

### L18 — Dorodnitsyn–Kaptsov (2021; preprint 2020), Discrete shallow water equations preserving symmetries and conservation laws

- **Equation：** Eulerian/Lagrangian SV 的离散模型
- **Reduction / optimal system：** 非群分类主任务
- **Method：** 直接构造保守不变格式
- **Conclusion：** 进一步连接表示与数值方案
- **Unfinished / scope：** 不是任意学习模型的自动等变保证
- **Association：** 求解器、网格及守恒律
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/2009.00710

### L19 — Paliathanasis (2020 preprint), Shallow-water equations with complete Coriolis force: Group Properties and Similarity Solutions

- **Equation：** 二维 SV 类含完整 Coriolis 项和纬度参数
- **Reduction / optimal system：** 报告一维最优系；极点联系已有九维情形
- **Method：** 按纬度分支的 Lie 分类
- **Conclusion：** 展示特殊参数处对称扩张
- **Unfinished / scope：** 原式与表格需符号审计；一维最优系不能代表所有二维到 ODE 约化
- **Association：** 参数分层与独立核验
- **阅读状态：** 预印本正文相关段落已读；发表版本待核
- **原文：** https://www.alphaxiv.org/abs/2012.10634

### L20 — Paliathanasis (2022), Lie Symmetry Analysis of the One-Dimensional Saint-Venant-Exner Model

- **Equation：** 一维移动床 SVE；Q=A*u^m
- **Reduction / optimal system：** 一维最优系与相似 ODE
- **Method：** 按通量指数分类、伴随作用
- **Conclusion：** 给出幂通量模型的生成元、约化与闭式解
- **Unfinished / scope：** 文献公式是待验证输入；不得外推到任意 Q 或二维 SVE
- **Association：** 项目起点与 CAS 回归样例
- **阅读状态：** 正文相关段落已读
- **原文：** https://doi.org/10.3390/sym14081679

### L21 — Dorodnitsyn–Kaptsov–Meleshko (2023; preprint 2020), Lie group symmetry analysis and invariant difference schemes of the two-dimensional shallow water equations in Lagrangian coordinates

- **Equation：** 二维 Lagrangian SV，研究二次底形等
- **Reduction / optimal system：** 分类与不变方案；不是任意底全解
- **Method：** Lie/变分分析、保守离散
- **Conclusion：** 连接连续代数与离散结构
- **Unfinished / scope：** J 非零、标号自由度与局部坐标条件不能省略
- **Association：** 二维表示转换与数值层
- **阅读状态：** 正文相关段落已读
- **原文：** https://www.alphaxiv.org/abs/2012.04410

### L22 — Paliathanasis–Leon–Leach (2026), Lie Symmetries and Similarity Solutions for a Shallow-Water Model with Bed Elevation in Lagrange Variables

- **Equation：** 从 SVE 提出的三阶标量材料坐标 PDE
- **Reduction / optimal system：** 一维最优系；行波及其它相似约化
- **Method：** 标量化、Lie 分类、ODE 线性化
- **Conclusion：** 报告一般 m 与 m=3 的对称差别
- **Unfinished / scope：** 必须验证标量式到原三平衡律的双向重构；不能仅靠标题认作等价
- **Association：** 消元—重构交换图核心测试
- **阅读状态：** 正文相关段落已读
- **原文：** https://doi.org/10.3390/math14030433

### L23 — Güngör–Özemir–Torres (2026 preprint), Lie symmetry analysis of the Saint–Venant equations with variable bottom

- **Equation：** 一维固定任意底 SV
- **Reduction / optimal system：** 底形分支、子代数与相似 ODE
- **Method：** Lie 分类、相平面与异宿连接
- **Conclusion：** 二次底上固定岸线的注排水不变解
- **Unfinished / scope：** 不是移动床 SVE 完整分类；边界/非负深度与局部解析需分层
- **Association：** 分类—约化—物理解验证
- **阅读状态：** 预印本相关正文已读
- **原文：** https://www.alphaxiv.org/abs/2610.34129

### L24 — Aksenov–Druzhkov (2019), Symmetries of the equations of two-dimensional shallow water over a rough bottom

- **Equation：** 二维固定底 SV
- **Reduction / optimal system：** 群分类；最优系待核
- **Method：** 确定系统；细目待全文
- **Conclusion：** 作为后续二维分类的前置文献
- **Unfinished / scope：** 不得与2020期刊论文视为独立新分类而重复计数成果
- **Association：** 连接 L14 的会议前篇
- **阅读状态：** 作者书目核实；正文待读
- **原文：** https://doi.org/10.1088/1742-6596/1205/1/012002

### L25 — Aksenov–Druzhkov (2019), Contact symmetries and conservation laws of the first order of the equation of one-dimensional shallow water over a rough bottom in Lagrange variables

- **Equation：** 一维材料坐标固定底 SV
- **Reduction / optimal system：** 接触对称；最优系待核
- **Method：** 接触分类与守恒律；细目待全文
- **Conclusion：** 扩展点对称之外的结构
- **Unfinished / scope：** 不能直接作为 Eulerian 点对称结果
- **Association：** 接触支线及 L11 对照
- **阅读状态：** 作者书目核实；正文待读
- **原文：** https://doi.org/10.1088/1742-6596/1392/1/012001

### L26 — Aksenov–Druzhkov (online 2020; author list 2021), Symmetries and Conservation Laws of the Equations of Two-Dimensional Shallow Water over Uneven Bottom

- **Equation：** 二维固定任意底 SV
- **Reduction / optimal system：** 核与扩张分类
- **Method：** 超定系统相容性
- **Conclusion：** 联合呈现对称与守恒律分类
- **Unfinished / scope：** 与 L14 等结果重叠；出版年版本需在正式参考文献中统一
- **Association：** 分类与守恒律关联汇编
- **阅读状态：** 出版页摘要已读
- **原文：** https://doi.org/10.1007/978-3-030-50302-4_7

### L27 — Satapathy–Raja Sekhar (2022), Analytic solutions for (2+1)-dimensional shallow water equations with flat bottom through Lie symmetry approach

- **Equation：** 二维平底浅水
- **Reduction / optimal system：** 二维子代数最优分类
- **Method：** 伴随作用的树结构
- **Conclusion：** 摘要报告不变解及部分行波解
- **Unfinished / scope：** 全文尚未核验；不得直接接受峰形解等物理声明
- **Association：** 最优系树算法的直接先例
- **阅读状态：** 出版页摘要已读
- **原文：** https://doi.org/10.1140/epjp/s13360-022-03373-4

### L28 — Liu–Zhang (2022), Axisymmetric solutions of the shallow water equations with bottom topography

- **Equation：** 二维浅水，轴对称底形为逆半径的二次函数
- **Reduction / optimal system：** 轴对称与自相似约化；非完整 Lie 分类
- **Method：** 稳态解处理近原点奇性
- **Conclusion：** 摘要报告全正时间有界弱解族
- **Unfinished / scope：** 固定底弱解；不能当作移动床环域解析芽
- **Association：** 径向模型、奇性与弱解分支
- **阅读状态：** 出版页摘要已读
- **原文：** https://doi.org/10.1007/s40687-022-00312-8

### L29 — Cheviakov–Zhao (2024), Shallow Water Models and Their Analytical Properties

- **Equation：** 多类浅水模型的书章
- **Reduction / optimal system：** 细目待全文
- **Method：** 分析性质综合
- **Conclusion：** 文献扩展阅读入口
- **Unfinished / scope：** 未读全文，不能据题名断言其具体分类范围
- **Association：** 补全跨模型引用网络
- **阅读状态：** 出版社及作者书目核实；正文待读
- **原文：** https://doi.org/10.1007/978-3-031-53074-6_3

### L30 — Chirkunov–Dobrokhotov–Medvedev–Minenkov (2014), Exact solutions of one-dimensional shallow-water equations over a flat or inclined bottom

- **Equation：** 一维平/斜底 SV
- **Reduction / optimal system：** 精确解；最优系细目待核
- **Method：** 细目待全文
- **Conclusion：** 特殊底形解构造的补读入口
- **Unfinished / scope：** 本轮只核查书目
- **Association：** 平/线性底线性化与解支线
- **阅读状态：** 期刊书目核实；正文待读
- **原文：** https://doi.org/10.4213/tmf8607

## 10. 本轮补查对新颖性判断的影响

Satapathy–Raja Sekhar (2022) 的出版摘要明确提出用树结构处理二维最优子代数的伴随分类。因此，“用树自动组织最优系”本身也不能直接作为新贡献；需阅读全文比较树节点、完备性证明与本项目参数分层、数据反馈、重构证据的区别。Liu–Zhang (2022) 为径向问题的弱解与近轴奇性提供独立参照，适合补充环域正深度解析 chart 的局限。上述两篇目前只核查出版摘要，不能代替全文审计。
