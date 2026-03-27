import importlib.util
import json
import os
import time
import subprocess
import sys
import threading
from typing import Any, Dict

import coverage


def _read_pipe_to_buffer(pipe, buffer_list, encoding="utf-8", errors="replace"):
    """Read from pipe into buffer_list in a thread so the pipe never blocks the child."""
    try:
        with pipe:
            for line in iter(pipe.readline, ""):
                buffer_list.append(line)
            # readline returns '' when pipe is closed; decode if we read bytes
            if buffer_list and isinstance(buffer_list[0], bytes):
                buffer_list[:] = [line.decode(encoding, errors=errors) for line in buffer_list]
    except Exception:
        pass


def _trace_branch_coverage_enabled() -> bool:
    return os.environ.get("AUTO_TRIMMER_TRACE_BRANCH_COVERAGE", "0").strip().lower() in (
        "1",
        "true",
        "yes",
        "on",
    )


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
                bufsize=1,
                cwd=script_dir,
            )
            out_lines = []
            reader = threading.Thread(target=_read_pipe_to_buffer, args=(proc.stdout, out_lines))
            reader.daemon = True
            reader.start()
            try:
                proc.wait(timeout=self.TRACE_TIMEOUT_SECONDS)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
                print("Error during tracing execution: tracing subprocess timed out")
                return self.covered_lines
            reader.join(timeout=2.0)
            stdout_text = "".join(out_lines) if out_lines else ""
            if stdout_text:
                self._parse_subprocess_output(stdout_text)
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


def _run_trace_subprocess(target_script, library_paths):
    lib_abs = [os.path.abspath(p) for p in library_paths]
    branch_on = _trace_branch_coverage_enabled()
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
    except Exception as e:
        print(f"Warning: failed to write coverage.json: {e}")

    cov.load()
    data = cov.get_data()
    for filename in data.measured_files():
        if any(filename.startswith(lp) for lp in lib_abs):
            lines = data.lines(filename)
            covered_lines[filename] = sorted(lines or [])

    for _, module in sys.modules.items():
        if hasattr(module, "__file__") and module.__file__:
            filepath = os.path.abspath(module.__file__)
            if filepath.endswith(".py") and any(filepath.startswith(lp) for lp in lib_abs):
                covered_lines.setdefault(filepath, [])

    branch_summary: dict = {"enabled": branch_on, "files": {}, "totals": {}}
    if branch_on and data.has_arcs():
        total_missing_arcs = 0
        files_with_missing = 0
        for filename in sorted(data.measured_files()):
            if not any(filename.startswith(lp) for lp in lib_abs):
                continue
            try:
                analysis = cov._analyze(filename)
            except Exception:
                continue
            if not analysis.has_arcs():
                continue
            missing_arcs = analysis.arcs_missing()
            total_missing_arcs += len(missing_arcs)
            nm = int(analysis.numbers.n_missing_branches)
            if nm > 0:
                files_with_missing += 1
            mba = analysis.missing_branch_arcs()
            missing_branch_lines = sorted(mba.keys())[:80]
            branch_summary["files"][filename] = {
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
        _run_trace_subprocess(target_script, library_paths)
