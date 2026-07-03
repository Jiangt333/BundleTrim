import importlib.util
import json
import os
import time
import subprocess
import sys
from typing import Any, Dict, List, Optional, Tuple

import coverage


class Tracer:
    # Coverage instrumentation can be very slow (e.g. chdb under coverage). Use env to override.
    TRACE_TIMEOUT_SECONDS = int(os.environ.get("AUTO_TRIMMER_TRACE_TIMEOUT", "300"))

    def __init__(self, target_script_path, library_paths):
        self.target_script = os.path.abspath(target_script_path)
        self.library_paths = [os.path.abspath(p) for p in library_paths]
        self.covered_lines = {}
        self.branch_summary: Dict[str, Any] = {}

    def run_trace(self):
        script_dir = os.path.dirname(self.target_script)
        print(f"Tracing {self.target_script}... (cwd={script_dir}, python={sys.executable})")
        command = [
            sys.executable,
            os.path.abspath(__file__),
            "--trace-subprocess",
            "--branch-coverage",
            "1",
            "--target-script",
            self.target_script,
            "--library-paths",
            *self.library_paths,
        ]

        try:
            proc = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=script_dir,
                env=os.environ.copy(),
            )
            try:
                stdout_text, _ = proc.communicate(timeout=self.TRACE_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                proc.kill()
                try:
                    stdout_text, _ = proc.communicate(timeout=10)
                except Exception:
                    stdout_text = ""
                print("Error during tracing execution: tracing subprocess timed out")
                if stdout_text:
                    self._parse_subprocess_output(stdout_text)
                return self.covered_lines
            if stdout_text:
                self._parse_subprocess_output(stdout_text)

            # Fallback: if marker payload was incomplete/malformed, but
            # the subprocess wrote `coverage.json`, rebuild branch_summary + covered_lines.
            if _needs_coverage_fallback(self.branch_summary, self.covered_lines):
                self._maybe_rebuild_from_coverage_json(script_dir)
        except Exception as e:
            print(f"Error during tracing execution: {e}")

        return self.covered_lines

    def _parse_subprocess_output(self, stdout):
        marker = "__AUTOTRIMMER_COVERAGE__="
        coverage_payload = None
        passthrough_lines = []
        for line in stdout.splitlines():
            if line.startswith(marker):
                coverage_payload = line[len(marker) :]
            else:
                passthrough_lines.append(line)

        if passthrough_lines:
            rendered = "\n".join(passthrough_lines)
            print(rendered, end="" if rendered.endswith("\n") else "\n")

        self.branch_summary = {}
        if coverage_payload:
            try:
                raw = json.loads(coverage_payload)
                if isinstance(raw, dict) and "lines" in raw:
                    lines_payload = raw["lines"]
                    self.branch_summary = raw.get("branch_summary") or {}
                else:
                    lines_payload = raw
                self.covered_lines = {path: set(lines) for path, lines in lines_payload.items()}
            except Exception as e:
                print(f"Failed to parse tracing output: {e}")

    def _maybe_rebuild_from_coverage_json(self, script_dir: str) -> None:
        cov_json_path = os.path.join(script_dir, "coverage.json")
        if not os.path.exists(cov_json_path):
            return
        try:
            with open(cov_json_path, "r", encoding="utf-8") as f:
                cov_json = json.load(f)
            self.covered_lines, self.branch_summary = build_branch_summary_and_covered_lines_from_coverage_json(
                cov_json,
                library_paths=self.library_paths,
                script_dir=script_dir,
            )
            print(f"[Tracer] Rebuilt branch_summary/covered_lines from {cov_json_path}")
        except Exception as e:
            print(f"[Tracer] Fallback rebuild from coverage.json failed: {e}")


def _needs_coverage_fallback(
    branch_summary: Optional[Dict[str, Any]], covered_lines: Dict[str, set]
) -> bool:
    # If enabled missing, treat payload as malformed and rebuild.
    if not isinstance(branch_summary, dict) or not branch_summary:
        return True
    if "enabled" not in branch_summary:
        return True
    # If there are no covered lines, payload may be truncated.
    if not covered_lines:
        return True
    return False


def build_branch_summary_and_covered_lines_from_coverage_json(
    coverage_json: Dict[str, Any],
    library_paths: List[str],
    script_dir: str,
) -> Tuple[Dict[str, set], Dict[str, Any]]:
    """
    Convert a `coverage.json` snapshot into the internal `branch_summary` shape
    used by downstream logging, reporting, and static analysis.

    Note: coverage.json typically uses file keys relative to the trace script dir;
    we normalize to absolute paths to match `library_paths`.
    """
    lib_abs = [os.path.abspath(p) for p in library_paths]
    files = coverage_json.get("files") or {}

    covered_lines: Dict[str, set] = {}
    branch_summary: Dict[str, Any] = {"enabled": True, "files": {}, "totals": {}}

    total_missing_arcs = 0
    files_with_missing = 0

    for rel_key, info in files.items():
        if not isinstance(info, dict):
            continue
        if not isinstance(rel_key, str):
            continue
        abs_path = rel_key if os.path.isabs(rel_key) else os.path.abspath(os.path.join(script_dir, rel_key))
        if not any(abs_path.startswith(lp) for lp in lib_abs):
            continue

        executed_lines = info.get("executed_lines") or []
        covered_lines[abs_path] = {int(x) for x in executed_lines if isinstance(x, int)}

        summary = info.get("summary") or {}
        n_branches = int(summary.get("num_branches") or 0)

        missing_branches = info.get("missing_branches") or []
        missing_arcs_sample: List[List[int]] = []
        missing_branch_lines_set = set()
        if isinstance(missing_branches, list):
            for pair in missing_branches[:25]:
                if not (isinstance(pair, (list, tuple)) and len(pair) == 2):
                    continue
                try:
                    a_i = int(pair[0])
                    b_i = int(pair[1])
                except Exception:
                    continue
                missing_arcs_sample.append([a_i, b_i])
                if a_i > 0:
                    missing_branch_lines_set.add(a_i)

        n_missing_branches = int(summary.get("missing_branches") or 0)
        if isinstance(missing_branches, list):
            total_missing_arcs += len(missing_branches)
        else:
            total_missing_arcs += n_missing_branches
        if n_missing_branches > 0:
            files_with_missing += 1

        branch_summary["files"][abs_path] = {
            "n_branches": n_branches,
            "n_missing_branches": n_missing_branches,
            "missing_arcs_sample": missing_arcs_sample,
            "missing_branch_lines": sorted(missing_branch_lines_set),
        }

    branch_summary["totals"] = {
        "files_measured": len(branch_summary["files"]),
        "files_with_missing_branches": files_with_missing,
        "missing_arcs": int(total_missing_arcs),
    }
    return covered_lines, branch_summary


def _normalize_coverage_json_files_keys_to_abs(
    coverage_json: Dict[str, Any],
    script_dir: str,
) -> Dict[str, Any]:
    """
    Normalize only `coverage_json["files"]` keys to absolute paths.
    (files_only normalization keeps schema stable.)
    """
    if not isinstance(coverage_json, dict):
        return coverage_json
    files = coverage_json.get("files")
    if not isinstance(files, dict):
        return coverage_json

    new_files: Dict[str, Any] = {}
    for key, info in files.items():
        if not isinstance(key, str):
            continue
        abs_path = key if os.path.isabs(key) else os.path.abspath(os.path.join(script_dir, key))
        new_files[abs_path] = info
    coverage_json["files"] = new_files
    return coverage_json


def _run_trace_subprocess(
    target_script: str,
    library_paths: List[str],
    branch_on: bool,
) -> None:
    """Library tracing subprocess: branch coverage enabled/disabled via argv."""
    lib_abs = [os.path.abspath(p) for p in library_paths]
    cov = coverage.Coverage(source=lib_abs, branch=branch_on)
    covered_lines = {}
    cov.start()

    script_dir = os.path.dirname(target_script)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    try:
        spec = importlib.util.spec_from_file_location("__main__", target_script)
        if spec and spec.loader:
            module = importlib.util.module_from_spec(spec)
            sys.modules["__main__"] = module
            spec.loader.exec_module(module)
    except Exception as e:
        print(f"Error during tracing execution: {e}")
    finally:
        cov.stop()
        cov.save()

    # Always export a JSON snapshot next to target lambda for post-run inspection.
    # This keeps `.coverage` (raw DB) and `coverage.json` (readable artifact) in sync.
    # Also archive every trace snapshot under one project-local directory.
    try:
        proj_dir = os.path.dirname(target_script)
        out_json = os.path.join(proj_dir, "coverage.json")
        cov.json_report(outfile=out_json)
        try:
            with open(out_json, "r", encoding="utf-8") as f:
                cov_json = json.load(f)
            cov_json = _normalize_coverage_json_files_keys_to_abs(cov_json, script_dir)
            with open(out_json, "w", encoding="utf-8") as f:
                json.dump(cov_json, f, ensure_ascii=False)
        except Exception:
            pass

        archive_dirname = (os.environ.get("AUTO_TRIMMER_COVERAGE_ARCHIVE_DIR") or ".autotrim_coverage_reports").strip()
        if not archive_dirname:
            archive_dirname = ".autotrim_coverage_reports"
        archive_dir = os.path.join(proj_dir, archive_dirname)
        os.makedirs(archive_dir, exist_ok=True)

        ts = time.strftime("%Y%m%d_%H%M%S")
        ms = int((time.time() % 1) * 1000)
        snap_name = f"coverage_{ts}_{ms:03d}.json"
        snap_path = os.path.join(archive_dir, snap_name)
        cov.json_report(outfile=snap_path)
        try:
            with open(snap_path, "r", encoding="utf-8") as f:
                cov_json = json.load(f)
            cov_json = _normalize_coverage_json_files_keys_to_abs(cov_json, script_dir)
            with open(snap_path, "w", encoding="utf-8") as f:
                json.dump(cov_json, f, ensure_ascii=False)
        except Exception:
            pass
    except Exception as e:
        print(f"Warning: failed to write coverage.json: {e}")

    cov.load()
    data = cov.get_data()
    for filename in data.measured_files():
        filename_abs = os.path.abspath(filename)
        if any(filename_abs.startswith(lp) for lp in lib_abs):
            lines = data.lines(filename)
            covered_lines[filename_abs] = sorted(lines or [])

    for _, module in sys.modules.items():
        if hasattr(module, "__file__") and module.__file__:
            filepath = os.path.abspath(module.__file__)
            if filepath.endswith(".py") and any(filepath.startswith(lp) for lp in lib_abs):
                covered_lines.setdefault(filepath, [])

    branch_summary: dict = {"enabled": branch_on, "files": {}, "totals": {}}
    if branch_on and data.has_arcs:
        total_missing_arcs = 0
        files_with_missing = 0
        for filename in sorted(data.measured_files()):
            filename_abs = os.path.abspath(filename)
            if not any(filename_abs.startswith(lp) for lp in lib_abs):
                continue
            try:
                analysis = cov._analyze(filename)
            except Exception:
                continue
            if not analysis.has_arcs:
                continue
            missing_arcs = analysis.arcs_missing()
            total_missing_arcs += len(missing_arcs)
            nm = int(analysis.numbers.n_missing_branches)
            if nm > 0:
                files_with_missing += 1
            mba = analysis.missing_branch_arcs()
            missing_branch_lines = sorted(mba.keys())[:80]
            branch_summary["files"][filename_abs] = {
                "n_branches": int(analysis.numbers.n_branches),
                "n_missing_branches": nm,
                "missing_arcs_sample": [list(pair) for pair in missing_arcs[:25]],
                "missing_branch_lines": missing_branch_lines,
            }
        branch_summary["totals"] = {
            "files_measured": len(branch_summary["files"]),
            "files_with_missing_branches": files_with_missing,
            "missing_arcs": total_missing_arcs,
        }
    else:
        branch_summary["totals"] = {
            "files_measured": 0,
            "files_with_missing_branches": 0,
            "missing_arcs": 0,
        }

    payload = {"lines": covered_lines, "branch_summary": branch_summary}
    print("__AUTOTRIMMER_COVERAGE__=" + json.dumps(payload, sort_keys=True))


if __name__ == "__main__":
    if "--trace-subprocess" in sys.argv:
        args = sys.argv[1:]
        target_script = args[args.index("--target-script") + 1]
        lib_index = args.index("--library-paths") + 1
        library_paths = args[lib_index:]
        branch_on = True
        if "--branch-coverage" in args:
            bc_idx = args.index("--branch-coverage") + 1
            if bc_idx < len(args):
                try:
                    branch_on = bool(int(args[bc_idx]))
                except Exception:
                    branch_on = True
        _run_trace_subprocess(target_script, library_paths, branch_on)
