# HDD 之前各步瘦身流程、依赖信息与粒度说明

## 一、整体流程（main.py 中 HDD 之前的顺序）

```
Tracer → Usage → SymbolGraph(pre) → PackageEntrySlimmer → 补全 covered_lines_map → SymbolGraph(完整) → ASTRewriter → HDD
```

| 步骤 | 依赖的信息 | 是否依赖覆盖 | 瘦身粒度 | 作用范围 |
|------|------------|--------------|----------|----------|
| **Tracer** | lambda.py、library_paths | — | 无瘦身，只采集 | 跑一次 lambda，得到库内哪些文件的哪些行被执行 |
| **Usage** | lambda.py 的 AST、library_paths | 否 | 无瘦身，只分析 | 得到「入口用了库的哪些符号」 |
| **SymbolGraph (pre)** | library_paths、covered_lines_map、target_usage | 覆盖+usage 都依赖 | 无瘦身，只建图 | 计算 live 符号、required_root_exports 等 |
| **PackageEntrySlimmer** | target_usage、symbol_graph（pre） | **有覆盖才跑** | **包级（根 __init__.py）** | 只改每个库的**根目录 __init__.py** 一个文件 |
| **补全 covered_lines_map** | 库内所有 .py 路径 | — | 无瘦身 | 给未在 tracer 结果里的文件填 `set()` |
| **SymbolGraph (完整)** | 同上，用补全后的 covered_lines_map | 是 | 无瘦身 | 再次建图，供 ASTRewriter 和后续 HDD 用 |
| **ASTRewriter** | covered_lines_map、symbol_graph | **有覆盖才跑** | **文件级 × 语句级** | 对库内**每个有 module_info 的 .py** 做 AST 重写 |

---

## 二、各步依赖信息详解

### 1. Tracer

- **输入**：`target_script`（lambda.py）、`library_paths`（待瘦身库根目录列表）。
- **输出**：`covered_lines_map`：`dict[文件绝对路径, set[行号]]`，表示该文件哪些行在「跑一次 lambda」时被执行过。
- **实现要点**：用 `coverage` 在子进程里跑 lambda，只统计 `library_paths` 下的 .py；超时则返回空。
- **粒度**：**行级**（仅用于“是否执行过”，不做瘦身）。

### 2. Usage

- **输入**：`target_script`、`library_paths`（仅用库名）。
- **输出**：`target_usage`：`dict[库名, set[属性名]]`。例如 `{'chdb': {'session'}}` 表示 lambda 里用了 `chdb.session`（或 `from chdb import session` 等）。
- **实现要点**：解析 lambda.py 的 AST，遍历 `Import`/`ImportFrom`/`Attribute`/`Call(getattr/hasattr)` 等，收集对库的顶层属性访问。
- **粒度**：**符号级**（包名 + 属性名），无瘦身。

### 3. SymbolGraph（pre / 完整）

- **输入**：`library_paths`、`covered_lines_map`、`target_usage`。
- **输出**：  
  - `live_symbols`：每个模块里「从 target_usage + 覆盖到的符号」出发，沿 import/ref 传递闭包得到的“活”符号。  
  - `required_root_exports(library_name)`：所有 live 模块里，通过「从根包 import 的符号」反推根包必须导出的名字。  
  - `import_render_for_root(library_name, attr)`：根包某个属性是字面量还是从子模块 import，用于 PackageEntrySlimmer 生成 `from .x import y`。  
  - `is_live_symbol(module_name, name)`：某模块某符号是否 live。
- **依赖覆盖**：覆盖参与 `_seed_live_symbols`（覆盖到的语句上的名字会进 seeds），进而影响 live_symbols 和 required_root_exports。
- **粒度**：图/符号级，无瘦身。

### 4. PackageEntrySlimmer

- **依赖**：  
  - `target_usage`：根包“至少”要暴露哪些名字（如 `session`）。  
  - `symbol_graph.required_root_exports(library_name)`：其它 live 模块从根包 import 的名字，根包也要导出。  
  - `symbol_graph.import_render_for_root(library_name, attr)`：每个 attr 是字面量还是子模块 import。
