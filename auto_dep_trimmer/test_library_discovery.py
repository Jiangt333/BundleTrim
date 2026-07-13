import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import main


class FakeDist:
    def __init__(self, name, files):
        self.metadata = {"Name": name}
        self.files = files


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
