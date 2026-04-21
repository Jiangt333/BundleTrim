import ast
import hashlib
import json
import logging
import os
import re
import ssl
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Optional, Set, Tuple

from .contract_schema import repair_contract_path_semantics, repair_tests_path_field_values
from analysis.ast_event_summary import build_summary
from analysis.library_branch_hints import collect_library_branch_hints
from analysis.dynamic_invocation_site_extractor import extract_dynamic_invocation_sites
from analysis.reachable_library_extractor import extract_reachable_library_context_cached

_LLM_LOG = logging.getLogger("AutoTrimmer")

# HTTP status codes worth retrying (transient server / rate limit).
_RETRIABLE_HTTP_STATUS = frozenset({408, 429, 500, 502, 503, 504})

# Accumulator for LLM API wait time (seconds).  main.py subtracts this from
# total wall-clock time so the reported trimming time excludes LLM network latency.
llm_wait_seconds: float = 0.0


DEFAULT_MODEL = os.environ.get("AUTO_TRIMMER_LLM_MODEL", "gpt-4o-mini")
DEFAULT_BASE_URL = os.environ.get("AUTO_TRIMMER_LLM_BASE_URL", "https://api.openai.com/v1")
DEFAULT_API_KEY = os.environ.get("AUTO_TRIMMER_LLM_API_KEY", "")


def contract_phase_model() -> str:
    """Stage-1 contract generation model; falls back to AUTO_TRIMMER_LLM_MODEL."""
    return (os.environ.get("AUTO_TRIMMER_LLM_MODEL_CONTRACT") or "").strip() or DEFAULT_MODEL


def _extract_event_key_strings(lambda_source: str) -> List[str]:
    """
    Heuristic: find event["key"] / event['key'] in the handler/module source.
    Returns unique key strings in appearance order.
    """
    try:
        tree = ast.parse(lambda_source)
    except Exception:
        return []

    keys: List[str] = []
    seen = set()

    class V(ast.NodeVisitor):
        def visit_Subscript(self, node: ast.Subscript) -> Any:
            # event["..."]
            if isinstance(node.value, ast.Name) and node.value.id in {"event", "e", "payload", "data"}:
                # Python AST: index can be ast.Constant or other
                sl = node.slice
                if isinstance(sl, ast.Constant) and isinstance(sl.value, str):
                    k = sl.value
                    if k not in seen:
                        seen.add(k)
                        keys.append(k)
            self.generic_visit(node)

    V().visit(tree)
    return keys


def _event_hash(event: Any) -> str:
    raw = json.dumps(event, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]


def _branch_hint_limit() -> int:
    raw = (os.environ.get("AUTO_TRIMMER_LLM_BRANCH_HINT_LIMIT") or "30").strip()
    try:
        n = int(raw)
    except ValueError:
        n = 30
    return max(1, min(n, 200))


def _select_and_log_branch_hints(branch_hints: List[Dict[str, Any]], phase: str) -> str:
    lim = _branch_hint_limit()
    selected = branch_hints[:lim]
    _LLM_LOG.info(
        "[LLM tests] %s branch_hints injected: %d/%d (limit=%d)",
        phase,
        len(selected),
        len(branch_hints),
        lim,
    )
    for i, h in enumerate(selected, start=1):
        if not isinstance(h, dict):
            continue
        kind = str(h.get("kind", "?"))
        line = int(h.get("line", 0) or 0)
        snippet = str(h.get("snippet", "")).strip().replace("\n", " ")
        _LLM_LOG.info(
            "[LLM tests]   [%s hint %d] kind=%s line=%d snippet=%s",
            phase,
            i,
            kind,
            line,
            snippet[:160],
        )
    return json.dumps(selected, ensure_ascii=False)


def _library_branch_hints_json(lambda_path: str, library_paths: Optional[List[str]], phase: str) -> str:
    if not library_paths:
        return "[]"
    hints = collect_library_branch_hints(lambda_path, library_paths)
    if not hints:
        _LLM_LOG.info("[LLM tests] %s library_branch_hints: (none or feature off)", phase)
        return "[]"
    lim = _branch_hint_limit()
    selected = hints[:lim]
    _LLM_LOG.info(
        "[LLM tests] %s library_branch_hints injected: %d/%d (limit=%d)",
        phase,
        len(selected),
        len(hints),
        lim,
    )
    for i, h in enumerate(selected[:15], start=1):
        if not isinstance(h, dict):
            continue
        fn = os.path.basename(str(h.get("file", "")))
        _LLM_LOG.info(
            "[LLM tests]   [%s lib hint %d] %s:%s kind=%s %s",
            phase,
            i,
            fn,
            h.get("line", 0),
            h.get("kind"),
            str(h.get("snippet", ""))[:100],
        )
    return json.dumps(selected, ensure_ascii=False)


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


def _dynamic_sites_limits() -> Tuple[int, int, int, int]:
    max_handler = _env_int("AUTO_TRIMMER_DYNAMIC_SITES_MAX_HANDLER", 8)
    max_library = _env_int("AUTO_TRIMMER_DYNAMIC_SITES_MAX_LIBRARY", 20)
    max_priority = _env_int("AUTO_TRIMMER_DYNAMIC_SITES_MAX_PRIORITY", 10)
    max_excerpt_chars = _env_int("AUTO_TRIMMER_DYNAMIC_SITE_MAX_EXCERPT_CHARS", 900)
    return max_handler, max_library, max_priority, max_excerpt_chars


def _priority_dynamic_sites_json(
    library_sites: List[Dict[str, Any]],
    branch_summary: Optional[Dict[str, Any]],
    phase: str,
    max_priority: int,
) -> str:
    """Library dynamic sites whose (file, line) matches a missing_branch_lines entry only."""
    if not branch_summary or not isinstance(branch_summary, dict):
        return "[]"

    files = branch_summary.get("files") or {}
    if not isinstance(files, dict):
        return "[]"

    missing_by_file: Dict[str, Set[int]] = {}
    for fpath, info in files.items():
        if not isinstance(info, dict):
            continue
        lines = info.get("missing_branch_lines") or []
        if not isinstance(lines, list):
            continue
        good: Set[int] = set()
        for x in lines:
            if isinstance(x, int):
                good.add(x)
            elif isinstance(x, str) and x.isdigit():
                good.add(int(x))
        if good:
            missing_by_file[_canonical_file_path(str(fpath))] = good

    if not missing_by_file:
        return "[]"

    priority: List[Dict[str, Any]] = []
    for s in library_sites:
        if len(priority) >= max_priority:
            break
        if not isinstance(s, dict):
            continue
        fp = str(s.get("file") or "")
        line = int(s.get("line") or 0)
        miss = missing_by_file.get(_canonical_file_path(fp))
        if miss is None and fp:
            miss = missing_by_file.get(fp)
        if miss and line in miss:
            priority.append(s)

    _LLM_LOG.info(
        "[LLM tests] %s priority_dynamic_sites: matched=%d/%d (max=%d)",
        phase,
        len(priority),
        len(library_sites),
        max_priority,
    )
    return json.dumps(priority, ensure_ascii=False)


def _priority_dynamic_sites_user_block(priority_json: str) -> str:
    """Non-empty user prompt section only when there are sites aligned with missing branch lines."""
    try:
        data = json.loads(priority_json)
    except (json.JSONDecodeError, TypeError):
        return ""
    if not isinstance(data, list) or not data:
        return ""
    body = json.dumps(data, ensure_ascii=False)
    return (
        "Dynamic invocation sites aligned with missing coverage branch lines in library code (JSON below). "
        "When this list is non-empty, incorporate these sites into your new tests: use "
        "`related_event_keys` and `candidate_targets` to choose `event` values so execution reaches "
        "these uncertain call sites while still addressing the `target_missing_branches` targets.\n"
        + body
        + "\n"
    )


def _dynamic_sites_jsons(
    lambda_path: str,
    library_paths: Optional[List[str]],
    *,
    phase: str,
    branch_summary: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str, str]:
    max_handler, max_library, max_priority, max_excerpt_chars = _dynamic_sites_limits()
    extracted = extract_dynamic_invocation_sites(
        lambda_path,
        library_paths or [],
        max_handler_sites=max_handler,
        max_library_sites=max_library,
        max_excerpt_chars=max_excerpt_chars,
    )
    handler_sites = extracted.get("handler_sites") or []
    library_sites = extracted.get("library_sites") or []

    handler_json = json.dumps(handler_sites, ensure_ascii=False)
    library_json = json.dumps(library_sites, ensure_ascii=False)
    priority_json = _priority_dynamic_sites_json(
        library_sites,
        branch_summary,
        phase=phase,
        max_priority=max_priority,
    )

    def _count_field(sites: List[Dict[str, Any]], field: str) -> Dict[str, int]:
        out: Dict[str, int] = {}
        for s in sites:
            if not isinstance(s, dict):
                continue
            v = str(s.get(field) or "unknown")
            out[v] = out.get(v, 0) + 1
        return out

    h_type = _count_field(handler_sites, "site_type")
    l_type = _count_field(library_sites, "site_type")
    l_unc = _count_field(library_sites, "uncertainty_level")
    _LLM_LOG.info(
        "[LLM tests] %s dynamic sites injected: handler=%d library=%d | handler_by_type=%s | library_by_type=%s | library_by_uncertainty=%s",
        phase,
        len(handler_sites),
        len(library_sites),
        h_type,
        l_type,
        l_unc,
    )
    # Keep log size bounded: print up to 2 examples per phase.
    for site in library_sites[:2]:
        if not isinstance(site, dict):
            continue
        _LLM_LOG.info(
            "[LLM tests]   [dyn example] type=%s %s:%s snippet=%s",
            site.get("site_type"),
            os.path.basename(str(site.get("file") or "")),
            site.get("line"),
            str(site.get("site_snippet") or "")[:120].replace("\n", " "),
        )

    return handler_json, library_json, priority_json


