import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(__file__))

import main


class FakeDist:
    def __init__(self, name, files, requires=None, base=""):
        self.metadata = {"Name": name}
        self.files = files
        self.requires = requires or []
        self._base = base

    def locate_file(self, path):
        return os.path.join(self._base, str(path))


class FakeMetadata:
    def __init__(self, packages_map, dists):
        self._packages_map = packages_map
        self._dists = dists

    def packages_distributions(self):
        return self._packages_map

    def distributions(self):
        return self._dists


def test_dist_names_for_imports_uses_record_fallback_when_top_level_map_missing(monkeypatch):
    fake = FakeMetadata(
        packages_map={},
        dists=[
            FakeDist(
                "scikit-image",
                [
                    "scikit_image-0.24.0.dist-info/METADATA",
                    "scikit_image-0.24.0.dist-info/RECORD",
                    "skimage/__init__.py",
                    "skimage/io/__init__.py",
                ],
            )
        ],
    )
    monkeypatch.setattr(main, "importlib_metadata", fake)

    assert main._dist_names_for_imports(["skimage"]) == ["scikit-image"]


def test_dist_names_for_imports_falls_back_to_import_name_when_no_dist_mapping(monkeypatch):
    fake = FakeMetadata(packages_map={}, dists=[])
    monkeypatch.setattr(main, "importlib_metadata", fake)

    assert main._dist_names_for_imports(["numpy"]) == ["numpy"]


def test_record_import_names_ignore_dist_info_scripts_and_binary_roots():
    dist = FakeDist(
        "example",
        [
            "example-1.0.dist-info/METADATA",
            "bin/tool",
            "example_pkg/__init__.py",
            "single_module.py",
            "_native.cpython-310-x86_64-linux-gnu.so",
        ],
    )

    assert main._distribution_import_names_from_records(dist) == {"example_pkg", "single_module"}


def test_requirements_seed_expands_copy_closure_but_not_trim_roots(tmp_path, monkeypatch):
    site = tmp_path / "site-packages"
    for rel in [
        "joblib/__init__.py",
        "joblib-1.4.2.dist-info/METADATA",
        "sklearn/__init__.py",
        "scikit_learn-1.5.2.dist-info/METADATA",
        "numpy/__init__.py",
        "numpy-1.26.4.dist-info/METADATA",
        "scipy/__init__.py",
        "scipy-1.11.4.dist-info/METADATA",
        "threadpoolctl.py",
        "threadpoolctl-3.5.0.dist-info/METADATA",
    ]:
        path = site / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    target = tmp_path / "app"
    target.mkdir()
    (target / "lambda.py").write_text("import joblib\nfrom sklearn.externals import joblib as ext_joblib\n", encoding="utf-8")
    (target / "requirements.txt").write_text(
        "scikit-learn==1.5.2\njoblib==1.4.2\n",
        encoding="utf-8",
    )

    dists = [
        FakeDist(
            "joblib",
            ["joblib/__init__.py", "joblib-1.4.2.dist-info/METADATA"],
            base=str(site),
        ),
        FakeDist(
            "scikit-learn",
            ["sklearn/__init__.py", "scikit_learn-1.5.2.dist-info/METADATA"],
            requires=["numpy>=1.19.5", "scipy>=1.6.0", "joblib>=1.2.0", "threadpoolctl>=3.1.0"],
            base=str(site),
        ),
        FakeDist(
            "numpy",
            ["numpy/__init__.py", "numpy-1.26.4.dist-info/METADATA"],
            base=str(site),
        ),
        FakeDist(
            "scipy",
            ["scipy/__init__.py", "scipy-1.11.4.dist-info/METADATA"],
            requires=["numpy<1.28.0,>=1.21.6"],
            base=str(site),
        ),
        FakeDist(
            "threadpoolctl",
            ["threadpoolctl.py", "threadpoolctl-3.5.0.dist-info/METADATA"],
            base=str(site),
        ),
    ]
    fake = FakeMetadata(
        packages_map={
            "joblib": ["joblib"],
            "sklearn": ["scikit-learn"],
            "numpy": ["numpy"],
            "scipy": ["scipy"],
            "threadpoolctl": ["threadpoolctl"],
        },
        dists=dists,
    )
    monkeypatch.setattr(main, "importlib_metadata", fake)
    def fake_find_spec(name):
        origins = {
            "joblib": str(site / "joblib" / "__init__.py"),
            "sklearn": str(site / "sklearn" / "__init__.py"),
            "numpy": str(site / "numpy" / "__init__.py"),
            "scipy": str(site / "scipy" / "__init__.py"),
            "threadpoolctl": str(site / "threadpoolctl.py"),
        }
        origin = origins.get(name)
        return SimpleNamespace(origin=origin, submodule_search_locations=None) if origin else None
    monkeypatch.setattr(main.importlib.util, "find_spec", fake_find_spec)
    monkeypatch.setattr(main, "_collect_runtime_loaded_library_paths", lambda _lambda, _sites: ([], []))

    library_paths = main._collect_library_paths_from_site_packages(str(target))
    basenames = {os.path.basename(path) for path in library_paths}

    assert basenames == {"joblib", "sklearn"}

    manifest = (target / "autotrim_library_manifest.json").read_text(encoding="utf-8")
    assert "numpy" in manifest
    assert "scipy" in manifest
    assert "threadpoolctl.py" in manifest


