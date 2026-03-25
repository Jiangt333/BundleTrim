# 外环每轮「本轮 trim 结束 · 覆盖率与瘦身率」日志指标说明

**日志上下文**：外环第 N 轮在 **`run_trim_passes`（Tracer → … → HDD，可含多轮 inner pass）全部完成之后**打印；因此标题为「本轮 trim 结束」，**不是**仅 Tracer 之后。其中「覆盖率」来自**最后一趟 inner pass** 的 Tracer 结果（`pass_covered` / `coverage_hint`）。

**统计范围**：在 `target_dir` 下递归遍历 `.py`，并跳过 `tmp/`、`log/`、`__pycache__/`、`.autotrim_fixtures/`、路径中含 `.bak`/`.origbak` 的目录等（见 `llm_integration.py` 中 `_metrics_walk_skip_directory`）。

**实现参考**：[llm_integration.py](../llm_integration.py)、[trim_pipeline.py](../trim_pipeline.py)、[core/hdd.py](../core/hdd.py)。

**示例**：以下「举例」列可参考某次运行第 1 轮日志，如 `compression_20260324/auto_trimmer_steps.log` 中 `17761 -> 932` 等。

**符号约定**（下表公式列统一用可读写法，不依赖 LaTeX 渲染）：

- `B`：字节总数；`L`：总行数；`N`：非空行数；`S`：AST 语义语句数；`A`：包导出名数。
- 下标 `start` / `end`：本轮 trim 前 / 后；`baseline` / `now`：外环首次采样 / 当前。
- `w_a, w_n, w_t, w_b`：综合加权权重。**默认已和为 1**：**0.38 / 0.27 / 0.10 / 0.25**（AST / 非空行 / 导出名 / 字节）。若通过环境变量修改任一项，则四者**再归一化**使和为 1。

---

## 1. 瘦身与综合指标

