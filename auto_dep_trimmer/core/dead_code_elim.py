"""
Function-local dead code elimination (DCE), run after HDD.

Conservative AST transforms: unreachable linear stmts, constant If/While/For,
assert True, redundant pure assigns, useless literal Expr.
Does not run oracle — only removes patterns that are semantically safe when
side-effect-free by construction.
"""

from __future__ import annotations

import ast
import logging
import os
from typing import Any, List, Set, Tuple, Union

_LOG = logging.getLogger("AutoTrimmer")

_MISSING = object()


def _ensure_nonempty_body(stmts: List[ast.stmt]) -> List[ast.stmt]:
    """Python grammar requires non-empty bodies for defs/classes/compound stmts."""
    return stmts if stmts else [ast.Pass()]


def _env_skip_dce() -> bool:
    return os.environ.get("AUTO_TRIMMER_SKIP_DCE", "").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


def _static_truthy(node: ast.AST) -> Any:
    """Return True / False / _MISSING for compile-time truth tests."""
    if isinstance(node, ast.Constant):
        try:
            return bool(node.value)
        except Exception:
            return _MISSING
    if isinstance(node, ast.Tuple):
        return bool(node.elts)
    if isinstance(node, ast.List):
        return bool(node.elts)
    if isinstance(node, ast.Set):
        return bool(node.elts)
    if isinstance(node, ast.Dict):
        return bool(node.keys)
    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.Not):
            v = _static_truthy(node.operand)
            if v is _MISSING:
                return _MISSING
            return not v
        if isinstance(node.op, ast.UAdd):
            v = _const_num(node.operand)
            if v is _MISSING:
                return _MISSING
            return bool(+v)
        if isinstance(node.op, ast.USub):
            v = _const_num(node.operand)
            if v is _MISSING:
                return _MISSING
            return bool(-v)
    if isinstance(node, ast.BoolOp):
        if isinstance(node.op, ast.And):
            for v in node.values:
                t = _static_truthy(v)
                if t is _MISSING:
                    return _MISSING
                if not t:
                    return False
            return True
        if isinstance(node.op, ast.Or):
            for v in node.values:
                t = _static_truthy(v)
                if t is _MISSING:
                    return _MISSING
                if t:
                    return True
            return False
    if isinstance(node, ast.Compare):
        if not _compare_chain_is_static(node):
            return _MISSING
        return _eval_compare_chain(node)
    return _MISSING


def _const_num(node: ast.AST) -> Any:
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        v = _const_num(node.operand)
        if v is _MISSING:
            return _MISSING
        return -v
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.UAdd):
        return _const_num(node.operand)
    return _MISSING


def _compare_chain_is_static(node: ast.Compare) -> bool:
    left = node.left
    for op, comp in zip(node.ops, node.comparators):
        if isinstance(op, (ast.Is, ast.IsNot, ast.Eq, ast.NotEq)):
            if not (isinstance(left, ast.Constant) and isinstance(comp, ast.Constant)):
                return False
        elif isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)):
            a = _const_num(left)
            b = _const_num(comp)
            if a is _MISSING or b is _MISSING:
                return False
        else:
            return False
        left = comp
    return True


def _eval_compare_chain(node: ast.Compare) -> Any:
    left = node.left
    for op, comp in zip(node.ops, node.comparators):
        if isinstance(op, ast.Eq):
            if left.value != comp.value:
                return False
        elif isinstance(op, ast.NotEq):
            if left.value == comp.value:
                return False
        elif isinstance(op, ast.Is):
            if left.value is not comp.value:
                return False
        elif isinstance(op, ast.IsNot):
            if left.value is comp.value:
                return False
        elif isinstance(op, (ast.Lt, ast.LtE, ast.Gt, ast.GtE)):
            a = _const_num(left)
            b = _const_num(comp)
            if isinstance(op, ast.Lt):
                ok = a < b
            elif isinstance(op, ast.LtE):
                ok = a <= b
            elif isinstance(op, ast.Gt):
                ok = a > b
            else:
                ok = a >= b
            if not ok:
                return False
        left = comp
    return True


