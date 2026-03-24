# 回滚机制说明：`.origbak`、`.bak` 与全流程失败点

本文描述 [`trim_pipeline.py`](../trim_pipeline.py) 一次 `run_trim_passes` 调用内，以及 [`core/hdd.py`](../core/hdd.py) 的 `HDDController.prune()` 内部，**磁盘上的库代码**在失败时会回到什么状态。

---

## 1. 两套备份分别是什么

| 备份路径 | 由谁创建 | 内容是什么 | 生命周期 |
|----------|----------|------------|----------|
| **`library_path + ".origbak"`** | [`library_backup.py`](../library_backup.py)，由 `run_trim_passes` 调用 | **整份库目录/单文件**（`copytree` / `copy2`，**不限于 .py**） | 每次 `run_trim_passes` **入口**会先 `cleanup` 再 `backup`，得到**本次调用的起点快照**；**每个 inner pass 成功结束后**会再次 `cleanup` + `backup`，把快照**更新为「上一 pass 全部成功后的当前库」**。 |
| **`library_path + ".bak"`** | `HDDController.__init__` 内 `_snapshot_python_sources` | **仅当前库里的 `.py` 源文件**（按路径镜像到 `.bak` 侧） | **每个 inner pass 进入 HDD 阶段时**新建/覆盖；`prune()` 返回后无论成败，在 `trim_pipeline` 的 **`finally: hdd.cleanup()`** 里**删除**（临时快照，不长期保留）。 |

**记忆口诀**：

- **`.origbak`**：**整条 `run_trim_passes` 的「检查点」**——失败时把整个库拉回到**最近一次成功 pass 结束后的状态**，或（若第一轮就失败）拉回到**本次 `run_trim_passes` 刚开始时**的库。
- **`.bak`**：**单次 HDD 的「开工底稿」**——只服务当前这一次 `prune()`，用于在 HDD 内部把**整库 .py** 从「HDD 开始改之前」恢复回来；**不**等价于「从未瘦身的原始工程」。

---

## 2. `run_trim_passes` 的时间线与 `.origbak` 何时更新

```
进入 run_trim_passes
    → cleanup(.origbak) 再 backup → 磁盘库状态记为 **T_entry**

for pass_idx = 1, 2, …:
    Tracer / Usage / SymbolGraph → 一般不改库文件
    PackageEntrySlimmer → 可能改库
    ASTRewriter → 可能改库
    HDDController 构造 → 拍 **.bak** = 当前磁盘上的库（仅 .py），记 **T_preHDD(pass)**

    hdd.prune()
        成功 → 库为 **T_postHDD(pass)**
        失败 → 见第 3、4 节；随后流水线还会 **restore(.origbak)**

    若 prune 成功:
        cleanup(.origbak) + backup → **.origbak 更新为 T_postHDD(pass)**（即本 pass 验收通过后的库）

若全部成功结束:
    最后再 cleanup(.origbak)（成功后不再保留检查点）
```

因此：

- **第 1 个 inner pass 的 HDD 若失败**：`.origbak` 里仍是 **`T_entry`**（本次 `run_trim_passes` 被调用瞬间的库，**尚未**经过本 pass 的 Slimmer/Rewriter/HDD 成功提交）。
- **第 k 个 inner pass 的 HDD 若失败**（k≥2）：`.origbak` 里是 **第 k−1 个 pass 完全成功结束后的库**（**不包含**第 k  pass 里 Slimmer/Rewriter 已写盘但未通过 HDD 最终验收的改动——因为失败后会用 `.origbak` 整体覆盖回去）。

---

## 3. 何时回滚到 `.origbak`，何时用 `.bak`

### 3.1 回滚到 `.origbak`（`restore_original_libraries`）

**触发条件**：[`trim_pipeline.py`](../trim_pipeline.py) 中 **当前 inner pass** 的 `hdd.prune(...)` 返回 **`False`**。