def test_runtime_loaded_roots_are_trim_roots_without_direct_import(tmp_path, monkeypatch):
    site = tmp_path / "site-packages"
    for rel in [
        "appdep/__init__.py",
        "appdep-1.0.dist-info/METADATA",
        "runtime_dep/__init__.py",
        "runtime_dep-1.0.dist-info/METADATA",
    ]:
        path = site / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    target = tmp_path / "app"
    target.mkdir()
    (target / "lambda.py").write_text("import appdep\n", encoding="utf-8")

    dists = [
        FakeDist("appdep", ["appdep/__init__.py", "appdep-1.0.dist-info/METADATA"], base=str(site)),
        FakeDist("runtime-dep", ["runtime_dep/__init__.py", "runtime_dep-1.0.dist-info/METADATA"], base=str(site)),
    ]
    fake = FakeMetadata(packages_map={"appdep": ["appdep"]}, dists=dists)
    monkeypatch.setattr(main, "importlib_metadata", fake)
    monkeypatch.setattr(
        main.importlib.util,
        "find_spec",
        lambda name: SimpleNamespace(origin=str(site / name / "__init__.py"), submodule_search_locations=None)
        if name == "appdep" else None,
    )
    monkeypatch.setattr(
        main,
        "_collect_runtime_loaded_library_paths",
        lambda _lambda, _sites: ([str(site / "runtime_dep")], ["runtime_dep"]),
    )

    library_paths = main._collect_library_paths_from_site_packages(str(target))
    assert {os.path.basename(path) for path in library_paths} == {"appdep", "runtime_dep"}

    data = __import__("json").loads((target / "autotrim_library_manifest.json").read_text(encoding="utf-8"))
    assert [os.path.basename(path) for path in data["runtime_loaded_library_paths"]] == ["runtime_dep"]