def _assert_condition_is_statically_true(stmt: ast.Assert) -> bool:
    t = _static_truthy(stmt.test)
    return t is True


def _may_have_side_effects(expr: ast.AST) -> bool:
    for n in ast.walk(expr):
        if isinstance(n, ast.Call):
            return True
        if isinstance(n, ast.Attribute) and isinstance(n.ctx, ast.Load):
            return True
        if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Load):
            return True
        if isinstance(n, ast.Lambda):
            return True
        if isinstance(n, ast.GeneratorExp):
            return True
        if isinstance(n, ast.Await):
            return True
        if isinstance(n, ast.Yield):
            return True
        if isinstance(n, ast.YieldFrom):
            return True
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            return True
    return False


def _expr_is_standalone_literal(node: ast.Expr) -> bool:
    v = node.value
    if isinstance(v, ast.Constant):
        return True
    if isinstance(v, ast.Tuple) and all(isinstance(e, ast.Constant) for e in v.elts):
        return True
    if isinstance(v, ast.List) and all(isinstance(e, ast.Constant) for e in v.elts):
        return True
    if isinstance(v, ast.Set) and all(isinstance(e, ast.Constant) for e in v.elts):
        return True
    return False


def _iter_is_statically_empty(node: ast.AST) -> bool:
    if isinstance(node, (ast.List, ast.Tuple, ast.Set)) and not node.elts:
        return True
    if isinstance(node, ast.Constant) and isinstance(node.value, (str, bytes)):
        return len(node.value) == 0
    if isinstance(node, ast.Dict) and not node.keys:
        return True
    return False


def _call_is_exit_like(stmt: ast.stmt) -> bool:
    if not isinstance(stmt, ast.Expr):
        return False
    if not isinstance(stmt.value, ast.Call):
        return False
    f = stmt.value.func
    if isinstance(f, ast.Name) and f.id in ("exit", "quit"):
        return True
    if (
        isinstance(f, ast.Attribute)
        and f.attr == "exit"
        and isinstance(f.value, ast.Name)
        and f.value.id == "sys"
    ):
        return True
    return False


def _stmt_terminates_flow(stmt: ast.stmt, in_loop: bool) -> bool:
    if isinstance(stmt, (ast.Return, ast.Raise)):
        return True
    if _call_is_exit_like(stmt):
        return True
    if in_loop and isinstance(stmt, (ast.Break, ast.Continue)):
        return True
    return False


def _collect_load_names_in_stmts(stmts: List[ast.stmt]) -> Set[str]:
    """All Name loads appearing anywhere under these stmts (including nested defs)."""
    out: Set[str] = set()
    for st in stmts:
        for n in ast.walk(st):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
                out.add(n.id)
    return out


def _function_global_nonlocal(func: Union[ast.FunctionDef, ast.AsyncFunctionDef]) -> Tuple[Set[str], Set[str]]:
    g: Set[str] = set()
    nl: Set[str] = set()
    for st in func.body:
        if isinstance(st, ast.Global):
            g.update(st.names)
        elif isinstance(st, ast.Nonlocal):
            nl.update(st.names)
    return g, nl


def _function_param_names(func: Union[ast.FunctionDef, ast.AsyncFunctionDef]) -> Set[str]:
    names: Set[str] = set()
    for a in func.args.args:
        names.add(a.arg)
    if func.args.vararg:
        names.add(func.args.vararg.arg)
    for a in func.args.kwonlyargs:
        names.add(a.arg)
    if func.args.kwarg:
        names.add(func.args.kwarg.arg)
    if hasattr(func.args, "posonlyargs"):
        for a in func.args.posonlyargs:
            names.add(a.arg)
    return names


