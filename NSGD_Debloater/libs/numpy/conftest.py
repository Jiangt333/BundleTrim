import os
import tempfile

import hypothesis
import pytest
import numpy
pass  # [NSGD] 闲置引用被裁剪


_old_fpu_mode = None
_collect_results = {}

# Use a known and persistent tmpdir for hypothesis' caches, which
# can be automatically cleared by the OS or user.
hypothesis.configuration.set_hypothesis_home_dir(
    os.path.join(tempfile.gettempdir(), ".hypothesis")
)

# We register two custom profiles for Numpy - for details see
# https://hypothesis.readthedocs.io/en/latest/settings.html
# The first is designed for our own CI runs; the latter also 
# forces determinism and is designed for use via np.test()
hypothesis.settings.register_profile(
    name="numpy-profile", deadline=None, print_blob=True,
)
hypothesis.settings.register_profile(
    name="np.test() profile",
    deadline=None, print_blob=True, database=None, derandomize=True,
    suppress_health_check=list(hypothesis.HealthCheck),
)
# Note that the default profile is chosen based on the presence 
# of pytest.ini, but can be overridden by passing the 
# --hypothesis-profile=NAME argument to pytest.
_pytest_ini = os.path.join(os.path.dirname(__file__), "..", "pytest.ini")
hypothesis.settings.load_profile(
    "numpy-profile" if os.path.isfile(_pytest_ini) else "np.test() profile"
)


def pytest_configure(config):
    pass  # [NSGD] 函数体被裁剪


def pytest_addoption(parser):
    pass  # [NSGD] 函数体被裁剪


def pytest_sessionstart(session):
    pass  # [NSGD] 函数体被裁剪


#FIXME when yield tests are gone.
@pytest.hookimpl()
def pytest_itemcollected(item):
    pass  # [NSGD] 函数体被裁剪


@pytest.fixture(scope="function", autouse=True)
def check_fpu_mode(request):
    pass  # [NSGD] 函数体被裁剪


@pytest.fixture(autouse=True)
def add_np(doctest_namespace):
    pass  # [NSGD] 函数体被裁剪

@pytest.fixture(autouse=True)
def env_setup(monkeypatch):
    pass  # [NSGD] 函数体被裁剪


@pytest.fixture(params=[True, False])
def weak_promotion(request):
    pass  # [NSGD] 函数体被裁剪
