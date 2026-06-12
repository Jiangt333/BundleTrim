#!/home/jiangt/agent-venv-python3.10/bin/python3.10
from __future__ import annotations

import argparse
import ast
import json
import os
import signal
import sys
from pathlib import Path

from pycg import formats
from pycg.pycg import CallGraphGenerator
from pycg.processing.base import ProcessingBase
from pycg.processing.preprocessor import PreProcessor
from pycg.machinery.definitions import Definition


DEFAULT_PANDAS_DIR = Path("/home/jiangt/agent-venv-python3.10/lib/python3.10/site-packages/pandas")
DEFAULT_PACKAGE_ROOT = Path("/home/jiangt/agent-venv-python3.10/lib/python3.10/site-packages")
DEFAULT_OUTPUT = Path("/home/jiangt/pycg_pandas_callgraph_patched.json")


def patch_pycg_for_python310() -> None:
    """Patch PyCG 0.0.6 to understand Python 3.8+ positional-only args.

    PyCG 0.0.6 indexes FunctionDef.args.args while walking defaults. In Python
    3.8+, positional defaults correspond to posonlyargs + args, so functions
    with defaults on positional-only parameters can raise IndexError before
    PyCG emits a graph.
    """

    def _get_fun_defaults_python310(self: PreProcessor, node):  # type: ignore[no-untyped-def]
        defaults = {}

        positional_args = list(getattr(node.args, "posonlyargs", [])) + list(node.args.args)
        start = len(positional_args) - len(node.args.defaults)
        for cnt, default_node in enumerate(node.args.defaults, start=start):
            if not default_node:
                continue
            if cnt < 0 or cnt >= len(positional_args):
                continue

            self.visit(default_node)
            defaults[positional_args[cnt].arg] = self.decode_node(default_node)

        for arg, default_node in zip(node.args.kwonlyargs, node.args.kw_defaults):
            if not default_node:
                continue
            self.visit(default_node)
            defaults[arg.arg] = self.decode_node(default_node)

        return defaults

    PreProcessor._get_fun_defaults = _get_fun_defaults_python310  # type: ignore[method-assign]

    def _visit_assign_safe(self: ProcessingBase, value, targets):  # type: ignore[no-untyped-def]
        self.visit(value)
        decoded = self.decode_node(value)

        def do_assign(decoded_value, target):  # type: ignore[no-untyped-def]
            self.visit(target)
            if decoded_value is None:
                return

            if isinstance(target, ast.Tuple):
                if isinstance(decoded_value, Definition):
                    return
                try:
                    decoded_len = len(decoded_value)
                except TypeError:
                    return
                for pos, elt in enumerate(target.elts):
                    if pos < decoded_len:
                        do_assign(decoded_value[pos], elt)
                return

            targetns = self._get_target_ns(target)
            for tns in targetns:
                if not tns:
                    continue
                defi = self._handle_assign(tns, decoded_value)
                splitted = tns.split(".")
                self.scope_manager.handle_assign(".".join(splitted[:-1]), splitted[-1], defi)

        for target in targets:
            do_assign(decoded, target)

    ProcessingBase._visit_assign = _visit_assign_safe  # type: ignore[method-assign]


def patch_pycg_import_recursion(recursive_imports: bool) -> None:
    if recursive_imports:
        return

    original_visit_import = PreProcessor.visit_Import

    def _analyze_submodule_noop(self, *args, **kwargs):  # type: ignore[no-untyped-def]
        return None

    def _visit_import_no_recursive(self, node, prefix="", level=0):  # type: ignore[no-untyped-def]
        try:
            return original_visit_import(self, node, prefix=prefix, level=level)
        except AttributeError as exc:
            if "get_def" in str(exc) or "get_defs" in str(exc):
                return None
            raise

    ProcessingBase.analyze_submodule = _analyze_submodule_noop  # type: ignore[method-assign]
    PreProcessor.analyze_submodule = _analyze_submodule_noop  # type: ignore[method-assign]
    PreProcessor.visit_Import = _visit_import_no_recursive  # type: ignore[method-assign]


def collect_entry_points(pandas_dir: Path, include_tests: bool, mode: str) -> list[str]:
    if mode == "init":
        init_path = pandas_dir / "__init__.py"
        return [str(init_path)] if init_path.exists() else []

    entry_points: list[str] = []
    for path in sorted(pandas_dir.rglob("*.py")):
        rel_parts = path.relative_to(pandas_dir).parts
        if not include_tests and ("tests" in rel_parts or "testing" in rel_parts):
            continue
        entry_points.append(str(path))
    return entry_points