**效果**：用 `.origbak` **整体覆盖** `library_paths` 指向的库（与 `backup_original_libraries` 时一致：目录则 `rmtree` 再 `copytree`，单文件则 `copy2`）。

**回到的时间点**：

- **第一轮 HDD 就失败**：回到 **`T_entry`**（本次 `run_trim_passes` 入口备份）。
- **第 k 轮 HDD 失败**（k≥2）：回到 **第 k−1 轮 pass 成功结束后的库**（见上节）。

**注意**：在调用 `restore_original_libraries` 之前，`prune()` 内部往往已经做过一次 **`.bak` 全库恢复**（见下）。两次恢复的关系是：

1. 先（在 `prune` 内）用 `.bak` 把库恢复到 **「本 pass 的 HDD 开始改之前」**（仍含本 pass 的 Slimmer/Rewriter 结果）。
2. 再（在 `trim_pipeline` 内）用 `.origbak` 把库恢复到 **「检查点」**，从而**连本 pass 的 Slimmer/Rewriter 一并撤销**（除非检查点恰好等于该状态——仅当没有更外层的 origbak 差异时）。

### 3.2 使用 `.bak`（`HDDController._restore`）

**触发条件**：仅在 **`prune()` 内部**，且属于下面两类（见第 4 节）。

**效果**：把 **`.bak` 里保存的所有 .py** 拷回对应 `library_paths`（与构造 `HDDController` 时快照一致）。

**回到的时间点**：**当前 inner pass 里，HDD 阶段开始之前**的 .py 状态，即本 pass 已经跑完 **PackageEntrySlimmer + ASTRewriter**（以及 Tracer 等）之后、**HDD 尚未对任何文件做持久化试探之前**（baseline 失败时实际上还未改文件，`.bak` 与磁盘仍一致；final 失败时则会撤销本 pass HDD 累积接受的所有 .py 修改）。

**`.bak` 删除**：`trim_pipeline` 在 `try/finally` 里 **`hdd.cleanup()`**，**无论 `prune` 成功与否**都会删掉 `.bak` 目录；删的是**临时快照**，不影响已经执行过的 `_restore()` 或 `restore_original_libraries` 对**工作库**的写回。

---

## 4. HDD 内部：baseline / fast / detailed / final 失败各回滚到哪里

以下均在 **同一次 `prune()`** 内，且 **`.bak` 快照已固定**为 **T_preHDD = 本 pass HDD 开始前的 .py 状态**。

### 4.1 Baseline oracle 失败（`prune` 开头第一次 `_test()`）

- **尚未**对任何库文件做 HDD 剪枝写入。
- 调用 **`_restore()`**：用 `.bak` 覆盖 live（通常与当前磁盘一致，属安全冗余）。
- **`prune()` 返回 `False`** → 外层再 **`restore_original_libraries`** → 回到 **`.origbak` 检查点**（第 1  pass 则 `T_entry`，否则上一 pass 成功末态）。

### 4.2 Fast 阶段：某个 `_fast_prune_file` 试探失败

- 对该文件：先写成 `pass\n`，再 `_test()`；若失败或超时，**把该文件内容从内存中的 `original` 写回**（**单文件回滚**，不调用整库 `_restore()`）。
- 其它文件不受影响。
- **只有**当后续 **Final** 失败或 baseline 已失败时，才会整库 `_restore()` / 外层 `.origbak`。

### 4.3 Detailed 阶段：某个 bundle trial 的 oracle 失败

- 对该文件：trial 写入失败后，**`_write_tree(current_tree, filepath)`** 把该文件恢复为**本文件在 detailed 循环中当前已接受的 AST 版本**（**单文件级**回滚到「本文件本轮 detailed 已稳定版本」）。
- **不**因为单次 trial 失败而调用整库 `_restore()`。

### 4.4 Final oracle 失败（`prune` 末尾最后一次 `_test()`）