class _FunctionDCE:
    def __init__(
        self,
        filepath: str,
        func: Union[ast.FunctionDef, ast.AsyncFunctionDef],
        *,
        parent_qualname: str = "",
        enclosing_class: str = "",
    ):
        self.filepath = os.path.abspath(filepath)
        self.func = func
        if enclosing_class:
            base = f"{enclosing_class}.{func.name}"
        else:
            base = func.name
        self.qualname = f"{parent_qualname}.{base}" if parent_qualname else base
        self.logs: List[str] = []
        self._child_reports: List[Tuple[str, List[str]]] = []

    def _note(self, lineno: int, reason: str) -> None:
        self.logs.append(f"删除第 {lineno} 行：{reason}")

    def _pass_body(
        self, body: List[ast.stmt], in_loop: bool, *, require_nonempty: bool = False
    ) -> List[ast.stmt]:
        body = self._dce_stmt_list(body, in_loop)
        body = self._strip_unreachable_linear(body, in_loop)
        if require_nonempty:
            body = _ensure_nonempty_body(body)
        return body

    def _strip_unreachable_linear(self, stmts: List[ast.stmt], in_loop: bool) -> List[ast.stmt]:
        out: List[ast.stmt] = []
        dead = False
        for st in stmts:
            if dead:
                ln = getattr(st, "lineno", 0) or 0
                if ln:
                    self._note(ln, "位于 return/raise/exit/break/continue 之后的不可达语句")
                continue
            out.append(st)
            if _stmt_terminates_flow(st, in_loop):
                dead = True
        return out

    def _dce_stmt_list(self, stmts: List[ast.stmt], in_loop: bool) -> List[ast.stmt]:
        out: List[ast.stmt] = []
        for st in stmts:
            new_list = self._transform_stmt(st, in_loop)
            out.extend(new_list)
        out = self._merge_redundant_assigns(out, in_loop)
        return out

    def _transform_stmt(self, st: ast.stmt, in_loop: bool) -> List[ast.stmt]:
        if isinstance(st, ast.If):
            t = _static_truthy(st.test)
            if t is True:
                ln = getattr(st, "lineno", 0) or 0
                if st.orelse and ln:
                    self._note(ln, "条件恒为 True，删除不可达的 else/elif 分支")
                return self._pass_body(st.body, in_loop, require_nonempty=True)
            if t is False:
                ln = getattr(st, "lineno", 0) or 0
                if st.body and ln:
                    self._note(ln, "条件恒为 False，删除不可达的 if 分支主体")
                return self._pass_body(st.orelse, in_loop)
            st.body = self._pass_body(st.body, in_loop, require_nonempty=True)
            st.orelse = self._pass_body(st.orelse, in_loop)
            return [st]

        if isinstance(st, ast.While):
            t = _static_truthy(st.test)
            if t is False:
                ln = getattr(st, "lineno", 0) or 0
                if st.body and ln:
                    self._note(ln, "while 条件恒为 False，删除永不执行的循环体")
                return self._pass_body(st.orelse, in_loop)
            st.body = self._pass_body(st.body, True, require_nonempty=True)
            st.orelse = self._pass_body(st.orelse, in_loop)
            return [st]

        if isinstance(st, ast.For):
            if _iter_is_statically_empty(st.iter):
                ln = getattr(st, "lineno", 0) or 0
                if st.body and ln:
                    self._note(ln, "for 迭代器在静态上为空，删除循环体")
                return self._pass_body(st.orelse, in_loop)
            st.body = self._pass_body(st.body, True, require_nonempty=True)
            st.orelse = self._pass_body(st.orelse, in_loop)
            return [st]

        if isinstance(st, ast.Assert):
            if _assert_condition_is_statically_true(st):
                ln = getattr(st, "lineno", 0) or 0
                if ln:
                    self._note(ln, "assert 条件恒为 True，删除冗余 assert")
                return []

        if isinstance(st, ast.Expr) and _expr_is_standalone_literal(st):
            ln = getattr(st, "lineno", 0) or 0
            if ln:
                self._note(ln, "无效果的字面量表达式语句")
            return []

        if isinstance(st, ast.Pass):
            return [st]

        if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
            return [self._dce_nested_function(st)]

        if isinstance(st, ast.ClassDef):
            st.body = self._pass_body(st.body, False, require_nonempty=True)
            return [st]

        if isinstance(st, ast.With):
            st.body = self._pass_body(st.body, in_loop, require_nonempty=True)
            return [st]

        if isinstance(st, ast.AsyncWith):
            st.body = self._pass_body(st.body, in_loop, require_nonempty=True)
            return [st]

        if isinstance(st, ast.Try):
            st.body = self._pass_body(st.body, in_loop, require_nonempty=True)
            for h in st.handlers:
                h.body = self._pass_body(h.body, in_loop, require_nonempty=True)
            st.orelse = self._pass_body(st.orelse, in_loop)
            st.finalbody = self._pass_body(st.finalbody, in_loop)
            return [st]

        if hasattr(ast, "Match") and isinstance(st, ast.Match):
            for c in st.cases:
                c.body = self._pass_body(c.body, in_loop, require_nonempty=True)
            return [st]

        if isinstance(
            st,
            (
                ast.Assign,
                ast.AnnAssign,
                ast.AugAssign,
                ast.Return,
                ast.Raise,
                ast.Delete,
                ast.Import,
                ast.ImportFrom,
                ast.Global,
                ast.Nonlocal,
                ast.Break,
                ast.Continue,
            ),
        ):
            return [st]

        if isinstance(st, ast.Expr):
            return [st]

        return [st]

    def _merge_redundant_assigns(self, stmts: List[ast.stmt], in_loop: bool) -> List[ast.stmt]:
        out: List[ast.stmt] = []
        i = 0
        while i < len(stmts):
            st = stmts[i]
            if (
                i + 1 < len(stmts)
                and isinstance(st, ast.Assign)
                and len(st.targets) == 1
                and isinstance(st.targets[0], ast.Name)
                and not _may_have_side_effects(st.value)
            ):
                st2 = stmts[i + 1]
                if (
                    isinstance(st2, ast.Assign)
                    and len(st2.targets) == 1
                    and isinstance(st2.targets[0], ast.Name)
                    and st.targets[0].id == st2.targets[0].id
                ):
                    mid_loads = _collect_load_names_in_stmts([st2])
                    if st.targets[0].id not in mid_loads:
                        ln = getattr(st, "lineno", 0) or 0
                        if ln:
                            self._note(
                                ln,
                                f"变量 {st.targets[0].id!r} 的赋值被后续赋值覆盖且中间无读取，删除中间赋值",
                            )
                        out.append(st2)
                        i += 2
                        continue
            out.append(st)
            i += 1
        return out

    def _dce_nested_function(
        self, node: Union[ast.FunctionDef, ast.AsyncFunctionDef]
    ) -> Union[ast.FunctionDef, ast.AsyncFunctionDef]:
        inner = _FunctionDCE(self.filepath, node, parent_qualname=self.qualname)
        self._child_reports.extend(inner.apply())
        return node

    def _trailing_pure_unused_assigns(self, body: List[ast.stmt]) -> List[ast.stmt]:
        g, nl = _function_global_nonlocal(self.func)

        def local_candidate(name: str) -> bool:
            return name not in g and name not in nl

        body = list(body)
        changed = True
        while changed and body:
            changed = False
            prefix = body[:-1]
            last = body[-1]
            if not isinstance(last, ast.Assign) or len(last.targets) != 1:
                break
            t = last.targets[0]
            if not isinstance(t, ast.Name):
                break
            if not local_candidate(t.id):
                break
            if _may_have_side_effects(last.value):
                break
            loads = _collect_load_names_in_stmts(prefix)
            if t.id in loads:
                break
            ln = getattr(last, "lineno", 0) or 0
            if ln:
                self._note(
                    ln,
                    f"变量 {t.id!r} 赋值后未被读取且不影响返回，删除末尾无用赋值",
                )
            body = prefix
            changed = True
        return body

    def apply(self) -> List[Tuple[str, List[str]]]:
        self.logs = []
        self._child_reports = []
        for _ in range(3):
            self.func.body = self._pass_body(self.func.body, False, require_nonempty=True)
            self.func.body = self._trailing_pure_unused_assigns(self.func.body)
            self.func.body = self._strip_unreachable_linear(self.func.body, False)
            self.func.body = _ensure_nonempty_body(self.func.body)
        ast.fix_missing_locations(self.func)
        own = list(self.logs)
        out = [(self.qualname, own)]
        out.extend(self._child_reports)
        return out


