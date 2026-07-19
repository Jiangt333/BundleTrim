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


def test_requirements_seed_expands_distribution_closure_and_roots(tmp_path, monkeypatch):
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
    (target / "lambda.py").write_text("import joblib\n", encoding="utf-8")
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
    monkeypatch.setattr(main.importlib.util, "find_spec", lambda name: SimpleNamespace(origin="/fake/site.py"))

    library_paths = main._collect_library_paths_from_site_packages(str(target))
    basenames = {os.path.basename(path) for path in library_paths}

    assert basenames == {"joblib", "sklearn", "numpy", "scipy", "threadpoolctl.py"}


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
    monkeypatch.setattr(main.importlib.util, "find_spec", lambda name: SimpleNamespace(origin="/fake/site.py"))
    monkeypatch.setenv("AUTO_TRIMMER_LIBRARY_ALLOWLIST", "joblib,sklearn,threadpoolctl.py,numpy")

    library_paths = main._collect_library_paths_from_site_packages(str(target))
    basenames = {os.path.basename(path) for path in library_paths}

    assert basenames == {"joblib", "sklearn", "numpy", "threadpoolctl.py"}
