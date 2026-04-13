"""
LLM-driven outer loop: expand data.json at the start of each outer round (round>=2), then run trim_pipeline,
stop on a weighted composite shrink score (AST / nonempty lines / package exports / bytes).
Invoked from main.py when --with-llm is set.
"""

from __future__ import annotations

import ast
import hashlib
import json
import logging
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

from .testcase_validation import validate_candidate_tests
from .llm_test_generator import (
    DEFAULT_API_KEY,
    generate_additional_tests,
    generate_initial_tests,
    generate_tests_from_contract,
)
from analysis.library_branch_report import build_branch_coverage_hint
from pipeline.trim import run_trim_passes


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def _metrics_walk_skip_directory(rel_root: str) -> bool:
    """Skip log/tmp/cache, fixture dirs, and HDD/library backup trees for net metrics."""
    if rel_root.startswith("log") or rel_root.startswith("tmp") or rel_root.startswith("__pycache__"):
        return True
    if rel_root.startswith(".autotrim_fixtures"):
        return True
    if any(seg.endswith(".bak") or seg.endswith(".origbak") for seg in rel_root.split(os.sep)):
        return True
    return False


def total_py_bytes(target_dir: str, exclude_names: Optional[set] = None) -> int:
    target_dir = os.path.abspath(target_dir)
    exclude_names = exclude_names or set()
    total = 0
    for root, _, files in os.walk(target_dir):
        rel_root = os.path.relpath(root, target_dir)
        if _metrics_walk_skip_directory(rel_root):
            continue
        for fn in files:
            if not fn.endswith(".py"):
                continue
            if fn in exclude_names:
                continue
            path = os.path.join(root, fn)
            try:
                total += os.path.getsize(path)
            except OSError:
                pass
    return total


def total_py_lines(target_dir: str, exclude_names: Optional[set] = None) -> Tuple[int, int]:
    """
    Return (total_lines, nonempty_lines) over `.py` files under target_dir.
    Excludes tmp/log/__pycache__ and HDD/library backup dirs (`.bak/.origbak`).
    """
    target_dir = os.path.abspath(target_dir)
    exclude_names = exclude_names or set()
    total_lines = 0
    nonempty_lines = 0
    for root, _, files in os.walk(target_dir):
        rel_root = os.path.relpath(root, target_dir)
        if _metrics_walk_skip_directory(rel_root):
            continue
        for fn in files:
            if not fn.endswith(".py"):
                continue
            if fn in exclude_names:
                continue
            path = os.path.join(root, fn)
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    for line in f:
                        total_lines += 1
                        if line.strip():
                            nonempty_lines += 1
            except OSError:
                pass
    return total_lines, nonempty_lines


def _is_module_docstring_expr(stmt: ast.stmt) -> bool:
    return (
        isinstance(stmt, ast.Expr)
        and isinstance(stmt.value, ast.Constant)
        and isinstance(stmt.value.value, str)
    )


def _count_semantic_stmt(stmt: ast.stmt) -> int:
    """Count one module/class/function body stmt; Pass -> 0; recurse into def/class/async."""
    if isinstance(stmt, ast.Pass):
        return 0
    if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return 1 + _count_semantic_stmts_in_body(stmt.body)
    return 1


def _count_semantic_stmts_in_body(body: List[ast.stmt]) -> int:
    """Body statements excluding leading docstring Expr; Pass excluded inside."""
    i = 0
    if body and _is_module_docstring_expr(body[0]):
        i = 1
    total = 0
    for stmt in body[i:]:
        total += _count_semantic_stmt(stmt)
    return total


def total_ast_semantic_stmt_count(target_dir: str, exclude_names: Optional[set] = None) -> int:
    """Sum semantic AST stmt counts over library .py files (excludes Pass; skips docstrings at block starts)."""
    target_dir = os.path.abspath(target_dir)
    exclude_names = exclude_names or set()
    total = 0
    for root, _, files in os.walk(target_dir):
        rel_root = os.path.relpath(root, target_dir)
        if _metrics_walk_skip_directory(rel_root):
            continue
        for fn in files:
            if not fn.endswith(".py"):
                continue
            if fn in exclude_names:
                continue
            path = os.path.join(root, fn)
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    source = f.read()
                tree = ast.parse(source)
                total += _count_semantic_stmts_in_body(tree.body)
            except (OSError, SyntaxError, ValueError):
                pass
    return total


def _exported_names_from_init_tree(tree: ast.Module) -> Optional[int]:
    """If __all__ is a literal list/tuple of strings, return its length; else None."""
    for node in tree.body:
        if not isinstance(node, ast.Assign):
            continue
        for t in node.targets:
            if isinstance(t, ast.Name) and t.id == "__all__":
                val = node.value
                if isinstance(val, (ast.List, ast.Tuple, ast.Set)):
                    strs = [
                        elt.value
                        for elt in val.elts
                        if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
                    ]
                    if len(strs) == len(val.elts):
                        return len(strs)
                return None
    return None


