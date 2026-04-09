# LLM 测试契约与测试用例生成 — 全流程说明（笔记向）

本文档描述 `auto_dep_trimmer` 中 **「轻量静态信息（AST）+ LLM」** 两阶段流程：**阶段 1 生成测试契约**、**阶段 2 按契约生成 `data.json` 测试用例**，以及 **多轮瘦身外环**。适用于整理笔记、 onboarding 与排错。

---

## 1. 为什么要两阶段？

| 问题 | 做法 |
|------|------|
| LLM 容易编造不存在的绝对路径（如 `/tmp/...`），本地跑不通 | 契约里用 **`@fixture:id`** 占位；**物化器**在 `target_dir` 下自动创建 `.autotrim_fixtures/...` |
| LLM 对 event key、分支描述幻觉 | **AST 摘要**提供确定性 `event_keys`、`branch_hints`、`io_hints`，写入 prompt 并参与 **机器校验** |
| 需要人把关业务语义（分支含义、负例是否合理） | 草案 **`autotrim_test_contract.json`** 可编辑；交互模式下终端 **yes/no** 后再定稿 **`approved`** |

**原则**：静态信息 **grounding + 校验**，不替代 LLM 写 `branches` 等业务描述；人可在 JSON 里补全。

---

## 2. 总览：从代码到瘦身结束

```mermaid
flowchart TB
  subgraph P1["阶段 1：契约"]
    L[lambda.py]
    A[ast_event_summary.build_summary]
    LLM1[LLM: llm_contract_generator]
    D[autotrim_test_contract.json 草案]
    H[人工编辑草案 / 终端 yes-no]
    AP[autotrim_test_contract.approved.json]
    L --> A
    A --> LLM1
    LLM1 --> D
    D --> H
    H -->|inject_static_grounding + validate| AP
  end
  subgraph P2["阶段 2：测试 + 外环"]
    LLM2[LLM: generate_tests_from_contract / generate_additional_tests]
    DJ[data.json]
    M[fixture_materializer]
    V[testcase_validation]
    T[trim_pipeline: Tracer + HDD 多轮]
    AP --> LLM2
    L --> LLM2
    LLM2 --> DJ
    AP --> M
    DJ --> M
    M --> V
    V --> T
    T --> LLM2
  end
```

**一次命令推荐**：`python main.py --target-dir <DIR> --with-llm-contract`  
内含：阶段 1 → 终端确认 → 写 `approved` → 调用与 `--with-llm --use-test-contract` 相同的 `run_llm_trim_loop`。

---

## 3. 如何运行（命令速查）

所有路径均相对于 **`auto_dep_trimmer`** 目录；`--target-dir` 指向 **含 `lambda.py` 的 Lambda 工程根目录**（依赖通常 `pip install -r requirements.txt -t .` 装在同一目录）。

### 3.1 推荐：单命令 + 交互确认

```bash
cd /path/to/auto_dep_trimmer
python main.py --target-dir /path/to/lambda_project --with-llm-contract
```

流程概要：

1. 准备日志、`lambda_autotrim_entry.py`、按需 `pip`、收集 `library_paths`。
2. **阶段 1**：LLM + AST → 写入 **`lambda_project/autotrim_test_contract.json`**。
   - **生成前（可选）**：环境变量 `AUTO_TRIMMER_CONTRACT_USER_NOTES`（多行说明）；交互终端下还会多一行提示，可用自然语言补充要求（无需懂 JSON schema）。
   - **生成后（可选）**：交互终端下可**多轮**输入自然语言，由 LLM **改契约并重写草案**（空行结束）；脚本/CI 可设 `AUTO_TRIMMER_CONTRACT_REVISE_NOTES` 做**一次**修订（见下表）。
3. 终端打印**草案绝对路径**；你**仍可手编**此文件（补充 branches、fixtures、`path_fields` 等），保存。
4. 提示：`审阅并保存后，是否定稿并继续生成测试与瘦身？[yes/no]:`
   - **`yes` / `y`**：重新读取磁盘上的草案 → 注入 `static_grounding` → **校验** → 写入 **`autotrim_test_contract.approved.json`** → 进入阶段 2。
   - **`no` / `n` / 空**：不写 `approved`，不跑阶段 2，退出码 **0**。
5. 若校验失败：打印错误，**不进入阶段 2**，退出码 **1**；修改草案后**再次运行整条命令**（会重新跑阶段 1 的 LLM）。

**注意**：`--with-llm` 与 `--with-llm-contract` **互斥**。

### 3.2 非交互（CI / 管道）

