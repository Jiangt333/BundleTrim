"""
LLM-driven outer loop: generate/expand data.json, run trim_pipeline each round, stop on bytes plateau.
Invoked from main.py when --with-llm is set.
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import sys
from typing import Any, Dict, List, Optional, Tuple

from testcase_validation import validate_candidate_tests
from llm_test_generator import (
    DEFAULT_API_KEY,
    generate_additional_tests,
    generate_initial_tests,
    generate_tests_from_contract,
)
from trim_pipeline import run_trim_passes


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


def total_py_bytes(target_dir: str, exclude_names: Optional[set] = None) -> int:
    target_dir = os.path.abspath(target_dir)
    exclude_names = exclude_names or set()
    total = 0
    for root, _, files in os.walk(target_dir):
        rel_root = os.path.relpath(root, target_dir)
        if rel_root.startswith("log") or rel_root.startswith("tmp") or rel_root.startswith("__pycache__"):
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

    User edits only ``autotrim_test_contract.json``; on ``yes``, that file is read, ``static_grounding`` is
    refreshed from AST, validated, then written to ``autotrim_test_contract.approved.json``.

    Non-interactive: set AUTO_TRIMMER_CONTRACT_ASSUME_YES=1 (still reads draft from disk after stage 1).
    """
    from ast_event_summary import build_summary
    from contract_schema import (
        approved_contract_path,
        inject_static_grounding,
        repair_contract_path_semantics,
        validate_contract,
    )
    from llm_contract_generator import generate_contract_dict, write_draft_contract

    if not (DEFAULT_API_KEY or "").strip():
        logger.error(
            "未设置 AUTO_TRIMMER_LLM_API_KEY。请 export AUTO_TRIMMER_LLM_API_KEY=... "
            "后重试 --with-llm-contract。"
        )
        raise SystemExit(1)

    target_dir = os.path.abspath(target_dir)
    logger.info("=== 阶段 1：生成测试契约草案 (LLM + AST) ===")
    contract = generate_contract_dict(lambda_script, requirements_path, logger)
    draft_path = write_draft_contract(target_dir, contract)
    draft_abs = os.path.abspath(draft_path)
    approved_abs = approved_contract_path(target_dir)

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
        + "保存文件后回到此终端。\n"
        + "=" * 72
        + "\n"
    )
    print(banner, flush=True)
    logger.info("契约草案路径: %s", draft_abs)

    assume_yes_raw = (os.environ.get("AUTO_TRIMMER_CONTRACT_ASSUME_YES") or "").strip().lower()
    assume_yes = assume_yes_raw in ("1", "true", "yes", "y")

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
      AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS (default 5) — stop after this many outer rounds without bytes shrink.
      AUTO_TRIMMER_LLM_IMPROVE_EPS (default 0.001) — min relative shrink vs round-start to count as improvement.
      AUTO_TRIMMER_LLM_MAX_NEW_TESTS (default 5) — cap new tests per LLM call.
      AUTO_TRIMMER_MAX_TRIM_PASSES (default 3) — inner Tracer→HDD passes per outer round.
      AUTO_TRIMMER_LLM_MAX_ROUNDS (default 50) — safety fuse on outer rounds.
    """
    no_improve_rounds = _env_int("AUTO_TRIMMER_LLM_NO_IMPROVE_ROUNDS", 5)
    improve_eps = _env_float("AUTO_TRIMMER_LLM_IMPROVE_EPS", 0.001)
    max_new_tests = _env_int("AUTO_TRIMMER_LLM_MAX_NEW_TESTS", 5)
    max_trim_passes = _env_int("AUTO_TRIMMER_MAX_TRIM_PASSES", 3)
    max_rounds_fuse = _env_int("AUTO_TRIMMER_LLM_MAX_ROUNDS", 50)

    if not (DEFAULT_API_KEY or "").strip():
        logger.error(
            "未设置 AUTO_TRIMMER_LLM_API_KEY，无法使用 --with-llm。请 export AUTO_TRIMMER_LLM_API_KEY=... "
            "或去掉 --with-llm 仅运行普通瘦身。"
        )
        raise SystemExit(1)

    contract_dict: Optional[Dict[str, Any]] = None
    if use_test_contract:
        from ast_event_summary import build_summary
        from contract_schema import (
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
        )
    else:
        logger.info("[LLM] Generating initial tests from scratch...")
        initial_tests = generate_initial_tests(lambda_script, requirements_path, max_tests=max_new_tests)

    if use_test_contract and contract_dict is not None and not has_except_handlers:
        initial_tests = [t for t in initial_tests if not t.get("expect_failure")]
    tests_for_data = initial_tests
    if contract_dict is not None:
        from fixture_materializer import materialize_and_resolve_tests, materialize_fixtures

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
    bytes_before = total_py_bytes(target_dir, exclude_names=excl)
    initial_py_bytes = bytes_before  # 累计瘦身率分母（全程不变）
    no_improve = 0
    best_bytes = bytes_before
    best_coverage_total_lines = 0
    prev_cov_lines: Optional[int] = None
    prev_cov_nz: Optional[int] = None
    last_llm_accepted: List[Dict[str, Any]] = []  # 上一轮采纳的 LLM 新用例（供本轮 log 说明）

    logger.info(
        "[LLM] Loop config: no_improve_rounds=%d improve_eps=%g max_new_tests=%d max_trim_passes=%d max_rounds_fuse=%d",
        no_improve_rounds,
        improve_eps,
        max_new_tests,
        max_trim_passes,
        max_rounds_fuse,
    )
    logger.info("[LLM] baseline total_py_bytes=%d (累计瘦身率将相对此值)", initial_py_bytes)

    for round_idx in range(1, max_rounds_fuse + 1):
        n_tests, test_names = _load_tests_summary(data_path)
        _log_round_separator(logger, round_idx, "开始")
        logger.info(
            "[LLM] 第 %d 轮 | 当前 data.json 用例数=%d | 用例名: %s",
            round_idx,
            n_tests,
            ", ".join(test_names[:20]) + (" ..." if len(test_names) > 20 else ""),
        )
        if last_llm_accepted:
            acc_names = [str(t.get("name", "<?>")) for t in last_llm_accepted]
            logger.info(
                "[LLM] 第 %d 轮 | 其中上一轮 LLM 新增并已采纳 %d 条: %s",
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
            logger.error("[LLM] Trim round failed; stop.")
            break

        bytes_after = total_py_bytes(target_dir, exclude_names=excl)
        round_ratio = (bytes_before - bytes_after) / bytes_before if bytes_before else 0.0
        cumulative_ratio = (initial_py_bytes - bytes_after) / initial_py_bytes if initial_py_bytes else 0.0

        coverage_hint = artifacts.get("coverage_hint") or {}
        prev_total_lines = _coverage_total_lines(artifacts.get("pass_covered") or {})
        cov_nz = int(coverage_hint.get("num_nonzero_files") or 0)
        cov_lib_files = int(coverage_hint.get("num_files_in_lib") or 0)

        _log_round_separator(logger, round_idx, "Tracer 后 · 覆盖率与瘦身率")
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
            "[LLM] 第 %d 轮 | 历史最佳 total_py_bytes=%d | 本 no_improve 计数将在本段后更新",
            round_idx,
            best_bytes,
        )

        # Improvement = new historical low on total .py bytes; optional minimum relative shrink this round
        new_best = bytes_after < best_bytes
        meaningful = improve_eps <= 0 or round_ratio >= improve_eps
        if new_best and meaningful:
            best_bytes = bytes_after
            no_improve = 0
            logger.info(
                "[LLM] 第 %d 轮 | 达成新的最小字节: best=%d, 本轮瘦身率=%.4f%%, no_improve 归零",
                round_idx,
                best_bytes,
                round_ratio * 100.0,
            )
        else:
            no_improve += 1
            if not new_best:
                logger.info(
                    "[LLM] 第 %d 轮 | 未刷新最小字节 best=%d, no_improve=%d/%d",
                    round_idx,
                    best_bytes,
                    no_improve,
                    no_improve_rounds,
                )
            else:
                logger.info(
                    "[LLM] 第 %d 轮 | 字节低于本轮起点但未达 improve_eps, no_improve=%d/%d",
                    round_idx,
                    no_improve,
                    no_improve_rounds,
                )

        prev_cov_lines = prev_total_lines
        prev_cov_nz = cov_nz
        bytes_before = bytes_after

        _log_round_separator(logger, round_idx, "本段结束")

        if no_improve >= no_improve_rounds:
            logger.info(
                "[LLM] 停止: 连续 %d 轮未形成有效瘦身改进 (相对历史最佳).",
                no_improve_rounds,
            )
            break

        with open(data_path, "r", encoding="utf-8") as f:
            current_data = json.load(f)
        existing_tests = current_data.get("tests", [])
        if not isinstance(existing_tests, list):
            existing_tests = []

        best_coverage_total_lines = max(best_coverage_total_lines, prev_total_lines)

        _log_round_separator(logger, round_idx, "LLM 生成下一轮用例")
        logger.info(
            "[LLM] 第 %d 轮 | 调用 LLM 前的覆盖基线: total_lines=%d nonzero_files=%d (将写入 prompt)",
            round_idx,
            prev_total_lines,
            cov_nz,
        )
        logger.info("[LLM] 第 %d 轮 | Generating additional tests...", round_idx)
        new_tests = generate_additional_tests(
            lambda_path=lambda_script,
            existing_tests=existing_tests,
            requirements_path=requirements_path,
            coverage_hint=coverage_hint,
            previous_total_lines=prev_total_lines,
            previous_nonzero_files=coverage_hint.get("num_nonzero_files", 0),
            best_total_lines=best_coverage_total_lines,
            max_new_tests=max_new_tests,
            approved_contract=contract_dict,
        )
        if not new_tests:
            logger.info("[LLM] 第 %d 轮 | LLM 未产出有效新用例；下一轮仍使用当前套件。", round_idx)
            last_llm_accepted = []
            continue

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
            continue

        next_tests = existing_tests + new_tests
        if contract_dict is not None:
            from fixture_materializer import materialize_and_resolve_tests, materialize_fixtures

            materialize_fixtures(contract_dict, target_dir)
            next_tests = materialize_and_resolve_tests(next_tests, contract_dict, target_dir)

        if use_test_contract and contract_dict is not None and not has_except_handlers:
            # Drop any negative/expect_failure tests from the LLM output.
            next_tests = [t for t in next_tests if not t.get("expect_failure")]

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
        logger.info(
            "[LLM] 第 %d 轮 | 覆盖率说明: 每条新用例不单独跑 Tracer；"
            "下一轮「第 %d 轮 · Tracer 后」将输出**全量套件**覆盖，"
            "「相对上一轮 Δ」可反映加入本批 LLM 用例后的整体覆盖变化。",
            round_idx,
            round_idx + 1,
        )

    logger.info("[LLM] Outer loop finished. Final best total_py_bytes=%d", best_bytes)
