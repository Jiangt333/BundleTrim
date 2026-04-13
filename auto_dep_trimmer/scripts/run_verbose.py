#!/usr/bin/env python3
"""
Verbose runner: 执行一轮 trim，并在每个阶段打印详细中间结果，便于核验。
用法: python run_verbose.py --target-dir /path/to/version-numpy
"""
import argparse
import json
import os
import shutil
import sys

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

# 复用 main 的工具函数
from main import (
    _collect_library_paths,
    _backup_original_libraries,
    _restore_original_libraries,
    _cleanup_original_backups,
    _original_backup_path,
)

def _sep(title):
    print("\n" + "=" * 70)
    print(f"  {title}")
    print("=" * 70)

def _show_coverage(covered_lines_map, library_paths, max_files=25, max_lines_per_file=15):
    """打印覆盖信息：文件数、每个文件覆盖行数及部分行号样例。"""
    in_lib = {p: os.path.abspath(p) for p in library_paths}
    lib_files = []
    for fpath, lines in covered_lines_map.items():
        for lp_abs in in_lib.values():
            if fpath.startswith(lp_abs) or fpath == lp_abs:
                lib_files.append((fpath, lines))
                break
    lib_files.sort(key=lambda x: x[0])
    print(f"库内被覆盖的文件数: {len(lib_files)}")
    for i, (fpath, lines) in enumerate(lib_files[:max_files]):
        base = os.path.dirname(os.path.abspath(library_paths[0])) if library_paths else ""
        short = os.path.relpath(fpath, base) if base else fpath
        line_list = sorted(lines) if lines else []
        sample = line_list[:max_lines_per_file]
        more = f" ... +{len(line_list)-max_lines_per_file} more" if len(line_list) > max_lines_per_file else ""
        print(f"  [{i+1}] {short}")
        print(f"       覆盖行数: {len(line_list)}  样例行号: {sample}{more}")
    if len(lib_files) > max_files:
        print(f"  ... 还有 {len(lib_files) - max_files} 个文件未列出")

def _show_usage(target_usage):
    print("target_usage (lambda 对每个库的静态使用):")
    for lib, attrs in sorted(target_usage.items()):
        attrs_str = sorted(attrs) if isinstance(attrs, set) else attrs
        print(f"  {lib}: {attrs_str}")

def _show_symbol_graph(symbol_graph, max_modules=30, max_live_per_module=20):
    """打印符号图摘要：模块数、每个模块的 live 符号数量及部分符号名。"""
    infos = symbol_graph.module_infos
    live = symbol_graph.live_symbols
    print(f"模块总数: {len(infos)}")
    print(f"有 live 符号的模块数: {sum(1 for m in infos if live.get(m))}")
    shown = 0
    for mod in sorted(infos.keys()):
        if shown >= max_modules:
            print(f"  ... 还有更多模块未列出")
            break
        names = live.get(mod, set())
        if not names:
            continue
        names_sorted = sorted(names)[:max_live_per_module]
        extra = f", ...+{len(names)-max_live_per_module}" if len(names) > max_live_per_module else ""
        print(f"  {mod}: {len(names)} live -> {names_sorted}{extra}")
        shown += 1

