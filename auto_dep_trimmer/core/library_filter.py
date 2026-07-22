from __future__ import annotations

import ast
import importlib.metadata as importlib_metadata
import json
import os
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, Iterable, List, Tuple

from core.risk_analyzer import _StaticRiskVisitor


TOOLING_ROOTS = {"_distutils_hack", "pkg_resources", "setuptools"}
PROTECTED_SINGLE_FILE_ROOTS = {"six.py"}
DIST_IMPORT_ALIASES = {
    "beautifulsoup4": {"bs4"},
    "opencv_python": {"cv2"},
    "pillow": {"PIL"},
    "pyyaml": {"yaml"},
    "scikit_learn": {"sklearn"},
}
NATIVE_SUFFIXES = (".so", ".pyd")

# These thresholds are used only after a root is classified as support-only:
# it is not imported directly by lambda.py and target_usage[root] is empty.
# Directly used roots are never skipped merely because they look risky.
PY_FILE_THRESHOLD = 300
# A single very dynamic module is enough to keep an indirect dependency intact.
# Example from calibration: typing_extensions reached 341.
HIGH_MODULE_RISK_THRESHOLD = 200
# Native extension + moderately dynamic Python wrapper is risky because the
# static trimmer can break Python/native binding assumptions.
# Example from calibration: markupsafe had native_files=1 and risk=119.
NATIVE_MODULE_RISK_THRESHOLD = 80
# Many native extension files usually indicate a compiled scientific/runtime
# stack whose import-time relationships are not safely represented by AST only.
# Examples from calibration: numpy/scipy/sklearn support dependencies.
MANY_NATIVE_FILES_THRESHOLD = 10
# Large re-export surfaces make it hard to know which import-time names are part
# of the public facade, so they count only when combined with a large root.
STAR_REEXPORT_THRESHOLD = 50
# A few dynamic imports plus nontrivial module risk means static dependency
# closure may be incomplete. Example from calibration: jinja2.
DYNAMIC_IMPORT_THRESHOLD = 3


@dataclass
class RootFilterMetrics:
    root: str
    root_name: str
    direct_import: bool
    requirement_declared: bool
    target_usage: List[str]
    target_usage_nonempty: bool
    support_only: bool
    py_files: int = 0
    native_files: int = 0
    is_libs: bool = False
    is_binary_file: bool = False
    is_tooling: bool = False
    is_protected_single_file: bool = False
    max_module_risk: int = 0
    max_module_risk_module: str = ""
    dynamic_import_count: int = 0
    star_reexport_count: int = 0
    high_risk: bool = False
    skip_trim: bool = False
    strong_risk_reasons: List[str] = field(default_factory=list)
    scored_risk_reasons: List[str] = field(default_factory=list)
    decision_reasons: List[str] = field(default_factory=list)


def root_name_from_path(path: str) -> str:
    base = os.path.basename(os.path.abspath(path).rstrip(os.sep))
    if base.endswith(".py"):
        return os.path.splitext(base)[0]
    return base


def read_lambda_import_roots(lambda_script: str) -> set[str]:
    try:
        with open(lambda_script, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=lambda_script)
    except Exception:
        return set()

    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if alias.name:
                    names.add(alias.name.split(".", 1)[0])
        elif isinstance(node, ast.ImportFrom):
            if node.level == 0 and node.module:
                names.add(node.module.split(".", 1)[0])
    return names


def load_manifest_lambda_imports(target_dir: str) -> set[str]:
    manifest_path = os.path.join(target_dir, "autotrim_library_manifest.json")
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return set()
    imports = data.get("lambda_imports") or []
    return {str(item).split(".", 1)[0] for item in imports if str(item)}


def load_manifest_requirement_distributions(target_dir: str) -> set[str]:
    manifest_path = os.path.join(target_dir, "autotrim_library_manifest.json")
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return set()
    names = data.get("requirements_seed_distributions") or []
    return {_normalize_dist_name(str(item)) for item in names if str(item)}


