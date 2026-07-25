import importlib.util
import json
import os
import signal
import time
import subprocess
import sys
from typing import Any, Dict, List

import coverage

try:
    from core.oracle_external import parse_external_wait_seconds
except ModuleNotFoundError:
    _tool_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    if _tool_root not in sys.path:
        sys.path.insert(0, _tool_root)
    from core.oracle_external import parse_external_wait_seconds


class Tracer:
    # Coverage instrumentation can be very slow for ML stacks; use env to override.
    TRACE_TIMEOUT_SECONDS = int(os.environ.get("AUTO_TRIMMER_TRACE_TIMEOUT", "1200"))

    def __init__(self, target_script_path, library_paths):
        self.target_script = os.path.abspath(target_script_path)
        self.library_paths = [os.path.abspath(p) for p in library_paths]
        self.covered_lines = {}
        self.external_wait_seconds = 0.0

    def run_trace(self):
        script_dir = os.path.dirname(self.target_script)
        print(f"Tracing {self.target_script}... (cwd={script_dir}, python={sys.executable})")
        command = [
            sys.executable,
            os.path.abspath(__file__),
            "--trace-subprocess",
            "--target-script",
            self.target_script,
            "--library-paths",
            *self.library_paths,
        ]

        try:
            env = os.environ.copy()
            tool_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            old_pythonpath = env.get("PYTHONPATH", "")
            env["PYTHONPATH"] = tool_root if not old_pythonpath else tool_root + os.pathsep + old_pythonpath
            proc = subprocess.Popen(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                cwd=script_dir,
                env=env,
            )
            try:
                stdout_text, _ = proc.communicate(timeout=self.TRACE_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    stdout_text, _ = proc.communicate(timeout=30)
                except Exception:
                    proc.kill()
                    try:
                        stdout_text, _ = proc.communicate(timeout=10)
                    except Exception:
                        stdout_text = ""
                print("Error during tracing execution: tracing subprocess timed out")
                if stdout_text:
                    self._parse_subprocess_output(stdout_text)
                if _needs_coverage_fallback(self.covered_lines):
                    self._maybe_rebuild_from_coverage_json(script_dir)
                return self.covered_lines
            if stdout_text:
                self._parse_subprocess_output(stdout_text)

            # Fallback: if marker payload was incomplete/malformed, but
            # the subprocess wrote `coverage.json`, rebuild covered_lines.
            if _needs_coverage_fallback(self.covered_lines):
                self._maybe_rebuild_from_coverage_json(script_dir)
        except Exception as e:
            print(f"Error during tracing execution: {e}")

        return self.covered_lines

    def _parse_subprocess_output(self, stdout):
        self.external_wait_seconds += parse_external_wait_seconds(stdout)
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

        if coverage_payload:
            try:
                raw = json.loads(coverage_payload)
                if isinstance(raw, dict) and "lines" in raw:
                    lines_payload = raw["lines"]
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
            self.covered_lines = build_covered_lines_from_coverage_json(
                cov_json,
                library_paths=self.library_paths,
                script_dir=script_dir,
            )
            print(f"[Tracer] Rebuilt covered_lines from {cov_json_path}")
        except Exception as e:
            print(f"[Tracer] Fallback rebuild from coverage.json failed: {e}")


def _needs_coverage_fallback(covered_lines: Dict[str, set]) -> bool:
    # If there are no covered lines, payload may be truncated.
    if not covered_lines:
        return True
    return False


def build_covered_lines_from_coverage_json(
    coverage_json: Dict[str, Any],
    library_paths: List[str],
    script_dir: str,
) -> Dict[str, set]:
    """
    Convert a `coverage.json` snapshot into the internal covered-lines shape.

    Note: coverage.json typically uses file keys relative to the trace script dir;
    we normalize to absolute paths to match `library_paths`.
    """
    lib_abs = [os.path.abspath(p) for p in library_paths]
    files = coverage_json.get("files") or {}

    covered_lines: Dict[str, set] = {}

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

    return covered_lines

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
) -> None:
    """Library tracing subprocess."""
    lib_abs = [os.path.abspath(p) for p in library_paths]
    script_dir = os.path.dirname(target_script)
    cov = coverage.Coverage(source=lib_abs)
    covered_lines = {}
    coverage_started = False
    coverage_emitted = False

    def _collect_covered_lines() -> Dict[str, List[int]]:
        collected: Dict[str, List[int]] = {}
        try:
            cov.load()
            data = cov.get_data()
            for filename in data.measured_files():
                filename_abs = os.path.abspath(filename)
                if any(filename_abs.startswith(lp) for lp in lib_abs):
                    lines = data.lines(filename)
                    collected[filename_abs] = sorted(lines or [])
        except Exception as e:
            print(f"Warning: failed to collect coverage data: {e}")
        return collected

    def _write_coverage_json() -> None:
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

    def _stop_save_emit_coverage() -> None:
        nonlocal coverage_started, coverage_emitted, covered_lines
        if coverage_emitted:
            return
        if coverage_started:
            try:
                cov.stop()
            except Exception as e:
                print(f"Warning: failed to stop coverage: {e}")
            try:
                cov.save()
            except Exception as e:
                print(f"Warning: failed to save coverage: {e}")
        _write_coverage_json()
        covered_lines = _collect_covered_lines()
        print("__AUTOTRIMMER_COVERAGE__=" + json.dumps({"lines": covered_lines}, sort_keys=True))
        sys.stdout.flush()
        coverage_emitted = True

    def _handle_termination(signum, frame):
        print(f"Tracing subprocess received signal {signum}; exporting partial coverage.")
        _stop_save_emit_coverage()
        raise SystemExit(124)

    signal.signal(signal.SIGTERM, _handle_termination)
    # 生成 .coverage 文件
    cov.start()
    coverage_started = True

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
        _stop_save_emit_coverage()


if __name__ == "__main__":
    if "--trace-subprocess" in sys.argv:
        args = sys.argv[1:]
        target_script = args[args.index("--target-script") + 1]
        lib_index = args.index("--library-paths") + 1
        library_paths = args[lib_index:]
        _run_trace_subprocess(target_script, library_paths)