| 指标（日志中的名称） | 含义 | 计算公式 | 计算方式（实现） | 反映什么 | 为什么需要 | 举例 |
| --- | --- | --- | --- | --- | --- | --- |
| **瘦身率(本轮)**（bytes） | 相对**本轮 trim 前**的体积下降比例 | **(B_start − B_end) ÷ B_start**；若 **B_start = 0** 则比例为 **0** | `total_py_bytes`：对范围内每个 `.py` 的 `os.path.getsize` 求和；round 起止各算一次 | 磁盘上源码字节层面的收缩 | 直观可读；长字符串/注释会影响 bytes | 17761→932 → **94.75%** |
| **瘦身率(相对 baseline 累计)**（bytes） | 相对**外环第一次采样**的累计体积下降 | **(B_baseline − B_now) ÷ B_baseline** | `initial_py_bytes` 在进外环前记一次；每轮用当前 `total_py_bytes` | 从任务开始累计瘦了多少 | 看总体进度；第 1 轮常与「本轮」相同 | baseline 17761 → now 932 |
| **行瘦身率(本轮)** | 总行数（含空行）下降比例 | **(L_start − L_end) ÷ L_start** | 逐文件读行，`total_lines += 1` | 文本规模（含空行） | 比 bytes 少受编码干扰，仍含空行 | 590→54 |
| **非空行瘦身率(本轮)** | 非空行下降比例 | **(N_start − N_end) ÷ N_start** | 行 `strip()` 非空则 `nonempty_lines += 1` | 实质代码行大致少了多少 | 更接近「可读代码量」 | 482→49 |
| **AST 语义语句瘦身率(本轮)** | 语义 AST 语句数下降比例 | **(S_start − S_end) ÷ S_start** | 每文件 `ast.parse`；`Pass` 不计；类/函数/异步递归进 body；块首模块级 docstring 的 `Expr` 跳过 | 结构复杂度少了多少 | HDD/重写删结构，AST 比行数更稳 | 156→17 |
| **AST 语义语句瘦身率(相对 baseline 累计)** | 相对外环初始 AST 的累计下降 | **(S_baseline − S_now) ÷ S_baseline** | 分母固定为 `initial_ast_stmts` | 从任务开始结构累计瘦了多少 | 与本轮 AST 对照，看是否持续减结构 | 第 1 轮常与本轮相同 |
| **包导出名数瘦身率(本轮/累计)** | 各库 `__init__.py`「导出规模」下降比例 | **(A_start − A_end) ÷ A_start**（累计用 **A_baseline** 与 **A_now**） | 每个 `library_paths`：有字面量 `__all__` 用其长度；否则公开名 fallback，多库**求和** | 对外 API 面缩了多少 | 与 package slimming / `__all__` 一致 | 12→1 |
| **综合瘦身(本轮加权)** | **四种**「本轮」比例的加权和 | **w_a×r_ast + w_n×r_nonempty + w_t×r_attr + w_b×r_bytes,round**<br>其中 **r_bytes,round = (B_start − B_end) ÷ B_start** | 权重 `AUTO_TRIMMER_COMPOSITE_W_AST` / `_W_NONEMPTY` / `_W_ATTRS` / `_W_BYTES` | 单轮结构/代码行/API/**体积** 综合变化 | 单轮摘要标量 | 随权重变化 |
| **综合瘦身(相对 baseline 累计加权)** | **四种**「相对初始」累计比例的加权和 | **w_a×r_ast,cum + w_n×r_nonempty,cum + w_t×r_attr,cum + w_b×r_bytes,cum** | `_composite_cumulative_shrink(...)` | **外环优化目标核心（含 bytes）** | **驱动 `best_composite`、`no_improve`、停机**；改进须超过 `AUTO_TRIMMER_LLM_IMPROVE_EPS`（默认 0.001） | 与上同阶 |

**默认权重设计（和为 1，无需再除）**

| 维度 | 默认权重 | 侧重 |
| --- | --- | --- |
| AST 语义语句 | **0.38** | 最能反映 Tracer+HDD 删掉的可执行/声明结构 |
| 非空行 | **0.27** | 可读代码体量 |
| 字节 | **0.25** | 磁盘上 `.py` 体积（含注释/长串等噪声，略低于 AST） |
| 包导出名 | **0.10** | `__init__` 公开 API 面，常随 import 裁剪变化，作辅助 |

- 算式：**w_a×r_ast + w_n×r_nonempty + w_t×r_attr + w_b×r_bytes**（默认 **w** 之和为 1）。

---

## 2. HDD oracle 汇总

| 字段 | 含义 | 计算公式 / 规则 | 计算方式 | 反映什么 | 为什么需要 | 举例 |
| --- | --- | --- | --- | --- | --- | --- |
| **attempts** | 本轮所有 inner pass 中 HDD oracle **总调用次数** | 各 pass 计数**相加** | `trim_pipeline` 聚合 `get_oracle_stats()` | HDD 试探强度 | 作通过率分母 | 如 **70** |
| **pass_strict** | **returncode == 0** 的次数 | **计数** | `subprocess.run` 成功退出 | 严格意义测试通过 | 可信成功 | 如 **37** |
| **fail_nonzero** | **returncode ≠ 0** 的次数 | **计数** | 失败时记 snippet | 试探失败、回滚 | 看剪枝难度 | 如 **33** |
| **timeouts** | 超过 `AUTO_TRIMMER_HDD_ORACLE_TIMEOUT_SECONDS`（默认 **180s**）的超时次数 | **计数** | trial 级仍按失败处理并回滚该 trial；final 级按“两道门”参与判定 | 用例/依赖是否过慢 | 识别压力/规模问题 | 如 **0** |
| **nonblocking_failures** | 被判定为 Gate B（压力/规模类）的失败次数 | **计数** | 如 `CompressionError`、超大输入、timeout 等，记录但不作为语义破坏依据 | 压力失败频度 | 避免“压力样例误阻断瘦身” | — |
| **strict_ok_rate** | 严格通过率 | **pass_strict ÷ attempts**（attempts = 0 时记 **0**） | 日志中 ×100 为百分比 | 严格成功率 | 评估稳定性 | 如 **52.86%** |
| **timeout_rate** | 超时占比 | **timeouts ÷ attempts** | 与日志中文说明一致 | 超时频率 | 与 strict 并列阅读 | — |

---

## 3. Tracer 覆盖率

| 指标 | 含义 | 计算公式 | 计算方式 | 反映什么 | 为什么需要 | 举例 |
| --- | --- | --- | --- | --- | --- | --- |
| **覆盖行实例总数** | 各文件「至少被执行过」的**不同行号个数**之和 | **对所有文件 f 求和：len(L_f)**，L_f 为文件 f 的覆盖行号集合 | `_coverage_total_lines`：对 `pass_covered` 每 path 的 `lines`（set）取 `len` 再相加；**同一行在同一文件内多次执行仍只计 1** | 当前 `data.json` 全量用例下库内「有痕迹」的行数 | 看触达范围；与 HDD fast 相关 | 如 **35** |
| **库内有行覆盖文件数 / 库内统计文件数** | 至少一条覆盖行的文件数 ÷ 库内统计文件数 | **有覆盖文件数 ÷ 库内文件总数**（均由 hint 统计） | `_compute_coverage_hint` | 多少文件**完全未被**当前套件碰到 | 解释 fast 成 `pass` 等 | 如 **3 / 5** |
| **相对上一轮覆盖率变化** | 与上一轮 trim 后同一指标对比 | **Δ行数总和**、**Δ非零覆盖文件数** | 外环保存 `prev_cov_lines` / `prev_cov_nz` | 新用例或 trim 是否改变触达 | 指导补测 | 第 1 轮：无上一轮可比 |

---

## 4. 停机与基线

| 指标 | 含义 | 公式 / 规则 | 反映什么 | 为什么需要 |
| --- | --- | --- | --- | --- |
| **历史最佳 total_py_bytes** | 至今最小字节总量 | 若本轮更小则**更新**（与 composite 刷新独立） | 字节历史最优 | 辅助观察 |
| **历史最佳 composite_cumulative** | 至今最大累计加权瘦身 | 若 **composite_cumulative > best + improve_eps** 则更新且 **no_improve = 0** | **主优化目标（含 bytes）** | 驱动外环是否还在变好 |
| **meaningful_round** | 本轮是否算「有意义」 | **improve_eps ≤ 0** 或 **round_composite ≥ improve_eps** | 是否视为有效工作轮 | 与内部逻辑一致 |
| **初始化综合瘦身基线** | 首次建立 **best_composite** | 首轮无历史 best 时，令 **best = 当前 composite_cumulative** | 外环优化起点 | 后续比较与 **no_improve** |

相关环境变量（节选）：

- `AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS`（默认 3）
- `AUTO_TRIMMER_LLM_IMPROVE_EPS`（默认 0.001）
- `AUTO_TRIMMER_COMPOSITE_W_AST` / `_W_NONEMPTY` / `_W_ATTRS` / `_W_BYTES`（默认 0.38 / 0.27 / 0.10 / 0.25，和为 1；与为 0 时回退再归一化）

---

## 5. 阅读小结

- **想判断「剪得狠不狠」**：看 **综合瘦身(累计加权)**（含 bytes），并辅以 AST / 非空行 / 导出名 / bytes 分项。
- **想判断「HDD 难不难」**：看 **attempts、fail_nonzero、strict_ok_rate、timeout_rate、nonblocking_failures**。
- **想判断「测试是否盖住库」**：看 **覆盖行总数** 与 **有覆盖文件数/总文件数**。
- **两道门语义**：Gate A（语义/结构破坏）会阻断并触发回滚；Gate B（压力/规模）只告警，不作为阻断回滚依据。

> **说明**：若希望「覆盖行」与**执行次数**一致，需 Tracer 改为 multiset；当前为**每文件一组已覆盖行号的 set**。

---

## 6. 库内分支提示与分支级 Tracer（可选）

若开启 CLI 默认的库分支功能（`--lib-branch-hints` + `--trace-branch-coverage`，可用 `--no-*` 关闭），日志中会出现 **`[Branch coverage]`** 段，且下一轮 LLM 增量提示会携带压缩后的 **`branch_coverage_hint`**。详见 [LIBRARY_BRANCH_COVERAGE.md](./LIBRARY_BRANCH_COVERAGE.md)。