def test_library_allowlist_filters_discovered_trim_roots(tmp_path, monkeypatch):
    site = tmp_path / "site-packages"
    for rel in [
        "joblib/__init__.py",
        "joblib-1.4.2.dist-info/METADATA",
        "sklearn/__init__.py",
        "scikit_learn-1.5.2.dist-info/METADATA",
        "numpy/__init__.py",
        "numpy.libs/libopenblas.so",
        "numpy-1.26.4.dist-info/METADATA",
        "scipy/__init__.py",
        "scipy-1.11.4.dist-info/METADATA",
        "threadpoolctl.py",
        "threadpoolctl-3.5.0.dist-info/METADATA",
    ]:
        path = site / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    target = tmp_path / "app"
    target.mkdir()
    (target / "lambda.py").write_text("import joblib\n", encoding="utf-8")
    (target / "requirements.txt").write_text(
        "scikit-learn==1.5.2\njoblib==1.4.2\n",
        encoding="utf-8",
    )

    dists = [
        FakeDist("joblib", ["joblib/__init__.py", "joblib-1.4.2.dist-info/METADATA"], base=str(site)),
        FakeDist(
            "scikit-learn",
            ["sklearn/__init__.py", "scikit_learn-1.5.2.dist-info/METADATA"],
            requires=["numpy>=1.19.5", "scipy>=1.6.0", "joblib>=1.2.0", "threadpoolctl>=3.1.0"],
            base=str(site),
        ),
        FakeDist(
            "numpy",
            ["numpy/__init__.py", "numpy.libs/libopenblas.so", "numpy-1.26.4.dist-info/METADATA"],
            base=str(site),
        ),
        FakeDist(
            "scipy",
            ["scipy/__init__.py", "scipy-1.11.4.dist-info/METADATA"],
            requires=["numpy<1.28.0,>=1.21.6"],
            base=str(site),
        ),
        FakeDist("threadpoolctl", ["threadpoolctl.py", "threadpoolctl-3.5.0.dist-info/METADATA"], base=str(site)),
    ]
    fake = FakeMetadata(
        packages_map={
            "joblib": ["joblib"],
            "sklearn": ["scikit-learn"],
            "numpy": ["numpy"],
            "scipy": ["scipy"],
            "threadpoolctl": ["threadpoolctl"],
        },
        dists=dists,
    )
    monkeypatch.setattr(main, "importlib_metadata", fake)
    def fake_find_spec(name):
        origins = {
            "joblib": str(site / "joblib" / "__init__.py"),
            "sklearn": str(site / "sklearn" / "__init__.py"),
            "numpy": str(site / "numpy" / "__init__.py"),
            "scipy": str(site / "scipy" / "__init__.py"),
            "threadpoolctl": str(site / "threadpoolctl.py"),
        }
        origin = origins.get(name)
        return SimpleNamespace(origin=origin, submodule_search_locations=None) if origin else None
    monkeypatch.setattr(main.importlib.util, "find_spec", fake_find_spec)
    monkeypatch.setattr(
        main,
        "_collect_runtime_loaded_library_paths",
        lambda _lambda, _sites: ([str(site / "numpy"), str(site / "threadpoolctl.py")], ["numpy", "threadpoolctl.py"]),
    )
    monkeypatch.setenv("AUTO_TRIMMER_LIBRARY_ALLOWLIST", "joblib,sklearn,threadpoolctl.py,numpy")

    library_paths = main._collect_library_paths_from_site_packages(str(target))
    basenames = {os.path.basename(path) for path in library_paths}

    assert basenames == {"joblib", "numpy", "threadpoolctl.py"}


def test_external_sdk_roots_are_copy_only_even_when_loaded(tmp_path, monkeypatch):
    site = tmp_path / "site-packages"
    for rel in [
        "boto3/__init__.py",
        "boto3-1.0.dist-info/METADATA",
        "wand/__init__.py",
        "wand-1.0.dist-info/METADATA",
    ]:
        path = site / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    target = tmp_path / "app"
    target.mkdir()
    (target / "lambda.py").write_text("import boto3\nimport wand\n", encoding="utf-8")

    dists = [
        FakeDist("boto3", ["boto3/__init__.py", "boto3-1.0.dist-info/METADATA"], base=str(site)),
        FakeDist("wand", ["wand/__init__.py", "wand-1.0.dist-info/METADATA"], base=str(site)),
    ]
    fake = FakeMetadata(packages_map={"boto3": ["boto3"], "wand": ["wand"]}, dists=dists)
    monkeypatch.setattr(main, "importlib_metadata", fake)
    monkeypatch.setattr(
        main.importlib.util,
        "find_spec",
        lambda name: SimpleNamespace(origin=str(site / name / "__init__.py"), submodule_search_locations=None),
    )
    monkeypatch.setattr(
        main,
        "_collect_runtime_loaded_library_paths",
        lambda _lambda, _sites: ([str(site / "boto3"), str(site / "wand")], ["boto3", "wand"]),
    )

    library_paths = main._collect_library_paths_from_site_packages(str(target))
    data = __import__("json").loads((target / "autotrim_library_manifest.json").read_text(encoding="utf-8"))

    assert {os.path.basename(path) for path in library_paths} == {"wand"}
    assert os.path.abspath(site / "boto3") in data["scope_excluded_hits"]
    assert os.path.abspath(site / "boto3") in data["copy_paths"]