def _env_flag(name: str, default: str = "0") -> bool:
    return os.environ.get(name, default).strip().lower() in ("1", "true", "yes", "on")


def _maybe_save_prompt(
    *,
    target_dir: Optional[str],
    round_idx: Optional[int],
    phase: str,
    system_prompt: str,
    user_prompt: str,
) -> None:
    """
    Save prompts for post-run audit.
    Controlled by AUTO_TRIMMER_SAVE_PROMPTS=1.
    Output dir (under target_dir): AUTO_TRIMMER_PROMPT_DIRNAME (default .autotrim_prompts)
    """
    if not _env_flag("AUTO_TRIMMER_SAVE_PROMPTS", "0"):
        return
    if not target_dir:
        return
    try:
        td = os.path.abspath(target_dir)
        if not os.path.isdir(td):
            return
        dirname = (os.environ.get("AUTO_TRIMMER_PROMPT_DIRNAME") or ".autotrim_prompts").strip()
        if not dirname:
            dirname = ".autotrim_prompts"
        out_dir = os.path.join(td, dirname)
        os.makedirs(out_dir, exist_ok=True)

        r = int(round_idx or 0)
        safe_phase = "".join(c if c.isalnum() or c in "._-" else "_" for c in (phase or "unknown"))
        fname = f"round{r:02d}_{safe_phase}.prompt.md"
        out_path = os.path.join(out_dir, fname)
        with open(out_path, "w", encoding="utf-8") as f:
            f.write("# AutoTrimmer LLM Prompt\n\n")
            f.write(f"- round: {r}\n")
            f.write(f"- phase: {safe_phase}\n\n")
            f.write("## system\n\n")
            f.write("```text\n")
            f.write(system_prompt.rstrip() + "\n")
            f.write("```\n\n")
            f.write("## user\n\n")
            f.write("```text\n")
            f.write(user_prompt.rstrip() + "\n")
            f.write("```\n")
        _LLM_LOG.info("[LLM tests] prompt saved: %s", out_path)
    except Exception as e:
        _LLM_LOG.warning("[LLM tests] failed to save prompt: %s", e)


def _handler_source_context_json(lambda_path: str) -> str:
    try:
        with open(lambda_path, "r", encoding="utf-8") as f:
            src = f.read()
        tree = ast.parse(src, filename=lambda_path)
    except Exception:
        return "[]"
    out: List[Dict[str, Any]] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == "handler":
            s = int(getattr(node, "lineno", 0) or 0)
            e = int(getattr(node, "end_lineno", 0) or s)
            lines = src.splitlines()
            block = []
            for ln in range(max(1, s), min(len(lines), e) + 1):
                block.append(f"{ln}: {lines[ln - 1]}")
            out.append(
                {
                    "file": lambda_path,
                    "qualname": "handler",
                    "start_line": s,
                    "end_line": e,
                    "source_excerpt": "\n".join(block),
                }
            )
            break
    return json.dumps(out, ensure_ascii=False)


def _full_reachable_context(lambda_path: str, library_paths: Optional[List[str]], target_dir: Optional[str]) -> Dict[str, Any]:
    """Return the FULL (untrimmed) reachable context, including all library entries.

    Used by branch-target mapping where completeness matters more than prompt size.
    """
    project_root = os.path.abspath(target_dir) if target_dir else os.path.dirname(os.path.abspath(lambda_path))
    max_depth = _env_int("AUTO_TRIMMER_REACHABLE_MAX_DEPTH", 10)
    if max_depth <= 0:
        md: Optional[int] = None
    else:
        md = max_depth
    raw_exclude = (os.environ.get("AUTO_TRIMMER_REACHABLE_EXCLUDE_MODULES") or "builtins,sys").strip()
    exclude = [x.strip() for x in raw_exclude.split(",") if x.strip()]
    include_stdlib = _env_flag("AUTO_TRIMMER_REACHABLE_INCLUDE_STDLIB", "0")
    try:
        cache_path = os.path.join(project_root, "reachable_library_context.json")
        use_cache = not _env_flag("AUTO_TRIMMER_REACHABLE_NO_CACHE", "0")
        ctx = extract_reachable_library_context_cached(
            project_root=project_root,
            business_file=lambda_path,
            entry_function="handler",
            max_depth=md,
            exclude_modules=exclude,
            include_stdlib=include_stdlib,
            library_paths=library_paths or [],
            cache_path=cache_path,
            use_cache=use_cache,
        )
    except Exception as e:
        _LLM_LOG.warning("[LLM tests] recursive reachable extractor failed: %s", e)
        return {
            "business": {"file_path": lambda_path, "numbered_code": ""},
            "libraries": [],
            "dynamic_calls": [],
            "errors": [str(e)],
            "meta": {},
        }
    return ctx


def _recursive_reachable_context(lambda_path: str, library_paths: Optional[List[str]], target_dir: Optional[str]) -> Dict[str, Any]:
    ctx = _full_reachable_context(lambda_path, library_paths, target_dir)
    return _trim_reachable_context_for_prompt(ctx)


# Conservative char budget for reachable context within a prompt.
# ~25K tokens × 4 chars/token ≈ 100K chars.  Leaves room for system prompt,
# contract, and other sections within the 131K token model limit.
_REACHABLE_CONTEXT_MAX_CHARS = _env_int("AUTO_TRIMMER_REACHABLE_PROMPT_MAX_CHARS", 100_000)


