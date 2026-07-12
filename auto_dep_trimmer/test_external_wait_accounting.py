
import json
import textwrap

from core.oracle_external import adjusted_seconds, parse_external_wait_seconds
from pipeline.trim import run_entry_script_oracle
from core.tracer import Tracer


def _marker(seconds, service="s3", operation="GetObject"):
    return "[AUTO_TRIM][EXTERNAL_WAIT] " + json.dumps(
        {"service": service, "operation": operation, "seconds": seconds}
    )


def test_parse_external_wait_sums_markers_and_filters_service():
    text = "\n".join([
        "noise",
        _marker(1.25),
        _marker(2.5, operation="PutObject"),
        _marker(7.0, service="dynamodb"),
        "[AUTO_TRIM][EXTERNAL_WAIT] not-json",
    ])
    assert parse_external_wait_seconds(text) == 10.75
    assert parse_external_wait_seconds(text, service="s3") == 3.75
    assert parse_external_wait_seconds(text, service="dynamodb") == 7.0


def test_adjusted_seconds_clamps_at_zero():
    assert adjusted_seconds(10, 3.5) == 6.5
    assert adjusted_seconds(2, 5) == 0.0


def test_run_entry_script_oracle_reports_external_wait_from_stdout_and_stderr(tmp_path):
    entry = tmp_path / "entry.py"
    entry.write_text(
        "import sys\n"
        f"print({_marker(0.4)!r})\n"
        f"print({_marker(0.6)!r}, file=sys.stderr)\n"
    )
    ok, detail = run_entry_script_oracle(str(entry))
    assert ok
    assert abs(detail["external_wait_seconds"] - 1.0) < 1e-9


def test_tracer_subprocess_keeps_tool_pythonpath_and_counts_external_wait(tmp_path, monkeypatch):
    lib = tmp_path / "libpkg"
    lib.mkdir()
    (lib / "__init__.py").write_text("def f():\n    return 1\n")
    entry = tmp_path / "entry.py"
    entry.write_text(
        "import sys\n"
        "import libpkg\n"
        f"print({_marker(0.125)!r}, file=sys.stderr)\n"
        "print(libpkg.f())\n"
    )
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    tracer = Tracer(str(entry), [str(lib)])
    covered = tracer.run_trace()
    assert str(lib / "__init__.py") in covered
    assert abs(tracer.external_wait_seconds - 0.125) < 1e-9