def load_manifest_library_allowlist(target_dir: str) -> set[str]:
    manifest_path = os.path.join(target_dir, "autotrim_library_manifest.json")
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return set()
    names = data.get("library_allowlist") or []
    return {str(item).strip().lower() for item in names if str(item).strip()}


def _normalize_dist_name(name: str) -> str:
    return name.lower().replace("-", "_").replace(".", "_")


def _root_names_for_distributions(dist_names: set[str]) -> set[str]:
    if not dist_names:
        return set()
    roots = set()
    try:
        packages = importlib_metadata.packages_distributions()
    except Exception:
        packages = {}
    for import_name, distributions in packages.items():
        if any(_normalize_dist_name(dist) in dist_names for dist in distributions or []):
            roots.add(str(import_name).split(".", 1)[0])
    roots.update(dist_names)
    for dist_name in dist_names:
        roots.update(DIST_IMPORT_ALIASES.get(dist_name, set()))
    return roots


def _iter_root_files(root: str) -> Iterable[str]:
    root = os.path.abspath(root)
    if os.path.isfile(root):
        yield root
        return
    if not os.path.isdir(root):
        return
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for filename in sorted(filenames):
            yield os.path.join(dirpath, filename)


class _RootFeatureVisitor(ast.NodeVisitor):
    def __init__(self) -> None:
        self.star_reexport_count = 0
        self.dynamic_import_count = 0

    def visit_ImportFrom(self, node: ast.ImportFrom) -> Any:
        if any(alias.name == "*" for alias in node.names):
            self.star_reexport_count += 1
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> Any:
        for target in node.targets:
            if isinstance(target, ast.Name) and target.id == "__all__":
                if isinstance(node.value, (ast.List, ast.Tuple, ast.Set)):
                    self.star_reexport_count += max(1, len(node.value.elts) // 20)
                else:
                    self.star_reexport_count += 1
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> Any:
        name = self._call_name(node.func)
        if name in {"__import__", "import_module"} or name.startswith("importlib."):
            self.dynamic_import_count += 1
        self.generic_visit(node)

    def _call_name(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            base = self._call_name(node.value)
            return f"{base}.{node.attr}" if base else node.attr
        return ""


def collect_root_filter_metrics(
    library_paths: List[str],
    target_usage: Dict[str, set],
    lambda_import_roots: set[str],
    requirement_declared_roots: set[str] | None = None,
) -> List[RootFilterMetrics]:
    requirement_declared_roots = requirement_declared_roots or set()
    metrics = []
    for root in sorted(os.path.abspath(p) for p in library_paths):
        root_name = root_name_from_path(root)
        usage = sorted(str(x) for x in (target_usage.get(root_name) or set()))
        direct_import = root_name in lambda_import_roots
        requirement_declared = root_name in requirement_declared_roots
        target_usage_nonempty = bool(usage)
        item = RootFilterMetrics(
            root=root,
            root_name=root_name,
            direct_import=direct_import,
            requirement_declared=requirement_declared,
            target_usage=usage,
            target_usage_nonempty=target_usage_nonempty,
            support_only=(not direct_import and not target_usage_nonempty),
            is_libs=root_name.endswith(".libs"),
            is_binary_file=os.path.isfile(root) and root.endswith(NATIVE_SUFFIXES),
            is_tooling=root_name in TOOLING_ROOTS,
            is_protected_single_file=os.path.isfile(root) and os.path.basename(root) in PROTECTED_SINGLE_FILE_ROOTS,
        )
        for filepath in _iter_root_files(root):
            if filepath.endswith(".py"):
                item.py_files += 1
                _add_python_file_metrics(item, root, filepath)
            elif filepath.endswith(NATIVE_SUFFIXES):
                item.native_files += 1
        _classify_root(item)
        metrics.append(item)
    return metrics


def _add_python_file_metrics(item: RootFilterMetrics, root: str, filepath: str) -> None:
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            tree = ast.parse(f.read(), filename=filepath)
    except Exception:
        score = 20
        module = _module_name_for_file(root, filepath)
        if score > item.max_module_risk:
            item.max_module_risk = score
            item.max_module_risk_module = module
        return

    risk_visitor = _StaticRiskVisitor()
    try:
        risk_visitor.visit(tree)
        score, _reasons = risk_visitor.score()
    except RecursionError:
        score = 999
    module = _module_name_for_file(root, filepath)
    if score > item.max_module_risk:
        item.max_module_risk = score
        item.max_module_risk_module = module

    feature_visitor = _RootFeatureVisitor()
    try:
        feature_visitor.visit(tree)
        item.dynamic_import_count += feature_visitor.dynamic_import_count
        item.star_reexport_count += feature_visitor.star_reexport_count
    except RecursionError:
        item.dynamic_import_count += 1


def _module_name_for_file(root: str, filepath: str) -> str:
    root_name = root_name_from_path(root)
    if os.path.isfile(root):
        return root_name
    rel = os.path.relpath(filepath, root)
    if rel.endswith(".py"):
        rel = rel[:-3]
    parts = [p for p in rel.split(os.sep) if p and p != "__init__"]
    return root_name if not parts else ".".join([root_name] + parts)


def _classify_root(item: RootFilterMetrics) -> None:
    if item.is_libs:
        item.strong_risk_reasons.append("binary_companion_libs_root")
    if item.is_binary_file:
        item.strong_risk_reasons.append("binary_extension_file")
    if item.is_tooling:
        item.strong_risk_reasons.append("startup_packaging_tooling")
    if item.is_protected_single_file:
        item.strong_risk_reasons.append("protected_single_file_root")

    # Rule 1: one extremely risky module in a support-only root is enough.
    # This catches compatibility/dynamic modules whose behavior is mostly
    # encoded through getattr/importlib/dunder dispatch rather than plain calls.
    if item.max_module_risk >= HIGH_MODULE_RISK_THRESHOLD:
        item.scored_risk_reasons.append(
            f"max_module_risk>={HIGH_MODULE_RISK_THRESHOLD}:{item.max_module_risk}"
        )
    # Rule 2: native extension plus a moderately risky Python layer is high-risk.
    # The Python code may be thin glue over binary symbols, so deleting/stubbing
    # names can break native binding paths even when ordinary AST edges look weak.
    if item.native_files >= 1 and item.max_module_risk >= NATIVE_MODULE_RISK_THRESHOLD:
        item.scored_risk_reasons.append(
            f"native_and_module_risk:native_files={item.native_files},"
            f"max_module_risk={item.max_module_risk}"
        )
    # Rule 3: many native extensions are high-risk by structure alone.
    # Scientific/ML roots often spread import initialization over many .so files.
    if item.native_files >= MANY_NATIVE_FILES_THRESHOLD:
        item.scored_risk_reasons.append(
            f"native_files>={MANY_NATIVE_FILES_THRESHOLD}:{item.native_files}"
        )
    # Rule 4: size alone is not enough. A large root becomes high-risk only when
    # it also has native code, a broad re-export facade, or dynamic imports.
    if item.py_files >= PY_FILE_THRESHOLD and (
        item.native_files >= 1
        or item.star_reexport_count >= STAR_REEXPORT_THRESHOLD
        or item.dynamic_import_count >= 2
    ):
        item.scored_risk_reasons.append(
            f"large_dynamic_root:py_files={item.py_files},native_files={item.native_files},"
            f"star_reexport_count={item.star_reexport_count},dynamic_import_count={item.dynamic_import_count}"
        )
    # Rule 5: repeated dynamic imports plus nontrivial static risk indicate that
    # import-time dependencies are intentionally resolved at runtime.
    if item.dynamic_import_count >= DYNAMIC_IMPORT_THRESHOLD and item.max_module_risk >= 40:
        item.scored_risk_reasons.append(
            f"dynamic_import_count>={DYNAMIC_IMPORT_THRESHOLD}:"
            f"{item.dynamic_import_count},max_module_risk={item.max_module_risk}"
        )

    item.high_risk = bool(item.strong_risk_reasons or item.scored_risk_reasons)
    item.skip_trim = bool(item.is_protected_single_file or (item.support_only and item.high_risk))
    if item.skip_trim:
        item.decision_reasons.extend(item.strong_risk_reasons)
        item.decision_reasons.extend(item.scored_risk_reasons)


def apply_support_only_high_risk_filter(
    library_paths: List[str],
    target_usage: Dict[str, set],
    lambda_script: str,
    logger=None,
) -> Tuple[List[str], Dict[str, Any]]:
    target_dir = os.path.dirname(os.path.abspath(lambda_script))
    lambda_import_roots = load_manifest_lambda_imports(target_dir) or read_lambda_import_roots(lambda_script)
    requirement_dist_names = load_manifest_requirement_distributions(target_dir)
    library_allowlist = load_manifest_library_allowlist(target_dir)
    requirement_declared_roots = _root_names_for_distributions(requirement_dist_names)
    metrics = collect_root_filter_metrics(
        library_paths,
        target_usage,
        lambda_import_roots,
        requirement_declared_roots=requirement_declared_roots,
    )
    filter_disabled = os.getenv("AUTO_TRIMMER_DISABLE_HIGH_RISK_LIBRARY_FILTER", "").strip().lower() in {
        "1",
        "true",
        "yes",
        "on",
    }
    excluded_if_enabled = [
        m for m in metrics
        if m.skip_trim and (m.is_protected_single_file or m.root_name.lower() not in library_allowlist)
    ]
    excluded = [] if filter_disabled else excluded_if_enabled
    excluded_roots = {m.root for m in excluded}
    filtered = [os.path.abspath(p) for p in library_paths if os.path.abspath(p) not in excluded_roots]
    profile = {
        "filter_disabled": filter_disabled,
        "lambda_import_roots": sorted(lambda_import_roots),
        "requirement_distributions": sorted(requirement_dist_names),
        "requirement_declared_roots": sorted(requirement_declared_roots),
        "library_allowlist": sorted(library_allowlist),
        "library_paths_before_filter": [os.path.abspath(p) for p in library_paths],
        "library_paths_after_filter": filtered,
        "excluded_trim_roots_if_enabled": [asdict(m) for m in excluded_if_enabled],
        "excluded_trim_roots": [asdict(m) for m in excluded],
        "root_metrics": [asdict(m) for m in metrics],
    }

    profile_path = os.path.join(target_dir, "library_filter_profile.json")
    try:
        with open(profile_path, "w", encoding="utf-8") as f:
            json.dump(profile, f, ensure_ascii=False, indent=2, sort_keys=True)
        if logger:
            logger.info("[LibraryFilter] profile written to %s", profile_path)
    except Exception as exc:
        if logger:
            logger.warning("[LibraryFilter] failed to write profile: %s", exc)

    if logger:
        if filter_disabled:
            summary = [
                {
                    "root": m.root,
                    "root_name": m.root_name,
                    "reasons": m.decision_reasons,
                }
                for m in excluded_if_enabled
            ]
            logger.info(
                "[LibraryFilter] disabled by AUTO_TRIMMER_DISABLE_HIGH_RISK_LIBRARY_FILTER; "
                "would exclude if enabled: %s",
                summary,
            )
        if excluded:
            summary = [
                {
                    "root": m.root,
                    "root_name": m.root_name,
                    "reasons": m.decision_reasons,
                }
                for m in excluded
            ]
            logger.info(
                "[LibraryFilter] support-only high-risk roots excluded from trimming: %s",
                summary,
            )
        else:
            logger.info("[LibraryFilter] no support-only high-risk roots excluded from trimming.")
        logger.info(
            "[LibraryFilter] trim roots before=%d after=%d excluded=%d",
            len(library_paths),
            len(filtered),
            len(excluded),
        )
    return filtered, profile