def test_top_level_single_py_is_trim_root_and_distutils_hack_is_copy_only(tmp_path, monkeypatch):
    site = tmp_path / "site-packages"
    for rel in [
        "six.py",
        "six-1.17.0.dist-info/METADATA",
        "_distutils_hack/__init__.py",
        "_distutils_hack/override.py",
        "setuptools-80.0.0.dist-info/METADATA",
        "appdep/__init__.py",
        "appdep-1.0.dist-info/METADATA",
    ]:
        path = site / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    target = tmp_path / "app"
    target.mkdir()
    (target / "lambda.py").write_text("import six\nimport appdep\n", encoding="utf-8")

    dists = [
        FakeDist("six", ["six.py", "six-1.17.0.dist-info/METADATA"], base=str(site)),
        FakeDist(
            "setuptools",
            ["_distutils_hack/__init__.py", "_distutils_hack/override.py", "setuptools-80.0.0.dist-info/METADATA"],
            base=str(site),
        ),
        FakeDist("appdep", ["appdep/__init__.py", "appdep-1.0.dist-info/METADATA"], base=str(site)),
    ]
    fake = FakeMetadata(packages_map={"six": ["six"], "appdep": ["appdep"]}, dists=dists)
    monkeypatch.setattr(main, "importlib_metadata", fake)

    def fake_find_spec(name):
        origins = {
            "six": str(site / "six.py"),
            "appdep": str(site / "appdep" / "__init__.py"),
        }
        origin = origins.get(name)
        return SimpleNamespace(origin=origin, submodule_search_locations=None) if origin else None

    monkeypatch.setattr(main.importlib.util, "find_spec", fake_find_spec)
    monkeypatch.setattr(
        main,
        "_collect_runtime_loaded_library_paths",
        lambda _lambda, _sites: ([str(site / "six.py"), str(site / "_distutils_hack"), str(site / "appdep")], ["six.py", "_distutils_hack", "appdep"]),
    )

    library_paths = main._collect_library_paths_from_site_packages(str(target))
    data = __import__("json").loads((target / "autotrim_library_manifest.json").read_text(encoding="utf-8"))

    assert {os.path.basename(path) for path in library_paths} == {"appdep", "six.py"}
    assert os.path.abspath(site / "six.py") in data["copy_paths"]
    assert os.path.abspath(site / "_distutils_hack") in data["copy_paths"]
    assert os.path.abspath(site / "six.py") not in data["non_trim_root_hits"]
    assert os.path.abspath(site / "_distutils_hack") in data["non_trim_root_hits"]


def test_native_and_metadata_roots_are_not_trim_roots(tmp_path, monkeypatch):
    site = tmp_path / "site-packages"
    for rel in [
        "pkg/__init__.py",
        "pkg.libs/libx.so",
        "_native.cpython-310-x86_64-linux-gnu.so",
        "pkg-1.0.dist-info/METADATA",
    ]:
        path = site / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    target = tmp_path / "app"
    target.mkdir()
    (target / "lambda.py").write_text("import pkg\n", encoding="utf-8")
    fake = FakeMetadata(
        packages_map={"pkg": ["pkg"]},
        dists=[
            FakeDist(
                "pkg",
                [
                    "pkg/__init__.py",
                    "pkg.libs/libx.so",
                    "_native.cpython-310-x86_64-linux-gnu.so",
                    "pkg-1.0.dist-info/METADATA",
                ],
                base=str(site),
            )
        ],
    )
    monkeypatch.setattr(main, "importlib_metadata", fake)
    monkeypatch.setattr(
        main.importlib.util,
        "find_spec",
        lambda name: SimpleNamespace(origin=str(site / "pkg" / "__init__.py"), submodule_search_locations=None),
    )
    monkeypatch.setattr(
        main,
        "_collect_runtime_loaded_library_paths",
        lambda _lambda, _sites: (
            [
                str(site / "pkg"),
                str(site / "pkg.libs"),
                str(site / "_native.cpython-310-x86_64-linux-gnu.so"),
            ],
            ["pkg", "pkg.libs", "_native.cpython-310-x86_64-linux-gnu.so"],
        ),
    )

    library_paths = main._collect_library_paths_from_site_packages(str(target))

    assert {os.path.basename(path) for path in library_paths} == {"pkg"}