def _public_export_fallback_count(tree: ast.Module) -> int:
    """Fallback: count public module-level defined/exported names (non-leading-underscore)."""
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            if not node.name.startswith("_"):
                names.add(node.name)
        elif isinstance(node, ast.Import):
            for alias in node.names:
                loc = alias.asname or alias.name.split(".")[0]
                if not loc.startswith("_"):
                    names.add(loc)
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name == "*":
                    continue
                loc = alias.asname or alias.name
                if not loc.startswith("_"):
                    names.add(loc)
        elif isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name) and not t.id.startswith("_"):
                    names.add(t.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            if not node.target.id.startswith("_"):
                names.add(node.target.id)
    return len(names)


def total_exported_attributes_count(library_paths: List[str]) -> int:
    """
    Per library package root: prefer len(__all__) when statically known; else public export fallback.
    """
    total = 0
    for lp in library_paths:
        ap = os.path.abspath(lp)
        if not os.path.isdir(ap):
            continue
        init_path = os.path.join(ap, "__init__.py")
        if not os.path.isfile(init_path):
            continue
        try:
            with open(init_path, "r", encoding="utf-8", errors="ignore") as f:
                tree = ast.parse(f.read())
            n = _exported_names_from_init_tree(tree)
            if n is not None:
                total += n
            else:
                total += _public_export_fallback_count(tree)
        except (OSError, SyntaxError, ValueError):
            pass
    return total


def _composite_cumulative_shrink(
    initial_ast: int,
    ast_after: int,
    initial_nonempty: int,
    nonempty_after: int,
    initial_attrs: int,
    attrs_after: int,
    initial_bytes: int,
    bytes_after: int,
    w_ast: float,
    w_nonempty: float,
    w_attrs: float,
    w_bytes: float,
) -> float:
    ra = (initial_ast - ast_after) / initial_ast if initial_ast else 0.0
    rl = (initial_nonempty - nonempty_after) / initial_nonempty if initial_nonempty else 0.0
    rattr = (initial_attrs - attrs_after) / initial_attrs if initial_attrs else 0.0
    rb = (initial_bytes - bytes_after) / initial_bytes if initial_bytes else 0.0
    return w_ast * ra + w_nonempty * rl + w_attrs * rattr + w_bytes * rb


def _coverage_total_lines(covered_lines_map: Dict[str, set]) -> int:
    total = 0
    for _, lines in (covered_lines_map or {}).items():
        if not lines:
            continue
        total += len(lines)
    return total


def _event_keys_from_test(t: Dict[str, Any]) -> List[str]:
    event = t.get("event", {})
    if not isinstance(event, dict):
        return []
    return sorted([str(k) for k in event.keys()])


def _fingerprint_event(t: Dict[str, Any]) -> str:
    event = t.get("event", {})
    ctx = t.get("context", {})
    try:
        raw = json.dumps({"event": event, "context": ctx}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:10]
    except Exception:
        return "unknown"


def _log_round_separator(logger: logging.Logger, round_idx: int, subtitle: str) -> None:
    """Visual delimiter between outer LLM rounds for log readability."""
    bar = "=" * 72
    label = f"第 {round_idx} 轮"
    mid = f"{label} · {subtitle}"
    pad = max(0, (72 - len(mid)) // 2)
    logger.info("")
    logger.info(bar)
    logger.info("%s%s", " " * pad, mid)
    logger.info(bar)


def _load_tests_summary(data_path: str) -> Tuple[int, List[str]]:
    try:
        with open(data_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except OSError:
        return 0, []
    tests = data.get("tests", [])
    if not isinstance(tests, list):
        return 0, []
    names = []
    for t in tests:
        if isinstance(t, dict):
            names.append(str(t.get("name", "<?>")))
        else:
            names.append("<?>")
    return len(tests), names


def run_llm_contract_interactive_pipeline(
    target_dir: str,
    lambda_script: str,
    entry_script: str,
    library_paths: List[str],
    logger: logging.Logger,
    requirements_path: Optional[str] = None,
) -> None:
    """
    Single entry: stage 1 (LLM + AST contract draft) → terminal yes/no → write approved → stage 2 (run_llm_trim_loop).

    Optional natural language (no schema knowledge required):
    - Before the first LLM call: env ``AUTO_TRIMMER_CONTRACT_USER_NOTES`` and/or a TTY prompt.
    - After the draft is written: TTY prompts to revise the draft via LLM (empty line to stop), or with
      ``AUTO_TRIMMER_CONTRACT_ASSUME_YES=1`` set ``AUTO_TRIMMER_CONTRACT_REVISE_NOTES`` for one-shot revise.

    User may still edit ``autotrim_test_contract.json`` by hand; on ``yes``, that file is read,
    ``static_grounding`` is refreshed from AST, validated, then written to ``autotrim_test_contract.approved.json``.

    Non-interactive: set AUTO_TRIMMER_CONTRACT_ASSUME_YES=1 (still reads draft from disk after stage 1).
    """
    from analysis.ast_event_summary import build_summary
    from .contract_schema import (
        approved_contract_path,
        inject_static_grounding,
        repair_contract_path_semantics,
        validate_contract,
    )
    from .llm_contract_generator import (
        generate_contract_dict,
        interactive_revise_contract_draft_loop,
        read_contract_user_requirements,
        write_draft_contract,
    )

    if not (DEFAULT_API_KEY or "").strip():
        logger.error(
            "未设置 AUTO_TRIMMER_LLM_API_KEY。请 export AUTO_TRIMMER_LLM_API_KEY=... "
            "后重试 --with-llm-contract。"
        )
        raise SystemExit(1)

    target_dir = os.path.abspath(target_dir)
    assume_yes_raw = (os.environ.get("AUTO_TRIMMER_CONTRACT_ASSUME_YES") or "").strip().lower()
    assume_yes = assume_yes_raw in ("1", "true", "yes", "y")

    logger.info("=== 阶段 1：生成测试契约草案 (LLM + AST) ===")
    user_req = read_contract_user_requirements(allow_tty_prompt=sys.stdin.isatty() and not assume_yes)
    contract = generate_contract_dict(
        lambda_script,
        requirements_path,
        logger,
        target_dir=target_dir,
        user_requirements=user_req or None,
        library_paths=library_paths,
    )
    draft_path = write_draft_contract(target_dir, contract)
    draft_abs = os.path.abspath(draft_path)
    approved_abs = approved_contract_path(target_dir)

    interactive_revise_contract_draft_loop(
        draft_abs,
        lambda_script,
        requirements_path,
        logger,
        target_dir=target_dir,
        assume_yes=assume_yes,
        library_paths=library_paths,
    )

    banner = (
        "\n"
        + "=" * 72
        + "\n"
        + "测试契约草案已写入（请仅此文件作为编辑源）：\n"
        + f"  {draft_abs}\n\n"
        + "可按需补充或修改，例如：\n"
        + "  • branches / coverage_hint\n"
        + "  • fixtures / path_fields / negative_tests / fixtures_extra\n"
        + "  • extra_keys_allowed（AST 未扫到的 key）\n"
        + "  • event_rules.required_keys（须 ⊆ AST event_keys ∪ extra_keys_allowed）\n\n"
        + "若上一步已在终端用自然语言做过契约修订，可继续手改 JSON 或保持不动。\n\n"
        + "保存文件后回到此终端。\n"
        + "=" * 72
        + "\n"
    )
    print(banner, flush=True)
    logger.info("契约草案路径: %s", draft_abs)

    if sys.stdin.isatty():
        try:
            raw = input("审阅并保存后，是否定稿并继续生成测试与瘦身？[yes/no]: ").strip().lower()
        except EOFError:
            raw = "no"
    else:
        if not assume_yes:
            logger.error(
                "当前不是交互终端；若需无人值守，请设置环境变量 AUTO_TRIMMER_CONTRACT_ASSUME_YES=1 "
                "（仍将根据磁盘上的草案做校验后再进入阶段2）。"
            )
            raise SystemExit(1)
        raw = "yes"
        logger.info("AUTO_TRIMMER_CONTRACT_ASSUME_YES=1：跳过确认，将读取草案并尝试定稿。")

    if raw in ("y", "yes"):
        pass
    elif raw in ("n", "no", ""):
        logger.info(
            "已取消：未写入 autotrim_test_contract.approved.json，未进入阶段2。"
            "可修改草案后再次运行: python main.py --target-dir <DIR> --with-llm-contract"
        )
        raise SystemExit(0)
    else:
        logger.error("请输入 yes 或 no（可简写 y/n）。")
        raise SystemExit(1)

    try:
        with open(draft_abs, "r", encoding="utf-8") as f:
            contract_data = json.load(f)
    except json.JSONDecodeError as e:
        logger.error("草案 JSON 无法解析: %s — 请修正 %s 后重新运行。", e, draft_abs)
        raise SystemExit(1) from e
    if not isinstance(contract_data, dict):
        logger.error("契约必须是 JSON 对象。请修正 %s 后重新运行。", draft_abs)
        raise SystemExit(1)

    ast_s = build_summary(lambda_script)
    inject_static_grounding(contract_data, ast_s)
    for line in repair_contract_path_semantics(contract_data):
        logger.info("[LLM contract] Path repair: %s", line)
    ok, err = validate_contract(contract_data, ast_s)
    if not ok:
        logger.error("契约校验失败，未进入阶段2: %s", err)
        logger.error("请修改上述草案文件后重新运行: python main.py --target-dir <DIR> --with-llm-contract")
        raise SystemExit(1)

    with open(approved_abs, "w", encoding="utf-8") as f:
        json.dump(contract_data, f, ensure_ascii=False, indent=2)
    logger.info("已定稿并写入: %s", approved_abs)
    logger.info("=== 阶段 2：按契约生成 data.json 并进入 LLM 外环 ===")

    run_llm_trim_loop(
        target_dir=target_dir,
        lambda_script=lambda_script,
        entry_script=entry_script,
        library_paths=library_paths,
        logger=logger,
        requirements_path=requirements_path,
        use_test_contract=True,
    )


def run_llm_trim_loop(
    target_dir: str,
    lambda_script: str,
    entry_script: str,
    library_paths: List[str],
    logger: logging.Logger,
    requirements_path: Optional[str] = None,
    use_test_contract: bool = False,
) -> None:
    """
    Environment (optional tuning):
      AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS (default 3) — stop after this many outer rounds without
        improvement in weighted cumulative shrink (AST semantic stmts / nonempty lines / pkg exports).
      AUTO_TRIMMER_LLM_IMPROVE_EPS (default 0.001) — min delta on composite_cumulative to count as improvement.
      AUTO_TRIMMER_COMPOSITE_W_AST / _W_NONEMPTY / _W_ATTRS / _W_BYTES — weights (default 0.38 / 0.27 / 0.10 / 0.25, sum=1); if any set via env, all are renormalized to sum 1.
      AUTO_TRIMMER_LLM_MAX_NEW_TESTS (default 5) — cap new tests per LLM call.
      AUTO_TRIMMER_MAX_TRIM_PASSES (default 1) — inner Tracer→HDD passes per outer round.
      AUTO_TRIMMER_LLM_MAX_ROUNDS (default 1) — safety fuse on outer rounds.

    stop/no_improve is driven by composite_cumulative (includes bytes).
    """
    no_improve_rounds = _env_int("AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS", 3)
    improve_eps = _env_float("AUTO_TRIMMER_LLM_IMPROVE_EPS", 0.001)
    max_new_tests = _env_int("AUTO_TRIMMER_LLM_MAX_NEW_TESTS", 5)
    max_trim_passes = _env_int("AUTO_TRIMMER_MAX_TRIM_PASSES", 1)
    max_rounds_fuse = _env_int("AUTO_TRIMMER_LLM_MAX_ROUNDS", 1)

    if not (DEFAULT_API_KEY or "").strip():
        logger.error(
            "未设置 AUTO_TRIMMER_LLM_API_KEY，无法使用 --with-llm。请 export AUTO_TRIMMER_LLM_API_KEY=... "
            "或去掉 --with-llm 仅运行普通瘦身。"
        )
        raise SystemExit(1)

    contract_dict: Optional[Dict[str, Any]] = None
    # Carries previous-round failure snapshot into next LLM prompt.
    # Must be initialized before the initial generation call.
    last_round_failure_meta: Dict[str, Any] = {}
    if use_test_contract:
        from analysis.ast_event_summary import build_summary
        from .contract_schema import (
            approved_contract_path,
            load_resolved_contract,
            repair_contract_path_semantics,
            validate_contract,
        )

        contract_dict = load_resolved_contract(target_dir)
        if contract_dict is None:
            ap = approved_contract_path(target_dir)
            logger.error(
                "[LLM] --use-test-contract 需要 %s（请从 autotrim_test_contract.json 复制并人工定稿）",
                ap,
            )
            raise SystemExit(1)
        for line in repair_contract_path_semantics(contract_dict):
            logger.info("[LLM] Contract path repair: %s", line)
        ast_s = build_summary(lambda_script)
        # Keep negative/expect_failure tests only when the handler has exception-catching branches.
        has_except_handlers = any(
            isinstance(bh, dict) and bh.get("kind") == "except"
            for bh in (ast_s.get("branch_hints") or [])
        )
        ok_c, err_c = validate_contract(contract_dict, ast_s)
        if not ok_c:
            logger.error("[LLM] Approved contract failed validation vs AST: %s", err_c)
            raise SystemExit(1)
        logger.info("[LLM] Loaded approved test contract; AST alignment OK.")

        if not has_except_handlers:
            # User intent: only generate/keep negative tests when we actually have exception-catching branches.
            contract_dict["negative_tests"] = []

    # Match validate_candidate_tests/testcase_validation semantics:
    # allow negative/expect_failure tests only when the handler has exception-catching branches.
    def _is_expect_failure_test(t: Any) -> bool:
        if not isinstance(t, dict):
            return False
        if bool(t.get("expect_failure", False)):
            return True
        ctx = t.get("context")
        if isinstance(ctx, dict) and bool(ctx.get("expect_failure", False)):
            return True
        return False

    data_path = os.path.join(target_dir, "data.json")
    if os.path.isfile(data_path):
        os.remove(data_path)
        logger.info("[LLM] Removed existing data.json (LLM starts from 0).")

    logger.info("")
    logger.info("*" * 72)
    logger.info("%s", "初始化 · LLM 从零生成首轮 data.json".center(72))
    logger.info("*" * 72)
    if use_test_contract and contract_dict is not None:
        logger.info("[LLM] Generating initial tests from approved contract...")
        initial_tests = generate_tests_from_contract(
            lambda_script,
            contract_dict,
            requirements_path,
            max_tests=max_new_tests,
            library_paths=library_paths,
            target_dir=target_dir,
            round_idx=1,
            previous_round_failure=last_round_failure_meta,
        )
    else:
        logger.info("[LLM] Generating initial tests from scratch...")
        initial_tests = generate_initial_tests(
            lambda_script,
            requirements_path,
            max_tests=max_new_tests,
            library_paths=library_paths,
            target_dir=target_dir,
            round_idx=1,
            previous_round_failure=last_round_failure_meta,
        )

    if use_test_contract and contract_dict is not None and not has_except_handlers:
        initial_tests = [t for t in initial_tests if not _is_expect_failure_test(t)]
    tests_for_data = initial_tests
    if contract_dict is not None:
        from support.fixture_materializer import materialize_and_resolve_tests, materialize_fixtures

        materialize_fixtures(contract_dict, target_dir)
        tests_for_data = materialize_and_resolve_tests(initial_tests, contract_dict, target_dir)

    data_obj = {"tests": tests_for_data}
    with open(data_path, "w", encoding="utf-8") as f:
        json.dump(data_obj, f, ensure_ascii=False, indent=2)
    logger.info(f"[LLM] Wrote initial data.json tests={len(initial_tests)}")

    for t in initial_tests:
        name = t.get("name", "<?>")
        keys = _event_keys_from_test(t)
        fp = _fingerprint_event(t)
        logger.info(f"[LLM]   [INIT] name={name} event_keys={keys} fp={fp}")

    ok, msg = validate_candidate_tests(target_dir, entry_script, initial_tests, contract=contract_dict)
    if not ok:
        logger.error("[LLM] Initial tests validation failed: %s", msg)
        raise SystemExit(1)

    excl = {os.path.basename(entry_script), "lambda.py", "lambda_autotrim_entry.py"}
    # Default weights sum to 1.0: AST (structure) > nonempty ≈ bytes > pkg exports (API surface).
    w_ast = _env_float("AUTO_TRIMMER_COMPOSITE_W_AST", 0.38)
    w_nonempty = _env_float("AUTO_TRIMMER_COMPOSITE_W_NONEMPTY", 0.27)
    w_attrs = _env_float("AUTO_TRIMMER_COMPOSITE_W_ATTRS", 0.10)
    w_bytes = _env_float("AUTO_TRIMMER_COMPOSITE_W_BYTES", 0.25)
    w_sum = w_ast + w_nonempty + w_attrs + w_bytes
    if w_sum <= 0:
        w_ast, w_nonempty, w_attrs, w_bytes = 0.38, 0.27, 0.10, 0.25
        w_sum = w_ast + w_nonempty + w_attrs + w_bytes
    w_ast, w_nonempty, w_attrs, w_bytes = (
        w_ast / w_sum,
        w_nonempty / w_sum,
        w_attrs / w_sum,
        w_bytes / w_sum,
    )

    bytes_before = total_py_bytes(target_dir, exclude_names=excl)
    initial_py_bytes = bytes_before  # 累计字节分母（计入综合加权）
    lines_before, nonempty_lines_before = total_py_lines(target_dir, exclude_names=excl)
    initial_py_lines = lines_before
    initial_nonempty_lines = nonempty_lines_before
    ast_before = total_ast_semantic_stmt_count(target_dir, exclude_names=excl)
    initial_ast_stmts = ast_before
    attrs_before_count = total_exported_attributes_count(library_paths)
    initial_attrs = attrs_before_count

    no_improve = 0
    best_bytes = bytes_before
    best_composite: Optional[float] = None  # weighted cumulative shrink vs initial (incl. bytes)
    best_coverage_total_lines = 0
    prev_cov_lines: Optional[int] = None
    prev_cov_nz: Optional[int] = None
    last_llm_accepted: List[Dict[str, Any]] = []  # 本轮开头采纳的 LLM 新用例（round>=2，供 log）
    last_coverage_hint: Dict[str, Any] = {}
    last_branch_coverage_hint: Dict[str, Any] = {}
    last_branch_summary: Dict[str, Any] = {}
    last_prev_total_lines = 0

    logger.info(
        "[LLM] Loop config: no_improve_rounds=%d improve_eps=%g max_new_tests=%d max_trim_passes=%d max_rounds_fuse=%d",
        no_improve_rounds,
        improve_eps,
        max_new_tests,
        max_trim_passes,
        max_rounds_fuse,
    )
    logger.info("[LLM] baseline total_py_bytes=%d (计入综合加权)", initial_py_bytes)
    logger.info(
        "[LLM] baseline metrics: nonempty_lines=%d ast_semantic_stmts=%d pkg_export_attrs=%d "
        "| composite weights: ast=%.4f nonempty=%.4f attrs=%.4f bytes=%.4f",
        initial_nonempty_lines,
        initial_ast_stmts,
        initial_attrs,
        w_ast,
        w_nonempty,
        w_attrs,
        w_bytes,
    )

    for round_idx in range(1, max_rounds_fuse + 1):
        _log_round_separator(logger, round_idx, "开始")

        if round_idx >= 2:
            _log_round_separator(logger, round_idx, "LLM 生成本轮用例（trim 前）")
            with open(data_path, "r", encoding="utf-8") as f:
                current_data = json.load(f)
            existing_tests = current_data.get("tests", [])
            if not isinstance(existing_tests, list):
                existing_tests = []

            logger.info(
                "[LLM] 第 %d 轮 | 调用 LLM 前的覆盖基线: total_lines=%d nonzero_files=%d (将写入 prompt)",
                round_idx,
                last_prev_total_lines,
                int(last_coverage_hint.get("num_nonzero_files") or 0),
            )
            logger.info("[LLM] 第 %d 轮 | Generating additional tests (before trim)...", round_idx)
            new_tests = generate_additional_tests(
                lambda_path=lambda_script,
                existing_tests=existing_tests,
                requirements_path=requirements_path,
                coverage_hint=last_coverage_hint,
                previous_total_lines=last_prev_total_lines,
                previous_nonzero_files=last_coverage_hint.get("num_nonzero_files", 0),
                best_total_lines=best_coverage_total_lines,
                max_new_tests=max_new_tests,
                approved_contract=contract_dict,
                library_paths=library_paths,
                branch_coverage_hint=last_branch_coverage_hint,
                branch_summary=last_branch_summary,
                target_dir=target_dir,
                round_idx=round_idx,
                previous_round_failure=last_round_failure_meta,
            )
            if not new_tests:
                logger.info("[LLM] 第 %d 轮 | LLM 未产出有效新用例；本轮 trim 仍使用当前套件。", round_idx)
                last_llm_accepted = []
            else:
                logger.info("[LLM] 第 %d 轮 | LLM 候选新用例: %d 条", round_idx, len(new_tests))
                for t in new_tests:
                    name = t.get("name", "<?>")
                    keys = _event_keys_from_test(t)
                    fp = _fingerprint_event(t)
                    logger.info(f"[LLM]   [CAND] name={name} event_keys={keys} fp={fp}")

                ok, msg = validate_candidate_tests(target_dir, entry_script, new_tests, contract=contract_dict)
                if not ok:
                    logger.warning(
                        "[LLM] 第 %d 轮 | 候选用例预校验失败: %s — 本批不写入 data.json。",
                        round_idx,
                        msg,
                    )
                    last_llm_accepted = []
                else:
                    next_tests = existing_tests + new_tests
                    if contract_dict is not None:
                        from support.fixture_materializer import materialize_and_resolve_tests, materialize_fixtures

                        materialize_fixtures(contract_dict, target_dir)
                        next_tests = materialize_and_resolve_tests(next_tests, contract_dict, target_dir)

                    if use_test_contract and contract_dict is not None and not has_except_handlers:
                        next_tests = [t for t in next_tests if not _is_expect_failure_test(t)]

                    current_data["tests"] = next_tests
                    with open(data_path, "w", encoding="utf-8") as f:
                        json.dump(current_data, f, ensure_ascii=False, indent=2)
                    last_llm_accepted = list(new_tests)
                    logger.info(
                        "[LLM] 第 %d 轮 | 已采纳 LLM 新用例=%d 条，累计用例=%d",
                        round_idx,
                        len(new_tests),
                        len(current_data["tests"]),
                    )

        n_tests, test_names = _load_tests_summary(data_path)
        logger.info(
            "[LLM] 第 %d 轮 | 当前 data.json 用例数=%d | 用例名: %s",
            round_idx,
            n_tests,
            ", ".join(test_names[:20]) + (" ..." if len(test_names) > 20 else ""),
        )
        if last_llm_accepted:
            acc_names = [str(t.get("name", "<?>")) for t in last_llm_accepted]
            logger.info(
                "[LLM] 第 %d 轮 | 其中本轮开头 LLM 新增并已采纳 %d 条: %s",
                round_idx,
                len(last_llm_accepted),
                ", ".join(acc_names[:15]) + (" ..." if len(acc_names) > 15 else ""),
            )

        success, artifacts = run_trim_passes(
            lambda_script=lambda_script,
            entry_script=entry_script,
            library_paths=library_paths,
            logger=logger,
            max_trim_passes=max_trim_passes,
        )
        if not success:
            fail_ost = artifacts.get("oracle_stats") or {}
            fail_att = int(fail_ost.get("attempts", 0) or 0)
            fail_strict = int(fail_ost.get("pass_strict", 0) or 0)
            fail_nonzero = int(fail_ost.get("fail_nonzero", 0) or 0)
            fail_to = int(fail_ost.get("timeouts", 0) or 0)
            fail_nb = int(fail_ost.get("nonblocking_failures", 0) or 0)
            fail_strict_rate = (fail_strict / fail_att) if fail_att else 0.0
            fail_to_rate = (fail_to / fail_att) if fail_att else 0.0
            fail_cov = artifacts.get("coverage_hint") or {}
            fail_cov_total = _coverage_total_lines(artifacts.get("pass_covered") or {})
            fail_cov_nz = int(fail_cov.get("num_nonzero_files") or 0)
            fail_cov_lib = int(fail_cov.get("num_files_in_lib") or 0)
            failure_reason = str(artifacts.get("failure_reason") or "unknown")
            failure_class = str(artifacts.get("failure_class") or "unknown")
            failed_case = str(artifacts.get("failed_case_name") or "")
            failed_exc = str(artifacts.get("failed_exception_type") or "")
            failed_loc = str(artifacts.get("failed_trace_file_line") or "")
            block_decision = str(artifacts.get("block_decision") or "rollback")

            _log_round_separator(logger, round_idx, "本轮 trim 失败 · 指标快照")
            logger.error(
                "[LLM] 第 %d 轮 | HDD oracle(失败快照): attempts=%d pass_strict=%d fail_nonzero=%d timeouts=%d "
                "nonblocking_failures=%d | strict_ok_rate=%.4f%% timeout_rate=%.4f%%",
                round_idx,
                fail_att,
                fail_strict,
                fail_nonzero,
                fail_to,
                fail_nb,
                fail_strict_rate * 100.0,
                fail_to_rate * 100.0,
            )
            logger.error(
                "[LLM] 第 %d 轮 | 覆盖率(失败快照): 覆盖行实例总数=%d | 库内有行覆盖文件数=%d / 库内统计文件数=%d",
                round_idx,
                fail_cov_total,
                fail_cov_nz,
                fail_cov_lib,
            )
            logger.error(
                "[LLM] 第 %d 轮 | 失败判定: failure_class=%s block_decision=%s failed_case=%s "
                "failed_exception=%s failed_location=%s",
                round_idx,
                failure_class,
                block_decision,
                failed_case or "n/a",
                failed_exc or "n/a",
                failed_loc or "n/a",
            )
            logger.error(
                "[LLM] 第 %d 轮 | 失败原因定位(原始摘要): %s",
                round_idx,
                failure_reason[:1500],
            )
            last_round_failure_meta = {
                "failure_reason": failure_reason,
                "failure_class": failure_class,
                "failed_case_name": failed_case,
                "failed_exception_type": failed_exc,
                "failed_trace_file_line": failed_loc,
                "block_decision": block_decision,
            }
            logger.error("[LLM] Trim round failed; stop.")
            break

        bytes_after = total_py_bytes(target_dir, exclude_names=excl)
        lines_after, nonempty_lines_after = total_py_lines(target_dir, exclude_names=excl)
        ast_after = total_ast_semantic_stmt_count(target_dir, exclude_names=excl)
        attrs_after_count = total_exported_attributes_count(library_paths)

        round_ratio = (bytes_before - bytes_after) / bytes_before if bytes_before else 0.0
        cumulative_ratio = (initial_py_bytes - bytes_after) / initial_py_bytes if initial_py_bytes else 0.0
        round_lines_ratio = (lines_before - lines_after) / lines_before if lines_before else 0.0
        cumulative_lines_ratio = (
            (initial_py_lines - lines_after) / initial_py_lines if initial_py_lines else 0.0
        )
        round_nonempty_ratio = (
            (nonempty_lines_before - nonempty_lines_after) / nonempty_lines_before
            if nonempty_lines_before
            else 0.0
        )
        cumulative_nonempty_ratio = (
            (initial_nonempty_lines - nonempty_lines_after) / initial_nonempty_lines
            if initial_nonempty_lines
            else 0.0
        )
        round_ast_ratio = (ast_before - ast_after) / ast_before if ast_before else 0.0
        cumulative_ast_ratio = (
            (initial_ast_stmts - ast_after) / initial_ast_stmts if initial_ast_stmts else 0.0
        )
        round_attr_ratio = (
            (attrs_before_count - attrs_after_count) / attrs_before_count
            if attrs_before_count
            else 0.0
        )
        cumulative_attr_ratio = (
            (initial_attrs - attrs_after_count) / initial_attrs if initial_attrs else 0.0
        )

        composite_cumulative = _composite_cumulative_shrink(
            initial_ast_stmts,
            ast_after,
            initial_nonempty_lines,
            nonempty_lines_after,
            initial_attrs,
            attrs_after_count,
            initial_py_bytes,
            bytes_after,
            w_ast,
            w_nonempty,
            w_attrs,
            w_bytes,
        )
        round_bytes_ratio = (bytes_before - bytes_after) / bytes_before if bytes_before else 0.0
        round_composite = (
            w_ast * round_ast_ratio
            + w_nonempty * round_nonempty_ratio
            + w_attrs * round_attr_ratio
            + w_bytes * round_bytes_ratio
        )

        coverage_hint = artifacts.get("coverage_hint") or {}
        prev_total_lines = _coverage_total_lines(artifacts.get("pass_covered") or {})
        cov_nz = int(coverage_hint.get("num_nonzero_files") or 0)
        cov_lib_files = int(coverage_hint.get("num_files_in_lib") or 0)

        best_coverage_total_lines = max(best_coverage_total_lines, prev_total_lines)
        last_coverage_hint = dict(coverage_hint)
        last_branch_coverage_hint = build_branch_coverage_hint(artifacts.get("branch_summary"))
        last_branch_summary = artifacts.get("branch_summary") or {}
        last_round_failure_meta = {}
        last_prev_total_lines = prev_total_lines

        _log_round_separator(logger, round_idx, "本轮 trim 结束 · 覆盖率与瘦身率")
        logger.info(
            "[LLM] 第 %d 轮 | 瘦身率(本轮): %.4f%%  (round_start=%d -> round_end=%d bytes)",
            round_idx,
            round_ratio * 100.0,
            bytes_before,
            bytes_after,
        )
        logger.info(
            "[LLM] 第 %d 轮 | 瘦身率(相对 baseline 累计): %.4f%%  (baseline=%d -> now=%d bytes, 已减 %d bytes)",
            round_idx,
            cumulative_ratio * 100.0,
            initial_py_bytes,
            bytes_after,
            max(0, initial_py_bytes - bytes_after),
        )
        logger.info(
            "[LLM] 第 %d 轮 | 行瘦身率(本轮): %.4f%%  (round_start=%d -> round_end=%d lines)",
            round_idx,
            round_lines_ratio * 100.0,
            lines_before,
            lines_after,
        )
        logger.info(
            "[LLM] 第 %d 轮 | 非空行瘦身率(本轮): %.4f%%  (round_start=%d -> round_end=%d nonempty_lines)",
            round_idx,
            round_nonempty_ratio * 100.0,
            nonempty_lines_before,
            nonempty_lines_after,
        )
        logger.info(
            "[LLM] 第 %d 轮 | AST 语义语句瘦身率(本轮): %.4f%%  (round_start=%d -> round_end=%d stmts)",
            round_idx,
            round_ast_ratio * 100.0,
            ast_before,
            ast_after,
        )
        logger.info(
            "[LLM] 第 %d 轮 | AST 语义语句瘦身率(相对 baseline 累计): %.4f%%",
            round_idx,
            cumulative_ast_ratio * 100.0,
        )
        logger.info(
            "[LLM] 第 %d 轮 | 包导出名数瘦身率(本轮): %.4f%%  (round_start=%d -> round_end=%d export_names)",
            round_idx,
            round_attr_ratio * 100.0,
            attrs_before_count,
            attrs_after_count,
        )
        logger.info(
            "[LLM] 第 %d 轮 | 包导出名数瘦身率(相对 baseline 累计): %.4f%%",
            round_idx,
            cumulative_attr_ratio * 100.0,
        )
        logger.info(
            "[LLM] 第 %d 轮 | 综合瘦身(本轮加权): %.6f | 综合瘦身(相对 baseline 累计加权): %.6f",
            round_idx,
            round_composite,
            composite_cumulative,
        )

        ost = artifacts.get("oracle_stats") or {}
        o_att = int(ost.get("attempts", 0) or 0)
        o_strict = int(ost.get("pass_strict", 0) or 0)
        o_fail = int(ost.get("fail_nonzero", 0) or 0)
        o_to = int(ost.get("timeouts", 0) or 0)
        o_nb = int(ost.get("nonblocking_failures", 0) or 0)
        strict_rate = (o_strict / o_att) if o_att else 0.0
        timeout_rate = (o_to / o_att) if o_att else 0.0
        logger.info(
            "[LLM] 第 %d 轮 | HDD oracle: attempts=%d pass_strict=%d fail_nonzero=%d timeouts=%d nonblocking_failures=%d "
            "| strict_ok_rate=%.4f%% timeout_rate=%.4f%% (timeout 不阻断整轮，但当前 trial 仍回滚)",
            round_idx,
            o_att,
            o_strict,
            o_fail,
            o_to,
            o_nb,
            strict_rate * 100.0,
            timeout_rate * 100.0,
        )

        logger.info(
            "[LLM] 第 %d 轮 | 覆盖率(Tracer, 当前 data.json 全量用例): "
            "覆盖行实例总数=%d | 库内有行覆盖文件数=%d / 库内统计文件数=%d",
            round_idx,
            prev_total_lines,
            cov_nz,
            cov_lib_files,
        )
        if prev_cov_lines is not None:
            d_lines = prev_total_lines - prev_cov_lines
            d_nz = cov_nz - (prev_cov_nz or 0)
            logger.info(
                "[LLM] 第 %d 轮 | 相对上一轮覆盖率变化: Δ覆盖行实例=%+d | Δ非零覆盖文件=%+d",
                round_idx,
                d_lines,
                d_nz,
            )
        else:
            logger.info("[LLM] 第 %d 轮 | 相对上一轮覆盖率变化: (第一轮，无上一轮可比)", round_idx)

        logger.info(
            "[LLM] 第 %d 轮 | 历史最佳 total_py_bytes=%d | 历史最佳 composite_cumulative=%s | "
            "本 no_improve 计数将在本段后更新",
            round_idx,
            best_bytes,
            f"{best_composite:.6f}" if best_composite is not None else "n/a",
        )

        # Stop driver: weighted cumulative shrink vs initial (含 bytes)
        meaningful_round = improve_eps <= 0 or round_composite >= improve_eps
        if best_composite is None:
            best_composite = composite_cumulative
            if bytes_after < best_bytes:
                best_bytes = bytes_after
            no_improve = 0
            logger.info(
                "[LLM] 第 %d 轮 | 初始化综合瘦身基线: composite_cumulative=%.6f (本轮加权=%.6f, meaningful_round=%s)",
                round_idx,
                composite_cumulative,
                round_composite,
                meaningful_round,
            )
        elif composite_cumulative > best_composite + improve_eps:
            best_composite = composite_cumulative
            if bytes_after < best_bytes:
                best_bytes = bytes_after
            no_improve = 0
            logger.info(
                "[LLM] 第 %d 轮 | 刷新综合瘦身最佳: composite_cumulative=%.6f (本轮加权=%.6f), "
                "best_bytes=%d, no_improve 归零",
                round_idx,
                best_composite,
                round_composite,
                best_bytes,
            )
        else:
            no_improve += 1
            logger.info(
                "[LLM] 第 %d 轮 | 未刷新综合瘦身最佳 best_composite=%.6f, no_improve=%d/%d "
                "(本轮加权=%.6f, meaningful_round=%s, bytes 本轮=%.4f%%)",
                round_idx,
                best_composite,
                no_improve,
                no_improve_rounds,
                round_composite,
                meaningful_round,
                round_ratio * 100.0,
            )

        prev_cov_lines = prev_total_lines
        prev_cov_nz = cov_nz
        bytes_before = bytes_after
        lines_before = lines_after
        nonempty_lines_before = nonempty_lines_after
        ast_before = ast_after
        attrs_before_count = attrs_after_count

        _log_round_separator(logger, round_idx, "本段结束")

        if no_improve >= no_improve_rounds:
            logger.info(
                "[LLM] 停止: 连续 %d 轮未提升综合瘦身(加权累计) best_composite=%.6f.",
                no_improve_rounds,
                best_composite if best_composite is not None else 0.0,
            )
            break

    logger.info(
        "[LLM] Outer loop finished. Final best total_py_bytes=%d (历史最小), best_composite=%s",
        best_bytes,
        f"{best_composite:.6f}" if best_composite is not None else "n/a",
    )