def _trim_reachable_context_for_prompt(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """Shrink reachable context so total serialized size stays within budget.

    Strategy (applied in order until under budget):
    0. Always strip ``numbered_code`` (full source) from all entries.
    1. Truncate library list, keeping entries with the most branch_hints first.
    2. Drop ``ast_branches`` > business-level only.
    """
    # --- Phase 0: unconditionally strip numbered_code from libraries ---
    # Full library source code is unnecessary for LLM test generation and
    # can be hundreds of KB.  Keep branch_hints, children_calls, metadata.
    # NOTE: business (lambda.py) numbered_code is kept — it's small and
    # critical for the LLM to understand how the handler processes input.
    libs = ctx.get("libraries")
    if isinstance(libs, list):
        libs_light = []
        for entry in libs:
            if not isinstance(entry, dict):
                libs_light.append(entry)
                continue
            libs_light.append({k: v for k, v in entry.items() if k != "numbered_code"})
        ctx = {**ctx, "libraries": libs_light}

    serialized = json.dumps(ctx, ensure_ascii=False)
    if len(serialized) <= _REACHABLE_CONTEXT_MAX_CHARS:
        return ctx

    budget = _REACHABLE_CONTEXT_MAX_CHARS

    # --- Phase 0.5: cap branch_hints per entry so no single entry dominates ---
    _MAX_BRANCH_HINTS_PER_ENTRY = _env_int("AUTO_TRIMMER_MAX_BRANCH_HINTS_PER_ENTRY", 30)
    libs_capped = ctx.get("libraries")
    if isinstance(libs_capped, list):
        capped = []
        for entry in libs_capped:
            if not isinstance(entry, dict):
                capped.append(entry)
                continue
            bh = entry.get("branch_hints")
            if isinstance(bh, list) and len(bh) > _MAX_BRANCH_HINTS_PER_ENTRY:
                entry = {**entry, "branch_hints": bh[:_MAX_BRANCH_HINTS_PER_ENTRY]}
            capped.append(entry)
        ctx = {**ctx, "libraries": capped}
        serialized = json.dumps(ctx, ensure_ascii=False)
        if len(serialized) <= budget:
            _LLM_LOG.info(
                "[LLM prompt] Trimmed reachable context: capped branch_hints to %d per entry (%d chars)",
                _MAX_BRANCH_HINTS_PER_ENTRY, len(serialized),
            )
            return ctx

    # --- Phase 1: truncate library list, keep entries with most branches ---
    # First, drop heavy ast_branches (library branches are already in per-entry branch_hints)
    ast_br = ctx.get("ast_branches")
    if isinstance(ast_br, dict):
        biz_b = ast_br.get("business_branches", [])
        biz_handler = ast_br.get("business_handler_branches", [])
        ctx = {
            **ctx,
            "ast_branches": {
                "business_branches": biz_b,
                "business_handler_branches": biz_handler,
                "reachable_library_function_branches_recursive": "<omitted for size>",
                "reachable_library_function_branches": "<omitted for size>",
            },
        }
        serialized = json.dumps(ctx, ensure_ascii=False)
        if len(serialized) <= budget:
            _LLM_LOG.info(
                "[LLM prompt] Trimmed reachable context: dropped library ast_branches (%d chars)",
                len(serialized),
            )
            return ctx

    libs_light = ctx.get("libraries")
    if isinstance(libs_light, list) and libs_light:
        scored = []
        for entry in libs_light:
            if not isinstance(entry, dict):
                scored.append((0, entry))
                continue
            bh = entry.get("branch_hints")
            score = len(bh) if isinstance(bh, list) else 0
            scored.append((score, entry))
        scored.sort(key=lambda x: x[0], reverse=True)

        # Binary search for max count that fits
        lo, hi = 1, len(scored)
        best_entries = [scored[0][1]]
        while lo <= hi:
            mid = (lo + hi) // 2
            subset = [e for _, e in scored[:mid]]
            trial = {**ctx, "libraries": subset}
            s = json.dumps(trial, ensure_ascii=False)
            if len(s) <= budget:
                best_entries = subset
                lo = mid + 1
            else:
                hi = mid - 1
        trial = {**ctx, "libraries": best_entries}
        serialized2 = json.dumps(trial, ensure_ascii=False)
        if len(serialized2) <= budget:
            _LLM_LOG.info(
                "[LLM prompt] Trimmed reachable context: kept %d/%d library entries (%d chars)",
                len(best_entries), len(scored), len(serialized2),
            )
            return trial

    return ctx


def _existing_tests_summary_json(target_dir: Optional[str]) -> str:
    if not target_dir:
        return json.dumps({"status": "no_target_dir", "message": "尚无测试，请从零生成", "tests": []}, ensure_ascii=False)
    data_path = os.path.join(target_dir, "data.json")
    if not os.path.isfile(data_path):
        return json.dumps({"status": "no_data_json", "message": "尚无测试，请从零生成", "tests": []}, ensure_ascii=False)
    try:
        with open(data_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return json.dumps({"status": "invalid_data_json", "message": "data.json 无法解析，按尚无测试处理", "tests": []}, ensure_ascii=False)
    tests = data.get("tests", []) if isinstance(data, dict) else []
    if not isinstance(tests, list) or not tests:
        return json.dumps({"status": "empty", "message": "尚无测试，请从零生成", "tests": []}, ensure_ascii=False)
    out: List[Dict[str, Any]] = []
    for t in tests[:200]:
        if not isinstance(t, dict):
            continue
        ev = t.get("event")
        out.append(
            {
                "name": str(t.get("name", "")),
                "event_keys": sorted(list(ev.keys())) if isinstance(ev, dict) else [],
                "expect_failure": bool(t.get("expect_failure")),
                "fingerprint": _event_hash({"event": t.get("event", {}), "context": t.get("context", {})}),
            }
        )
    return json.dumps({"status": "ok", "tests": out}, ensure_ascii=False)


def _goal_for_branch_kind(kind: str) -> str:
    k = (kind or "").lower()
    if k in {"if", "elif", "else"}:
        return "cover_true_false_paths"
    if k in {"for", "while"}:
        return "cover_enter_skip_exit_paths"
    if k in {"try", "except", "finally"}:
        return "cover_exception_and_finally_paths"
    if k == "short_circuit":
        return "cover_short_circuit_paths"
    return "cover_branch_paths"


def _canonical_file_path(path: str) -> str:
    """Stable path key for matching coverage file paths to AST branch file paths."""
    if not path:
        return ""
    try:
        return os.path.normcase(os.path.realpath(os.path.abspath(os.path.normpath(path))))
    except Exception:
        return os.path.normcase(os.path.abspath(os.path.normpath(path)))


def _lookup_branch_nodes_for_coverage_file(
    file_index: Dict[str, List[Tuple[str, Dict[str, Any]]]],
    coverage_path: str,
) -> List[Tuple[str, Dict[str, Any]]]:
    """
    Match tracer/coverage absolute path to AST records (also absolute or project-relative).
    """
    can = _canonical_file_path(coverage_path)
    if can and can in file_index:
        return list(file_index[can])
    base = os.path.basename(coverage_path)
    matches: List[str] = []
    for k in file_index:
        if os.path.basename(k) == base:
            matches.append(k)
    if len(matches) == 1:
        return list(file_index[matches[0]])
    return []


def _flatten_file_branch_index(reachable_ctx: Optional[Dict[str, Any]]) -> Dict[str, List[Tuple[str, Dict[str, Any]]]]:
    """
    canonical_file_path -> [(bidx_key, node), ...]
    """
    index: Dict[str, List[Tuple[str, Dict[str, Any]]]] = {}
    bidx = _normalize_branch_index(reachable_ctx)
    seen: Set[Tuple[str, str]] = set()
    for key, node in bidx.items():
        fp = str(node.get("file") or "")
        can = _canonical_file_path(fp)
        if not can:
            continue
        pair = (can, key)
        if pair in seen:
            continue
        seen.add(pair)
        index.setdefault(can, []).append((key, node))
    return index


def _arc_distance_to_line(arc: Any, line: int) -> int:
    if not isinstance(arc, (list, tuple)) or len(arc) != 2:
        return 10**9
    try:
        a = int(arc[0])
        b = int(arc[1])
    except (TypeError, ValueError):
        return 10**9
    # coverage may use negative endpoints for synthetic branch ids — use abs for distance
    a0 = abs(a) if a < 0 else a
    b0 = abs(b) if b < 0 else b
    return min(abs(a0 - line), abs(b0 - line))


def _normalize_branch_index(reachable_ctx: Optional[Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
    """
    Flatten recursive ast branch catalog into:
      key=f"{file}::{function}::{depth}" -> {"file","function","depth","branches":[...]}
    """
    out: Dict[str, Dict[str, Any]] = {}
    if not isinstance(reachable_ctx, dict):
        return out
    ast_br = reachable_ctx.get("ast_branches")
    if not isinstance(ast_br, dict):
        return out

    biz = ast_br.get("business_branches") or []
    if isinstance(biz, list):
        for b in biz:
            if not isinstance(b, dict):
                continue
            fp = str(b.get("file") or "")
            fn = str(b.get("function") or "handler")
            dp = int(b.get("depth") or 0)
            key = f"{fp}::{fn}::{dp}"
            out.setdefault(key, {"file": fp, "function": fn, "depth": dp, "branches": []})
            out[key]["branches"].append(
                {
                    "line": int(b.get("line") or 0),
                    "kind": str(b.get("kind") or ""),
                    "condition_snippet": str(b.get("condition_snippet") or ""),
                }
            )

    rec = ast_br.get("reachable_library_function_branches_recursive") or []
    if isinstance(rec, list):
        for node in rec:
            if not isinstance(node, dict):
                continue
            fp = str(node.get("file") or "")
            fn = str(node.get("function") or "")
            dp = int(node.get("depth") or 0)
            if not fp or not fn:
                continue
            key = f"{fp}::{fn}::{dp}"
            out.setdefault(key, {"file": fp, "function": fn, "depth": dp, "branches": []})
            branches = node.get("branches") or []
            if isinstance(branches, list):
                for b in branches:
                    if not isinstance(b, dict):
                        continue
                    out[key]["branches"].append(
                        {
                            "line": int(b.get("line") or 0),
                            "kind": str(b.get("kind") or ""),
                            "condition_snippet": str(b.get("condition_snippet") or ""),
                        }
                    )
    return out


def _target_missing_branches_json(
    *,
    branch_summary: Optional[Dict[str, Any]],
    reachable_ctx: Optional[Dict[str, Any]],
    round_idx: int,
) -> str:
    """
    Map coverage.py missing branch arcs / missing_branch_lines onto recursively extracted
    AST branch hints (function-scoped only). Used in additional-test generation (round>=2).
    """
    payload: Dict[str, Any] = {
        "round": int(round_idx),
        "totals": {
            "missing_arcs": 0,
            "mapped_targets": 0,
            "unmapped_arcs": 0,
            "missing_arcs_reported_total": 0,
        },
        "targets": [],
        "unmapped": [],
        "priority": [],
        "meta": {
            "branch_trace_enabled": False,
            "mapping_policy": "missing_branch_lines_primary_arc_proximity_secondary",
        },
    }
    if not isinstance(branch_summary, dict):
        return json.dumps(payload, ensure_ascii=False)

    enabled = bool(branch_summary.get("enabled"))
    payload["meta"]["branch_trace_enabled"] = enabled
    files = branch_summary.get("files") or {}
    if not isinstance(files, dict):
        return json.dumps(payload, ensure_ascii=False)

    totals_meta = branch_summary.get("totals") or {}
    reported_missing = 0
    if isinstance(totals_meta, dict):
        try:
            reported_missing = int(totals_meta.get("missing_arcs") or 0)
        except (TypeError, ValueError):
            reported_missing = 0

    file_index = _flatten_file_branch_index(reachable_ctx)
    # (key, branch_line) -> {line, kind, snippet, arcs}
    branch_arc_map: Dict[Tuple[str, int], Dict[str, Any]] = {}
    unmapped_list: List[Dict[str, Any]] = []
    proximity_limit = _env_int("AUTO_TRIMMER_MISSING_BRANCH_ARC_PROXIMITY", 4)

    per_file_arc_count = 0
    for fpath, info in files.items():
        if not isinstance(info, dict):
            continue
        arcs = info.get("missing_arcs_sample") or []
        if not isinstance(arcs, list):
            arcs = []
        mlines = info.get("missing_branch_lines") or []
        line_set: Set[int] = set()
        for x in mlines:
            if isinstance(x, int):
                line_set.add(x)
            elif isinstance(x, str) and x.isdigit():
                line_set.add(int(x))

        per_file_arc_count += len(arcs)

        candidates = _lookup_branch_nodes_for_coverage_file(file_index, str(fpath))
        # Flatten (key, node) -> rows with branch dicts
        rows: List[Tuple[str, Dict[str, Any], Dict[str, Any]]] = []
        for key, node in candidates:
            branches = node.get("branches") or []
            if not isinstance(branches, list):
                continue
            for b in branches:
                if not isinstance(b, dict):
                    continue
                ln = int(b.get("line") or 0)
                if ln <= 0:
                    continue
                rows.append((key, node, b))

        if not rows:
            for arc in arcs:
                if isinstance(arc, (list, tuple)) and len(arc) == 2:
                    try:
                        unmapped_list.append(
                            {
                                "file": str(fpath),
                                "missing_arc": [int(arc[0]), int(arc[1])],
                                "reason": "no_ast_branches_for_file",
                            }
                        )
                    except (TypeError, ValueError):
                        pass
            continue

        # Prefer AST branches on missing_branch_lines when provided; else use all rows for arc matching.
        if line_set:
            primary_rows = [r for r in rows if int(r[2].get("line") or 0) in line_set]
            if not primary_rows:
                primary_rows = list(rows)
        else:
            primary_rows = list(rows)

        # Greedy: assign each missing arc to the nearest AST branch line (within proximity_limit).
        for arc in arcs:
            if not isinstance(arc, (list, tuple)) or len(arc) != 2:
                continue
            try:
                a0 = int(arc[0])
                a1 = int(arc[1])
            except (TypeError, ValueError):
                continue

            best: Optional[Tuple[str, Dict[str, Any], Dict[str, Any]]] = None
            best_d = 10**9
            for key, node, br in primary_rows:
                ln = int(br.get("line") or 0)
                if ln <= 0:
                    continue
                d = _arc_distance_to_line(arc, ln)
                if d < best_d:
                    best_d = d
                    best = (key, node, br)

            if best is None or best_d > proximity_limit:
                unmapped_list.append(
                    {
                        "file": str(fpath),
                        "missing_arc": [a0, a1],
                        "reason": "ast_mapping_not_found" if best is None else "arc_too_far_from_branch_line",
                    }
                )
                continue

            key, node, br = best
            ln = int(br.get("line") or 0)
            bk = (key, ln)
            if bk not in branch_arc_map:
                branch_arc_map[bk] = {
                    "line": ln,
                    "kind": str(br.get("kind") or ""),
                    "condition_snippet": str(br.get("condition_snippet") or ""),
                    "missing_arcs": [],
                    "arc_hint": [],
                    "goal": _goal_for_branch_kind(str(br.get("kind") or "")),
                    "_file": node.get("file"),
                    "_function": node.get("function"),
                    "_depth": int(node.get("depth") or 0),
                    "_key": key,
                }
            ent = branch_arc_map[bk]
            pair = [a0, a1]
            if pair not in ent["missing_arcs"]:
                ent["missing_arcs"].append(pair)
                ent["arc_hint"].append(pair)

        # missing_branch_lines with no arc in missing_arcs_sample (sample capped) — still surface as targets.
        if line_set:
            for key, node, br in primary_rows:
                ln = int(br.get("line") or 0)
                if ln <= 0 or ln not in line_set:
                    continue
                bk = (key, ln)
                if bk in branch_arc_map:
                    continue
                branch_arc_map[bk] = {
                    "line": ln,
                    "kind": str(br.get("kind") or ""),
                    "condition_snippet": str(br.get("condition_snippet") or ""),
                    "missing_arcs": [],
                    "arc_hint": [],
                    "goal": _goal_for_branch_kind(str(br.get("kind") or "")),
                    "_file": node.get("file"),
                    "_function": node.get("function"),
                    "_depth": int(node.get("depth") or 0),
                    "_key": key,
                }

    # Group branch_arc_map entries into targets per bidx key
    grouped: Dict[str, Dict[str, Any]] = {}
    for bk, ent in branch_arc_map.items():
        key = str(ent.get("_key") or bk[0])
        if key not in grouped:
            grouped[key] = {
                "file": ent.get("_file"),
                "function": ent.get("_function"),
                "depth": int(ent.get("_depth") or 0),
                "branches": [],
            }
        grouped[key]["branches"].append(
            {
                "line": int(ent.get("line") or 0),
                "kind": str(ent.get("kind") or ""),
                "condition_snippet": str(ent.get("condition_snippet") or ""),
                "missing_arcs": ent.get("missing_arcs") or [],
                "arc_hint": ent.get("arc_hint") or [],
                "goal": str(ent.get("goal") or ""),
            }
        )

    targets = list(grouped.values())

    def _prio_score(t: Dict[str, Any]) -> Tuple[int, int, int]:
        branches = t.get("branches") or []
        n = len(branches) if isinstance(branches, list) else 0
        special = 0
        if isinstance(branches, list):
            for b in branches:
                k = str((b or {}).get("kind") or "")
                if k in {"short_circuit", "except", "finally"}:
                    special += 1
        return (int(t.get("depth") or 0), n, special)

    targets_sorted = sorted(targets, key=_prio_score, reverse=True)
    mapped_count = sum(len(t.get("branches") or []) for t in targets_sorted if isinstance(t.get("branches"), list))

    payload["targets"] = targets_sorted
    payload["priority"] = [
        {
            "file": str(t.get("file") or ""),
            "function": str(t.get("function") or ""),
            "depth": int(t.get("depth") or 0),
            "branch_count": len(t.get("branches") or []),
        }
        for t in targets_sorted[:20]
    ]
    payload["unmapped"] = unmapped_list
    payload["totals"] = {
        "missing_arcs": reported_missing if reported_missing > 0 else per_file_arc_count,
        "mapped_targets": int(mapped_count),
        "unmapped_arcs": len(unmapped_list),
        "missing_arcs_reported_total": reported_missing,
    }
    return json.dumps(payload, ensure_ascii=False)


def _ast_branch_catalog_json_from_reachable(
    business_branch_hints: List[Dict[str, Any]],
    reachable_ctx: Dict[str, Any],
) -> str:
    ast_br = reachable_ctx.get("ast_branches") if isinstance(reachable_ctx, dict) else {}
    if not isinstance(ast_br, dict):
        ast_br = {}
    biz = ast_br.get("business_branches")
    rec = ast_br.get("reachable_library_function_branches_recursive")
    if not isinstance(biz, list):
        biz = []
    if not isinstance(rec, list):
        rec = []
    # Backward-compat fields + explicit recursive fields.
    return json.dumps(
        {
            "business_handler_branches": business_branch_hints,
            "reachable_library_function_branches": rec,
            "business_branches": biz,
            "reachable_library_function_branches_recursive": rec,
        },
        ensure_ascii=False,
    )


def _dynamic_clues_summary_json(
    handler_sites_json: str,
    library_sites_json: str,
    target_missing_branches_json: str,
    extra_dynamic_calls_json: str = "[]",
) -> str:
    try:
        hs = json.loads(handler_sites_json)
    except Exception:
        hs = []
    try:
        ls = json.loads(library_sites_json)
    except Exception:
        ls = []
    try:
        tm = json.loads(target_missing_branches_json)
    except Exception:
        tm = []
    try:
        ex = json.loads(extra_dynamic_calls_json)
    except Exception:
        ex = []
    missing_view: Any
    if isinstance(tm, (list, dict)):
        missing_view = tm
    else:
        missing_view = []
    return json.dumps(
        {
            "handler_dynamic_sites": hs if isinstance(hs, list) else [],
            "library_dynamic_sites": ls if isinstance(ls, list) else [],
            "missing_branches_view": missing_view,
            "dynamic_calls": ex if isinstance(ex, list) else [],
        },
        ensure_ascii=False,
    )


def _maybe_save_prompt_inputs(
    *,
    target_dir: Optional[str],
    round_idx: Optional[int],
    phase: str,
    source_context_json: str,
    ast_branches_json: str,
    target_missing_branches_json: str,
    recursive_extractor_meta_json: str = "{}",
) -> None:
    if not target_dir:
        return
    try:
        td = os.path.abspath(target_dir)
        if not os.path.isdir(td):
            return
        out_dir = os.path.join(td, ".autotrim_prompt_inputs")
        os.makedirs(out_dir, exist_ok=True)
        r = int(round_idx or 0)
        safe_phase = "".join(c if c.isalnum() or c in "._-" else "_" for c in (phase or "unknown"))
        out_path = os.path.join(out_dir, f"round{r:02d}_{safe_phase}.inputs.json")
        def _loads(s: str, default: str) -> Any:
            try:
                return json.loads(s or default)
            except Exception:
                return json.loads(default)

        payload = {
            "round": r,
            "phase": safe_phase,
            "source_context": _loads(source_context_json, "{}"),
            "ast_branches": _loads(ast_branches_json, "{}"),
            "target_missing_branches": _loads(target_missing_branches_json, "{}"),
            "dynamic_reflection_clues": {},
            "recursive_extractor_meta": _loads(recursive_extractor_meta_json, "{}"),
        }
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        _LLM_LOG.info("[LLM tests] prompt inputs saved: %s", out_path)
    except Exception as e:
        _LLM_LOG.warning("[LLM tests] failed to save prompt inputs: %s", e)


def _save_llm_messages_json(
    *,
    target_dir: Optional[str],
    round_idx: Optional[int],
    phase: str,
    messages: List[Dict[str, Any]],
    model: Optional[str] = None,
    call_tag: str = "",
) -> None:
    """
    Persist the exact chat ``messages`` (and request metadata) sent to the LLM, for inspection.
    Written next to structured inputs under ``<target_dir>/.autotrim_prompt_inputs/``.

    Filename: ``round{NN}_{phase}[_{call_tag}].messages.json`` — no API key is stored.
    """
    if not target_dir:
        return
    try:
        td = os.path.abspath(target_dir)
        if not os.path.isdir(td):
            return
        out_dir = os.path.join(td, ".autotrim_prompt_inputs")
        os.makedirs(out_dir, exist_ok=True)
        r = int(round_idx or 0)
        safe_phase = "".join(c if c.isalnum() or c in "._-" else "_" for c in (phase or "unknown"))
        raw_tag = (call_tag or "").strip()
        safe_tag = "".join(c if c.isalnum() or c in "._-" else "_" for c in raw_tag) if raw_tag else ""
        base = f"round{r:02d}_{safe_phase}"
        if safe_tag:
            base = f"{base}_{safe_tag}"
        out_path = os.path.join(out_dir, f"{base}.messages.json")
        use_model = (model or "").strip() or DEFAULT_MODEL
        doc: Dict[str, Any] = {
            "round": r,
            "phase": safe_phase,
            "model": use_model,
            "api_base_url": DEFAULT_BASE_URL,
            "temperature": 0.4,
            "response_format": {"type": "json_object"},
            "messages": messages,
        }
        if safe_tag:
            doc["call_tag"] = safe_tag
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(doc, f, ensure_ascii=False, indent=2)
        _LLM_LOG.info("[LLM tests] full prompt messages saved: %s", out_path)
    except Exception as e:
        _LLM_LOG.warning("[LLM tests] failed to save prompt messages json: %s", e)


def _safe_extract_first_json_object(text: str) -> Dict[str, Any]:
    """
    Extract the first top-level JSON object from model output.
    """
    # Prefer fenced blocks first
    m = re.search(r"```json\s*({.*?})\s*```", text, flags=re.DOTALL)
    if m:
        return json.loads(m.group(1))

    # Fallback: find first '{' ... last '}' and parse
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        candidate = text[start : end + 1]
        return json.loads(candidate)

    raise ValueError("No JSON object found in model output")


def _normalize_expect_failure_flags(
    tests: List[Dict[str, Any]],
    approved_contract: Dict[str, Any],
) -> None:
    """
    Best-effort guardrail for LLM output:
    - If a test omits required event keys, mark it as expect_failure.
    - If test name contains 'negative', mark it as expect_failure.
    This keeps malformed/missing-key negatives out of the positive batch validator.
    """
    required_keys = set()
    event_rules = approved_contract.get("event_rules") if isinstance(approved_contract, dict) else None
    if isinstance(event_rules, dict):
        req = event_rules.get("required_keys")
        if isinstance(req, list):
            for k in req:
                if isinstance(k, str) and k.strip():
                    required_keys.add(k)
    for t in tests:
        if not isinstance(t, dict):
            continue
        if t.get("expect_failure"):
            continue
        name = str(t.get("name", "")).lower()
        event = t.get("event", {})
        if not isinstance(event, dict):
            t["expect_failure"] = True
            continue
        if "negative" in name:
            t["expect_failure"] = True
            continue
        if required_keys and any(k not in event for k in required_keys):
            t["expect_failure"] = True


def _llm_http_max_attempts() -> int:
    raw = (os.environ.get("AUTO_TRIMMER_LLM_HTTP_RETRIES") or "3").strip()
    try:
        n = int(raw)
    except ValueError:
        n = 3
    return max(1, min(n, 10))


def _call_openai_chat(messages: List[Dict[str, str]], model: Optional[str] = None) -> str:
    """
    Call OpenAI-compatible chat completion API via HTTP.
    Expects an OpenAI-compatible response with:
      choices[0].message.content

    Retries on transient network/TLS and retryable HTTP errors (default 3 attempts).
    Configure via AUTO_TRIMMER_LLM_HTTP_RETRIES (1–10, default 3).
    """
    global llm_wait_seconds
    api_key = DEFAULT_API_KEY
    if not api_key:
        raise RuntimeError(
            "Missing AUTO_TRIMMER_LLM_API_KEY. Please set it before running the orchestrator."
        )

    url = DEFAULT_BASE_URL.rstrip("/") + "/chat/completions"
    use_model = (model or "").strip() or DEFAULT_MODEL
    payload = {
        "model": use_model,
        "messages": messages,
        # Ask model to format JSON; some providers honor response_format.
        "response_format": {"type": "json_object"},
        "temperature": 0.4,
    }
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + api_key,
        },
        method="POST",
    )

    timeout_s = float((os.environ.get("AUTO_TRIMMER_LLM_HTTP_TIMEOUT") or "120").strip() or "120")
    max_attempts = _llm_http_max_attempts()
    last_exc: Optional[BaseException] = None

    for attempt in range(1, max_attempts + 1):
        try:
            _t_llm_start = time.perf_counter()
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
            llm_wait_seconds += time.perf_counter() - _t_llm_start
            parsed = json.loads(raw)
            if "choices" not in parsed:
                raise RuntimeError(
                    f"LLM API 返回了非预期格式（缺少 'choices'）。\n"
                    f"响应摘要: {raw[:500]}\n"
                    f"完整响应 keys: {list(parsed.keys())}"
                )
            return parsed["choices"][0]["message"]["content"]
        except urllib.error.HTTPError as e:
            last_exc = e
            # Auth / client errors: do not retry
            if e.code in (401, 403, 404, 400):
                try:
                    body = (e.read() or b"").decode("utf-8", errors="replace")[:400]
                except Exception:
                    body = ""
                raise RuntimeError(
                    f"LLM API HTTP {e.code} (no retry). Body snippet: {body}"
                ) from e
            if e.code not in _RETRIABLE_HTTP_STATUS or attempt >= max_attempts:
                raise
            try:
                e.read()
            except Exception:
                pass
            _LLM_LOG.warning(
                "[LLM] HTTP %s on attempt %d/%d; retrying after backoff…",
                e.code,
                attempt,
                max_attempts,
            )
            time.sleep(1.0 * attempt)
        except (urllib.error.URLError, TimeoutError, OSError, ssl.SSLError) as e:
            last_exc = e
            if attempt >= max_attempts:
                break
            _LLM_LOG.warning(
                "[LLM] Network/TLS error on attempt %d/%d: %s; retrying after backoff…",
                attempt,
                max_attempts,
                e,
            )
            time.sleep(1.5 * attempt)

    raise RuntimeError(
        f"LLM API failed after {max_attempts} attempt(s). Last error: {last_exc!r}"
    ) from last_exc


# Prompt templates (you can edit these to change generation behavior)
SYSTEM_PROMPT = (
    "You are an expert test generator for serverless Python lambdas. "
    "You must only output valid JSON matching the required schema. "
    "Do not include explanations."
)

INITIAL_PROMPT_TEMPLATE = """
Given the lambda source code, generate initial test cases from scratch.

Constraints:
- Output JSON with key "tests": an array of test objects.
- Each test object must contain:
  - "name": unique string
  - "event": JSON object for handler input
  - "context": JSON object (can be empty)
- Ensure each test event triggers distinct branches as much as possible.
- If handler expects certain keys in event, include them.
- PRIORITY: branch coverage over stress/performance.
- Do NOT generate stress/performance/extreme-volume tests (no huge files, no very large directories, no giant payloads).
- Keep fixture intent small and representative; focus on semantic branch conditions only.
- Only generate NEW test cases; never modify existing tests.
- Generated tests must be runnable/valid; invalid tests are useless.
- If test setup needs files/directories, create them in test workflow.
- Unless exception-checking branches exist, avoid negative/stress cases that intentionally trigger runtime errors.

Heuristic detected event keys (may be incomplete): {event_keys}
AST branch hints in the handler (cover these conditions/branches first): {branch_hints}
Business code source context (with line numbers): {business_source_context_json}
Recursively reachable library function source context (with line numbers): {library_function_source_context_json}

Handler excerpts around dynamic/reflective invocation sites (heuristic, local excerpts): {handler_excerpts_json}
Library dynamic invocation sites (heuristic; near-site excerpts): {library_dynamic_sites_json}
Use event field values to drive execution into these library branches when possible.

Current requirements (optional): {requirements}
Existing tests summary (from data.json): {existing_tests_summary_json}
Previous round failure info (if any): {previous_round_failure_json}
Recursive extractor meta: {recursive_extractor_meta_json}
"""

ADDITIONAL_PROMPT_TEMPLATE = """
You previously ran the trimmer with some tests, and it may not have achieved enough code coverage.

You are given:
- The lambda source code (same as before)
- Existing tests (current data.json)
- The goal: produce additional tests that achieve higher coverage than the previous tests.
- Treat the previous achieved coverage as the baseline; your new tests should aim to increase the coverage metric as much as possible.

MUST — target missing branches (highest priority):
- Read JSON `target_missing_branches` (field `targets`, `unmapped`, `totals`, `priority`).
- You MUST design tests to cover the listed concrete branches first: each entry has file, function, line, kind, condition_snippet, and optional missing_arcs / goal.
- Respond with tests that map to those targets one-by-one where possible; do NOT answer with vague instructions like "improve coverage" without tying tests to those targets.
- If `unmapped` arcs exist, still try to cover nearby control flow in the same file when you can infer intent from source context; otherwise focus on `targets`.

Constraints:
- Output JSON with key "tests": an array of test objects.
- Each test must contain "name", "event", "context".
- New tests must be consistent with the lambda's expected event schema.
- Do not duplicate existing tests (use different event values).
- PRIORITY: improve branch coverage, not pressure testing.
- Do NOT generate stress/performance/extreme-volume tests (no huge files, giant payloads, or mass file trees).
- Keep each test lightweight and branch-targeted.
- Only generate NEW test cases; never modify existing tests.
- Generated tests must compile/run in project context.
- If setup requires files/directories, create them.
- Unless exception-checking branches exist, do not add negative/stress tests just to trigger runtime errors.

Detected event keys (may be incomplete): {event_keys}
Business code source context (with line numbers): {business_source_context_json}
Recursively reachable library function source context (with line numbers): {library_function_source_context_json}

Runtime branch summary from last trim (library files only; branch tracing is always on): {branch_coverage_hint}
Target missing branches to cover this round (precise targets): {target_missing_branches_json}

{priority_dynamic_block}Previous coverage baseline:
- previous_total_lines={previous_total_lines}
- previous_nonzero_files={previous_nonzero_files}
Best coverage so far:
- best_total_lines={best_total_lines}

Existing tests:
{existing_tests_json}
Previous round failure info: {previous_round_failure_json}
Recursive extractor meta: {recursive_extractor_meta_json}
"""

CONTRACT_TESTS_SYSTEM_PROMPT = (
    "You are an expert test generator for serverless Python lambdas. "
    "You must only output valid JSON with key \"tests\" (array). "
    "Each test has name, event, context. For any path-like event field listed in path_fields of the "
    "approved contract, values MUST be exactly one of the allowed strings (usually @fixture:id). "
    "Never use bare paths like /nonexistent/..., /tmp/..., or Windows paths — only @fixture:... from allowed. "
    "For negative tests set expect_failure true and use the nonexistent-path @fixture id from allowed if present. "
    "Cover branch ids from the contract when possible (you may set context._autotrim_branch_ids). "
    "When library AST branch hints are provided, prefer event values that can reach those library branches "
    "(static hints only; stay within path_fields and fixtures). "
    "Do not include explanations."
)

CONTRACT_TESTS_PROMPT_TEMPLATE = """
Generate initial test cases strictly according to this APPROVED test contract (JSON):

```json
{contract_json}
```

Constraints:
- Output JSON with key "tests": array of test objects with "name", "event", "context".
- Obey path_fields: each listed event_key must use ONLY strings from "allowed" (must be @fixture:... if listed that way).
- Never invent filesystem path strings; if you need a missing directory use @fixture:<nonexistent_id> from allowed.
- MUST prioritize covering contract.branches targets first (ids/descriptions/coverage_hint), then add other tests.
- When context._autotrim_branch_ids is available, populate it with the specific contract branch ids each test targets.
- Focus on branch-semantic coverage only; do NOT create stress/performance/extreme-size cases.
- Negative tests: set "expect_failure": true and still use only allowed @fixture values for path fields; omit a key only when testing missing-key (no literal paths).
- Only generate NEW tests, do not modify existing tests.
- Generated tests must be runnable/valid.
- If setup needs files/directories, create them.
- Unless exception-checking branches exist, avoid extra negative/stress tests that intentionally crash.

Business code source context (with line numbers): {business_source_context_json}
Recursively reachable library function source context (with line numbers): {library_function_source_context_json}


Handler excerpts around dynamic/reflective invocation sites (heuristic, local excerpts): {handler_excerpts_json}
Library dynamic invocation sites (heuristic; near-site excerpts): {library_dynamic_sites_json}
Target missing branches to cover this round (precise targets): {target_missing_branches_json}


Optional requirements:
```
{requirements}
```
Existing tests summary (from data.json): {existing_tests_summary_json}
Previous round failure info (if any): {previous_round_failure_json}
Recursive extractor meta: {recursive_extractor_meta_json}
"""

ADDITIONAL_WITH_CONTRACT_BLOCK = """

APPROVED test contract (must still obey path_fields and fixtures):
```json
{contract_json}
```
"""

TARGETED_ADDITIONAL_PROMPT_TEMPLATE = """
You previously ran the trimmer with some tests, and coverage was measured.
The following branches are NOT yet covered.
Generate NEW test cases that specifically target these uncovered branches.

MUST — target missing branches (highest priority):
- Read JSON `target_missing_branches` (field `targets`).
- Design tests to cover the listed concrete branches: each entry has file, function, line, kind, condition_snippet, and optional goal.
- Respond with tests that map to those targets one-by-one where possible.

Relevant source context for these targets only:
Business code context: {business_source_context_json}
Library function context (filtered to targets): {library_function_source_context_json}

Handler excerpts around dynamic invocation sites: {handler_excerpts_json}
Library dynamic invocation sites (near uncovered branches): {library_dynamic_sites_json}
{priority_dynamic_block}

Constraints:
- Output JSON with key "tests": an array of test objects with "name", "event", "context".
- New tests must be consistent with the lambda's expected event schema.
- Do not duplicate existing tests.
- PRIORITY: cover the listed target branches.
- Do NOT generate stress/performance/extreme-volume tests.
- Keep each test lightweight and branch-targeted.
- Only generate NEW tests; never modify existing tests.
- Generated tests must compile/run in project context.

Detected event keys: {event_keys}
Previous coverage baseline:
- previous_total_lines={previous_total_lines}
- previous_nonzero_files={previous_nonzero_files}
Best coverage so far:
- best_total_lines={best_total_lines}

Existing tests:
{existing_tests_json}
Runtime branch summary: {branch_coverage_hint}
{contract_block}"""


def _filter_libraries_for_targets(
    reachable_ctx: Dict[str, Any],
    target_missing_branches_json: str,
) -> Dict[str, Any]:
    """Return a copy of reachable_ctx with only library entries whose
    (file, function) appears in the target_missing_branches targets.
    Always keeps the business entry and meta information.
    """
    try:
        parsed = json.loads(target_missing_branches_json)
    except (json.JSONDecodeError, TypeError):
        return reachable_ctx

    targets = parsed.get("targets") if isinstance(parsed, dict) else None
    if not isinstance(targets, list) or not targets:
        return reachable_ctx

    # Build set of (file, function) pairs from targets
    target_pairs: set[tuple[str, str]] = set()
    for t in targets:
        if not isinstance(t, dict):
            continue
        f = t.get("file", "")
        fn = t.get("function", "")
        if f and fn:
            target_pairs.add((f, fn))

    if not target_pairs:
        return reachable_ctx

    libs = reachable_ctx.get("libraries")
    if not isinstance(libs, list):
        return reachable_ctx

    filtered = []
    for entry in libs:
        if not isinstance(entry, dict):
            filtered.append(entry)
            continue
        sp = entry.get("source_path") or ""
        fn = entry.get("function") or ""
        if (sp, fn) in target_pairs:
            filtered.append(entry)

    if not filtered:
        return reachable_ctx

    _LLM_LOG.info(
        "[LLM targeted] Filtered libraries: %d/%d entries match %d target functions",
        len(filtered), len(libs), len(target_pairs),
    )
    return {**reachable_ctx, "libraries": filtered}


def _batch_targets(
    targets: list[Dict[str, Any]],
    max_branches_per_batch: int,
) -> list[list[Dict[str, Any]]]:
    """Split targets into batches, each with at most max_branches_per_batch
    total branches across all target functions in the batch."""
    batches: list[list[Dict[str, Any]]] = []
    current_batch: list[Dict[str, Any]] = []
    current_branches = 0

    for t in targets:
        if not isinstance(t, dict):
            continue
        branch_count = len(t.get("branches", []))
        if branch_count == 0:
            continue
        if current_batch and current_branches + branch_count > max_branches_per_batch:
            batches.append(current_batch)
            current_batch = [t]
            current_branches = branch_count
        else:
            current_batch.append(t)
            current_branches += branch_count

    if current_batch:
        batches.append(current_batch)

    return batches


def generate_targeted_additional_tests(
    lambda_path: str,
    existing_tests: List[Dict[str, Any]],
    requirements_path: Optional[str],
    previous_total_lines: int,
    previous_nonzero_files: int,
    best_total_lines: int,
    max_new_tests: int,
    approved_contract: Optional[Dict[str, Any]] = None,
    library_paths: Optional[List[str]] = None,
    branch_coverage_hint: Optional[Dict[str, Any]] = None,
    branch_summary: Optional[Dict[str, Any]] = None,
    *,
    target_dir: Optional[str] = None,
    round_idx: int = 0,
    previous_round_failure: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Generate targeted tests for uncovered branches, one batch at a time.

    Similar to generate_additional_tests but filters library context to only
    include functions relevant to the current batch of uncovered branch targets.
    """
    with open(lambda_path, "r", encoding="utf-8") as f:
        lambda_source = f.read()

    event_keys = _extract_event_key_strings(lambda_source)
    ast_summary = build_summary(lambda_path)
    reachable_ctx = _recursive_reachable_context(lambda_path, library_paths, target_dir)

    # Use the FULL (untrimmed) context for branch-target mapping so that all
    # library files with missing arcs can be mapped, not just the 6 entries
    # that survived prompt trimming.
    full_ctx = _full_reachable_context(lambda_path, library_paths, target_dir)

    # Get all missing branch targets
    full_target_missing_json = _target_missing_branches_json(
        branch_summary=branch_summary,
        reachable_ctx=full_ctx,
        round_idx=round_idx,
    )
    try:
        full_target_data = json.loads(full_target_missing_json)
    except (json.JSONDecodeError, TypeError):
        full_target_data = {}

    all_targets = full_target_data.get("targets", [])
    if not isinstance(all_targets, list) or not all_targets:
        _LLM_LOG.info("[LLM targeted] No uncovered branch targets, skipping targeted generation")
        return []

    batch_size = _env_int("AUTO_TRIMMER_TARGETED_BATCH_SIZE", 8)
    batches = _batch_targets(all_targets, batch_size)
    _LLM_LOG.info(
        "[LLM targeted] %d uncovered targets split into %d batches (batch_size=%d)",
        len(all_targets), len(batches), batch_size,
    )

    all_new_tests: List[Dict[str, Any]] = []
    bch = branch_coverage_hint if branch_coverage_hint is not None else {}
    branch_cov_json = json.dumps(bch, ensure_ascii=False)
    handler_excerpts_json, library_dynamic_sites_json, priority_dynamic_sites_json = _dynamic_sites_jsons(
        lambda_path,
        library_paths,
        phase="targeted_additional",
        branch_summary=branch_summary,
    )
    priority_dynamic_block = _priority_dynamic_sites_user_block(priority_dynamic_sites_json)
    business_source_context_json = json.dumps(reachable_ctx.get("business") or {}, ensure_ascii=False)

    for batch_idx, batch in enumerate(batches):
        # Build a focused target_missing_branches JSON for this batch
        batch_target_data = {
            "round": round_idx,
            "totals": full_target_data.get("totals", {}),
            "targets": batch,
            "unmapped": [],
            "priority": [],
            "meta": full_target_data.get("meta", {}),
        }
        batch_target_json = json.dumps(batch_target_data, ensure_ascii=False)

        # Filter library context to only functions in this batch
        filtered_ctx = _filter_libraries_for_targets(reachable_ctx, batch_target_json)
        library_function_source_context_json = json.dumps(
            filtered_ctx.get("libraries") or [], ensure_ascii=False
        )

        existing_tests_json = json.dumps(existing_tests + all_new_tests, ensure_ascii=False, indent=2)

        contract_block = ""
        if approved_contract is not None:
            contract_block = "\n\nAPPROVED test contract:\n```json\n" + json.dumps(approved_contract, ensure_ascii=False, indent=2) + "\n```\n"

        user_prompt = TARGETED_ADDITIONAL_PROMPT_TEMPLATE.format(
            target_missing_branches_json=batch_target_json,
            business_source_context_json=business_source_context_json,
            library_function_source_context_json=library_function_source_context_json,
            handler_excerpts_json=handler_excerpts_json,
            library_dynamic_sites_json=library_dynamic_sites_json,
            priority_dynamic_block=priority_dynamic_block,
            event_keys=event_keys,
            previous_total_lines=previous_total_lines,
            previous_nonzero_files=previous_nonzero_files,
            best_total_lines=best_total_lines,
            existing_tests_json=existing_tests_json,
            branch_coverage_hint=branch_cov_json,
            contract_block=contract_block,
        )

        messages = [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ]
        _save_llm_messages_json(
            target_dir=target_dir,
            round_idx=round_idx,
            phase=f"targeted_batch_{batch_idx}",
            messages=messages,
            model=None,
        )

        try:
            content = _call_openai_chat(messages, model=None)
        except Exception as e:
            _LLM_LOG.warning("[LLM targeted] Batch %d/%d failed: %s", batch_idx + 1, len(batches), e)
            continue

        parsed = _safe_extract_first_json_object(content)
        if not isinstance(parsed, dict):
            continue
        tests = parsed.get("tests", [])
        if not isinstance(tests, list):
            continue

        for t in tests[:max_new_tests]:
            if isinstance(t, dict) and "name" in t and "event" in t and "context" in t:
                all_new_tests.append(t)

        _LLM_LOG.info(
            "[LLM targeted] Batch %d/%d: generated %d tests for %d target functions",
            batch_idx + 1, len(batches), len(all_new_tests), len(batch),
        )

    if approved_contract is not None:
        _normalize_expect_failure_flags(all_new_tests, approved_contract)
        for line in repair_tests_path_field_values(all_new_tests, approved_contract):
            _LLM_LOG.info("[LLM tests] Targeted test path repair: %s", line)

    return all_new_tests


def generate_initial_tests(
    lambda_path: str,
    requirements_path: Optional[str],
    max_tests: int,
    library_paths: Optional[List[str]] = None,
    *,
    target_dir: Optional[str] = None,
    round_idx: int = 1,
    previous_round_failure: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    with open(lambda_path, "r", encoding="utf-8") as f:
        lambda_source = f.read()

    req_text = ""
    if requirements_path and os.path.isfile(requirements_path):
        with open(requirements_path, "r", encoding="utf-8") as f:
            req_text = f.read().strip()

    event_keys = _extract_event_key_strings(lambda_source)
    ast_summary = build_summary(lambda_path)
    branch_hints = ast_summary.get("branch_hints") or []
    branch_hints_json = _select_and_log_branch_hints(branch_hints, phase="initial")
    reachable_ctx = _recursive_reachable_context(lambda_path, library_paths, target_dir)
    business_source_context_json = json.dumps(reachable_ctx.get("business") or {}, ensure_ascii=False)
    library_function_source_context_json = json.dumps(reachable_ctx.get("libraries") or [], ensure_ascii=False)
    target_missing_branches_json = _target_missing_branches_json(
        branch_summary=None,
        reachable_ctx=reachable_ctx,
        round_idx=round_idx,
    )
    handler_excerpts_json, library_dynamic_sites_json, _priority_dummy = _dynamic_sites_jsons(
        lambda_path, library_paths, phase="initial", branch_summary=None
    )
    existing_tests_summary_json = _existing_tests_summary_json(target_dir)
    previous_round_failure_json = json.dumps(previous_round_failure or {}, ensure_ascii=False)
    recursive_extractor_meta_json = json.dumps(reachable_ctx.get("meta") or {}, ensure_ascii=False)

    user_prompt = INITIAL_PROMPT_TEMPLATE.format(
        event_keys=event_keys,
        branch_hints=branch_hints_json,
        business_source_context_json=business_source_context_json,
        library_function_source_context_json=library_function_source_context_json,

        handler_excerpts_json=handler_excerpts_json,

        library_dynamic_sites_json=library_dynamic_sites_json,
        requirements=req_text,
        existing_tests_summary_json=existing_tests_summary_json,
        previous_round_failure_json=previous_round_failure_json,
        recursive_extractor_meta_json=recursive_extractor_meta_json,
    )
    _maybe_save_prompt_inputs(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="initial",
        source_context_json=json.dumps(
            {
                "business": json.loads(business_source_context_json),
                "libraries_recursive": json.loads(library_function_source_context_json),
            },
            ensure_ascii=False,
        ),
        ast_branches_json="{}",
        target_missing_branches_json=target_missing_branches_json,

        recursive_extractor_meta_json=recursive_extractor_meta_json,
    )
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    _maybe_save_prompt(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="initial",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )
    _save_llm_messages_json(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="initial",
        messages=messages,
        model=None,
    )
    content = _call_openai_chat(messages, model=None)
    parsed = _safe_extract_first_json_object(content)
    tests = parsed.get("tests", [])
    if not isinstance(tests, list):
        raise ValueError("LLM output missing tests array")

    # Post-process: limit + basic shape checks
    out: List[Dict[str, Any]] = []
    for t in tests[:max_tests]:
        if not isinstance(t, dict):
            continue
        if "name" not in t or "event" not in t or "context" not in t:
            continue
        out.append(t)
    return out


def generate_tests_from_contract(
    lambda_path: str,
    approved_contract: Dict[str, Any],
    requirements_path: Optional[str],
    max_tests: int,
    library_paths: Optional[List[str]] = None,
    *,
    target_dir: Optional[str] = None,
    round_idx: int = 1,
    previous_round_failure: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    for line in repair_contract_path_semantics(approved_contract):
        _LLM_LOG.info("[LLM tests] Contract path repair: %s", line)

    with open(lambda_path, "r", encoding="utf-8") as f:
        lambda_source = f.read()

    req_text = ""
    if requirements_path and os.path.isfile(requirements_path):
        with open(requirements_path, "r", encoding="utf-8") as f:
            req_text = f.read().strip()

    contract_json = json.dumps(approved_contract, ensure_ascii=False, indent=2)
    reachable_ctx = _recursive_reachable_context(lambda_path, library_paths, target_dir)
    business_source_context_json = json.dumps(reachable_ctx.get("business") or {}, ensure_ascii=False)
    library_function_source_context_json = json.dumps(reachable_ctx.get("libraries") or [], ensure_ascii=False)
    ast_summary = build_summary(lambda_path)
    target_missing_branches_json = _target_missing_branches_json(
        branch_summary=None,
        reachable_ctx=reachable_ctx,
        round_idx=round_idx,
    )
    handler_excerpts_json, library_dynamic_sites_json, _priority_dummy = _dynamic_sites_jsons(
        lambda_path, library_paths, phase="contract_initial", branch_summary=None
    )
    existing_tests_summary_json = _existing_tests_summary_json(target_dir)
    previous_round_failure_json = json.dumps(previous_round_failure or {}, ensure_ascii=False)
    recursive_extractor_meta_json = json.dumps(reachable_ctx.get("meta") or {}, ensure_ascii=False)
    user_prompt = CONTRACT_TESTS_PROMPT_TEMPLATE.format(
        contract_json=contract_json,

        business_source_context_json=business_source_context_json,
        library_function_source_context_json=library_function_source_context_json,

        handler_excerpts_json=handler_excerpts_json,
        library_dynamic_sites_json=library_dynamic_sites_json,
        target_missing_branches_json=target_missing_branches_json,

        requirements=req_text or "(none)",
        existing_tests_summary_json=existing_tests_summary_json,
        previous_round_failure_json=previous_round_failure_json,
        recursive_extractor_meta_json=recursive_extractor_meta_json,
    )
    _maybe_save_prompt_inputs(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="contract_initial",
        source_context_json=json.dumps(
            {
                "business": json.loads(business_source_context_json),
                "libraries_recursive": json.loads(library_function_source_context_json),
            },
            ensure_ascii=False,
        ),
        ast_branches_json="{}",
        target_missing_branches_json=target_missing_branches_json,

        recursive_extractor_meta_json=recursive_extractor_meta_json,
    )
    messages = [
        {"role": "system", "content": CONTRACT_TESTS_SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    _maybe_save_prompt(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="contract_initial",
        system_prompt=CONTRACT_TESTS_SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )
    _save_llm_messages_json(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="contract_initial",
        messages=messages,
        model=None,
    )
    content = _call_openai_chat(messages, model=None)
    parsed = _safe_extract_first_json_object(content)
    tests = parsed.get("tests", [])
    if not isinstance(tests, list):
        raise ValueError("LLM output missing tests array")

    out: List[Dict[str, Any]] = []
    for t in tests[:max_tests]:
        if not isinstance(t, dict):
            continue
        if "name" not in t or "event" not in t or "context" not in t:
            continue
        out.append(t)
    _normalize_expect_failure_flags(out, approved_contract)
    for line in repair_tests_path_field_values(out, approved_contract):
        _LLM_LOG.info("[LLM tests] Test path repair: %s", line)
    return out


def generate_additional_tests(
    lambda_path: str,
    existing_tests: List[Dict[str, Any]],
    requirements_path: Optional[str],
    coverage_hint: Dict[str, Any],
    previous_total_lines: int,
    previous_nonzero_files: int,
    best_total_lines: int,
    max_new_tests: int,
    approved_contract: Optional[Dict[str, Any]] = None,
    library_paths: Optional[List[str]] = None,
    branch_coverage_hint: Optional[Dict[str, Any]] = None,
    branch_summary: Optional[Dict[str, Any]] = None,
    *,
    target_dir: Optional[str] = None,
    round_idx: int = 0,
    previous_round_failure: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    with open(lambda_path, "r", encoding="utf-8") as f:
        lambda_source = f.read()

    req_text = ""
    if requirements_path and os.path.isfile(requirements_path):
        with open(requirements_path, "r", encoding="utf-8") as f:
            req_text = f.read().strip()

    event_keys = _extract_event_key_strings(lambda_source)
    ast_summary = build_summary(lambda_path)
    branch_hints = ast_summary.get("branch_hints") or []
    reachable_ctx = _recursive_reachable_context(lambda_path, library_paths, target_dir)
    business_source_context_json = json.dumps(reachable_ctx.get("business") or {}, ensure_ascii=False)
    library_function_source_context_json = json.dumps(reachable_ctx.get("libraries") or [], ensure_ascii=False)
    handler_excerpts_json, library_dynamic_sites_json, priority_dynamic_sites_json = _dynamic_sites_jsons(
        lambda_path,
        library_paths,
        phase="additional",
        branch_summary=branch_summary,
    )
    target_missing_branches_json = _target_missing_branches_json(
        branch_summary=branch_summary,
        reachable_ctx=reachable_ctx,
        round_idx=round_idx,
    )
    bch = branch_coverage_hint if branch_coverage_hint is not None else {}
    branch_cov_json = json.dumps(bch, ensure_ascii=False)
    previous_round_failure_json = json.dumps(previous_round_failure or {}, ensure_ascii=False)
    recursive_extractor_meta_json = json.dumps(reachable_ctx.get("meta") or {}, ensure_ascii=False)

    existing_tests_json = json.dumps(existing_tests, ensure_ascii=False, indent=2)
    priority_dynamic_block = _priority_dynamic_sites_user_block(priority_dynamic_sites_json)
    user_prompt = ADDITIONAL_PROMPT_TEMPLATE.format(
        event_keys=event_keys,
        business_source_context_json=business_source_context_json,
        library_function_source_context_json=library_function_source_context_json,

        handler_excerpts_json=handler_excerpts_json,

        library_dynamic_sites_json=library_dynamic_sites_json,
        target_missing_branches_json=target_missing_branches_json,

        priority_dynamic_block=priority_dynamic_block,
        branch_coverage_hint=branch_cov_json,
        previous_total_lines=previous_total_lines,
        previous_nonzero_files=previous_nonzero_files,
        best_total_lines=best_total_lines,
        existing_tests_json=existing_tests_json,
        previous_round_failure_json=previous_round_failure_json,
        recursive_extractor_meta_json=recursive_extractor_meta_json,
    )
    _maybe_save_prompt_inputs(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="additional",
        source_context_json=json.dumps(
            {
                "business": json.loads(business_source_context_json),
                "libraries_recursive": json.loads(library_function_source_context_json),
            },
            ensure_ascii=False,
        ),
        ast_branches_json="{}",
        target_missing_branches_json=target_missing_branches_json,

        recursive_extractor_meta_json=recursive_extractor_meta_json,
    )
    if approved_contract is not None:
        user_prompt += ADDITIONAL_WITH_CONTRACT_BLOCK.format(
            contract_json=json.dumps(approved_contract, ensure_ascii=False, indent=2)
        )
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
    _maybe_save_prompt(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="additional",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )
    _save_llm_messages_json(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="additional",
        messages=messages,
        model=None,
    )
    content = _call_openai_chat(messages, model=None)
    parsed = _safe_extract_first_json_object(content)
    tests = parsed.get("tests", [])
    if not isinstance(tests, list):
        raise ValueError("LLM output missing tests array")

    out: List[Dict[str, Any]] = []
    for t in tests:
        if len(out) >= max_new_tests:
            break
        if not isinstance(t, dict):
            continue
        if "name" not in t or "event" not in t or "context" not in t:
            continue
        out.append(t)
    if approved_contract is not None:
        _normalize_expect_failure_flags(out, approved_contract)
        for line in repair_tests_path_field_values(out, approved_contract):
            _LLM_LOG.info("[LLM tests] Additional test path repair: %s", line)
    return out

