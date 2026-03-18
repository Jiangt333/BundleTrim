# Auto-Trimmer 代码整体流程说明

## 一、入口与日志

- **入口**：`main.py` 的 `main()`，参数 `--target-dir` 指向包含 `lambda.py` 和依赖库的目录。
- **日志输出**：
  1. **控制台**：所有 INFO/WARNING/ERROR 同时打到 stdout（通过 `utils.logger.setup_logger()` 的 StreamHandler）。
  2. **target_dir 内**：`<target-dir>/auto_trimmer_steps.log`，与当次运行相关的步骤记录（覆盖、usage、各阶段结果等）。
  3. **时间戳详细 log**：`<auto_dep_trimmer>/log/trim_<测试用例名>_YYYYMMDD_HHMMSS.log`（测试用例名取自 `--target-dir` 的目录名，如 `compression`、`chdb-olap`），与 2 内容一致，且包含 **全流程各阶段 + Detailed HDD 每次尝试剪枝的详细过程**。便于按测试用例与时间区分每次运行、排查单次剪枝结果。

目录 `log/` 在首次需要写时间戳 log 时自动创建。

---

## 二、主流程概览（main.py）

```
1. 解析 --target-dir，挂载上述三种日志（含 log/trim_<ts>.log）
2. 备份库目录 (*.origbak)
3. for pass_idx in 1..MAX_TRIM_PASSES (默认 3):
   a. Tracer → covered_lines_map
   b. Usage → target_usage
   c. SymbolGraph(pre) → 供 PackageEntrySlimmer
   d. [有覆盖] PackageEntrySlimmer → 重写各库根 __init__.py
   e. 补全 covered_lines_map（未出现文件填空 set）
   f. SymbolGraph(完整) → 供 ASTRewriter、HDD、protected_files
   g. [有覆盖] ASTRewriter → 按覆盖+live 重写各 .py 顶层语句
   h. 计算 protected_files（live 符号所在模块对应文件）
   i. HDDController.prune(covered_lines_map) → Fast path + Detailed HDD
   j. [失败] 从 *.origbak 恢复并退出
   k. 固定点检测：若本轮覆盖签名与上一轮相同则 break
4. 删除 *.origbak，打印完成
```

---

## 三、各阶段说明

### 1. Tracer（core/tracer.py）

- **作用**：得到「跑一次 lambda」时，库内哪些文件的哪些行被执行」。
- **实现**：子进程里用 `coverage.Coverage(source=library_paths)` 执行 lambda（`exec_module`），收集后过滤出库路径下的文件与行号，输出 `covered_lines_map`（dict[abs_path, set[line_no]]）。
- **细节**：子进程 **cwd=script_dir**（lambda 所在目录），避免相对路径/import 问题；stdout 用线程读取避免管道阻塞；超时由 `AUTO_TRIMMER_TRACE_TIMEOUT` 控制（默认 300s）。

### 2. Usage（core/usage.py）

- **作用**：从 lambda 的 AST 得到「用了哪些库的哪些符号」。
- **输出**：`target_usage`，例如 `{'chdb': {'session'}}`、`{'snappy': {'compress'}}`。
- **实现**：遍历 Import/ImportFrom/Attribute/Call(getattr/hasattr)，只统计库名对应的顶层属性。

### 3. SymbolGraph（core/symbol_graph.py）

- **作用**：建立库内模块与符号的依赖图，并计算「活符号」和根包必须导出。
- **输入**：library_paths、covered_lines_map、target_usage。
- **输出**：`live_symbols`（每模块的活符号）、`required_root_exports`、`import_render_for_root`、`is_live_symbol` 等，供 PackageEntrySlimmer、ASTRewriter、HDD 使用。
- **活符号**：从 target_usage 与覆盖行上的符号出发，沿 import/ref 传递闭包得到。

### 4. PackageEntrySlimmer（core/package_slimmer.py）

- **条件**：`any(covered_lines_map.values())` 为真时才执行。
- **作用**：只改写**每个库的根 __init__.py**，用「target_usage + required_root_exports」和 `import_render_for_root` 生成最小 import 与 `__all__`，整文件替换。

### 5. ASTRewriter（core/rewriter.py）

- **条件**：同上，有覆盖才执行。
- **作用**：对库内每个 .py 做 AST 重写：按顶层语句（Import、Assign、FunctionDef、ClassDef 等）结合覆盖与 live 决定保留或替换为 pass/缩体，并可能收缩 `__all__`、import 列表等。

### 6. HDDController（core/hdd.py）

