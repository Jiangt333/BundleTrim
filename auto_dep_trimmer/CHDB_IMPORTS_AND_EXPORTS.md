# chdb 包：query 来源、依赖与导出说明

## 一、`query` 从哪里来

chdb 里有两层「query」：

1. **包顶层 `query`（最源头）**  
   - **定义位置**: `chdb/__init__.py` 第 66–78 行  
   - **含义**: 模块级函数 `def query(sql, output_format="CSV", path="", udf_path=""):`，内部调用 C 扩展 `_chdb.query(...)`，是对底层引擎的 Python 封装。  
   - 同文件里有 `sql = query`，所以 `query` 和 `sql` 是同一个函数。

2. **Session 的 `.query` 方法**  
   - **定义位置**: `chdb/session/state.py` 第 42–46 行  
   - **实现**: `Session.query(self, sql, fmt="CSV", udf_path="")` 内部调用的是上面包顶层的 `query`：  
     `return query(sql, fmt, path=self._path, udf_path=udf_path)`  
   - **依赖**: `session/state.py` 文件开头有 `from chdb import query`，这里的 `query` 就是 `chdb/__init__.py` 里的那个函数。

因此：**chdb 的 query 的“源头”是 `chdb/__init__.py` 里定义的那个函数，它再调用 `_chdb.query`；Session.query 只是带 path 的包装。**

---

## 二、各子包依赖与导出

### 1. 根包 `chdb`（`chdb/__init__.py`）

| 依赖进来 | 导出出去（含 __all__） |
|----------|------------------------|
| `from . import _chdb` | `query`, `sql`, `PyReader`, `ChdbError`, `chdb_version`, `engine_version`, `to_df`, `to_arrowTable`, `dbapi`, `session`, `udf`, `utils` |
| `from . import dbapi, session, udf, utils` | 子包作为对象暴露 |

- 顶层定义的 `query`、`to_df`、`to_arrowTable`、`ChdbError` 等都在本文件；子包通过 `from . import dbapi, session, udf, utils` 挂到包命名空间。

### 2. `chdb.session`

| 文件 | 依赖 | 导出 |
|------|------|------|
| `session/__init__.py` | `from .state import Session` | `Session`（__all__ = ["Session"]） |
| `session/state.py` | `from chdb import query` | （不直接对外，供 Session 用） |

- **Session** 在 `state.py` 定义；**Session.query** 调的就是 `chdb/__init__.py` 里的 `query`。

### 3. `chdb.dataframe`

| 文件 | 依赖 | 导出 |
|------|------|------|
| `dataframe/__init__.py` | `from .query import Table, pandas_read_parquet`；需要 pyarrow/pandas | `Table`, `query`(=Table.queryStatic), `sql`, `pandas_read_parquet` |
| `dataframe/query.py` | `from chdb import query as chdb_query` | `Table`, `pandas_read_parquet` 等 |

- 这里的 `query`/`sql` 是 **Table.queryStatic**，和包顶层的 `query` 不同，但底层会用到 `chdb_query`（即根包 query）。

### 4. `chdb.dbapi`

| 文件 | 依赖 | 导出 |
|------|------|------|
| `dbapi/__init__.py` | `from .constants import FIELD_TYPE`；`from . import connections as _orig_conn`；`from .. import chdb_version` | `Connect`/`Connection`、常量（STRING/BINARY/…）、`get_client_info` 等 |

- 实现分散在 connections、cursors、constants 等模块。

### 5. `chdb.udf`

| 文件 | 依赖 | 导出 |
|------|------|------|
| `udf/__init__.py` | `from .udf import chdb_udf, generate_udf` | `chdb_udf`, `generate_udf` |

### 6. `chdb.utils`

| 文件 | 依赖 | 导出 |
|------|------|------|
| `utils/__init__.py` | `from .types import *` | __all__: `flatten_dict`, `convert_to_columnar`, `infer_data_type`, `infer_data_types` |

---

## 三、__init__.py 是不是“暴露给外部用的”？

**是。** 在 Python 里：

- `import chdb` 或 `from chdb import session` 会执行 **chdb/__init__.py**；
- 该文件顶层定义的变量、以及 `from . import dbapi, session, udf, utils` 引入的子包，都会挂在 `chdb` 这个包命名空间下；
- `__all__` 表示“通过 `from chdb import *` 会导出哪些名字”（很多工具也会参考它做 API 文档/补全）。

所以根包的 **chdb/__init__.py** 就是 chdb 对外的“门面”：谁用 `from chdb import query` 或 `from chdb import session`，拿到的都是 __init__.py 里暴露出来的名字。

---

## 四、version-numpy/lambda.py 里的 query？

**version-numpy/lambda.py 里没有使用 chdb，也没有名为 query 的 chdb 依赖。** 该 lambda 只用了：

- `time`, `logging`, `numpy`
- 没有 `import chdb` 或 `from chdb import ...`

因此 **不存在“version-numpy 里的 query 依赖 chdb 哪个文件”** 的说法。

若你指的是 **chdb-olap 的 lambda**（`chdb-olap/lambda.py`），则：

- 使用的是：`from chdb import session as chs` → `sess = chs.Session()` → `sess.query(...)`  
- 这里的 **query** 是：
  - **模块**: `chdb.session`
  - **对象**: `Session` 的实例方法
  - **定义**: **chdb/session/state.py** 里的 **Session.query** 方法（第 42–46 行）  
- 该方法内部调用的函数是 **chdb/__init__.py** 里定义的顶层 **query** 函数（即对 `_chdb.query` 的封装）。

总结：chdb-olap lambda 里的 `sess.query` → 来自 **chdb/session/state.py** 的 **Session.query** 方法 → 内部调用 **chdb/__init__.py** 的 **query** 函数。
