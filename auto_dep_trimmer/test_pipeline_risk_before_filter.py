import logging
from types import SimpleNamespace

from pipeline import trim


def test_risk_analyzer_runs_before_library_filter(monkeypatch, tmp_path):
    app = tmp_path / "app"
    app.mkdir()
    lambda_script = app / "lambda.py"
    entry_script = app / "lambda_autotrim_entry.py"
    lambda_script.write_text("def handler(event, context):\n    return 'ok'\n", encoding="utf-8")
    entry_script.write_text("print('ok')\n", encoding="utf-8")

    safe_lib = tmp_path / "site-packages" / "safe_lib"
    risky_lib = tmp_path / "site-packages" / "risky_lib"
    safe_lib.mkdir(parents=True)
    risky_lib.mkdir(parents=True)
    (safe_lib / "__init__.py").write_text("x = 1\n", encoding="utf-8")
    (risky_lib / "__init__.py").write_text("x = 1\n", encoding="utf-8")

    order = []
    risk_seen_paths = []
    filter_seen_paths = []
    hdd_seen_paths = []

    monkeypatch.setattr("support.library_backup.cleanup_original_backups", lambda paths: None)
    monkeypatch.setattr("support.library_backup.backup_original_libraries", lambda paths: None)
    monkeypatch.setattr("support.library_backup.restore_original_libraries", lambda paths: None)

    class FakeTracer:
        def __init__(self, entry, libs):
            self.external_wait_seconds = 0.0

        def run_trace(self):
            return {}

    monkeypatch.setattr("core.tracer.Tracer", FakeTracer)
    monkeypatch.setattr("core.usage.analyze_target_usage", lambda lambda_path, libs: {"safe_lib": True})

    class FakeSymbolGraph:
        def __init__(self, libs, covered, usage):
            order.append("symbol_graph")
            self.libs = list(libs)
            self.live_graph_symbols = set()
            self.module_infos = {}

        def module_live_graph_symbols(self, module_name):
            return set()

    monkeypatch.setattr("core.symbol_graph.LibrarySymbolGraph", FakeSymbolGraph)

    def fake_analyze_risk(libs, entry, graph, logger):
        order.append("risk")
        risk_seen_paths.extend(libs)
        return SimpleNamespace(
            allow_aggressive=False,
            to_jsonable=lambda: {"allow_aggressive": False},
        )

    monkeypatch.setattr(trim, "analyze_risk", fake_analyze_risk)

    def fake_filter(libs, usage, lambda_path, logger):
        order.append("filter")
        filter_seen_paths.extend(libs)
        return [str(safe_lib)], {"excluded": [str(risky_lib)]}

    monkeypatch.setattr("core.library_filter.apply_support_only_high_risk_filter", fake_filter)
    monkeypatch.setattr(
        trim,
        "build_static_gate",
        lambda libs, graph, risk, logger, strategy: SimpleNamespace(to_jsonable=lambda: {}),
    )
    monkeypatch.setattr("core.dead_code_elim.run_function_dead_code_elimination", lambda libs, logger: None)
    monkeypatch.setattr(trim, "run_entry_script_oracle", lambda entry: (True, {"external_wait_seconds": 0.0}))

    class FakeHDD:
        def __init__(self, entry, libs, **kwargs):
            hdd_seen_paths.extend(libs)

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

    ok, _ = trim.run_trim_passes(
        str(lambda_script),
        str(entry_script),
        [str(safe_lib), str(risky_lib)],
        logging.getLogger("test-risk-before-filter"),
    )

    assert ok is True
    assert order.index("risk") < order.index("filter")
    assert risk_seen_paths == [str(safe_lib), str(risky_lib)]
    assert filter_seen_paths == [str(safe_lib), str(risky_lib)]
    assert hdd_seen_paths == [str(safe_lib)]