- **作用**：在「包级 + 语句级」瘦身之后，再做两层剪枝并用 Oracle 校验。
- **Fast path**：对「覆盖为空的文件」逐个整文件改成 `pass`，每次改完跑一次 `python lambda.py`（Oracle）；通过则保留，否则回滚。**Protected 文件不参与 Fast path。**
- **Detailed HDD**：对「有覆盖的文件」（含 protected）做 **Def-Use + Bundle 剪枝**：
  - 对当前 AST 建 Def-Use；从每个顶层声明出发算出一个「bundle」（该声明 + 被其依赖的语句）。
  - 按 body 从后往前，尝试把该 bundle 内所有语句替换为 pass/占位；写回文件后跑 Oracle。
  - **通过**：保留此次剪枝，用 trial 作为新的 current_tree，本文件继续下一轮 while。
  - **失败**：回滚文件，并**在同一 log 中记录**此次尝试的内容与失败原因（见下）。

**Oracle**：`subprocess.run([python, lambda.py], cwd=script_dir, timeout=60)`；returncode==0 为通过，超时当前实现视为「通过」。失败时最近一次错误摘要存在 `_last_oracle_error`，供 Detailed HDD 写入 log。

---

## 四、Detailed HDD 在 log 中的详细记录

以下内容会同时写入 **target_dir 的 auto_trimmer_steps.log** 和 **log/trim_YYYYMMDD_HHMMSS.log**（因为都使用同一 logger）：

- 每个文件的入口：`HDD detailed pruning file: <filepath>`。
- **每次尝试剪枝**：
  - `HDD 触发依赖感知剪枝：节点 <主节点描述> 连同其 <n_deps> 个依赖节点被打包测试`
  - `[Detailed HDD] 尝试剪枝: 文件=..., 主节点=..., 依赖数=..., body索引=[...], bundle内容=[...]`
- **每次 Oracle 结果**：
  - 通过：`[Detailed HDD] Oracle 通过 -> 已应用此次剪枝 (...)` 及 `Bundle 剪枝成功：...`
  - 失败：`[Detailed HDD] Oracle 失败 -> 已回滚. 失败原因摘要: <最近一次 Oracle 错误摘要>`
- 若写入 trial 失败：`[Detailed HDD] 写入 trial 失败，跳过本 bundle`。
- 每个文件结束：`HDD detailed slimming applied to <filepath>`。

通过「主节点、依赖数、body 索引、bundle 内容」和「通过/失败 + 失败原因摘要」，可以完整复现每次剪枝尝试与结果。

---

## 五、数据流简图

```
lambda.py + target_dir
        │
        ▼
   Tracer ──────────────────► covered_lines_map (file → set(line))
        │
        ├──────────────────► Usage ──► target_usage (lib → set(attr))
        │
        ▼
   SymbolGraph(pre) ────────► live_symbols, required_root_exports, ...
        │
        ▼
   PackageEntrySlimmer ─────► 各库根 __init__.py 重写
        │
        ▼
   补全 covered_lines_map
        │
        ▼
   SymbolGraph(完整) ────────► protected_files, 供 ASTRewriter / HDD
        │
        ▼
   ASTRewriter ─────────────► 各 .py 顶层语句保留/pass/缩体
        │
        ▼
   HDDController.prune()
        │
        ├─ Fast path: 未覆盖文件 → 整文件 pass，Oracle 校验
        │
        └─ Detailed HDD: 有覆盖文件 → Def-Use + Bundle 逐 bundle 尝试替换，Oracle 校验
                                    → 每次尝试与结果写入 log/trim_<ts>.log
        │
        ▼
   固定点检测 → 下一 pass 或结束
```

---

## 六、关键文件与职责

| 文件 | 职责 |
|------|------|
| **main.py** | 入口；日志挂载（含 log/trim_<ts>.log）；库备份/恢复；循环 Tracer→Usage→SymbolGraph→Slimmer→Rewriter→HDD；固定点检测。 |
| **core/tracer.py** | 子进程跑 lambda + coverage，产出 covered_lines_map；cwd、超时、管道读取。 |
| **core/usage.py** | 解析 lambda AST，产出 target_usage。 |
| **core/symbol_graph.py** | 建图、live 符号、required_root_exports、import_render_for_root。 |
| **core/package_slimmer.py** | 仅重写各库根 __init__.py。 |
| **core/rewriter.py** | 按覆盖+live 重写各 .py 顶层 AST。 |
| **core/hdd.py** | Fast path（整文件 pass）+ Detailed HDD（Def-Use bundle 剪枝）；Oracle；**每次 Detailed HDD 尝试的内容与结果写入 logger（即同时进 log/trim_<ts>.log）**。 |
| **utils/logger.py** | 提供同名 logger（AutoTrimmer），供 main 与 hdd 共用。 |

上述流程与日志行为一致地体现在当前代码中；时间戳 log 文件名格式为 `trim_<测试用例名>_YYYYMMDD_HHMMSS.log`，便于按测试用例与时间区分每次运行。