- **条件**：仅当 `any(covered_lines_map.values())` 为真时才执行（有行级覆盖才敢重写包入口）。
- **做什么**：只改写**每个库的根 __init__.py** 一个文件；用 `used_attrs = target_usage + required_root_exports`，按 `import_render_for_root` 生成：  
  - 字面量 → `attr = value_src`  
  - 子模块/子包 → `from .submodule import name [as export_name]` 或 `from . import a, b`  
  - 最后写 `__all__ = [ ... ]`。  
  原有内容全部被替换，不做逐行保留。

### 5. ASTRewriter

- **依赖**：  
  - `covered_lines_map`：每个文件哪些行被覆盖。  
  - `symbol_graph`：live 符号、模块的 providers/symbols/covered_stmt_refs、all_exports 等。
- **条件**：仅当 `any(covered_lines_map.values())` 为真时才执行。
- **做什么**：对**库内每个 .py**（有 module_info 的）做一次 **AST 重写**，按**顶层语句**逐条处理（见下节）。
- **粒度**：**文件级 × 语句级**（每个顶层节点：保留 / 换成 pass / 缩成 pass+docstring）。

---

## 三、瘦身粒度与具体举例

### 粒度 1：包级（PackageEntrySlimmer）—— 只动「根 __init__.py」一个文件

- **粒度**：**一个库只改一个文件**：`<库根>/__init__.py`。  
- **内容粒度**：整文件重写，不是“删几行”，而是用「最小需要的 import + __all__」整体替换。

**例子（chdb，target_usage={'chdb': {'session'}}）**：

- 原来根 `__init__.py` 可能有：`query`、`sql`、`to_df`、`ChdbError`、`from . import dbapi, session, udf, utils`、大段 `__all__` 等。
- required_root_exports 会包含：lambda 用的 `session`，以及 live 链里从 chdb 根 import 的符号（例如某处 `from chdb import query` 则要保留 `query`）。
- Slimmer 生成的新根 __init__ 大致形态：
  - 字面量：`chdb_version = ('2', '0', '4')` 等若被需要会保留为 `attr = ...`。
  - 子包：`from . import dbapi, session, udf, utils` 或按需只写 `from .session import Session` 等。
  - `__all__ = ["session", "query", ...]` 只列 used_attrs。
- **不涉及**：子包下的 `session/__init__.py`、`dbapi/__init__.py` 等，都不在这一步改。

---

### 粒度 2：文件级 × 语句级（ASTRewriter）—— 每个 .py 的「顶层语句」逐条决定保留/替换

- **粒度**：**单文件内按「顶层 AST 节点」**（每条 import、assign、class、function、Expr 等）决定：  
  - 保留原样  
  - 整条换成 `pass`  
  - 或（函数/类）只保留 docstring + 函数体/类体缩成 `pass`。
- **不做的**：不做“删某一行”或“删函数里某几句”；要么整条语句保留，要么整条变成 pass（或缩体）。

**具体规则与例子**：

| 节点类型 | 保留条件 | 否则 |
|----------|----------|------|
| **Import** | 任一带入的名字被覆盖 或 是 live 或 在 covered_stmt_refs 或（模块 live 且在该模块 loaded_names） | 该 import 整条 → `pass`；若部分保留则只留需要的 alias |
| **ImportFrom** | 同上（含 `from x import *` 时按 names_needed_from_star 收缩为显式名字） | 整条 → `pass` 或 只保留需要的 alias |
| **FunctionDef / ClassDef** | 该节点行与 covered 有交 或 该名字是 live 或 特殊双下方法/有装饰器则保留 | **保留**；否则 **整颗节点** 的 body 缩成 `pass`（可保留首行 docstring） |
| **Assign / AnnAssign** | 行被覆盖 或 左侧某名字是 live；若赋的是 `__all__` 则按 live 重写为最小列表 | 整条 → `pass` |
| **AugAssign**（如 __all__ +=） | 覆盖或非 exact 则保留 | → `pass` |
| **Expr**（如 __all__.append） | 同上 | → `pass` |
| 其他顶层节点 | 行在 covered 里则保留 | → `pass` |

**例子 1：import**

- 原：`from . import dbapi, session, udf, utils`  
- 若只有 `session` 是 live/被覆盖用到，则重写后可能变成：`from . import session`，其它别名删掉；若一个都不需要则整句变 `pass`。

**例子 2：函数**

