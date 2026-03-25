# Auto-Trimmer 库内分支覆盖优化说明

## 1. 背景与目标

本次优化聚焦一个核心问题：

- 过去 LLM 测试生成主要围绕 `lambda.py`/`handler` 的业务分支（A/B）
- 对依赖库内部分支（C/D）缺乏显式引导
- 结果是：业务分支可能覆盖了，但库内关键分支未覆盖，进而影响 HDD 剪枝安全性

优化目标：

1. 给 LLM 提供“可到达的库内分支提示”（静态）
2. 在 Tracer 阶段产出“库内分支覆盖状态”（运行时）
3. 在日志和下一轮 LLM prompt 中持续反馈“哪些库分支仍未覆盖”
4. 支持开关与限额，控制大仓库/大依赖下的性能成本

---

## 2. 功能总览

### 2.1 新增能力（MVP）

- **库分支静态提示注入**（Library AST Branch Hints）
  - 从 `handler` 中解析对依赖库的静态调用
  - 定位库源码中的函数/方法
  - 提取控制流分支（`if/while/for/try/match` 等）
  - 以结构化 hints 注入 LLM 的初始/增量/契约 prompt

- **Tracer 分支覆盖采集**（branch=True）
  - 在库路径范围内启用 coverage 的分支模式
  - 输出每文件缺失分支弧摘要（missing arcs）
  - 形成 `branch_summary` 提供日志和下一轮 LLM 使用

- **结构化分支覆盖日志**
  - 每次 Tracer 后输出 `[Branch coverage]` 段
  - 汇总：测量文件数、缺失分支文件数、总缺失分支弧数
  - 列出部分缺失分支样本
  - 尝试将“静态库分支 hint”与“运行时缺失分支行”对照

- **增量 prompt 新增 branch_coverage_hint**
  - 下一轮 LLM 生成 additional tests 时，会看到“上一轮缺失分支摘要”
  - 使 LLM 从“按文件低覆盖补齐”升级为“按分支缺口补齐”

### 2.2 保留的边界（本期不做）

- **按用例级别 branch 覆盖归因（test1/test2 对应哪条分支）**未在本期实现
  - 需要每用例单独跑 tracer，成本高
  - 目前是“整套件级（suite-level）”分支覆盖

---

## 4. 参数与默认行为（CLI 优先）

当前已改为**命令行参数控制，默认启用**。

### 4.1 CLI 参数

- `--lib-branch-hints` / `--no-lib-branch-hints`
  - 默认：开启
  - 作用：是否注入库分支静态提示到 LLM

- `--trace-branch-coverage` / `--no-trace-branch-coverage`
  - 默认：开启
  - 作用：Tracer 是否采集库分支覆盖

- `--lib-branch-max-call-targets N`
  - 默认：24
  - 作用：静态分析最多解析多少个库调用目标

- `--lib-branch-max-hints-total N`
  - 默认：120
  - 作用：总库分支 hint 上限（进入 prompt 前）

### 4.2 环境变量（兼容）

底层模块仍读取环境变量；`main.py` 会将 CLI 选项桥接到这些 env：

- `AUTO_TRIMMER_LIB_BRANCH_HINTS`
- `AUTO_TRIMMER_TRACE_BRANCH_COVERAGE`
- `AUTO_TRIMMER_LIB_BRANCH_MAX_CALL_TARGETS`
- `AUTO_TRIMMER_LIB_BRANCH_MAX_HINTS_TOTAL`
- 另有原有 `AUTO_TRIMMER_LLM_BRANCH_HINT_LIMIT` 仍生效（最终序列化上限）

---

## 5. 如何运行

### 5.1 默认启用（推荐）

```bash
python main.py --target-dir <YOUR_TARGET_DIR> --with-llm
```

### 5.2 显式关闭分支优化（排障/对照）

```bash
python main.py --target-dir <YOUR_TARGET_DIR> --with-llm   --no-lib-branch-hints --no-trace-branch-coverage
```

### 5.3 调大限额（覆盖探索更积极）

```bash
python main.py --target-dir <YOUR_TARGET_DIR> --with-llm   --lib-branch-max-call-targets 48   --lib-branch-max-hints-total 240
```

