from core.startup_protection import is_startup_critical_file


def test_distutils_hack_init_is_startup_critical():
    assert is_startup_critical_file('/tmp/site-packages/_distutils_hack/__init__.py') is True


def test_normal_module_is_not_startup_critical():
    assert is_startup_critical_file('/tmp/site-packages/spacy/util.py') is False
