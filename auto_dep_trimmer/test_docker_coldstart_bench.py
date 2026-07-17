import io
import json
from pathlib import Path

from scripts import docker_deploy
from scripts import docker_coldstart_bench as bench


class _Payload:
    def __init__(self, obj):
        self._buf = io.StringIO(json.dumps(obj))

    def read(self):
        return self._buf.read()


class _Client:
    def __init__(self, response):
        self.response = response

    def invoke(self, **kwargs):
        return self.response


def test_resolve_app_dir_for_payload_handles_timestamped_trimmed_name():
    app_dir = bench.resolve_app_dir_for_payload("textblob-trimmed-20260709-103620")
    assert app_dir == str(Path(bench.BENCHMARK_ROOT) / "textblob")


def test_load_test_event_reads_timestamped_trimmed_payload():
    event = bench.load_test_event("textblob-trimmed-20260709-103620")
    assert isinstance(event, dict)
    assert event.get("text")


def test_load_test_event_prefers_explicit_benchmark_dir_name(tmp_path, monkeypatch):
    root = tmp_path / "bench"
    app = root / "demo_app"
    app.mkdir(parents=True)
    (app / "data.json").write_text(json.dumps({"tests": [{"event": {"text": "ok"}}]}))
    monkeypatch.setattr(bench, "BENCHMARK_ROOT", str(root))

    assert bench.resolve_app_dir_for_payload("demo_app") == str(app)
    assert bench.load_test_event("demo_app") == {"text": "ok"}


def test_invoke_and_collect_discards_function_error():
    client = _Client({
        "FunctionError": "Unhandled",
        "Payload": _Payload({"errorMessage": "boom"}),
    })
    assert bench.invoke_and_collect(client, "demo", {"x": 1}) is None


def test_deploy_coldstart_benchmark_defaults_to_project_output_dir(tmp_path, monkeypatch):
    app_dir = tmp_path / "demo"
    app_dir.mkdir()
    data_path = app_dir / "data.json"
    data_path.write_text(json.dumps({"tests": [{"event": {"x": 1}}]}))
    output_dir = tmp_path / "demo-trimmed-20260717-120000"
    calls = []

    def fake_run(cmd, check):
        calls.append((cmd, check))

    monkeypatch.setattr(docker_deploy.subprocess, "run", fake_run)

    returned = docker_deploy.run_coldstart_benchmark(
        function_name="demo-trimmed-20260717-120000",
        app_dir=str(app_dir),
        region="us-east-1",
        iterations=100,
        output_dir=str(output_dir),
    )

    assert returned == str(output_dir)
    cmd = calls[0][0]
    assert "--output-dir" in cmd
    assert cmd[cmd.index("--output-dir") + 1] == str(output_dir)