def build_call_graph(entry_points: list[str], package_root: Path, max_iter: int) -> dict[str, list[str]]:
    cg = CallGraphGenerator(entry_points, str(package_root), max_iter, "call-graph")
    cg.analyze()
    return formats.Simple(cg).generate()


class PyCGFileTimeout(TimeoutError):
    pass


def _timeout_handler(_signum, _frame):  # type: ignore[no-untyped-def]
    raise PyCGFileTimeout("per-file PyCG timeout")


def build_call_graph_chunked(
    entry_points: list[str],
    package_root: Path,
    max_iter: int,
    per_file_timeout: int,
) -> tuple[dict[str, list[str]], dict[str, str]]:
    merged: dict[str, set[str]] = {}
    errors: dict[str, str] = {}

    old_handler = signal.signal(signal.SIGALRM, _timeout_handler)
    try:
        for idx, entry_point in enumerate(entry_points, start=1):
            try:
                if per_file_timeout > 0:
                    signal.alarm(per_file_timeout)
                graph = build_call_graph([entry_point], package_root, max_iter)
            except Exception as exc:  # PyCG is best-effort on modern pandas syntax.
                errors[entry_point] = f"{type(exc).__name__}: {exc}"
                continue
            finally:
                signal.alarm(0)

            for src, dsts in graph.items():
                merged.setdefault(src, set()).update(dsts)

            if idx == 1 or idx % 50 == 0 or idx == len(entry_points):
                print(
                    f"processed {idx}/{len(entry_points)} files; "
                    f"nodes={len(merged)} errors={len(errors)}",
                    flush=True,
                )
    finally:
        signal.alarm(0)
        signal.signal(signal.SIGALRM, old_handler)

    return {src: sorted(dsts) for src, dsts in sorted(merged.items())}, errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run PyCG on pandas with a Python 3.10 compatibility patch."
    )
    parser.add_argument("--pandas-dir", type=Path, default=DEFAULT_PANDAS_DIR)
    parser.add_argument("--package-root", type=Path, default=DEFAULT_PACKAGE_ROOT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--mode",
        choices=("init", "all"),
        default="all",
        help="Use pandas/__init__.py as PyCG entry point, or all pandas .py files.",
    )
    parser.add_argument(
        "--recursive-imports",
        action="store_true",
        help="Allow PyCG to recursively analyze imported submodules. Disabled by default for bounded pandas-only runs.",
    )
    parser.add_argument(
        "--include-tests",
        action="store_true",
        help="Include pandas/tests and pandas/testing entry points.",
    )
    parser.add_argument(
        "--single-pass",
        action="store_true",
        help="Run one PyCG analysis over all entry points instead of the bounded per-file merger.",
    )
    parser.add_argument(
        "--per-file-timeout",
        type=int,
        default=20,
        help="Timeout in seconds for one file in chunked mode. 0 disables the timeout.",
    )
    parser.add_argument(
        "--max-iter",
        type=int,
        default=1,
        help="PyCG max-iter. 1 is the bounded default; -1 asks PyCG for fix-point iteration.",
    )
    parser.add_argument(
        "--recursion-limit",
        type=int,
        default=100000,
        help="Python recursion limit used while PyCG walks pandas/imported ASTs.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    pandas_dir = args.pandas_dir.resolve()
    package_root = args.package_root.resolve()
    output_path = args.output.resolve()

    if not pandas_dir.is_dir():
        raise SystemExit(f"pandas dir does not exist: {pandas_dir}")
    if not package_root.is_dir():
        raise SystemExit(f"package root does not exist: {package_root}")

    sys.setrecursionlimit(args.recursion_limit)
    patch_pycg_for_python310()
    patch_pycg_import_recursion(args.recursive_imports)
    entry_points = collect_entry_points(pandas_dir, args.include_tests, args.mode)
    if not entry_points:
        raise SystemExit(f"no Python files found under: {pandas_dir}")

    if args.single_pass:
        graph = build_call_graph(entry_points, package_root, args.max_iter)
        errors = {}
    else:
        graph, errors = build_call_graph_chunked(
            entry_points, package_root, args.max_iter, args.per_file_timeout
        )

    os.makedirs(output_path.parent, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(graph))

    errors_path = output_path.with_suffix(output_path.suffix + ".errors.json")
    with open(errors_path, "w", encoding="utf-8") as f:
        f.write(json.dumps(errors, indent=2, sort_keys=True))

    print(
        f"mode={args.mode} entry_points={len(entry_points)} "
        f"max_iter={args.max_iter} recursive_imports={args.recursive_imports} "
        f"single_pass={args.single_pass}"
    )
    print(f"wrote {len(graph)} PyCG nodes to {output_path}")
    print(f"wrote {len(errors)} per-file PyCG errors to {errors_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
