import argparse
import ast
import importlib.util
import json
import os
import sys
from typing import Any, Dict, List, Optional, Set, Tuple

from ast_event_summary import collect_branch_hints_from_stmts


def _numbered_text_from_lines(lines: List[str], start_line: int = 1) -> str:
    out: List[str] = []
    ln = max(1, int(start_line))
    for line in lines:
        out.append(f"{ln}  {line}")
        ln += 1
    return "\n".join(out)


def _numbered_full_file(path: str) -> str:
    with open(path, "r", encoding="utf-8") as f:
        lines = f.read().splitlines()
    return _numbered_text_from_lines(lines, 1)


def _module_name_from_root(root: str) -> str:
    base = os.path.basename(root.rstrip(os.sep))
    if base.endswith(".py"):
        return os.path.splitext(base)[0]
    return base


def _is_under(path: str, roots: List[str]) -> bool:
    ap = os.path.abspath(path)
    for r in roots:
        rr = os.path.abspath(r)
        if ap == rr or ap.startswith(rr + os.sep):
            return True
    return False


def _discover_library_paths(target_dir: str) -> List[str]:
    target_dir = os.path.abspath(target_dir)
    roots: Set[str] = set()
    # Prefer dist-info RECORDs.
    for name in os.listdir(target_dir):
        if not name.endswith(".dist-info"):
            continue
        record = os.path.join(target_dir, name, "RECORD")
        if not os.path.isfile(record):
            continue
        try:
            with open(record, "r", encoding="utf-8") as f:
                for raw in f:
                    row = raw.strip()
                    if not row:
                        continue
                    rel = row.split(",", 1)[0].strip().replace("\\", "/")
                    top = rel.split("/", 1)[0]
                    if not top or top.endswith(".dist-info") or top.endswith(".egg-info"):
                        continue
                    full = os.path.join(target_dir, top)
                    if os.path.isdir(full):
                        roots.add(os.path.abspath(full))
                    elif top.endswith(".py") and os.path.isfile(full):
                        roots.add(os.path.abspath(full))
        except OSError:
            continue
    if roots:
        return sorted(roots)
    # Fallback: top-level packages/modules in target dir.
    for name in os.listdir(target_dir):
        if name.startswith("."):
            continue
        if name in {"__pycache__", "log", "tmp"}:
            continue
        full = os.path.join(target_dir, name)
        if os.path.isdir(full) and os.path.isfile(os.path.join(full, "__init__.py")):
            roots.add(os.path.abspath(full))
        elif os.path.isfile(full) and full.endswith(".py") and name != "lambda.py":
            roots.add(os.path.abspath(full))
    return sorted(roots)


def _resolve_relative_module(module_name: str, level: int, module: str, is_package: bool) -> str:
    parts = [p for p in module_name.split(".") if p]
    base_parts = parts[:] if is_package else parts[:-1]
    pop = max(0, level - 1)
    if pop >= len(base_parts):
        kept: List[str] = []
    else:
        kept = base_parts[: len(base_parts) - pop]
    if module:
        kept.append(module)
    return ".".join(kept).strip(".")


def _build_import_maps(
    tree: ast.Module, module_name: str = "", is_package: bool = False
) -> Tuple[Dict[str, str], Dict[str, Tuple[str, str]]]:
    alias_to_module: Dict[str, str] = {}
    alias_to_symbol: Dict[str, Tuple[str, str]] = {}
    for node in tree.body:
        if isinstance(node, ast.Import):
            for a in node.names:
                local = a.asname or a.name.split(".")[0]
                alias_to_module[local] = a.name
        elif isinstance(node, ast.ImportFrom):
            mod = node.module or ""
            if node.level and node.level > 0:
                mod = _resolve_relative_module(module_name, int(node.level), mod, is_package)
            if not mod:
                continue
            for a in node.names:
                if a.name == "*":
                    continue
                local = a.asname or a.name
                alias_to_symbol[local] = (mod, a.name)
    return alias_to_module, alias_to_symbol