标准输入不是 TTY 时，必须设置：

```bash
export AUTO_TRIMMER_CONTRACT_ASSUME_YES=1   # 或 yes / true / y
python main.py --target-dir /path/to/lambda_project --with-llm-contract
```

仍会执行阶段 1，然后从磁盘读草案、校验、写 `approved`、阶段 2。若需在无人值守下让 LLM **根据自然语言改一版草案**，可同时设置 `AUTO_TRIMMER_CONTRACT_REVISE_NOTES`（见环境变量表）。

### 3.3 仅生成契约草案（不跑测试、不 trim）

```bash
python main.py --target-dir /path/to/lambda_project --generate-contract
```

写出 **`autotrim_test_contract.json`** 后**直接退出**（同样支持生成前 `AUTO_TRIMMER_CONTRACT_USER_NOTES`、生成后交互修订或 `AUTO_TRIMMER_CONTRACT_REVISE_NOTES`）。

### 3.4 已有定稿：只跑「契约模式」LLM 外环

事先准备好 **`autotrim_test_contract.approved.json`**（可手工复制/编辑草案后改名）。

```bash
python main.py --target-dir /path/to/lambda_project --with-llm --use-test-contract
```

**无**阶段 1、**无**终端 yes/no。

### 3.5 无契约：原始 LLM 生成测试

```bash
python main.py --target-dir /path/to/lambda_project --with-llm
```

不读契约文件；首轮用 `generate_initial_tests`，行为与早期版本一致。

### 3.6 仅传统瘦身（无 LLM）

```bash
python main.py --target-dir /path/to/lambda_project
```

---

## 4. 环境变量（LLM 与契约）

| 变量 | 含义 |
|------|------|
| **`AUTO_TRIMMER_LLM_API_KEY`** | 必填（凡调用 LLM 时）。 |
| `AUTO_TRIMMER_LLM_BASE_URL` | OpenAI 兼容 API 根，默认 `https://api.openai.com/v1`。 |
| `AUTO_TRIMMER_LLM_MODEL` | 阶段 2、追加测试等默认模型。 |
| **`AUTO_TRIMMER_LLM_MODEL_CONTRACT`** | 可选；**仅阶段 1 生成契约**用；未设则回退到 `AUTO_TRIMMER_LLM_MODEL`。 |
| `AUTO_TRIMMER_LLM_HTTP_TIMEOUT` / `AUTO_TRIMMER_LLM_HTTP_RETRIES` | HTTP 超时与重试。 |
| **外环停轮** | `AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS`、`AUTO_TRIMMER_LLM_IMPROVE_EPS`、`AUTO_TRIMMER_LLM_MAX_NEW_TESTS`、`AUTO_TRIMMER_MAX_TRIM_PASSES`、`AUTO_TRIMMER_LLM_MAX_ROUNDS` 等（见 `README.md`）。 |
| **`AUTO_TRIMMER_CONTRACT_ASSUME_YES`** | 非 TTY 时等价于对「是否继续」回答 yes；为 1 时跳过生成前/生成后的**交互**提问（仍可读 `USER_NOTES` / `REVISE_NOTES`）。 |
| **`AUTO_TRIMMER_CONTRACT_USER_NOTES`** | 阶段 1 **首次**生成契约时并入 user prompt 的自然语言要求（可与 TTY 单行追加合并）。 |
| **`AUTO_TRIMMER_CONTRACT_REVISE_NOTES`** | 草案写出后 **LLM 修订一轮**的说明（非交互或 `ASSUME_YES` 时常用；交互模式下以终端多轮为准）。 |
| `AUTO_TRIMMER_CONTRACT_REVISE_MAX_ROUNDS` | 交互修订最大轮数，默认 `8`，上限 `20`。 |

本地可把密钥放在 **`auto_dep_trimmer/.env`**（与 `main.py` 同目录），键名同上；未在 shell 中设置的项会被自动加载。

---

## 5. 阶段 1：契约如何生成（技术细节）

### 5.1 确定性输入：AST 摘要（无 LLM）

模块：**`ast_event_summary.py`**，入口 **`build_summary(lambda_path, handler_name="handler")`**。

对**模块顶层**名为 `handler` 的函数体扫描：