- Fast + Detailed 已全部跑完，磁盘上可能累积了多步已接受的修改。
- 调用 **`_restore()`**：**整库 .py** 从 **`.bak`（T_preHDD）** 恢复 → **撤销本 pass 内 HDD 接受的所有 .py 变更**。
- **`prune()` 返回 `False`** → 外层 **`restore_original_libraries`** → 库再到 **`.origbak`**，即再撤销本 pass 的 **Slimmer/Rewriter**（相对检查点而言）。

---

## 5. HDD 以外阶段失败时有没有自动回滚？

| 阶段 | 是否改库 | 失败时（当前实现） |
|------|----------|-------------------|
| Tracer | 通常仅采集覆盖 | 若抛异常：**无**专门回滚；磁盘保持已进入本 pass 后的状态（若前面已改库则可能不一致）。 |
| Usage / SymbolGraph | 只读分析 | 同上。 |
| PackageEntrySlimmer | **会改库** | 若 `slim()` 中途抛异常：**无**中间快照回滚。 |
| ASTRewriter | **会改库** | 若 `rewrite()` 中途抛异常：**无**中间快照回滚。 |

**结论**：**结构化、可预期的「瘦身失败」**主要体现在 **HDD 的 oracle 失败**路径上，此时有 **`.bak` + `.origbak` 双重恢复**。**Slimmer/Rewriter 中途崩溃**不在本文档所述的回滚范围内，需依赖版本管理或手动恢复。

---

## 6. 流程图（简化）

```mermaid
flowchart TD
  entry[run_trim_passes 入口]
  orig1[cleanup + backup 到 .origbak 检查点 T_checkpoint]
  pass[Inner pass: Slimmer + Rewriter]
  bak[HDDController 拍 .bak 于 T_preHDD]
  prune[prune: baseline / fast / detailed / final]
  ok{prune 成功?}
  upd[cleanup + backup 更新 .origbak 为当前库]
  next{还有下一 pass 且未固定点?}
  fail_restore_bak[HDD._restore 从 .bak 可选]
  fail_orig[restore_original_libraries 从 .origbak]
  endok[成功返回 cleanup .origbak]
  endfail[失败返回]

  entry --> orig1
  orig1 --> pass
  pass --> bak
  bak --> prune
  prune --> ok
  ok -->|是| upd
  upd --> next
  next -->|是| pass
  next -->|否| endok
  ok -->|否| fail_restore_bak
  fail_restore_bak --> fail_orig
  fail_orig --> endfail
```

（`prune` 失败路径上，**fast/detailed 单步失败**多数只动单文件；**整库 `_restore()`** 在 baseline/final 类失败时使用，见第 4 节。）

---

## 7. 与 LLM 外环的关系（便于对照日志）

- **一次外环「第 N 轮」**通常调用 **一次** `run_trim_passes`。
- 该轮 **开始时**磁盘库状态 = 上一轮 trim 成功结束后的状态（或首轮初始）。
- 本轮 **`run_trim_passes` 入口**的 `.origbak` 备份 = **本轮 trim 尚未执行时**的库。
- 因此：**外环层面「整轮 trim 失败」**时，库会回到 **「本轮 `run_trim_passes` 调用前」**；**不是**自动回到「整个项目从未瘦身」的最初版本，除非那一状态恰好就是该检查点。

---

## 8. 相关源码位置

| 行为 | 文件与位置 |
|------|------------|
| `.origbak` 备份 / 恢复 / 清理 | [`library_backup.py`](../library_backup.py) |
| `run_trim_passes` 检查点与失败恢复 | [`trim_pipeline.py`](../trim_pipeline.py) L77–78, L176–184, L186–187, L198 |
| `.bak` 快照、`_restore`、`prune`、fast/detailed 单文件回滚 | [`core/hdd.py`](../core/hdd.py) `__init__` / `_snapshot_python_sources` / `_restore` / `prune` / `_fast_prune_file` / `_prune_file` |
| HDD 结束后删除 `.bak` | [`trim_pipeline.py`](../trim_pipeline.py) `finally: hdd.cleanup()` |