def _extract_local_defs(tree: ast.Module) -> Set[str]:
    out: Set[str] = set()
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            out.add(n.name)
    return out


def _attr_chain(node: ast.Attribute) -> Tuple[Optional[str], List[str]]:
    attrs: List[str] = [node.attr]
    cur: ast.AST = node.value
    while isinstance(cur, ast.Attribute):
        attrs.append(cur.attr)
        cur = cur.value
    attrs.reverse()
    if isinstance(cur, ast.Name):
        return cur.id, attrs
    return None, attrs


def _dynamic_note(node: ast.Call) -> Optional[str]:
    f = node.func
    if isinstance(f, ast.Name) and f.id in {"getattr", "eval", "exec", "__import__", "locals", "globals"}:
        return f"dynamic call via {f.id}"
    if isinstance(f, ast.Call):
        if isinstance(f.func, ast.Name) and f.func.id == "getattr":
            return "dynamic call via getattr"
        return "dynamic call via computed callable"
    if not isinstance(f, (ast.Name, ast.Attribute)):
        return "dynamic call via complex expression"
    return None


def _resolve_call_target(
    call_node: ast.Call,
    alias_to_module: Dict[str, str],
    alias_to_symbol: Dict[str, Tuple[str, str]],
    local_defs: Set[str],
) -> Optional[Tuple[str, str]]:
    f = call_node.func
    if isinstance(f, ast.Name):
        nm = f.id
        if nm in local_defs:
            return None
        if nm in alias_to_symbol:
            mod, sym = alias_to_symbol[nm]
            return mod, sym
        if nm in alias_to_module:
            return alias_to_module[nm], ""
        return None
    if isinstance(f, ast.Attribute):
        base, attrs = _attr_chain(f)
        if not base:
            return None
        if base in alias_to_module:
            mod = alias_to_module[base]
            sym = ".".join(attrs)
            return mod, sym
        if base in alias_to_symbol:
            mod, sym0 = alias_to_symbol[base]
            sym = ".".join([sym0] + attrs)
            return mod, sym
    return None


def _module_path_from_library_roots(module_name: str, library_paths: List[str]) -> Optional[str]:
    for root in library_paths:
        rbase = _module_name_from_root(root)
        if module_name != rbase and not module_name.startswith(rbase + "."):
            continue
        rem = module_name[len(rbase) :].lstrip(".")
        if os.path.isfile(root):
            if module_name == rbase:
                return os.path.abspath(root)
            continue
        if not rem:
            p = os.path.join(root, "__init__.py")
            if os.path.isfile(p):
                return os.path.abspath(p)
            continue
        rel = rem.replace(".", os.sep)
        p1 = os.path.join(root, rel + ".py")
        if os.path.isfile(p1):
            return os.path.abspath(p1)
        p2 = os.path.join(root, rel, "__init__.py")
        if os.path.isfile(p2):
            return os.path.abspath(p2)
    return None


def _find_module_source_path(
    module_name: str,
    project_root: str,
    library_paths: List[str],
    include_stdlib: bool,
    exclude_modules: Set[str],
) -> Tuple[Optional[str], Optional[str]]:
    if not module_name:
        return None, "empty module name"
    top = module_name.split(".", 1)[0]
    if top in exclude_modules or module_name in exclude_modules:
        return None, "excluded module"

    by_root = _module_path_from_library_roots(module_name, library_paths)
    if by_root:
        return by_root, None

    try:
        spec = importlib.util.find_spec(module_name)
    except Exception:
        spec = None
    if spec is None:
        return None, "module spec not found"
    origin = spec.origin
    if not origin:
        return None, "no source file"
    if origin in {"built-in", "frozen"}:
        return None, "built-in module, no source code available"
    if not origin.endswith(".py"):
        return None, "non-Python module (native extension or compiled)"
    ap = os.path.abspath(origin)
    if not include_stdlib:
        proj = os.path.abspath(project_root)
        if not (ap.startswith(proj + os.sep) or _is_under(ap, library_paths)):
            return None, "stdlib excluded by include_stdlib=false"
    return ap, None