def _dce_visit_module_body(tree: ast.Module, filepath: str) -> List[str]:
    all_logs: List[str] = []

    def visit_stmts(stmts: List[ast.stmt], *, enclosing_class: str = "") -> None:
        for st in stmts:
            if isinstance(st, (ast.FunctionDef, ast.AsyncFunctionDef)):
                dce = _FunctionDCE(filepath, st, enclosing_class=enclosing_class)
                reports = dce.apply()
                rel = os.path.abspath(filepath)
                for qn, lg in reports:
                    if lg:
                        detail = "；".join(lg)
                        all_logs.append(f"{rel}::{qn} — {detail}")
                    else:
                        all_logs.append(f"{rel}::{qn} — 无死代码")
            elif isinstance(st, ast.ClassDef):
                visit_stmts(st.body, enclosing_class=st.name)

    visit_stmts(tree.body)
    return all_logs


def _iter_library_py_files(library_paths: List[str]) -> List[str]:
    out: List[str] = []
    lib_abs = [os.path.abspath(lp) for lp in library_paths]
    for lp in lib_abs:
        if os.path.isfile(lp) and lp.endswith(".py"):
            out.append(lp)
        elif os.path.isdir(lp):
            for root, _dirs, files in os.walk(lp):
                if "/tests/" in root.replace("\\", "/") or "/testing/" in root.replace("\\", "/"):
                    continue
                for fn in files:
                    if fn.endswith(".py"):
                        out.append(os.path.join(root, fn))
    return sorted(set(out))