- 原：`def to_df(r): ... 多行 ...`  
- 若 `to_df` 所在行未覆盖且不是 live，则整颗函数变成（可选保留首行 docstring）`def to_df(r): pass`（或 docstring + pass）。

**例子 3：赋值**

- 原：`engine_version = str(_chdb.query(...))`  
- 若该行未覆盖且 `engine_version` 不是 live，则整条 → `pass`。

**例子 4：__all__**

- 若根 __init__ 有 `__all__ = ["PyReader", "ChdbError", "query", ...]`，且 live 只有 `query`、`session` 等，则重写为 `__all__ = ["query", "session", ...]`（仅保留 live 中的公开名）。

---

## 四、依赖与粒度小结表

| 步骤 | 依赖信息 | 需要覆盖才跑 | 瘦身粒度 | 举例 |
|------|----------|--------------|----------|------|
| Tracer | lambda + 库路径 | — | 无（行级采集） | 得到 chdb/__init__.py 的 {1,2,66,67,...} |
| Usage | lambda AST | 否 | 无（符号级） | {'chdb': {'session'}} |
| SymbolGraph | 路径+覆盖+usage | 覆盖参与 live 种子 | 无 | live_symbols['chdb.session'] = {'Session'}, ... |
| PackageEntrySlimmer | usage + symbol_graph | 是 | **包级**：只改根 __init__.py 一整份 | chdb/__init__.py 整文件 → 最小 import + __all__ |
| ASTRewriter | 覆盖 + symbol_graph | 是 | **文件×语句级**：每个 .py 的每条顶层语句 | 某文件里未覆盖的 `def foo` → `def foo(): pass`；未用 import → pass |

---

## 五、和 HDD 的衔接

- **HDD Fast path**：对「覆盖为空的文件」整文件改成 `pass`，粒度是**整个 .py 文件**。  
- **HDD Detailed**：对「有覆盖的文件」做 Def-Use + Bundle，在**单文件内**按**语句/声明**为单元做增删，粒度比 ASTRewriter 更细（可以只删一簇依赖的 stmt，而不是整函数体缩成 pass）。

因此：**HDD 之前的瘦身** = **包级（根 __init__ 整文件重写）+ 文件×语句级（每文件顶层 AST 节点保留/ pass/ 缩体）**；**不**做行级、也不做“函数内删几行”的粒度。

---

## 六、有覆盖的文件 vs protected files（与 HDD Detailed 的关系）

- **covered files（有覆盖的文件）**：`covered_lines_map` 里**至少有一行**被 tracer 执行到的文件；这些文件会进入 Detailed HDD 的 `files_to_process`，做 Def-Use/Bundle 剪枝。
- **protected files**：所有「**所在模块**在 `live_symbols` 里非空」的模块对应的**文件路径**的集合：  
  `protected_files = { info.filepath for info in symbol_graph.module_infos.values() if symbol_graph.live_symbols.get(info.module_name) }`  
  即：该 .py 对应的模块有“活”符号（被 usage 或覆盖链用到），就视为 protected。

**关系**：**有覆盖的文件 ⊆ protected files**（在正常一次 pass 下）。

原因：`live_symbols` 的种子来自 (1) **覆盖**：某文件某行被覆盖 → 该文件对应模块里、定义在这几行上的符号会加入 seeds → 该模块进入 live；(2) **target_usage**：入口用到的根包符号及其传递依赖。所以只要某个**文件**有至少一行被覆盖，该文件所属的**模块**就至少有一个符号因覆盖被加入 seeds，该模块就有 live，该文件的路径就会在 `protected_files` 里。因此所有进入 Detailed HDD 的“有覆盖的文件”都属于某个 live 模块，即都是 protected。

**之前的行为**：Detailed HDD 里曾对 `if filepath in protected_files: continue`，即**跳过所有 protected 文件**。于是所有“有覆盖的文件”都被跳过，Detailed HDD 实际处理文件数为 0（log 里 “HDD detailed pruning will process 0 covered files” 中的 0 是“真正去 _prune_file 的文件数”，因为 19 个 covered 全被 skip 掉了）。  
**当前行为**：已去掉该跳过逻辑，Detailed HDD 也会对 protected 文件做 Def-Use/Bundle 剪枝（例如根 __init__.py、session/__init__.py 等），因此有覆盖的文件现在都会被实际处理。