def _read_and_parse(path: str) -> Tuple[Optional[str], Optional[ast.Module], Optional[str]]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            src = f.read()
    except OSError as e:
        return None, None, f"read error: {e}"
    try:
        tree = ast.parse(src, filename=path)
    except SyntaxError as e:
        return src, None, f"ast parse error: {e}"
    return src, tree, None


def _find_qual_in_module(
    tree: ast.Module,
    qualname: str,
) -> Optional[ast.AST]:
    if not qualname:
        return None
    parts = [p for p in qualname.split(".") if p]
    if not parts:
        return None
    if len(parts) == 1:
        for n in tree.body:
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == parts[0]:
                return n
        return None
    # First try Class.method shape.
    if len(parts) == 2:
        cls, meth = parts
        for n in tree.body:
            if isinstance(n, ast.ClassDef) and n.name == cls:
                for b in n.body:
                    if isinstance(b, (ast.FunctionDef, ast.AsyncFunctionDef)) and b.name == meth:
                        return b
    # Fallback: last segment as top-level function.
    last = parts[-1]
    for n in tree.body:
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == last:
            return n
    return None


def _resolve_reexport_target(
    tree: ast.Module, module_name: str, qualname: str, is_package: bool
) -> Optional[Tuple[str, str]]:
    if "." in qualname:
        return None
    for n in tree.body:
        if not isinstance(n, ast.ImportFrom):
            continue
        for a in n.names:
            local = a.asname or a.name
            if local != qualname:
                continue
            mod = n.module or ""
            # Handle relative imports.
            if n.level and n.level > 0:
                mod = _resolve_relative_module(module_name, int(n.level), mod, is_package)
            return mod, a.name
    return None


def _candidate_module_qual_pairs(module_name: str, symbol: str) -> List[Tuple[str, str]]:
    if not symbol:
        return []
    parts = [p for p in symbol.split(".") if p]
    out: List[Tuple[str, str]] = []
    for i in range(len(parts), -1, -1):
        mod = module_name + ("." + ".".join(parts[:i]) if i > 0 else "")
        qual = ".".join(parts[i:])
        if qual:
            out.append((mod, qual))
    # direct fallback
    out.append((module_name, parts[-1]))
    seen: Set[Tuple[str, str]] = set()
    uniq: List[Tuple[str, str]] = []
    for x in out:
        if x in seen:
            continue
        seen.add(x)
        uniq.append(x)
    return uniq


def _extract_calls_and_dynamic(
    source: str,
    tree: ast.Module,
    body_owner: ast.AST,
    module_name: str = "",
    is_package: bool = False,
) -> Tuple[List[Tuple[str, str]], List[Dict[str, Any]]]:
    alias_to_module, alias_to_symbol = _build_import_maps(
        tree, module_name=module_name, is_package=is_package
    )
    local_defs = _extract_local_defs(tree)
    static_calls: List[Tuple[str, str]] = []
    dynamic_calls: List[Dict[str, Any]] = []

    class V(ast.NodeVisitor):
        def visit_Call(self, node: ast.Call) -> Any:
            note = _dynamic_note(node)
            seg = ast.get_source_segment(source, node) or ""
            if note:
                dynamic_calls.append(
                    {
                        "file": "",
                        "line": int(getattr(node, "lineno", 0) or 0),
                        "column": int(getattr(node, "col_offset", 0) or 0),
                        "expression": seg.strip().replace("\n", " "),
                        "note": note,
                    }
                )
            t = _resolve_call_target(node, alias_to_module, alias_to_symbol, local_defs)
            if t:
                static_calls.append(t)
            self.generic_visit(node)

    if isinstance(body_owner, ast.Module):
        V().visit(body_owner)
    else:
        # Analyze function/method body only.
        stmts = getattr(body_owner, "body", [])
        V().visit(ast.Module(body=stmts, type_ignores=[]))  # type: ignore[arg-type]
    return static_calls, dynamic_calls


