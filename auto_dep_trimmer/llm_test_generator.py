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
from typing import Any, Dict, List, Optional, Tuple

from contract_schema import repair_contract_path_semantics, repair_tests_path_field_values
from ast_event_summary import build_summary
from library_branch_hints import collect_library_branch_hints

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

Heuristic detected event keys (may be incomplete): {event_keys}
AST branch hints in the handler (cover these conditions/branches first): {branch_hints}
Library AST branch hints (from static call resolution into vendored deps; incomplete — no dynamic calls): {library_branch_hints}
Use event field values to drive execution into these library branches when possible.

Current requirements (optional): {requirements}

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

Detected event keys (may be incomplete): {event_keys}
AST branch hints in the handler (target these first): {branch_hints}
Library AST branch hints (static; may be incomplete): {library_branch_hints}
Runtime branch summary from last trim (library files only; set AUTO_TRIMMER_TRACE_BRANCH_COVERAGE=1 for detail): {branch_coverage_hint}
Previous coverage baseline:
- previous_total_lines={previous_total_lines}
- previous_nonzero_files={previous_nonzero_files}
Best coverage so far:
- best_total_lines={best_total_lines}

Coverage hint (best-effort, focus on lowest-covered files first): {coverage_hint}

Existing tests:
{existing_tests_json}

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

Library AST branch hints (static resolution into vendored libraries; incomplete): {library_branch_hints}

Lambda source:
```python
{lambda_source}
```

Optional requirements:
```
{requirements}
```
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

    user_prompt = INITIAL_PROMPT_TEMPLATE.format(
        event_keys=event_keys,
        branch_hints=branch_hints_json,
        library_branch_hints=lib_hints_json,
        requirements=req_text,
        lambda_source=lambda_source,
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
    user_prompt = CONTRACT_TESTS_PROMPT_TEMPLATE.format(
        contract_json=contract_json,
        library_branch_hints=lib_hints_json,
        lambda_source=lambda_source,
        requirements=req_text or "(none)",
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
    bch = branch_coverage_hint if branch_coverage_hint is not None else {}
    branch_cov_json = json.dumps(bch, ensure_ascii=False)

    existing_tests_json = json.dumps(existing_tests, ensure_ascii=False, indent=2)
    user_prompt = ADDITIONAL_PROMPT_TEMPLATE.format(
        event_keys=event_keys,
        branch_hints=branch_hints_json,
        library_branch_hints=lib_hints_json,
        branch_coverage_hint=branch_cov_json,
        coverage_hint=coverage_hint,
        previous_total_lines=previous_total_lines,
        previous_nonzero_files=previous_nonzero_files,
        best_total_lines=best_total_lines,
        existing_tests_json=existing_tests_json,
        lambda_source=lambda_source,
    )
    if approved_contract is not None:
        user_prompt += ADDITIONAL_WITH_CONTRACT_BLOCK.format(
            contract_json=json.dumps(approved_contract, ensure_ascii=False, indent=2)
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

