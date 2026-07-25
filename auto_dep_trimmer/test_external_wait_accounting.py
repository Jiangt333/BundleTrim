
import json
import textwrap
from pathlib import Path

from core.oracle_external import adjusted_seconds, parse_external_wait_seconds
from pipeline.trim import run_entry_script_oracle
from core.tracer import Tracer


def _marker(seconds, service="http", operation="GET"):
    return "[AUTO_TRIM][EXTERNAL_WAIT] " + json.dumps(
        {"service": service, "operation": operation, "seconds": seconds}
    )


def test_parse_external_wait_sums_all_markers():
    text = "\n".join([
        "noise",
        _marker(1.25),
        _marker(2.5, operation="POST"),
        _marker(7.0),
        "[AUTO_TRIM][EXTERNAL_WAIT] not-json",
    ])
    assert parse_external_wait_seconds(text) == 10.75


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


def test_tracer_timeout_exports_partial_coverage(tmp_path, monkeypatch):
    lib = tmp_path / "slowpkg"
    lib.mkdir()
    (lib / "__init__.py").write_text("def touched():\n    return 42\n")
    entry = tmp_path / "entry.py"
    entry.write_text(
        "import time\n"
        "import slowpkg\n"
        "slowpkg.touched()\n"
        "time.sleep(10)\n"
    )
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    monkeypatch.setattr(Tracer, "TRACE_TIMEOUT_SECONDS", 1)

    tracer = Tracer(str(entry), [str(lib)])
    covered = tracer.run_trace()

    assert str(lib / "__init__.py") in covered
    assert covered[str(lib / "__init__.py")]


def test_generated_entry_records_urllib3_external_wait(tmp_path, monkeypatch):
    from utils.lambda_main import prepare_entry_script

    lambda_py = tmp_path / "lambda.py"
    lambda_py.write_text(
        "import urllib3\n"
        "def handler(event, context=None):\n"
        "    urllib3.connectionpool.HTTPConnectionPool.urlopen(pool, 'GET', '/')\n"
        "    return 'ok'\n"
    )
    (tmp_path / "data.json").write_text('{"event": {}}')
    entry = prepare_entry_script(str(lambda_py))

    class Pool:
        pass

    def fake_urlopen(self, method, url, *args, **kwargs):
        return b"ok"

    import urllib3.connectionpool
    monkeypatch.setattr(urllib3.connectionpool.HTTPConnectionPool, "urlopen", fake_urlopen)
    ns = {"__name__": "entry_under_test", "pool": Pool()}
    exec(Path(entry).read_text(), ns)
    ns["_install_urllib3_wait_instrumentation"]()
    before = ns["_external_wait_snapshot"]()
    urllib3.connectionpool.HTTPConnectionPool.urlopen(Pool(), "GET", "/")
    after = ns["_external_wait_snapshot"]()
    assert after.get("http", 0.0) > before.get("http", 0.0)


def test_generated_entry_has_no_s3_specific_external_wait_patch(tmp_path):
    from utils.lambda_main import prepare_entry_script

    lambda_py = tmp_path / "lambda.py"
    lambda_py.write_text("def handler(event, context=None):\n    return 'ok'\n")
    (tmp_path / "data.json").write_text('{"event": {}}')
    entry = prepare_entry_script(str(lambda_py))
    text = Path(entry).read_text()

    assert "botocore.client" not in text
    assert "BaseClient" not in text
    assert '_record_external_wait("s3"' not in text
    assert "_EXTERNAL_WAIT_TOTALS = {}" in text


def test_generated_entry_records_requests_external_wait_and_does_not_override_explicit_timeout(tmp_path, monkeypatch):
    from utils.lambda_main import prepare_entry_script

    lambda_py = tmp_path / "lambda.py"
    lambda_py.write_text("def handler(event, context=None):\n    return 'ok'\n")
    (tmp_path / "data.json").write_text('{"event": {}}')
    entry = prepare_entry_script(str(lambda_py))

    seen = {}

    def fake_request(self, method, url, **kwargs):
        seen.update(kwargs)
        return object()

    import requests.sessions
    monkeypatch.setattr(requests.sessions.Session, "request", fake_request)
    ns = {"__name__": "entry_under_test"}
    exec(Path(entry).read_text(), ns)
    ns["_install_requests_wait_instrumentation"]()
    before = ns["_external_wait_snapshot"]()
    requests.sessions.Session().request("GET", "https://example.com", timeout=7)
    after = ns["_external_wait_snapshot"]()
    assert seen["timeout"] == 7
    assert after.get("http", 0.0) > before.get("http", 0.0)


def test_generated_entry_records_urllib_request_external_wait(tmp_path, monkeypatch):
    from utils.lambda_main import prepare_entry_script

    lambda_py = tmp_path / "lambda.py"
    lambda_py.write_text("def handler(event, context=None):\n    return 'ok'\n")
    (tmp_path / "data.json").write_text('{"event": {}}')
    entry = prepare_entry_script(str(lambda_py))

    seen = {}

    def fake_urlopen(url, data=None, timeout=None, *args, **kwargs):
        seen["timeout"] = timeout
        return object()

    import urllib.request
    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    ns = {"__name__": "entry_under_test"}
    exec(Path(entry).read_text(), ns)
    ns["_install_urllib_request_wait_instrumentation"]()
    before = ns["_external_wait_snapshot"]()
    urllib.request.urlopen("https://example.com")
    after = ns["_external_wait_snapshot"]()
    assert seen["timeout"] == 30.0
    assert after.get("http", 0.0) > before.get("http", 0.0)