### 5.4 契约流程同样支持

```bash
python main.py --target-dir <YOUR_TARGET_DIR> --with-llm-contract
```

---

## 6. 日志怎么看

### 6.1 新增关键日志

- LLM 注入日志：
  - `[LLM tests] ... library_branch_hints injected: x/y`
- 分支覆盖日志：
  - `[Branch coverage] library: files_measured=... files_with_missing_branches=... total_missing_branch_arcs=...`
  - `[Branch coverage]   file=... missing_branches=... sample=[(a,b), ...]`

### 6.2 结果解读

- `files_with_missing_branches` 持续下降：说明库内分支覆盖在改善
- `total_missing_branch_arcs` 持续下降：说明 LLM 新用例逐步触达更多库分支
- 若长期不降：
  - 说明提示不足以驱动到目标分支，或分支触发条件复杂
  - 可提高限额，或在契约中增加更强约束（event 区间、枚举值、边界值）

---

## 7. 示例（A/B 业务分支 + C/D 库分支）

业务：
- `value>10` -> `process_large(value)`
- 否则 -> `process_small(value)`

库：
- `process_large`: `if x>100` (C) else (D)

旧策略可能只生成：
- `value=20`（走 A + D）
- `value=5`（走 B）

新策略会额外看到库分支 hint（`x>100`）与未覆盖分支摘要，倾向补充：
- `value=200`（走 A + C）

从而减少“库中分支未覆盖即被误剪”的风险。

---

## 8. 实现效果与收益

### 8.1 预期收益

- **更强的测试驱动瘦身安全性**：从“行覆盖导向”提升到“分支缺口导向”
- **更好的迭代反馈闭环**：上一轮缺口可直接反馈给下一轮 LLM
- **可控性能成本**：支持禁用、限额、降级

### 8.2 当前验证情况

- 参数解析已生效（`main.py --help` 可见新参数）
- 单元测试新增并通过：
  - `test_library_branch_coverage.py`
  - 与现有 `test_contract_two_phase.py` 一起通过

---

## 9. 已知限制与注意事项

1. **静态解析能力有限**
   - 对动态调用（`getattr`、反射、运行时拼接）无法精确定位

2. **Tracer 分支覆盖仅针对库路径**
   - MVP 重点是库内分支，业务分支仍主要靠 `handler` AST hints

3. **suite-level，不是 per-test 归因**
   - 目前无法直接回答“哪条测试覆盖了哪条分支”
   - 如需该能力，需要二期实现按用例单独 tracer

4. **性能权衡**
   - 大依赖（如大型 cryptography 生态）下，分支 tracing 与静态解析都会增开销
   - 可用 `--no-*` 或限额控制

---

## 10. 推荐实践

1. 先以默认参数跑 1~2 轮，观察 `[Branch coverage]` 指标变化
2. 若无明显提升：
   - 提高 `--lib-branch-max-call-targets`
   - 提高 `--lib-branch-max-hints-total`
3. 若耗时过高：
   - 先关 `--trace-branch-coverage`，保留 `--lib-branch-hints`
4. 若仍无法覆盖关键库分支：
   - 在契约中手工补边界值测试（比纯 prompt 依赖更稳）

---

## 11. 后续可选增强（建议）

- 二期：`AUTO_TRIMMER_BRANCH_COVERAGE_PER_TEST` / `--branch-coverage-per-test`
  - 输出 `test_name -> covered_branch_arcs`
- 针对“未覆盖分支”自动生成最小 counterexample 候选输入（半符号化）
- 引入分支收益评分，限制“低收益高成本”测试样本增长

---

## 12. 快速命令清单

```bash
# 默认启用分支优化
python main.py --target-dir <DIR> --with-llm

# 关闭分支优化（对照实验）
python main.py --target-dir <DIR> --with-llm --no-lib-branch-hints --no-trace-branch-coverage

# 增加静态提示上限
python main.py --target-dir <DIR> --with-llm --lib-branch-max-call-targets 48 --lib-branch-max-hints-total 240

# 契约流程
python main.py --target-dir <DIR> --with-llm-contract
```
