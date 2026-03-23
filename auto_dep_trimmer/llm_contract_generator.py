"""
Stage 1: AST summary + LLM → autotrim_test_contract.json draft.
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any, Dict, Optional

from ast_event_summary import build_summary
from contract_schema import draft_contract_path, inject_static_grounding, validate_contract
from llm_test_generator import _call_openai_chat, _safe_extract_first_json_object, contract_phase_model

STAGE1_SYSTEM = (
    "You output exactly one JSON object: an autotrim test contract for AWS Lambda-style Python handlers. "
    "Required: schema_version=1, lambda_hint (handler string, event_top_level_keys array), "
    "branches (array of {{id, description, coverage_hint?}}), "
    "event_rules with required_keys (non-empty) and types object, "
    "fixtures object (fixture id → spec with kind directory_with_files | empty_directory | path_literal), "
    "path_fields array (event_key + allowed list of @fixture:id or literals), "
    "negative_tests array (can be empty; entries with expect_failure, event_template), "
    "fixtures_extra optional for path_literal e.g. nonexistent paths, "
    "extra_keys_allowed array (empty if none). "
    "You may include static_grounding as {{}}; the tool will merge AST fields. "
    "Never invent absolute filesystem paths in examples — use only @fixture:id for path-like keys listed in path_fields. "
    "If AST io_hints include filesystem_walk, define a directory_with_files fixture with at least one file. "
    "required_keys must be a subset of AST event_keys plus any keys you list in extra_keys_allowed. "
    "Output JSON only."
)

USER_TEMPLATE = """
AST static summary (authoritative for event keys; align required_keys and extra_keys_allowed):
```json
{ast_json}
```

Optional requirements.txt:
```
{requirements}
```

Full lambda.py:
```python
{lambda_source}
```
"""


def generate_contract_dict(
    lambda_path: str,
    requirements_path: Optional[str],
    logger: Optional[logging.Logger] = None,
) -> Dict[str, Any]:
    log = logger or logging.getLogger("AutoTrimmer")
    ast_summary = build_summary(lambda_path)
    with open(lambda_path, "r", encoding="utf-8") as f:
        lambda_source = f.read()
    req = ""
    if requirements_path and os.path.isfile(requirements_path):
        with open(requirements_path, "r", encoding="utf-8") as f:
            req = f.read().strip()
    ast_json = json.dumps(ast_summary, ensure_ascii=False, indent=2)
    user = USER_TEMPLATE.format(ast_json=ast_json, requirements=req or "(none)", lambda_source=lambda_source)
    model = contract_phase_model()
    messages = [
        {"role": "system", "content": STAGE1_SYSTEM},
        {"role": "user", "content": user},
    ]
    content = _call_openai_chat(messages, model=model)
    parsed = _safe_extract_first_json_object(content)
    if not isinstance(parsed, dict):
        raise ValueError("LLM contract output is not a JSON object")
    inject_static_grounding(parsed, ast_summary)
    ok, err = validate_contract(parsed, ast_summary)
    if not ok:
        log.warning("[LLM contract] First draft failed validation: %s — retrying once.", err)
        retry_user = (
            user
            + f"\n\nPrevious validation failed:\n{err}\n"
            + "Fix the entire contract JSON. Respond with the full contract object only."
        )
        messages2 = [
            {"role": "system", "content": STAGE1_SYSTEM},
            {"role": "user", "content": retry_user},
        ]
        content2 = _call_openai_chat(messages2, model=model)
        parsed = _safe_extract_first_json_object(content2)
        if not isinstance(parsed, dict):
            raise ValueError("LLM contract retry output is not a JSON object")
        inject_static_grounding(parsed, ast_summary)
        ok2, err2 = validate_contract(parsed, ast_summary)
        if not ok2:
            raise ValueError(f"Contract validation failed after retry: {err2}")
    return parsed


def write_draft_contract(target_dir: str, contract: Dict[str, Any]) -> str:
    path = draft_contract_path(target_dir)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(contract, f, ensure_ascii=False, indent=2)
    return path
