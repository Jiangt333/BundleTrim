# 回滚机制总结（当前实现）

本文仅作表格化摘要；更长说明见 [ROLLBACK_MECHANISM_v1.md](ROLLBACK_MECHANISM_v1.md)；源码见 [library_backup.py](../library_backup.py)、[trim_pipeline.py](../trim_pipeline.py)、[core/hdd.py](../core/hdd.py)。

---

## 1. 两套备份


| 项目                 | `.origbak`                                                                                                                                   | `.bak`                                                                                                 |
| ------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------ | ---------------------------------------------------------------------------------------------------------- |
| **路径**             | `library_path + ".origbak"`（与每个 `library_paths` 项一一对应）                                                                                           | `library_path + ".bak"`                                                                                    |
| **何时创建 / 更新**      | 每次进入 `run_trim_passes`：**先** `cleanup` 再 `backup`，写入当前磁盘上的**整库**；**每个 inner pass 的 HDD 成功结束后**再次 `cleanup` + `backup`，更新为**该 pass 结束后的当前库**。     | 每个 inner pass 执行到 **HDD** 时，在 `HDDController.__init_`_ 里对当前库 **仅拷贝 `.py`** 到 `.bak`（镜像目录结构）。               |
| **内容是什么**          | **整份库目录/单文件**（`copytree` / `copy2`，**不限于 .py**）                                                                              | 仅库内 `.py` 源文件（按相对路径落到 `.bak` 下）。                                                                   |
| **回滚时恢复到「什么时候」的库** | **检查点**：① 若当前是 **第 1 个 inner pass** 且 HDD 失败 → 等价于 **本次 `run_trim_passes` 调用入口瞬间**的库；② 若 **第 k（k≥2）个 pass** HDD 失败 → **第 k−1 个 pass 全部成功结束**后的库。 | **本 pass 的 HDD 阶段开始改文件之前**的 **.py 状态**（本 pass 已跑完 PackageEntrySlimmer + ASTRewriter 之后、HDD 试探尚未提交或需整库撤销时）。 |
| **由谁触发恢复**         | `trim_pipeline`：`hdd.prune` 返回 `False` 时调用 `restore_original_libraries`。                                                                         | `HDDController._restore()`：`prune()` 内 **baseline 失败**或 **final 失败**等路径整库恢复 **.py**（与快照一致）。                |
| **生命周期**           | 入口创建/刷新；**HDD 失败**后 `restore` 再 `cleanup` 删除；**整条 `run_trim_passes` 成功返回前**最后再 `cleanup` 删除。                                                     | **单次 HDD 专用**；`prune` 返回后无论成败，`trim_pipeline` 的 `finally: hdd.cleanup()` **删除** `.bak`。                    |


---

## 2. 全流程各阶段与失败时的行为

范围：**一次 `run_trim_passes` 调用**内，单个 **inner pass**（`Trim pass i`）的顺序。


| 阶段                         | 是否改写磁盘上的库           | 失败 / 异常时（当前实现）                                                                                                        |
| -------------------------- | ------------------- | --------------------------------------------------------------------------------------------------------------------- |
| `run_trim_passes` 入口  | 否（仅写 `.origbak`）    | 若此处之前已异常：无本文档所述机制。                                                                                                    |
| **Tracer**                 | 一般不写库（以采集覆盖为主）      | 抛异常：**无**自动回滚到检查点。                                                                                                    |
| **Usage**                  | 否                   | 同上。                                                                                                                   |
| **SymbolGraph(pre)**       | 否                   | 同上。                                                                                                                   |
| **PackageEntrySlimmer**    | **是**               | 抛异常：**无**分段快照回滚；磁盘可能停留在部分改写状态。                                                                                        |
| **补全 covered_lines_map**   | 否（内存数据结构）           | 同上。                                                                                                                   |
| **SymbolGraph(完整)**        | 否                   | 同上。                                                                                                                   |
| **ASTRewriter**            | **是**               | 抛异常：**无**分段快照回滚。                                                                                                      |
| **HDD：构造 `HDDController`** | 否（生成 `.bak` 快照） | 构造失败：无 `.bak` 清理需求或尚未创建完成（视异常点而定）。                                                                                    |
| **HDD：baseline `_test`**   | 否（尚未改库）             | 失败：`prune` 内 `_restore()` → 所有 .py 回到 `.bak` 快照；再 `restore_original_libraries` → 整库回到 `.origbak` 检查点。            |
| **HDD：fast**               | 是（按文件尝试写成 `pass`）   | 单次 `_test` 失败：**仅该文件**用内存中的原文写回；**不**整库 `_restore()`。试探失败不会用 .bak，也不会用 .origbak。<br>Fast（_fast_prune_file）：在改成 pass\n 之前已经把整文件读进内存变量 original；oracle 失败时把 original 写回该文件。只有这一个文件的「改前内容」，和两套备份无关。                                                                 |
| **HDD：detailed**           | 是（按 trial 写 AST）    | 单次 trial 失败：**仅该文件**写回 detailed 循环中**当前已接受**的版本；**不**整库 `_restore()`。 <br>Detailed（_prune_file）：某次 bundle trial 失败时，用内存里的 current_tree（该文件在本轮 detailed 里已经接受的版本）写回磁盘，相当于只撤销这一次 trial，不是从 .bak/.origbak 恢复。                                                |
| **HDD：final `_test`**      | 否（只跑 oracle）        | 失败：`prune` 内 `_restore()` → 所有 .py 回到 `.bak` 快照；再 `restore_original_libraries` → 整库回到 `.origbak` 检查点。 |
| `prune` 成功之后           | 否（逻辑继续）             | —                                                                                                                     |
| **inner pass 成功收尾**        | 否                   | `cleanup` + `backup` 更新 `.origbak` 为当前库。                                                                          |


**说明**：
- 带 **「无自动回滚」** 的阶段若失败，依赖进程中断时的磁盘现状；**HDD oracle 失败**路径具备 `.bak` + `.origbak` 的成套恢复。
- .bak 只在 prune() 里 _restore() 整库 .py 时用（例如 baseline / final 失败）。
- .origbak 只在 run_trim_passes 里 prune 整体返回 False 后 restore_original_libraries 时用。
所以：Fast/Detailed 单步失败 = 单文件 + 内存状态回滚；整库备份不参与这一步。

---

## 3. 一句话对照

- `.origbak`：一次 `run_trim_passes` 的**跨 pass 检查点**（失败则整库回到检查点）。
- `.bak`：单次 **HDD** 的 **.py 开工快照**（用于撤销**本 pass HDD** 已接受的改动）；`prune` 结束即删。

