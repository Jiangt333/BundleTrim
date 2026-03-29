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

from contract_schema import repair_contract_path_semantics, repair_tests_path_field_values
from ast_event_summary import build_summary
from library_branch_hints import collect_library_branch_hints
from dynamic_invocation_site_extractor import extract_dynamic_invocation_sites
from reachable_library_extractor import extract_reachable_library_context_cached

_LLM_LOG = logging.getLogger("AutoTrimmer")

# HTTP status codes worth retrying (transient server / rate limit).
_RETRIABLE_HTTP_STATUS = frozenset({408, 429, 500, 502, 503, 504})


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


def _uncertainty_rank(u: str) -> int:
    u = (u or "").lower()
    if u == "low":
        return 0
    if u == "medium":
        return 1
    if u == "high":
        return 2
    return 3


def _priority_dynamic_sites_json(
    library_sites: List[Dict[str, Any]],
    branch_summary: Optional[Dict[str, Any]],
    phase: str,
    max_priority: int,
) -> str:
    if not branch_summary or not isinstance(branch_summary, dict):
        return json.dumps(library_sites[:max_priority], ensure_ascii=False)

    files = branch_summary.get("files") or {}
    if not isinstance(files, dict):
        return json.dumps(library_sites[:max_priority], ensure_ascii=False)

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
            missing_by_file[str(fpath)] = good

    priority: List[Dict[str, Any]] = []
    for s in library_sites:
        if len(priority) >= max_priority:
            break
        if not isinstance(s, dict):
            continue
        fp = str(s.get("file") or "")
        line = int(s.get("line") or 0)
        miss = missing_by_file.get(fp)
        if miss and line in miss:
            priority.append(s)

    if priority:
        _LLM_LOG.info(
            "[LLM tests] %s priority_dynamic_sites: matched=%d/%d (max=%d)",
            phase,
            len(priority),
            len(library_sites),
            max_priority,
        )
        return json.dumps(priority, ensure_ascii=False)

    # Fallback: low uncertainty first.
    ranked = sorted(library_sites, key=lambda x: _uncertainty_rank(str((x or {}).get("uncertainty_level") or "")))
    selected = ranked[:max_priority]
    _LLM_LOG.info(
        "[LLM tests] %s priority_dynamic_sites fallback by uncertainty: using=%d/%d (max=%d)",
        phase,
        len(selected),
        len(library_sites),
        max_priority,
    )
    return json.dumps(selected, ensure_ascii=False)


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