def _append_slimmer_marker_if_needed(new_source: str) -> str:
    lines = new_source.splitlines()
    last_nonempty_idx = None
    for idx in range(len(lines) - 1, -1, -1):
        if lines[idx].strip():
            last_nonempty_idx = idx
            break
    last_line_stripped = lines[last_nonempty_idx].strip() if last_nonempty_idx is not None else ""
    if last_line_stripped != "#slimmer":
        if not new_source.endswith("\n"):
            new_source += "\n"
        new_source += "#slimmer\n"
    return new_source


def run_function_dead_code_elimination(library_paths: List[str], logger: logging.Logger) -> None:
    """
    After HDD: for each library .py file, run one round of function-local DCE and log per function.
    """
    if _env_skip_dce():
        logger.info("[DCE] 已跳过（AUTO_TRIMMER_SKIP_DCE=1）")
        return

    logger.info("[DCE] 阶段开始（函数内死代码清除）")
    files = _iter_library_py_files(library_paths)
    dce_removed_lines = 0
    dce_written_files = 0
    for filepath in files:
        try:
            with open(filepath, "r", encoding="utf-8") as f:
                source = f.read()
            tree = ast.parse(source, filename=filepath)
        except Exception as e:
            logger.warning("[DCE] 跳过无法解析的文件 %s: %s", filepath, e)
            continue

        try:
            file_logs = _dce_visit_module_body(tree, filepath)
        except Exception as e:
            logger.warning("[DCE] 处理失败 %s: %s", filepath, e)
            continue

        for line in file_logs:
            logger.debug("[DCE] %s", line)

        try:
            ast.fix_missing_locations(tree)
            new_source = ast.unparse(tree)
            # Guardrail: never write syntactically-invalid source produced by DCE.
            ast.parse(new_source, filename=filepath)
        except Exception as e:
            logger.warning("[DCE] unparse 失败 %s: %s", filepath, e)
            continue

        if new_source.strip() == source.strip():
            continue

        new_source = _append_slimmer_marker_if_needed(new_source)
        try:
            with open(filepath, "w", encoding="utf-8") as f:
                f.write(new_source)
            dce_written_files += 1
            dce_removed_lines += len(file_logs)
            logger.debug("[DCE] 已写回 %s", os.path.abspath(filepath))
        except Exception as e:
            logger.warning("[DCE] 写回失败 %s: %s", filepath, e)

    logger.info("[DCE] 阶段结束，共修改 %d 个文件、移除 %d 处死代码",
                dce_written_files, dce_removed_lines)
