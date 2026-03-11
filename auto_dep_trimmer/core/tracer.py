import importlib.util
import json
import os
import subprocess
import sys

import coverage


class Tracer:
    TRACE_TIMEOUT_SECONDS = 300

    def __init__(self, target_script_path, library_paths):
        self.target_script = os.path.abspath(target_script_path)
        self.library_paths = [os.path.abspath(p) for p in library_paths]
        self.covered_lines = {}

    def run_trace(self):
        print(f"Tracing {self.target_script}...")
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
            proc = subprocess.run(
                command,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                check=False,
                timeout=self.TRACE_TIMEOUT_SECONDS,
            )
            if proc.stdout:
                self._parse_subprocess_output(proc.stdout)
        except subprocess.TimeoutExpired:
            print("Error during tracing execution: tracing subprocess timed out")

        return self.covered_lines

    def _parse_subprocess_output(self, stdout):
        marker = "__AUTOTRIMMER_COVERAGE__="
        coverage_payload = None
        passthrough_lines = []
        for line in stdout.splitlines():
            if line.startswith(marker):
                coverage_payload = line[len(marker):]
            else:
                passthrough_lines.append(line)

        if passthrough_lines:
            rendered = "\n".join(passthrough_lines)
            print(rendered, end="" if rendered.endswith("\n") else "\n")

        if coverage_payload:
            try:
                raw = json.loads(coverage_payload)
                self.covered_lines = {path: set(lines) for path, lines in raw.items()}
            except Exception as e:
                print(f"Failed to parse tracing output: {e}")


def _run_trace_subprocess(target_script, library_paths):
    cov = coverage.Coverage(source=library_paths)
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

    cov.load()
    for filename in cov.get_data().measured_files():
        if any(filename.startswith(lp) for lp in library_paths):
            lines = cov.get_data().lines(filename)
            covered_lines[filename] = sorted(lines or [])

    for _, module in sys.modules.items():
        if hasattr(module, "__file__") and module.__file__:
            filepath = os.path.abspath(module.__file__)
            if filepath.endswith(".py") and any(filepath.startswith(lp) for lp in library_paths):
                covered_lines.setdefault(filepath, [])

    print("__AUTOTRIMMER_COVERAGE__=" + json.dumps(covered_lines, sort_keys=True))


if __name__ == "__main__":
    if "--trace-subprocess" in sys.argv:
        args = sys.argv[1:]
        target_script = args[args.index("--target-script") + 1]
        lib_index = args.index("--library-paths") + 1
        library_paths = args[lib_index:]
        _run_trace_subprocess(target_script, library_paths)