def _recursive_reachable_context(lambda_path: str, library_paths: Optional[List[str]], target_dir: Optional[str]) -> Dict[str, Any]:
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
        return extract_reachable_library_context_cached(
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


def _target_missing_branches_json(
    branch_summary: Optional[Dict[str, Any]],
    library_catalog: List[Dict[str, Any]],
) -> str:
    if not branch_summary or not isinstance(branch_summary, dict):
        return "[]"
    files = branch_summary.get("files") or {}
    if not isinstance(files, dict):
        return "[]"
    hints_by_file: Dict[str, List[Dict[str, Any]]] = {}
    for fn in library_catalog:
        if not isinstance(fn, dict):
            continue
        f = str(fn.get("file") or "")
        bh = fn.get("branch_hints") or []
        if f and isinstance(bh, list):
            hints_by_file.setdefault(f, []).extend([x for x in bh if isinstance(x, dict)])
    out: List[Dict[str, Any]] = []
    for fpath, info in files.items():
        if not isinstance(info, dict):
            continue
        mlines = info.get("missing_branch_lines") or []
        if not isinstance(mlines, list) or not mlines:
            continue
        line_set = set()
        for x in mlines:
            if isinstance(x, int):
                line_set.add(x)
        mapped = []
        for h in hints_by_file.get(str(fpath), []):
            line = int(h.get("line") or 0)
            if line in line_set:
                mapped.append(h)
        out.append(
            {
                "file": str(fpath),
                "missing_branch_lines": sorted(list(line_set)),
                "missing_arcs_sample": info.get("missing_arcs_sample") or [],
                "target_branch_conditions": mapped[:40],
            }
        )
    return json.dumps(out, ensure_ascii=False)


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
    return json.dumps(
        {
            "handler_dynamic_sites": hs if isinstance(hs, list) else [],
            "library_dynamic_sites": ls if isinstance(ls, list) else [],
            "missing_branches_view": tm if isinstance(tm, list) else [],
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
    dynamic_reflection_clues_json: str,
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
        payload = {
            "round": r,
            "phase": safe_phase,
            "source_context": json.loads(source_context_json or "[]"),
            "ast_branches": json.loads(ast_branches_json or "[]"),
            "target_missing_branches": json.loads(target_missing_branches_json or "[]"),
            "dynamic_reflection_clues": json.loads(dynamic_reflection_clues_json or "{}"),
            "recursive_extractor_meta": json.loads(recursive_extractor_meta_json or "{}"),
        }
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        _LLM_LOG.info("[LLM tests] prompt inputs saved: %s", out_path)
    except Exception as e:
        _LLM_LOG.warning("[LLM tests] failed to save prompt inputs: %s", e)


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
            with urllib.request.urlopen(req, timeout=timeout_s) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
            parsed = json.loads(raw)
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
Business + recursively reachable-library AST branches (function-scoped): {ast_branch_catalog_json}
Handler excerpts around dynamic/reflective invocation sites (heuristic, local excerpts): {handler_excerpts_json}
Library AST branch hints (from static call resolution into vendored deps; incomplete — no dynamic calls): {library_branch_hints}
Library dynamic invocation sites (heuristic; near-site excerpts): {library_dynamic_sites_json}
Use event field values to drive execution into these library branches when possible.

Dynamic site enumeration policy (MUST FOLLOW):
- For each dynamic/reflective site excerpt, if the exact runtime target is uncertain, you MUST conservatively enumerate multiple candidate tests.
- Base enumeration on `related_event_keys` / `candidate_targets` from the provided JSON.
- Prefer covering branches, not guessing exact function identity.

Current requirements (optional): {requirements}
Existing tests summary (from data.json): {existing_tests_summary_json}
Previous round failure info (if any): {previous_round_failure_json}
Recursive extractor meta: {recursive_extractor_meta_json}

Lambda source:
```python
{lambda_source}
```
"""

ADDITIONAL_PROMPT_TEMPLATE = """
You previously ran the trimmer with some tests, and it may not have achieved enough code coverage.

You are given:
- The lambda source code (same as before)
- Existing tests (current data.json)
- A coverage hint summary: files with low or zero coverage counts
- The goal: produce additional tests that achieve higher coverage than the previous tests.
- Treat the previous achieved coverage as the baseline; your new tests should aim to increase the coverage metric as much as possible.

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
AST branch hints in the handler (target these first): {branch_hints}
Business code source context (with line numbers): {business_source_context_json}
Recursively reachable library function source context (with line numbers): {library_function_source_context_json}
Business + recursively reachable-library AST branches (function-scoped): {ast_branch_catalog_json}
Library AST branch hints (static; may be incomplete): {library_branch_hints}
Runtime branch summary from last trim (library files only; set AUTO_TRIMMER_TRACE_BRANCH_COVERAGE=1 for detail): {branch_coverage_hint}
Target missing branches to cover this round (precise targets): {target_missing_branches_json}
Dynamic/reflection clues merged with missing branches view: {dynamic_reflection_clues_json}
Priority dynamic invocation sites near missing branches (best-effort; may be empty): {priority_dynamic_sites_json}
Dynamic site enumeration policy (MUST FOLLOW):
- For each dynamic/reflective site excerpt (even if runtime target is uncertain), you MUST conservatively enumerate multiple candidate tests.
- Base enumeration on `related_event_keys` / `candidate_targets` from the provided JSON.
- Prefer covering branches, not guessing exact function identity.
Previous coverage baseline:
- previous_total_lines={previous_total_lines}
- previous_nonzero_files={previous_nonzero_files}
Best coverage so far:
- best_total_lines={best_total_lines}

Coverage hint (best-effort, focus on lowest-covered files first): {coverage_hint}

Existing tests:
{existing_tests_json}
Existing tests summary (from data.json): {existing_tests_summary_json}
Previous round failure info: {previous_round_failure_json}
Recursive extractor meta: {recursive_extractor_meta_json}

Lambda source:
```python
{lambda_source}
```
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
- Prefer covering branches[].id / descriptions from the contract.
- Focus on branch-semantic coverage only; do NOT create stress/performance/extreme-size cases.
- Negative tests: set "expect_failure": true and still use only allowed @fixture values for path fields; omit a key only when testing missing-key (no literal paths).
- Only generate NEW tests, do not modify existing tests.
- Generated tests must be runnable/valid.
- If setup needs files/directories, create them.
- Unless exception-checking branches exist, avoid extra negative/stress tests that intentionally crash.

Library AST branch hints (static resolution into vendored libraries; incomplete): {library_branch_hints}
Business code source context (with line numbers): {business_source_context_json}
Recursively reachable library function source context (with line numbers): {library_function_source_context_json}
Business + recursively reachable-library AST branches (function-scoped): {ast_branch_catalog_json}

Handler excerpts around dynamic/reflective invocation sites (heuristic, local excerpts): {handler_excerpts_json}
Library dynamic invocation sites (heuristic; near-site excerpts): {library_dynamic_sites_json}
Target missing branches to cover this round (precise targets): {target_missing_branches_json}
Dynamic/reflection clues merged with missing branches view: {dynamic_reflection_clues_json}
Dynamic site enumeration policy (MUST FOLLOW):
- For each dynamic/reflective site excerpt, if the exact runtime target is uncertain, you MUST conservatively enumerate multiple candidate tests based on `related_event_keys` / `candidate_targets`.

Lambda source:
```python
{lambda_source}
```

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
    lib_hints_json = _library_branch_hints_json(lambda_path, library_paths or [], phase="initial")
    reachable_ctx = _recursive_reachable_context(lambda_path, library_paths, target_dir)
    library_catalog = [
        {
            "file": x.get("source_path"),
            "qualname": x.get("function"),
            "branch_hints": x.get("branch_hints", []),
        }
        for x in (reachable_ctx.get("libraries") or [])
        if isinstance(x, dict)
    ]
    business_source_context_json = json.dumps(reachable_ctx.get("business") or {}, ensure_ascii=False)
    library_function_source_context_json = json.dumps(reachable_ctx.get("libraries") or [], ensure_ascii=False)
    ast_branch_catalog_json = _ast_branch_catalog_json_from_reachable(branch_hints, reachable_ctx)
    target_missing_branches_json = "[]"
    handler_excerpts_json, library_dynamic_sites_json, _priority_dummy = _dynamic_sites_jsons(
        lambda_path, library_paths, phase="initial", branch_summary=None
    )
    dynamic_reflection_clues_json = _dynamic_clues_summary_json(
        handler_excerpts_json,
        library_dynamic_sites_json,
        target_missing_branches_json,
        extra_dynamic_calls_json=json.dumps(reachable_ctx.get("dynamic_calls") or [], ensure_ascii=False),
    )
    existing_tests_summary_json = _existing_tests_summary_json(target_dir)
    previous_round_failure_json = json.dumps(previous_round_failure or {}, ensure_ascii=False)
    recursive_extractor_meta_json = json.dumps(reachable_ctx.get("meta") or {}, ensure_ascii=False)

    user_prompt = INITIAL_PROMPT_TEMPLATE.format(
        event_keys=event_keys,
        branch_hints=branch_hints_json,
        business_source_context_json=business_source_context_json,
        library_function_source_context_json=library_function_source_context_json,
        ast_branch_catalog_json=ast_branch_catalog_json,
        handler_excerpts_json=handler_excerpts_json,
        library_branch_hints=lib_hints_json,
        library_dynamic_sites_json=library_dynamic_sites_json,
        requirements=req_text,
        existing_tests_summary_json=existing_tests_summary_json,
        previous_round_failure_json=previous_round_failure_json,
        recursive_extractor_meta_json=recursive_extractor_meta_json,
        lambda_source=lambda_source,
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
        ast_branches_json=ast_branch_catalog_json,
        target_missing_branches_json=target_missing_branches_json,
        dynamic_reflection_clues_json=dynamic_reflection_clues_json,
        recursive_extractor_meta_json=recursive_extractor_meta_json,
    )
    _maybe_save_prompt(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="initial",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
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
    lib_hints_json = _library_branch_hints_json(lambda_path, library_paths or [], phase="contract_initial")
    reachable_ctx = _recursive_reachable_context(lambda_path, library_paths, target_dir)
    library_catalog = [
        {
            "file": x.get("source_path"),
            "qualname": x.get("function"),
            "branch_hints": x.get("branch_hints", []),
        }
        for x in (reachable_ctx.get("libraries") or [])
        if isinstance(x, dict)
    ]
    business_source_context_json = json.dumps(reachable_ctx.get("business") or {}, ensure_ascii=False)
    library_function_source_context_json = json.dumps(reachable_ctx.get("libraries") or [], ensure_ascii=False)
    ast_summary = build_summary(lambda_path)
    ast_branch_catalog_json = _ast_branch_catalog_json_from_reachable(
        ast_summary.get("branch_hints") or [],
        reachable_ctx,
    )
    target_missing_branches_json = "[]"
    handler_excerpts_json, library_dynamic_sites_json, _priority_dummy = _dynamic_sites_jsons(
        lambda_path, library_paths, phase="contract_initial", branch_summary=None
    )
    dynamic_reflection_clues_json = _dynamic_clues_summary_json(
        handler_excerpts_json,
        library_dynamic_sites_json,
        target_missing_branches_json,
        extra_dynamic_calls_json=json.dumps(reachable_ctx.get("dynamic_calls") or [], ensure_ascii=False),
    )
    existing_tests_summary_json = _existing_tests_summary_json(target_dir)
    previous_round_failure_json = json.dumps(previous_round_failure or {}, ensure_ascii=False)
    recursive_extractor_meta_json = json.dumps(reachable_ctx.get("meta") or {}, ensure_ascii=False)
    user_prompt = CONTRACT_TESTS_PROMPT_TEMPLATE.format(
        contract_json=contract_json,
        library_branch_hints=lib_hints_json,
        business_source_context_json=business_source_context_json,
        library_function_source_context_json=library_function_source_context_json,
        ast_branch_catalog_json=ast_branch_catalog_json,
        handler_excerpts_json=handler_excerpts_json,
        library_dynamic_sites_json=library_dynamic_sites_json,
        target_missing_branches_json=target_missing_branches_json,
        dynamic_reflection_clues_json=dynamic_reflection_clues_json,
        lambda_source=lambda_source,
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
        ast_branches_json=ast_branch_catalog_json,
        target_missing_branches_json=target_missing_branches_json,
        dynamic_reflection_clues_json=dynamic_reflection_clues_json,
        recursive_extractor_meta_json=recursive_extractor_meta_json,
    )
    _maybe_save_prompt(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="contract_initial",
        system_prompt=CONTRACT_TESTS_SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )
    messages = [
        {"role": "system", "content": CONTRACT_TESTS_SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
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
    branch_hints_json = _select_and_log_branch_hints(branch_hints, phase="additional")
    lib_hints_json = _library_branch_hints_json(lambda_path, library_paths or [], phase="additional")
    reachable_ctx = _recursive_reachable_context(lambda_path, library_paths, target_dir)
    library_catalog = [
        {
            "file": x.get("source_path"),
            "qualname": x.get("function"),
            "branch_hints": x.get("branch_hints", []),
        }
        for x in (reachable_ctx.get("libraries") or [])
        if isinstance(x, dict)
    ]
    business_source_context_json = json.dumps(reachable_ctx.get("business") or {}, ensure_ascii=False)
    library_function_source_context_json = json.dumps(reachable_ctx.get("libraries") or [], ensure_ascii=False)
    ast_branch_catalog_json = _ast_branch_catalog_json_from_reachable(branch_hints, reachable_ctx)
    handler_excerpts_json, library_dynamic_sites_json, priority_dynamic_sites_json = _dynamic_sites_jsons(
        lambda_path,
        library_paths,
        phase="additional",
        branch_summary=branch_summary,
    )
    target_missing_branches_json = _target_missing_branches_json(branch_summary, library_catalog)
    dynamic_reflection_clues_json = _dynamic_clues_summary_json(
        handler_excerpts_json,
        library_dynamic_sites_json,
        target_missing_branches_json,
        extra_dynamic_calls_json=json.dumps(reachable_ctx.get("dynamic_calls") or [], ensure_ascii=False),
    )
    bch = branch_coverage_hint if branch_coverage_hint is not None else {}
    branch_cov_json = json.dumps(bch, ensure_ascii=False)
    existing_tests_summary_json = _existing_tests_summary_json(target_dir)
    previous_round_failure_json = json.dumps(previous_round_failure or {}, ensure_ascii=False)
    recursive_extractor_meta_json = json.dumps(reachable_ctx.get("meta") or {}, ensure_ascii=False)

    existing_tests_json = json.dumps(existing_tests, ensure_ascii=False, indent=2)
    user_prompt = ADDITIONAL_PROMPT_TEMPLATE.format(
        event_keys=event_keys,
        branch_hints=branch_hints_json,
        business_source_context_json=business_source_context_json,
        library_function_source_context_json=library_function_source_context_json,
        ast_branch_catalog_json=ast_branch_catalog_json,
        handler_excerpts_json=handler_excerpts_json,
        library_branch_hints=lib_hints_json,
        library_dynamic_sites_json=library_dynamic_sites_json,
        target_missing_branches_json=target_missing_branches_json,
        dynamic_reflection_clues_json=dynamic_reflection_clues_json,
        priority_dynamic_sites_json=priority_dynamic_sites_json,
        branch_coverage_hint=branch_cov_json,
        coverage_hint=coverage_hint,
        previous_total_lines=previous_total_lines,
        previous_nonzero_files=previous_nonzero_files,
        best_total_lines=best_total_lines,
        existing_tests_json=existing_tests_json,
        existing_tests_summary_json=existing_tests_summary_json,
        previous_round_failure_json=previous_round_failure_json,
        recursive_extractor_meta_json=recursive_extractor_meta_json,
        lambda_source=lambda_source,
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
        ast_branches_json=ast_branch_catalog_json,
        target_missing_branches_json=target_missing_branches_json,
        dynamic_reflection_clues_json=dynamic_reflection_clues_json,
        recursive_extractor_meta_json=recursive_extractor_meta_json,
    )
    if approved_contract is not None:
        user_prompt += ADDITIONAL_WITH_CONTRACT_BLOCK.format(
            contract_json=json.dumps(approved_contract, ensure_ascii=False, indent=2)
        )
    _maybe_save_prompt(
        target_dir=target_dir,
        round_idx=round_idx,
        phase="additional",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": user_prompt},
    ]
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