| 字段 | 含义 |
|------|------|
| `event_keys` | `event["k"]`、`event.get("k", ...)` 等；`event` 别名默认：`event`, `e`, `payload`, `data`。`get(变量)` 时 **`event_get_dynamic: true`**，不把变量当 key。 |
| `branch_hints` | **递归**遍历 handler 体内所有语句块：记录 **`if`**（含 `elif`/`else` 链上每个 `if` 的 **test**）、**`while` 条件**、**`for` / `async for`**（`for tgt in iter` 整句摘要）、**`try:`**、各 **`except`**（类型/`as`）、**`with` 上下文表达式**；Python 3.10+ 还有 **`match` 主题**与各 **`case`**（含 `guard`）。嵌套 **`def` / `class` 体内的控制流也会扫**。每条为 `kind` + `snippet`（约 120 字符）+ `line`。 |
| `io_hints` | 启发式：`os.walk`、`open(`、`os.path.join`、`Path(` / `pathlib` 等 → 如 `filesystem_walk`, `file_read`。 |
| `handler_name` | 解析到的 handler 名。 |

该 JSON **必填**进入阶段 1 的 user prompt，并在后处理写入契约的 **`static_grounding`**（以 AST 为准）。

### 5.2 LLM 调用

模块：**`llm_contract_generator.py`**  

- **System prompt**：要求输出**单个 JSON 对象**（契约），含 `schema_version`、`lambda_hint`、`branches`、`event_rules`、`fixtures`、`path_fields`、`negative_tests` 等；**禁止**随意杜撰机器绝对路径；若有 `filesystem_walk` 类 hint 需有含文件的目录夹具等。  
- **User 内容**：`lambda.py` 全文 + **AST 摘要 JSON** + 可选 `requirements.txt` 全文。  
- **解析**：从模型返回中提取首个 JSON 对象（与 `llm_test_generator._safe_extract_first_json_object` 同类逻辑）。  
- **后处理**：  
  1. **`inject_static_grounding(contract, ast_summary)`** — 覆盖/填充 `static_grounding.event_keys_from_ast`、`branch_hint_count`。  
  2. **`validate_contract(contract, ast_summary)`** — 不通过则 **log + 带错误摘要再请求 LLM 一次**（最多两轮）。

### 5.3 阶段 1 输出文件

| 文件 | 说明 |
|------|------|
| **`{target_dir}/autotrim_test_contract.json`** | 草案（`--generate-contract` 或 `--with-llm-contract` 阶段 1 写入）。 |

---

## 6. 定稿与校验（交互「yes」之后）

1. **读取**磁盘上的 **`autotrim_test_contract.json`**（支持你手工改动后的版本）。  
2. **`inject_static_grounding`** 再次执行（保证与当前 `lambda.py` 一致）。  
3. **`validate_contract`**（见下一节）。  
4. 成功则写入 **`autotrim_test_contract.approved.json`**（格式化 JSON）。  
5. 进入 **`run_llm_trim_loop(..., use_test_contract=True)`**，内部会 **再次** `load_resolved_contract` + `validate_contract`（双保险）。

---

## 7. 契约 JSON：字段说明与校验规则

当前 **`schema_version` 必须为 `1`**。校验实现见 **`contract_schema.py`**。

### 7.1 顶层常用字段

| 字段 | 说明 |
|------|------|
| `schema_version` | 固定 `1`。 |
| `lambda_hint` | 建议含 `handler`、`event_top_level_keys`（给人/LLM 看，校验不逐项强制所有子键）。 |
| **`static_grounding`** | 工具写入：`event_keys_from_ast`、`branch_hint_count`。 |
| **`extra_keys_allowed`** | **字符串数组**；AST 未扫到但业务存在的 event key 放这里，否则 `required_keys` 不能引用。 |
| **`branches`** | 数组：`id`, `description`, 可选 `coverage_hint` — 供阶段 2 LLM 尽量覆盖（可配合 `context._autotrim_branch_ids`，handler 可忽略）。 |
| **`event_rules`** | **`required_keys`**：非空字符串数组，每个 key 必须 ∈ **AST `event_keys` ∪ `extra_keys_allowed`**。可选 `optional_keys`、`types`。 |
| **`fixtures`** | 夹具 id → 规格对象（见 §8）。 |
| **`fixtures_extra`** | 与 `fixtures` 合并参与 `@fixture:id` 解析；常用于 `path_literal` / 负例专用 id。 |
| **`path_fields`** | 数组：每项 `event_key` + **`allowed`**（字符串列表）。测试中若 `event` 含该 key，则值必须是 **`allowed` 之一**（常为 `@fixture:xxx`）。`@fixture:id` 必须在 `fixtures`∪`fixtures_extra` 中有定义。 |
| **`negative_tests`** | 负例模板：`id`, `description`, **`expect_failure`**（推荐 `true`）, **`event_template`**（可含 `@fixture:`）。 |