def _show_library_symbol_graph_detail(symbol_graph, library_paths, max_modules_to_detail=15, max_symbols_per_module=25):
    """打印库内符号图详情：模块列表、有 live 的模块的 symbols/providers/refs/star_imports/all_exports。"""
    infos = symbol_graph.module_infos
    live = symbol_graph.live_symbols
    lib_names = set()
    for lp in library_paths:
        base = os.path.basename(lp.rstrip("/"))
        if base.endswith(".py"):
            base = os.path.splitext(base)[0]
        lib_names.add(base)

    print("库内符号图总体:")
    print(f"  模块总数 (module_infos): {len(infos)}")
    print(f"  路径->模块 (path_to_module): {len(symbol_graph.path_to_module)}")
    print(f"  live_symbols 非空模块数: {sum(1 for m in infos if live.get(m))}")

    print("\n各库 required_root_exports (根包必须导出的名字):")
    for lib in sorted(lib_names):
        req = symbol_graph.required_root_exports(lib)
        print(f"  {lib}: {sorted(req) if req else '(空)'}")

    print("\n有 live 符号的模块 — 库内符号图详情 (symbols / providers / refs / star_imports / all_exports):")
    modules_with_live = [m for m in sorted(infos.keys()) if live.get(m)]
    for mod in modules_with_live[:max_modules_to_detail]:
        info = infos[mod]
        names = live.get(mod, set())
        print(f"\n  --- 模块: {mod} ---")
        print(f"      filepath: {info.filepath}")
        print(f"      live 符号数: {len(names)} -> {sorted(names)[:max_symbols_per_module]}{'...' if len(names)>max_symbols_per_module else ''}")
        # symbols
        syms = list(info.symbols.items())[:max_symbols_per_module]
        print(f"      symbols (前{len(syms)}个):")
        for name, rec in syms:
            refs_str = sorted(rec.refs)[:5]
            refs_extra = f"...+{len(rec.refs)-5}" if len(rec.refs) > 5 else ""
            prov = rec.provider
            prov_str = f"{prov.kind}" if prov else "None"
            if prov and prov.module_name:
                prov_str += f" -> {prov.module_name}.{prov.symbol_name or '?'}"
            print(f"        {name}: refs={refs_str}{refs_extra} provider={prov_str}")
        # providers 摘要（与 symbols 重复时可简化）
        print(f"      providers 数量: {len(info.providers)}")
        if info.star_imports:
            print(f"      star_imports: {info.star_imports}")
        if info.all_exports is not None:
            exports_preview = sorted(info.all_exports)[:10]
            print(f"      all_exports: {exports_preview}{'...' if len(info.all_exports)>10 else ''}")
        print(f"      covered_stmt_refs (覆盖语句引用名): {sorted(info.covered_stmt_refs)[:15]}{'...' if len(info.covered_stmt_refs)>15 else ''}")
    if len(modules_with_live) > max_modules_to_detail:
        print(f"\n  ... 还有 {len(modules_with_live) - max_modules_to_detail} 个有 live 的模块未展开")

    print("\n所有模块名列表 (前若干):")
    for i, mod in enumerate(sorted(infos.keys())[:50]):
        n_live = len(live.get(mod, set()))
        print(f"  {mod} (live={n_live})")
    if len(infos) > 50:
        print(f"  ... 共 {len(infos)} 个模块")

def _show_protected(protected_files, library_paths):
    rel = set()
    for p in protected_files:
        for lp in library_paths:
            lp_abs = os.path.abspath(lp)
            if p.startswith(lp_abs):
                rel.add(os.path.relpath(p, lp_abs))
                break
    print(f"protected 文件数: {len(protected_files)}")
    for f in sorted(rel)[:30]:
        print(f"  {f}")
    if len(rel) > 30:
        print(f"  ... 还有 {len(rel)-30} 个")