def _extract_numbered_function_code(source: str, fn_node: ast.AST) -> Tuple[int, int, str]:
    s = int(getattr(fn_node, "lineno", 0) or 0)
    e = int(getattr(fn_node, "end_lineno", 0) or s)
    lines = source.splitlines()
    block = lines[max(0, s - 1) : max(0, e)]
    return s, e, _numbered_text_from_lines(block, s)


def extract_reachable_library_context(
    *,
    project_root: str,
    business_file: str,
    max_depth: Optional[int] = 10,
    exclude_modules: Optional[List[str]] = None,
    include_stdlib: bool = False,
    library_paths: Optional[List[str]] = None,
) -> Dict[str, Any]:
    project_root = os.path.abspath(project_root)
    business_file = os.path.abspath(business_file)
    exclude_set = set(exclude_modules or [])
    lib_paths = [os.path.abspath(p) for p in (library_paths or _discover_library_paths(project_root))]
    errors: List[str] = []

    src0, tree0, err0 = _read_and_parse(business_file)
    if err0 or src0 is None or tree0 is None:
        return {
            "business": {"file_path": business_file, "numbered_code": ""},
            "libraries": [],
            "dynamic_calls": [],
            "errors": [f"business parse failed: {err0 or 'unknown'}"],
        }

    static0, dynamic0 = _extract_calls_and_dynamic(
        src0, tree0, tree0, module_name=_module_name_from_root(business_file), is_package=False
    )
    for d in dynamic0:
        d["file"] = business_file

    out_libs: List[Dict[str, Any]] = []
    out_dynamic: List[Dict[str, Any]] = list(dynamic0)
    visited: Set[Tuple[str, str]] = set()
    # queue items: (module_name, symbol, depth, caller)
    queue: List[Tuple[str, str, int, str]] = []
    for mod, sym in static0:
        if not mod:
            continue
        queue.append((mod, sym, 1, "business"))

    max_nodes = int(os.environ.get("AUTO_TRIMMER_REACHABLE_MAX_NODES", "400") or "400")
    nodes = 0
    while queue and nodes < max_nodes:
        mod, sym, depth, caller = queue.pop(0)
        if max_depth is not None and depth > int(max_depth):
            continue
        top = mod.split(".", 1)[0]
        if top in exclude_set or mod in exclude_set:
            continue

        candidates = _candidate_module_qual_pairs(mod, sym) if sym else [(mod, "")]
        resolved = False
        for cand_mod, cand_qual in candidates:
            key = (cand_mod, cand_qual)
            if key in visited:
                resolved = True
                break
            if not cand_qual:
                continue
            mpath, reason = _find_module_source_path(
                cand_mod, project_root, lib_paths, include_stdlib, exclude_set
            )
            if not mpath:
                out_libs.append(
                    {
                        "module": cand_mod,
                        "function": cand_qual,
                        "source_path": None,
                        "depth": depth,
                        "unavailable_reason": reason or "source unavailable",
                        "children_calls": [],
                    }
                )
                visited.add(key)
                resolved = True
                break

            srcm, treem, errm = _read_and_parse(mpath)
            if errm or srcm is None or treem is None:
                out_libs.append(
                    {
                        "module": cand_mod,
                        "function": cand_qual,
                        "source_path": mpath,
                        "depth": depth,
                        "unavailable_reason": errm or "parse failed",
                        "children_calls": [],
                    }
                )
                visited.add(key)
                resolved = True
                break

            is_pkg_mod = os.path.basename(mpath) == "__init__.py"
            fn = _find_qual_in_module(treem, cand_qual)
            if fn is None:
                rex = _resolve_reexport_target(treem, cand_mod, cand_qual, is_package=is_pkg_mod)
                if rex:
                    queue.append((rex[0], rex[1], depth, caller))
                    visited.add(key)
                    resolved = True
                    break
                continue

            start_line, end_line, numbered = _extract_numbered_function_code(srcm, fn)
            raw_hints = collect_branch_hints_from_stmts(srcm, getattr(fn, "body", []))
            branch_hints = [
                {
                    "kind": h.get("kind"),
                    "line": int(h.get("line") or 0),
                    "condition_snippet": str(h.get("snippet") or ""),
                    "file": mpath,
                    "qualname": cand_qual,
                }
                for h in raw_hints
                if isinstance(h, dict)
            ]

            static_inner, dynamic_inner = _extract_calls_and_dynamic(
                srcm, treem, fn, module_name=cand_mod, is_package=is_pkg_mod
            )
            for d in dynamic_inner:
                d["file"] = mpath
            out_dynamic.extend(dynamic_inner)

            children: List[str] = []
            for cm, cs in static_inner:
                if not cm:
                    continue
                label = cm + ("." + cs if cs else "")
                children.append(label)
                queue.append((cm, cs, depth + 1, cand_mod + ":" + cand_qual))

            out_libs.append(
                {
                    "module": cand_mod,
                    "function": cand_qual,
                    "source_path": mpath,
                    "depth": depth,
                    "start_line": start_line,
                    "end_line": end_line,
                    "numbered_code": numbered,
                    "children_calls": sorted(list(set(children))),
                    "branch_hints": branch_hints,
                    "called_from": caller,
                }
            )
            visited.add(key)
            resolved = True
            nodes += 1
            break

        if not resolved and sym:
            errors.append(f"unresolved target: {mod}.{sym}")

    if nodes >= max_nodes:
        errors.append(f"max nodes reached: {max_nodes}")

    return {
        "business": {
            "file_path": business_file,
            "numbered_code": _numbered_full_file(business_file),
        },
        "libraries": out_libs,
        "dynamic_calls": out_dynamic,
        "errors": errors,
        "meta": {
            "project_root": project_root,
            "max_depth": max_depth,
            "include_stdlib": include_stdlib,
            "exclude_modules": sorted(list(exclude_set)),
            "library_paths": lib_paths,
        },
    }


