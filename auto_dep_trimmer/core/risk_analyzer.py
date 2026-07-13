from __future__ import annotations

import ast
import json
import logging
import os
import subprocess
import sys
import textwrap
from dataclasses import dataclass, field
from typing import Any


RISK_MODE_ENV = "AUTO_TRIMMER_RISK_MODE"
MAX_DEPTH_ENV = "AUTO_TRIMMER_RISK_MAX_DEPTH"
MAX_DEPTH_RATIO_ENV = "AUTO_TRIMMER_RISK_MAX_DEPTH_RATIO"
GLOBAL_THRESHOLD_ENV = "AUTO_TRIMMER_RISK_GLOBAL_THRESHOLD"
PROFILE_TIMEOUT_ENV = "AUTO_TRIMMER_RISK_PROFILE_TIMEOUT_SECONDS"


@dataclass
class ModuleRisk:
    module: str
    filepath: str
    score: int
    reasons: list[str] = field(default_factory=list)
    allow_method_dd: bool = False


@dataclass
class RiskProfile:
    mode: str
    global_score: int
    allow_aggressive: bool
    reasons: list[str]
    modules: dict[str, ModuleRisk]
    runtime_profile: dict[str, Any] = field(default_factory=dict)

    def allow_method_dd_for_file(self, filepath: str, path_to_module: dict[str, str] | None = None) -> bool:
        if self.mode == "safe":
            return False
        if self.mode == "aggressive":
            return True
        if not self.allow_aggressive:
            return False
        module = None
        if path_to_module:
            module = path_to_module.get(os.path.abspath(filepath))
        if not module:
            module = self._module_from_known_path(filepath)
        if not module:
            return False
        info = self.modules.get(module)
        return bool(info and info.allow_method_dd)

    def _module_from_known_path(self, filepath: str) -> str | None:
        ap = os.path.abspath(filepath)
        for module, info in self.modules.items():
            if os.path.abspath(info.filepath) == ap:
                return module
        return None

    def to_jsonable(self) -> dict[str, Any]:
        return {
            "mode": self.mode,
            "global_score": self.global_score,
            "allow_aggressive": self.allow_aggressive,
            "allow_fine_grained": self.allow_aggressive,
            "reasons": self.reasons,
            "runtime_profile": self.runtime_profile,
            "modules": {
                name: {
                    "filepath": m.filepath,
                    "score": m.score,
                    "reasons": m.reasons,
                    "allow_method_dd": m.allow_method_dd,
                }
                for name, m in sorted(self.modules.items())
            },
        }


