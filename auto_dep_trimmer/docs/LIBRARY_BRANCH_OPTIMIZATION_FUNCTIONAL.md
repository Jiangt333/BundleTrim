# 库内分支覆盖优化（LLM + 静态提示 + 分支覆盖日志）

## 1. 它解决什么问题

在 Auto-Trimmer 里，LLM 生成的测试用例主要覆盖业务 `handler` 的分支；但依赖库内部的分支（如库函数里的 `if/else`）可能仍未被触发，导致后续基于覆盖的裁剪风险变大。

本优化让系统：

- 给 LLM 注入“可能触达的库内分支（静态提示）”
- 让 Tracer 在依赖库上采集“分支级覆盖缺口（runtime）”
- 在每轮日志里给出库内分支缺口摘要，用于下一轮 LLM 的补测

> 备注：当前实现是 **整套件（suite-level）** 分支覆盖，不区分哪个用例触发了哪条分支。

## 2. 功能开关（默认启用）

从 `main.py` 运行时可用 CLI 控制（默认都开启）：

### 2.1 静态库分支提示（给 LLM）

- 启用：`--lib-branch-hints`
- 关闭：`--no-lib-branch-hints`

### 2.2 分支级覆盖采集（给日志 + 下一轮 prompt）

- 启用：`--trace-branch-coverage`
- 关闭：`--no-trace-branch-coverage`

### 2.3 限额（避免分析/提示过大）

- `--lib-branch-max-call-targets N`（默认 24）：最多分析多少个库调用目标
- `--lib-branch-max-hints-total N`（默认 120）：库分支提示条数上限

## 3. 如何运行

### 3.1 常规使用（推荐）

```bash
python main.py --target-dir <YOUR_TARGET_DIR> --with-llm
```

### 3.2 关闭库分支优化（做对照实验）

```bash
python main.py --target-dir <YOUR_TARGET_DIR> --with-llm   --no-lib-branch-hints --no-trace-branch-coverage
```

### 3.3 调大限额（当库分支提示不够时）

```bash
python main.py --target-dir <YOUR_TARGET_DIR> --with-llm   --lib-branch-max-call-targets 48   --lib-branch-max-hints-total 240
```

### 3.4 契约模式（use-test-contract）也支持

```bash
python main.py --target-dir <YOUR_TARGET_DIR> --with-llm-contract
```

## 4. 日志怎么读

在每次 Tracer 之后，你会看到类似：

- `[LLM tests] ... library_branch_hints injected: x/y ...`
- `[Branch coverage] library: files_measured=... files_with_missing_branches=... total_missing_branch_arcs=...`
- 若存在缺口，会继续输出每个文件的示例：
  - `[Branch coverage]   file=<xxx>.py missing_branches=... sample=[...]`

这些缺口摘要会被压缩进下一轮 LLM 的 additional prompt（`branch_coverage_hint`），帮助生成更可能触达库内未覆盖分支的事件输入。

## 5. 一个直观例子

业务：

- `handler` 分支 A 会调用库 `lib.process_large(x)`

库：

- `process_large` 内部还有 `if x > 100`（库分支 C）和 `else`（库分支 D）

以前可能只测到 `x=20`（走 D），没有测到 `x=200`（走 C）。

现在系统会：

- 静态提示库里 `if x > 100` 的分支可能可触达
- Tracer 在分支覆盖层面提示该文件仍有 missing branch arcs
- LLM 在下一轮倾向生成能触发该库分支 C 的输入

## 6. 当前限制

- 分支缺口是 **整套件累计** 的（不支持“test1 覆盖 C / test2 覆盖 D”这种归因）
- 静态库提示依赖“handler 到库函数的静态可解析调用形状”，对动态/反射调用支持较弱