def _parse_args(argv: List[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="Recursive reachable library extractor for lambda.py")
    p.add_argument("--target-dir", required=True, help="Project root containing lambda.py")
    p.add_argument("--business-file", default="", help="Optional business file path; defaults to <target-dir>/lambda.py")
    p.add_argument("--max-depth", type=int, default=10, help="Max recursive depth; <=0 means unlimited")
    p.add_argument("--exclude-modules", nargs="*", default=["builtins", "sys"], help="Modules to exclude")
    p.add_argument("--include-stdlib", action="store_true", help="Include stdlib source when available")
    p.add_argument("--output", default="", help="Output JSON path")
    return p.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    ns = _parse_args(argv or sys.argv[1:])
    target_dir = os.path.abspath(ns.target_dir)
    business_file = os.path.abspath(ns.business_file) if ns.business_file else os.path.join(target_dir, "lambda.py")
    if not os.path.isfile(business_file):
        print(f"business file not found: {business_file}", file=sys.stderr)
        return 2
    max_depth = None if int(ns.max_depth) <= 0 else int(ns.max_depth)
    payload = extract_reachable_library_context(
        project_root=target_dir,
        business_file=business_file,
        max_depth=max_depth,
        exclude_modules=list(ns.exclude_modules or []),
        include_stdlib=bool(ns.include_stdlib),
    )
    out_path = ns.output.strip() if isinstance(ns.output, str) else ""
    if not out_path:
        out_path = os.path.join(target_dir, "reachable_library_context.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    print(out_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