class _StaticRiskVisitor(ast.NodeVisitor):
    DYNAMIC_CALLS = {"getattr", "setattr", "hasattr", "delattr", "eval", "exec", "__import__"}
    DYNAMIC_METHODS = {
        "__getattr__",
        "__getattribute__",
        "__setattr__",
        "__delattr__",
        "__call__",
        "__new__",
        "__init_subclass__",
        "__class_getitem__",
    }
    DISPATCH_PREFIXES = ("_eval_", "_dispatch", "_print_", "_parse_", "_handle_")

    def __init__(self) -> None:
        self.functions: list[str] = []
        self.classes = 0
        self.dunder_methods = 0
        self.dynamic_methods = 0
        self.dispatch_methods = 0
        self.dynamic_calls = 0
        self.importlib_calls = 0
        self.recursive_functions = 0
        self.max_class_bases = 0
        self._function_stack: list[str] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> Any:
        self.classes += 1
        self.max_class_bases = max(self.max_class_bases, len(node.bases))
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> Any:
        self._visit_function(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> Any:
        self._visit_function(node)

    def _visit_function(self, node: ast.AST) -> None:
        name = getattr(node, "name", "")
        self.functions.append(name)
        if name.startswith("__") and name.endswith("__"):
            self.dunder_methods += 1
        if name in self.DYNAMIC_METHODS:
            self.dynamic_methods += 1
        if name.startswith(self.DISPATCH_PREFIXES):
            self.dispatch_methods += 1
        self._function_stack.append(name)
        self.generic_visit(node)
        self._function_stack.pop()

    def visit_Call(self, node: ast.Call) -> Any:
        func_name = self._call_name(node.func)
        if func_name in self.DYNAMIC_CALLS:
            self.dynamic_calls += 1
        if func_name and (func_name.startswith("importlib.") or func_name == "import_module"):
            self.importlib_calls += 1
        if self._function_stack and func_name == self._function_stack[-1]:
            self.recursive_functions += 1
        self.generic_visit(node)

    def _call_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            base = self._call_name(node.value)
            return f"{base}.{node.attr}" if base else node.attr
        return ""

    def score(self) -> tuple[int, list[str]]:
        score = 0
        reasons = []

        def add(points: int, label: str, count: int = 1) -> None:
            nonlocal score
            if count <= 0:
                return
            score += points * count
            reasons.append(f"{label}={count}(+{points * count})")

        add(3, "recursive_functions", min(self.recursive_functions, 40))
        add(6, "dynamic_methods", self.dynamic_methods)
        add(3, "dispatch_methods", self.dispatch_methods)
        add(1, "dynamic_calls", min(self.dynamic_calls, 30))
        add(2, "importlib_calls", self.importlib_calls)
        add(1, "dunder_methods", min(self.dunder_methods, 10))
        if self.classes >= 20:
            add(8, "many_classes", 1)
        if len(self.functions) >= 100:
            add(8, "many_functions", 1)
        if self.max_class_bases >= 4:
            add(6, "wide_inheritance", 1)
        return score, reasons


def analyze_risk(
    library_paths: list[str],
    entry_script: str,
    symbol_graph: Any | None = None,
    logger: logging.Logger | None = None,
) -> RiskProfile:
    log = logger or logging.getLogger("AutoTrimmer")
    mode = (os.environ.get(RISK_MODE_ENV) or "auto").strip().lower()
    if mode not in {"auto", "safe", "aggressive"}:
        log.warning("[RiskAnalyzer] Unknown %s=%r; using auto", RISK_MODE_ENV, mode)
        mode = "auto"

    global_threshold = int((os.environ.get(GLOBAL_THRESHOLD_ENV) or "300").strip() or "300")
    modules = _analyze_static_modules(library_paths, symbol_graph)
    # Use the riskiest module as the global static signal. Summing every
    # module would classify large libraries as risky merely because they are
    # large, which is not what we want for pandas-like packages.
    global_score = max((m.score for m in modules.values()), default=0)
    top_reasons = _top_global_reasons(modules)

    runtime_profile = _profile_baseline(entry_script, library_paths, log)
    
    depth_limit = int((os.environ.get(MAX_DEPTH_ENV) or "700").strip() or "700")
    ratio_limit = float((os.environ.get(MAX_DEPTH_RATIO_ENV) or "0.70").strip() or "0.70")
    recursion_limit = int(runtime_profile.get("recursion_limit") or 1000)
    max_depth = int(runtime_profile.get("max_depth") or 0)

    reasons = list(top_reasons)
    runtime_risky = False
    if runtime_profile.get("failed"):
        runtime_risky = True
        reasons.append("baseline_profile_failed")
    if max_depth >= depth_limit:
        runtime_risky = True
        reasons.append(f"max_depth>={depth_limit}:{max_depth}")
    if recursion_limit and max_depth / recursion_limit >= ratio_limit:
        runtime_risky = True
        reasons.append(f"max_depth_ratio>={ratio_limit:.2f}:{max_depth}/{recursion_limit}")

    if mode == "safe":
        allow_aggressive = False
    elif mode == "aggressive":
        allow_aggressive = True
    else:
        allow_aggressive = global_score < global_threshold and not runtime_risky

    for m in modules.values():
        m.allow_method_dd = allow_aggressive

    profile = RiskProfile(
        mode=mode,
        global_score=global_score,
        allow_aggressive=allow_aggressive,
        reasons=reasons,
        modules=modules,
        runtime_profile=runtime_profile,
    )
    log.info(
        "[RiskAnalyzer] mode=%s allow_aggressive=%s global_score=%d threshold=%d "
        "max_depth=%s recursion_limit=%s",
        profile.mode,
        profile.allow_aggressive,
        profile.global_score,
        global_threshold,
        runtime_profile.get("max_depth", "n/a"),
        runtime_profile.get("recursion_limit", "n/a"),
    )
    for item in sorted(modules.values(), key=lambda x: x.score, reverse=True)[:12]:
        log.info(
            "[RiskAnalyzer] module=%s score=%d allow_method_dd=%s reasons=%s",
            item.module,
            item.score,
            item.allow_method_dd,
            ", ".join(item.reasons[:6]) or "none",
        )
    return profile


def _analyze_static_modules(library_paths: list[str], symbol_graph: Any | None) -> dict[str, ModuleRisk]:
    modules = {}
    if symbol_graph is not None:
        items = [
            (name, info.filepath)
            for name, info in getattr(symbol_graph, "module_infos", {}).items()
            if getattr(info, "filepath", "").endswith(".py")
        ]
    else:
        items = []
        for library_path in library_paths:
            library_path = os.path.abspath(library_path)
            library_name = os.path.basename(library_path.rstrip(os.sep))
            for root, dirs, files in os.walk(library_path):
                dirs.sort()
                for filename in sorted(files):
                    if not filename.endswith(".py"):
                        continue
                    path = os.path.join(root, filename)
                    rel = os.path.relpath(path, library_path)[:-3]
                    parts = [p for p in rel.split(os.sep) if p != "__init__"]
                    module = library_name if not parts else ".".join([library_name] + parts)
                    items.append((module, path))

    for module, filepath in sorted(items):
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                tree = ast.parse(f.read(), filename=filepath)
        except Exception:
            modules[module] = ModuleRisk(module, filepath, 20, ["parse_failed"])
            continue
        visitor = _StaticRiskVisitor()
        try:
            visitor.visit(tree)
        except RecursionError:
            modules[module] = ModuleRisk(module, filepath, 999, ["ast_visit_recursion_error"])
            continue
        score, reasons = visitor.score()
        modules[module] = ModuleRisk(module, filepath, score, reasons)
    return modules


def _top_global_reasons(modules: dict[str, ModuleRisk], limit: int = 8) -> list[str]:
    result = []
    for m in sorted(modules.values(), key=lambda x: x.score, reverse=True)[:limit]:
        if m.score <= 0:
            continue
        result.append(f"{m.module}:{m.score}")
    return result


def _profile_baseline(entry_script: str, library_paths: list[str], logger: logging.Logger) -> dict[str, Any]:
    timeout_s = int((os.environ.get(PROFILE_TIMEOUT_ENV) or "180").strip() or "180")
    roots = [os.path.abspath(p) for p in library_paths]
    code = textwrap.dedent(
        """
        import json, os, runpy, sys
        entry = sys.argv[1]
        roots = json.loads(sys.argv[2])
        depth = 0
        max_depth = 0
        calls = 0
        module_calls = {}

        def profiler(frame, event, arg):
            global depth, max_depth, calls
            if event == "call":
                depth += 1
                calls += 1
                if depth > max_depth:
                    max_depth = depth
                filename = os.path.abspath(frame.f_code.co_filename)
                for root in roots:
                    if filename.startswith(root):
                        rel = os.path.relpath(filename, root)
                        module_calls[rel] = module_calls.get(rel, 0) + 1
                        break
            elif event == "return":
                depth = max(0, depth - 1)

        failed = False
        error = ""
        try:
            sys.setprofile(profiler)
            runpy.run_path(entry, run_name="__main__")
        except SystemExit as exc:
            code = exc.code
            if code not in (None, 0):
                failed = True
                error = type(exc).__name__ + ": " + str(exc)[:300]
        except BaseException as exc:
            failed = True
            error = type(exc).__name__ + ": " + str(exc)[:300]
        finally:
            sys.setprofile(None)
        payload = {
            "failed": failed,
            "error": error,
            "max_depth": max_depth,
            "calls": calls,
            "recursion_limit": sys.getrecursionlimit(),
            "top_module_calls": sorted(module_calls.items(), key=lambda x: x[1], reverse=True)[:30],
        }
        print("[AUTO_TRIM][RISK_PROFILE] " + json.dumps(payload, sort_keys=True), file=sys.stderr)
        sys.exit(1 if failed else 0)
        """
    )
    try:
        ret = subprocess.run(
            [sys.executable, "-c", code, entry_script, json.dumps(roots)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=timeout_s,
            cwd=os.path.dirname(entry_script),
            env={**os.environ, "PYTHONHASHSEED": "0"},
        )
    except subprocess.TimeoutExpired:
        return {"failed": True, "error": "profile_timeout", "max_depth": 0}

    combined = (ret.stderr or b"").decode("utf-8", errors="replace") + "\n" + (
        ret.stdout or b""
    ).decode("utf-8", errors="replace")
    marker = "[AUTO_TRIM][RISK_PROFILE] "
    for line in combined.splitlines():
        if marker in line:
            try:
                payload = json.loads(line.split(marker, 1)[1])
                if payload.get("failed"):
                    logger.warning("[RiskAnalyzer] baseline profile failed: %s", payload.get("error"))
                return payload
            except json.JSONDecodeError:
                break
    return {"failed": True, "error": "profile_marker_missing", "max_depth": 0}
