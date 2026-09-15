import logging
from io import StringIO
from types import SimpleNamespace

from pipeline import trim


def test_pipeline_passes_all_library_paths_to_hdd(monkeypatch, tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    lambda_script = app / "lambda.py"
    entry_script = app / "lambda_autotrim_entry.py"
    lambda_script.write_text("def handler(event, context):\n    return 'ok'\n", encoding="utf-8")
    entry_script.write_text("print('ok')\n", encoding="utf-8")

    first_lib = tmp_path / "site-packages" / "first_lib"
    second_lib = tmp_path / "site-packages" / "second_lib"
    first_lib.mkdir(parents=True)
    second_lib.mkdir(parents=True)
    (first_lib / "__init__.py").write_text("x = 1\n", encoding="utf-8")
    (second_lib / "__init__.py").write_text("x = 2\n", encoding="utf-8")
    library_paths = [str(first_lib), str(second_lib)]

    seen = {"tracer": [], "usage": [], "graph": [], "hdd": []}

    monkeypatch.delenv("AUTO_TRIMMER_DISABLE_RISK_ANALYSIS", raising=False)
    monkeypatch.setenv("AUTO_TRIMMER_STRATEGY", "conservative")
    monkeypatch.setattr("support.library_backup.cleanup_original_backups", lambda paths: None)
    monkeypatch.setattr("support.library_backup.backup_original_libraries", lambda paths: None)
    monkeypatch.setattr("support.library_backup.restore_original_libraries", lambda paths: None)

    class FakeTracer:
        def __init__(self, entry, libs):
            seen["tracer"] = list(libs)
            self.external_wait_seconds = 0.0

        def run_trace(self):
            return {}

    monkeypatch.setattr("core.tracer.Tracer", FakeTracer)

    def fake_usage(lambda_path, libs):
        seen["usage"] = list(libs)
        return {}

    monkeypatch.setattr("core.usage.analyze_target_usage", fake_usage)

    class FakeSymbolGraph:
        def __init__(self, libs, covered, usage):
            seen["graph"] = list(libs)
            self.live_graph_symbols = set()
            self.module_infos = {}
            self.path_to_module = {}

        def module_live_graph_symbols(self, module_name):
            return set()

    monkeypatch.setattr("core.symbol_graph.LibrarySymbolGraph", FakeSymbolGraph)
    monkeypatch.setattr(
        trim,
        "analyze_risk",
        lambda libs, entry, graph, logger: SimpleNamespace(
            allow_aggressive=False,
            to_jsonable=lambda: {"allow_aggressive": False},
        ),
    )
    monkeypatch.setattr("core.dead_code_elim.run_function_dead_code_elimination", lambda libs, logger: None)
    monkeypatch.setattr(trim, "run_entry_script_oracle", lambda entry: (True, {"external_wait_seconds": 0.0}))

    class FakeHDD:
        def __init__(self, entry, libs, **kwargs):
            seen["hdd"] = list(libs)

        def prune(self, covered):
            return True

        def cleanup(self):
            pass

        def get_oracle_stats(self):
            return {}

        def get_last_oracle_error(self):
            return ""

        def get_last_failure_metadata(self):
            return {}

        def get_stmt_type_stats(self):
            return {}

        def get_library_timing_stats(self):
            return {}

        def dump_stmt_type_report(self):
            return "stmt stats"

        def dump_library_timing_report(self):
            return "library timing stats"

    monkeypatch.setattr("core.hdd.HDDController", FakeHDD)

    logger = logging.getLogger("test-pipeline-all-library-paths")
    logger.setLevel(logging.INFO)
    log_stream = StringIO()
    log_handler = logging.StreamHandler(log_stream)
    logger.addHandler(log_handler)
    try:
        ok, artifacts = trim.run_trim_passes(
            str(lambda_script),
            str(entry_script),
            library_paths,
            logger,
        )
    finally:
        logger.removeHandler(log_handler)

    assert ok is True
    for stage in ("tracer", "usage", "graph", "hdd"):
        assert seen[stage] == library_paths
    assert not any(key.endswith("_profile") for key in artifacts)
    assert not any(
        record["stage"].rsplit(".", 1)[-1].lower() == "filter"
        for record in artifacts["stage_timings"]["stages"]
    )
    assert not any(
        path.name.endswith("_profile.json") and "filter" in path.name
        for path in app.iterdir()
    )
