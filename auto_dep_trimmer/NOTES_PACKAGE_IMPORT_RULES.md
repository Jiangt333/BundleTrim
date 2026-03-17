# Python 包依赖与导入规律总结（笔记用）

## 一、`__all__` 的作用与局限

| 要点 | 说明 |
|------|------|
| **__all__ 只影响谁** | 仅影响 `from 包 import *` 时导出哪些名字；不影响 `from 包 import 某名字` 或 `import 包; 包.某名字`。 |
| **子包引用根包** | 子包（或任意模块）可直接 `from 根包 import 某名字`，**不需要**该名字出现在根包的 __all__ 里。 |
| **同一对象多个名字** | 如 `sql = query`，两个名字指向同一对象；__all__ 里列两个只是允许两种写法，不会多一份代码。 |

**结论**：__all__ 是“星号导入的名单”，不是“能否被引用的权限”。

---

## 二、包与子包的“上下级”与执行顺序

| 规律 | 说明 |
|------|------|
| **父包先于子包** | 只要用到子包（如 `import chdb.session`），Python 会**先**加载父包 chdb（执行 chdb/__init__.py），**再**加载 chdb.session。 |
| **执行顺序 = 代码书写顺序** | 某个 __init__.py 从上到下执行；遇到 `from . import 子包` 时，**立刻**转去执行该子包的 __init__.py，执行完再回到当前 __init__.py 继续往下。 |
| **子包内其他 .py** | 子包下非 __init__.py 的文件（如 state.py、query.py）**不会自动执行**，只在**第一次被 import 到**时执行（被谁 import 由各 __init__.py 或其它模块的 import 决定）。 |

**结论**：有“父子”加载顺序；具体哪些文件执行、何时执行，完全由 **import 链** 决定。

---

## 三、谁在什么时候执行（按触发方式）

| 你写的代码 | 会执行到的文件（典型顺序） |
|------------|----------------------------|
| `import chdb` 或 `from chdb import xxx` | chdb/__init__.py（若 __init__ 里有 `from . import session` 等，会继续执行各子包 __init__ 及它们 import 的 .py） |
| `import chdb.session` 或 `from chdb.session import Session` | chdb/__init__.py → chdb/session/__init__.py → 若 session/__init__ 里有 `from .state import Session`，则 session/state.py |
| `from chdb.dataframe import Table` | chdb/__init__.py → dataframe/__init__.py → dataframe/query.py（被 __init__ 的 import 触发） |
| `python -m chdb` | chdb/__init__.py（包先被加载）→ **chdb/__main__.py**（仅此种方式会执行 __main__.py） |

**结论**：普通 import **不会**执行 __main__.py；__main__.py 只在 `python -m 包名` 时执行。

---

## 四、循环与跨层依赖

| 规律 | 说明 |
|------|------|
| **根包先定义，再 import 子包** | 根 __init__.py 里通常先定义函数/类（如 query），再 `from . import 子包`；子包里的代码（如 state.py）里再 `from chdb import query` 时，query 已在 chdb 的命名空间中。 |
| **子包可引用根包任意名字** | 不要求根包 __all__ 列出；只要在子包执行时，根包已定义该名字即可（由 import 顺序保证）。 |
| **依赖关系** | “谁 import 谁”决定执行顺序；两个 __all__ 之间无依赖，各自只管自己模块的 `import *`。 |

---

## 五、常见包结构规律（可推广到其他库）

1. **根 __init__.py**：定义或导入顶层 API，再 `from . import 子包1, 子包2, ...`，最后用 __all__ 列出“包对外名字”。
2. **子包 __init__.py**：从本包内其它 .py 做 `from .xxx import ...`，用 __all__ 列出该子包的对外名字。
3. **执行顺序**：谁被 import，谁就从自己的 __init__.py 第一行开始执行；遇到 import 子模块/子包就跳转执行，执行完再返回。
4. **非 __init__ 的 .py**：只在第一次被某条 import 链引用时执行，没有“全包统一先执行完所有 __init__”的全局顺序。

---

## 六、一句话记忆

- **__all__**：只管 `from 包 import *`，不管“能不能被引用”。
- **父子包**：用子包必先执行父包 __init__；只写 `import chdb.session` 也会执行 chdb/__init__.py。
- **__main__.py**：只有 `python -m 包名` 会执行，import 不会。
- **其他 .py**：第一次被 import 到时才执行，顺序由 import 链决定。
