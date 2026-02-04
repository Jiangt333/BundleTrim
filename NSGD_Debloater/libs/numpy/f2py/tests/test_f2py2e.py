import textwrap, re, sys, subprocess, shlex
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

import pytest
pass  # [NSGD] 闲置引用被裁剪
pass  # [NSGD] 闲置引用被裁剪

#########################
# CLI utils and classes #
#########################

PPaths = namedtuple("PPaths", "finp, f90inp, pyf, wrap77, wrap90, cmodf")


def get_io_paths(fname_inp, mname="untitled"):
    pass  # [NSGD] 函数体被裁剪


##############
# CLI Fixtures and Tests #
#############


@pytest.fixture(scope="session")
def hello_world_f90(tmpdir_factory):
    pass  # [NSGD] 函数体被裁剪


@pytest.fixture(scope="session")
def hello_world_f77(tmpdir_factory):
    pass  # [NSGD] 函数体被裁剪


@pytest.fixture(scope="session")
def retreal_f77(tmpdir_factory):
    pass  # [NSGD] 函数体被裁剪

@pytest.fixture(scope="session")
def f2cmap_f90(tmpdir_factory):
    pass  # [NSGD] 函数体被裁剪


def test_gen_pyf(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_gen_pyf_stdout(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_gen_pyf_no_overwrite(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.xfail
def test_f2py_skip(capfd, retreal_f77, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_f2py_only(capfd, retreal_f77, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_file_processing_switch(capfd, hello_world_f90, retreal_f77,
                                monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_mod_gen_f77(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_lower_cmod(capfd, hello_world_f77, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_lower_sig(capfd, hello_world_f77, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_build_dir(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_overwrite(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_latexdoc(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_nolatexdoc(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_shortlatex(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_restdoc(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_norestexdoc(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_debugcapi(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.xfail(reason="Consistently fails on CI.")
def test_debugcapi_bld(hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_wrapfunc_def(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_nowrapfunc(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_inclheader(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_inclpath():
    pass  # [NSGD] 函数体被裁剪


def test_hlink():
    pass  # [NSGD] 函数体被裁剪


def test_f2cmap(capfd, f2cmap_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_quiet(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_verbose(capfd, hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


def test_version(capfd, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


@pytest.mark.xfail(reason="Consistently fails on CI.")
def test_npdistop(hello_world_f90, monkeypatch):
    pass  # [NSGD] 函数体被裁剪


# Numpy distutils flags
# TODO: These should be tested separately


def test_npd_fcompiler():
    pass  # [NSGD] 函数体被裁剪


def test_npd_compiler():
    pass  # [NSGD] 函数体被裁剪


def test_npd_help_fcompiler():
    pass  # [NSGD] 函数体被裁剪


def test_npd_f77exec():
    pass  # [NSGD] 函数体被裁剪


def test_npd_f90exec():
    pass  # [NSGD] 函数体被裁剪


def test_npd_f77flags():
    pass  # [NSGD] 函数体被裁剪


def test_npd_f90flags():
    pass  # [NSGD] 函数体被裁剪


def test_npd_opt():
    pass  # [NSGD] 函数体被裁剪


def test_npd_arch():
    pass  # [NSGD] 函数体被裁剪


def test_npd_noopt():
    pass  # [NSGD] 函数体被裁剪


def test_npd_noarch():
    pass  # [NSGD] 函数体被裁剪


def test_npd_debug():
    pass  # [NSGD] 函数体被裁剪


def test_npd_link_auto():
    pass  # [NSGD] 函数体被裁剪


def test_npd_lib():
    pass  # [NSGD] 函数体被裁剪


def test_npd_define():
    pass  # [NSGD] 函数体被裁剪


def test_npd_undefine():
    pass  # [NSGD] 函数体被裁剪


def test_npd_incl():
    pass  # [NSGD] 函数体被裁剪


def test_npd_linker():
    pass  # [NSGD] 函数体被裁剪