### 7.2 与 AST 的硬约束（摘要）

- `event_rules.required_keys` ⊆ **`static_grounding.event_keys_from_ast`**（以运行时 AST 为准）∪ **`extra_keys_allowed`**。  
- `path_fields[].event_key` 须在 `required` ∪ `optional` ∪ `extra` 或 AST keys 的可接受集合内（实现见代码）。  
- 每个 **`@fixture:id`** 在 **`merge_fixture_defs(fixtures + fixtures_extra)`** 中有定义。

---

## 8. 夹具（fixtures）与物化

模块：**`fixture_materializer.py`**。

### 8.1 三种 `kind`

| `kind` | 作用 |
|--------|------|
| **`directory_with_files`** | `relative_root` 相对 `target_dir`，其下按 `files` 写文件。 |
| **`empty_directory`** | 创建空目录（`relative_root`）。 |
| **`path_literal`** | **只用字段 `path`（字符串）**，不要用 `relative_root`（常见 LLM 错误）。`path` 为相对则解析在 `target_dir` 下；**`"__NONEXISTENT__"`** 表示在 `.autotrim_fixtures/__nonexistent__/` 下生成**不存在**的子路径，用于负例。工具会自动把缺 `path` / 误写 `relative_root` 的 `path_literal` 规范为 `path: __NONEXISTENT__`。 |

文件内容：`encoding` 为 `text` 或 **`base64`**（`data` 为 base64 字符串）。

**安全**：路径必须在 `target_dir` 内（`commonpath`）；`relative_root` 不得含 `..` 或绝对路径。

### 8.2 占位符

- 测试中（及负例模板里）字符串形如 **`@fixture:my_id`**（仅整串匹配，正则 `^@fixture:([a-zA-Z0-9_]+)$`）。  
- **物化**：先创建所有夹具，再递归替换为**绝对路径**；残留未解析占位符 → 校验失败。

**用户无需手建** `.autotrim_fixtures`；工具 **`exist_ok`** 创建并幂等覆盖同名文件。

---

## 9. 阶段 2：测试用例如何生成

模块：**`llm_test_generator.py`**。

### 9.1 首轮：`generate_tests_from_contract`

- **输入**：`lambda.py` 全文、**approved 契约 JSON**、可选 `requirements.txt`、`max_tests`（来自 `AUTO_TRIMMER_LLM_MAX_NEW_TESTS` 等）。  
- **System/User prompt**：要求只输出 JSON，含 **`tests`** 数组；每项含 **`name`, `event`, `context`**；**`path_fields` 所列 key 的值必须 ∈ `allowed`**；尽量覆盖 `branches`；不要裸绝对路径。  
- **后处理**：截断条数、过滤缺字段项。

### 9.2 写入与校验

- 写入 **`{target_dir}/data.json`**：`{"tests": [...]}`。  
- **`validate_candidate_tests(..., contract=contract_dict)`**（**`testcase_validation.py`**）：  
  - **物化**夹具；  
  - **`validate_tests_path_fields`**；  
  - **正例**（无 `expect_failure`）：与已有 `data.json` 合并后跑 **`lambda_autotrim_entry.py`**，期望 **returncode == 0**；  
  - **负例**（`expect_failure: true` 的候选用例）：**逐条单独**跑 entry，期望 **≠ 0**；  
  - 契约里 **`negative_tests`** 且 `expect_failure`：逐条物化模板后同样单独跑，期望 **≠ 0**。  
- 校验过程会 **备份/恢复** `data.json`，避免失败污染。

### 9.3 外环与追加测试

模块：**`llm_integration.py`** → **`run_llm_trim_loop`**。

每轮：

1. **`run_trim_passes`**（Tracer + HDD，多 pass）。  
2. 根据字节变化、`AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS` 等决定是否继续。  
3. 调用 **`generate_additional_tests`**；若 `use_test_contract`，user 末尾 **附加 approved 契约 JSON**，约束路径与分支。  
4. 新用例同样经 **`validate_candidate_tests`**（契约模式下同上）。

入口脚本 **`lambda_autotrim_entry.py`** 由 **`utils/lambda_main.prepare_entry_script`** 生成，逐条读取 `tests[].event` / `tests[].context` 调 `handler`；**额外字段**（如 `expect_failure`）被忽略，不影响执行。

---

## 10. `data.json` 中每条测试的结构

```json
{
  "name": "唯一或可读名称",
  "event": { },
  "context": { }
}
```