def main():
    parser = argparse.ArgumentParser(description="Verbose one-pass trim with per-stage output")
    parser.add_argument("--target-dir", required=True, help="Directory containing lambda.py and deps")
    parser.add_argument("--pass-idx", type=int, default=1, help="Which trim pass (default 1)")
    parser.add_argument("--output", "-o", help="Also write stage summary to this file")
    args = parser.parse_args()
    target_dir = os.path.abspath(args.target_dir)
    target_script = os.path.join(target_dir, "lambda.py")

    if not os.path.exists(target_script):
        print(f"ERROR: Target script not found: {target_script}", file=sys.stderr)
        sys.exit(1)

    library_paths = _collect_library_paths(target_dir)
    print(f"Detected libraries: {library_paths}")
    if not library_paths:
        print("No library paths. Abort.", file=sys.stderr)
        sys.exit(1)

    _backup_original_libraries(library_paths)
    pass_idx = args.pass_idx
    out_lines = []

    def log(s):
        print(s)
        out_lines.append(s)

    try:
        # ---------- 1. Tracer ----------
        _sep(f"阶段 1: Tracer (覆盖) — Pass {pass_idx}")
        from core.tracer import Tracer
        tracer = Tracer(target_script, library_paths)
        covered_lines_map = tracer.run_trace()
        if not covered_lines_map:
            log("ERROR: No coverage. Restoring and aborting.")
            _restore_original_libraries(library_paths)
            sys.exit(1)
        log("Tracer 完成。覆盖结果（仅库内文件）:")
        _show_coverage(covered_lines_map, library_paths)
        # 可序列化摘要供核验
        lp_abs_list = [os.path.abspath(lp) for lp in library_paths]
        def short_path(p):
            for lp_abs in lp_abs_list:
                if p.startswith(lp_abs):
                    return os.path.relpath(p, lp_abs)
            return p
        coverage_summary = {short_path(k): len(v) for k, v in covered_lines_map.items() if v and any(k.startswith(lp) for lp in lp_abs_list)}
        log(f"\n覆盖摘要(文件名->覆盖行数): {json.dumps(coverage_summary, indent=2)}")

        # ---------- 2. Usage ----------
        _sep(f"阶段 2: Usage (目标脚本对库的静态使用)")
        from core.usage import analyze_target_usage
        target_usage = analyze_target_usage(target_script, library_paths)
        _show_usage(target_usage)

        # ---------- 3. SymbolGraph (pre-slim，用于 PackageSlimmer) ----------
        _sep(f"阶段 3: SymbolGraph (pre-slim，用于 PackageSlimmer)")
        from core.symbol_graph import LibrarySymbolGraph
        pre_slim_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
        log("库内符号图 (pre-slim):")
        _show_library_symbol_graph_detail(pre_slim_graph, library_paths, max_modules_to_detail=15, max_symbols_per_module=25)

        # ---------- 4. PackageSlimmer ----------
        _sep(f"阶段 4: PackageSlimmer (包入口瘦身)")
        from core.package_slimmer import PackageEntrySlimmer
        for lp in library_paths:
            if not os.path.isdir(lp):
                continue
            init_path = os.path.join(lp, "__init__.py")
            if os.path.exists(init_path):
                with open(init_path, "r") as f:
                    before = f.read()
                line_count_before = len(before.splitlines())
                log(f"  {os.path.basename(lp)}/__init__.py 瘦身前行数: {line_count_before}")
        PackageEntrySlimmer(library_paths, target_usage, pre_slim_graph).slim()
        log("PackageEntrySlimmer.slim() 已执行。瘦身后 __init__.py 内容示例:")
        for lp in library_paths:
            if not os.path.isdir(lp):
                continue
            init_path = os.path.join(lp, "__init__.py")
            if os.path.exists(init_path):
                with open(init_path, "r") as f:
                    after = f.read()
                log(f"\n--- {os.path.basename(lp)}/__init__.py (瘦身后) ---\n{after[:1500]}{'...[truncated]' if len(after)>1500 else ''}\n---")

        # 补全 covered_lines_map 中未出现的库文件为空集合
        for lp in library_paths:
            if os.path.isdir(lp):
                for root, dirs, files in os.walk(lp):
                    for file in files:
                        if file.endswith(".py"):
                            fullpath = os.path.join(root, file)
                            if fullpath not in covered_lines_map:
                                covered_lines_map[fullpath] = set()
            elif os.path.isfile(lp) and lp.endswith(".py"):
                if lp not in covered_lines_map:
                    covered_lines_map[lp] = set()

        # ---------- 5. SymbolGraph (post-slim, 用于 Rewriter) ----------
        _sep(f"阶段 5: SymbolGraph (post-slim，用于 ASTRewriter)")
        symbol_graph = LibrarySymbolGraph(library_paths, covered_lines_map, target_usage)
        log("Live 符号摘要:")
        _show_symbol_graph(symbol_graph)

        # ---------- 6. ASTRewriter ----------
        _sep(f"阶段 6: ASTRewriter (基于覆盖与 live 的 AST 重写)")
        from core.rewriter import ASTRewriter
        rewriter = ASTRewriter(library_paths, covered_lines_map, symbol_graph)
        rewriter.rewrite()
        # 统计被改写的文件：对比 origbak 与当前（这里仅说明改动了）
        log("ASTRewriter.rewrite() 已执行（对所有 covered_lines_map 中的库内 .py 做了重写）。")

        # ---------- 7. HDD ----------
        _sep(f"阶段 7: HDDController.prune()")
        protected_files = {
            info.filepath
            for info in symbol_graph.module_infos.values()
            if symbol_graph.live_symbols.get(info.module_name)
        }
        log("Protected 文件（不会被 fast-prune 整文件替换）:")
        _show_protected(protected_files, library_paths)
        log("\n调用 HDDController.prune(covered_lines_map) ...")
        from core.hdd import HDDController
        hdd = HDDController(target_script, library_paths, protected_files=protected_files)
        success = hdd.prune(covered_lines_map)
        if not success:
            log("HDD 失败，恢复备份并退出")
            _restore_original_libraries(library_paths)
            sys.exit(1)
        hdd.cleanup()
        log("\nHDD 完成，trim 本轮成功。")

    except Exception as e:
        import traceback
        log(f"Exception: {e}")
        traceback.print_exc()
        _restore_original_libraries(library_paths)
        sys.exit(1)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            f.write("\n".join(out_lines))
        print(f"\nStage summary written to {args.output}")

    print("\n" + "=" * 70)
    print("  Verbose run finished successfully.")
    print("=" * 70)

if __name__ == "__main__":
    main()
