import json
import os

from core.library_filter import (
    apply_support_only_high_risk_filter,
    collect_root_filter_metrics,
)


def _write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_direct_import_high_risk_root_is_not_filtered(tmp_path):
    target = tmp_path / "case"
    target.mkdir()
    _write(target / "lambda.py", "import numpy\n")
    numpy = target / "site-packages" / "numpy"
    _write(numpy / "__init__.py", "import importlib\nx = importlib.import_module('math')\n")
    _write(numpy / "_core.cpython-310-x86_64-linux-gnu.so", "")
    manifest = {
        "lambda_imports": ["numpy"],
        "library_paths": [str(numpy)],
        "copy_paths": [str(numpy)],
    }
    (target / "autotrim_library_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    filtered, profile = apply_support_only_high_risk_filter(
        [str(numpy)],
        {"numpy": set()},
        str(target / "lambda.py"),
    )

    assert filtered == [os.path.abspath(numpy)]
    assert profile["excluded_trim_roots"] == []
    assert profile["root_metrics"][0]["direct_import"] is True
    assert profile["root_metrics"][0]["skip_trim"] is False


def test_support_only_strong_risk_roots_are_filtered(tmp_path):
    target = tmp_path / "case"
    target.mkdir()
    _write(target / "lambda.py", "import spacy\n")
    spacy = target / "site-packages" / "spacy"
    libs = target / "site-packages" / "numpy.libs"
    tooling = target / "site-packages" / "_distutils_hack"
    _write(spacy / "__init__.py", "def load(): return None\n")
    libs.mkdir(parents=True)
    _write(tooling / "__init__.py", "x = 1\n")
    manifest = {
        "lambda_imports": ["spacy"],
        "library_paths": [str(spacy), str(libs), str(tooling)],
        "copy_paths": [str(spacy), str(libs), str(tooling)],
    }
    (target / "autotrim_library_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    filtered, profile = apply_support_only_high_risk_filter(
        [str(spacy), str(libs), str(tooling)],
        {"spacy": {"load"}, "numpy.libs": set(), "_distutils_hack": set()},
        str(target / "lambda.py"),
    )

    assert filtered == [os.path.abspath(spacy)]
    excluded_names = {item["root_name"] for item in profile["excluded_trim_roots"]}
    assert excluded_names == {"numpy.libs", "_distutils_hack"}


def test_support_only_low_risk_root_is_not_filtered(tmp_path):
    target = tmp_path / "case"
    target.mkdir()
    low = target / "site-packages" / "small_dep"
    _write(low / "__init__.py", "VALUE = 1\n")

    metrics = collect_root_filter_metrics(
        [str(low)],
        {"small_dep": set()},
        {"app"},
    )

    assert metrics[0].support_only is True
    assert metrics[0].high_risk is False
    assert metrics[0].skip_trim is False


def test_requirement_declared_root_is_not_support_only(tmp_path):
    target = tmp_path / "case"
    target.mkdir()
    _write(target / "lambda.py", "import joblib\n")
    sklearn = target / "site-packages" / "sklearn"
    _write(sklearn / "__init__.py", "def f(): return None\n")
    for idx in range(10):
        _write(sklearn / f"_native{idx}.cpython-310-x86_64-linux-gnu.so", "")
    manifest = {
        "lambda_imports": ["joblib"],
        "requirements_seed_distributions": ["scikit-learn"],
        "library_paths": [str(sklearn)],
        "copy_paths": [str(sklearn)],
    }
    (target / "autotrim_library_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    filtered, profile = apply_support_only_high_risk_filter(
        [str(sklearn)],
        {"sklearn": set()},
        str(target / "lambda.py"),
    )

    assert filtered == [os.path.abspath(sklearn)]
    assert profile["root_metrics"][0]["requirement_declared"] is True
    assert profile["root_metrics"][0]["support_only"] is False
    assert profile["root_metrics"][0]["high_risk"] is True
    assert profile["root_metrics"][0]["skip_trim"] is False


def test_top_level_six_py_is_filtered(tmp_path):
    target = tmp_path / "case"
    target.mkdir()
    _write(target / "lambda.py", "import six\n")
    six = target / "site-packages" / "six.py"
    _write(six, "string_types = (str,)\n")
    manifest = {
        "lambda_imports": ["six"],
        "library_paths": [str(six)],
        "copy_paths": [str(six)],
    }
    (target / "autotrim_library_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    filtered, profile = apply_support_only_high_risk_filter(
        [str(six)],
        {"six": {"string_types"}},
        str(target / "lambda.py"),
    )

    assert filtered == []
    assert profile["excluded_trim_roots"][0]["root_name"] == "six"
    assert profile["excluded_trim_roots"][0]["is_protected_single_file"] is True
    assert profile["excluded_trim_roots"][0]["decision_reasons"] == ["protected_single_file_root"]


def test_library_allowlist_keeps_support_only_high_risk_root(tmp_path):
    target = tmp_path / "case"
    target.mkdir()
    _write(target / "lambda.py", "import joblib\n")
    numpy = target / "site-packages" / "numpy"
    _write(numpy / "__init__.py", "import importlib\nx = importlib.import_module('math')\n")
    for idx in range(10):
        _write(numpy / f"_native{idx}.cpython-310-x86_64-linux-gnu.so", "")
    manifest = {
        "lambda_imports": ["joblib"],
        "library_allowlist": ["numpy"],
        "library_paths": [str(numpy)],
        "copy_paths": [str(numpy)],
    }
    (target / "autotrim_library_manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    filtered, profile = apply_support_only_high_risk_filter(
        [str(numpy)],
        {"numpy": set()},
        str(target / "lambda.py"),
    )

    assert filtered == [os.path.abspath(numpy)]
    assert profile["library_allowlist"] == ["numpy"]
    assert profile["root_metrics"][0]["support_only"] is True
    assert profile["root_metrics"][0]["skip_trim"] is True
    assert profile["excluded_trim_roots"] == []