契约模式下，`event` 里路径类字段多为 **`@fixture:id`**，校验前会被替换为绝对路径。  
可选：`expect_failure: true`（用于 LLM 输出的负例候选用例；契约里的负例主要在 **`negative_tests`**）。

---

## 11. 完整契约示例（精简、合法示意）

下列仅作笔记参考；真实项目需按你的 `lambda.py` 调整 `required_keys`、fixtures、path_fields。

```json
{
  "schema_version": 1,
  "lambda_hint": {
    "handler": "handler",
    "event_top_level_keys": ["local_path", "folder_name"]
  },
  "static_grounding": {
    "event_keys_from_ast": ["local_path", "folder_name"],
    "branch_hint_count": 2
  },
  "extra_keys_allowed": [],
  "branches": [
    {
      "id": "has_files",
      "description": "目录存在且可遍历",
      "coverage_hint": "使用含文件的目录夹具"
    }
  ],
  "event_rules": {
    "required_keys": ["local_path", "folder_name"],
    "types": {
      "local_path": "string",
      "folder_name": "string"
    }
  },
  "fixtures": {
    "sample_dir": {
      "kind": "directory_with_files",
      "relative_root": ".autotrim_fixtures/sample",
      "files": {
        "readme.txt": { "encoding": "text", "data": "hello" }
      }
    },
    "empty_dir": {
      "kind": "empty_directory",
      "relative_root": ".autotrim_fixtures/empty"
    }
  },
  "fixtures_extra": {
    "nonexistent": {
      "kind": "path_literal",
      "path": "__NONEXISTENT__"
    }
  },
  "path_fields": [
    {
      "event_key": "local_path",
      "allowed": ["@fixture:sample_dir", "@fixture:empty_dir"]
    }
  ],
  "negative_tests": [
    {
      "id": "bad_path",
      "description": "路径不存在时应失败",
      "expect_failure": true,
      "event_template": {
        "local_path": "@fixture:nonexistent",
        "folder_name": "x"
      }
    }
  ]
}
```

> **注意**：保存草案后点 **yes**，工具会**再次**根据当前 `lambda.py` 填写 `static_grounding` 并校验；`required_keys` 必须仍满足 ⊆ AST ∪ `extra_keys_allowed`。

---

## 12. `data.json` 示例片段（契约模式下，写入前）

（路径仍为占位符；物化后变为绝对路径。）

```json
{
  "tests": [
    {
      "name": "walk_sample_dir",
      "event": {
        "local_path": "@fixture:sample_dir",
        "folder_name": "sub"
      },
      "context": {}
    }
  ]
}
```

---

## 13. 日志与排错

| 现象 | 排查 |
|------|------|
| 阶段 1 失败 | 看 `AUTO_TRIMMER_LLM_*`、网络；`auto_dep_trimmer/log/trim_*.log` 与 `target_dir/auto_trimmer_steps.log`。 |
| 契约校验失败 | 对照 §7：`required_keys` 与 AST；`path_fields` 与 `@fixture` 定义；JSON 语法。 |
| 首轮测试校验失败 | `path_fields` 是否允许 LLM 输出的值；夹具是否创建成功；负例是否被 handler 吞掉（不抛错则 returncode 仍为 0）。 |
| 非 TTY 报错 | 设置 `AUTO_TRIMMER_CONTRACT_ASSUME_YES=1`。 |

**调 prompt**：`llm_contract_generator.py`（契约）、`llm_test_generator.py` 中 `CONTRACT_TESTS_*`、`INITIAL_PROMPT_TEMPLATE`、`ADDITIONAL_PROMPT_TEMPLATE` 等。

---

## 14. 源码索引（便于深入）

| 主题 | 文件 |
|------|------|
| CLI、互斥 flag | `main.py` |
| 交互流水线 | `llm_integration.py` → `run_llm_contract_interactive_pipeline` |
| LLM 外环 | `llm_integration.py` → `run_llm_trim_loop` |
| AST 摘要 | `ast_event_summary.py` |
| 契约校验 / 路径 | `contract_schema.py` |
| 阶段 1 LLM | `llm_contract_generator.py` |
| 阶段 2 LLM | `llm_test_generator.py` |
| 物化 | `fixture_materializer.py` |
| 测试运行与分桶 | `testcase_validation.py` |
| 入口脚本生成 | `utils/lambda_main.py` |
| 简要说明 | `README.md` |

---

## 15. 版本说明

文档与当前仓库实现一致；若你升级 CLI 或校验规则，请以 **`contract_schema.py` / `main.py --help`** 为准并同步笔记。

---

*生成用途：个人笔记整理；可复制全文或节选到 Obsidian / Notion 等。*
