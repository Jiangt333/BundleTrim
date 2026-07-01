from core.blocker_ids import (
    blocker_kind,
    is_blocker_kind,
    is_oracle_blocker,
    make_cycle_blocker,
    make_dep_blocker,
    make_direct_blocker,
    make_import_wake_key,
    make_oracle_attr_blocker,
    make_oracle_import_blocker,
    make_oracle_module_blocker,
    make_oracle_name_blocker,
    parse_blocker_id,
    parse_symbol_blocker,
)


def test_dep_direct_symbol_blocker_round_trip():
    dep_top = make_dep_blocker("numpy", "show_config")
    assert dep_top == "<dep>:numpy.show_config"
    assert parse_blocker_id(dep_top) == {
        "kind": "dep",
        "module": "numpy",
        "scope": None,
        "name": "show_config",
    }

    dep_scoped = make_dep_blocker("numpy.ma.core", "reshape", scope="MaskedArray")
    assert dep_scoped == "<dep>:numpy.ma.core:MaskedArray.reshape"
    assert parse_symbol_blocker(dep_scoped, "dep") == {
        "kind": "dep",
        "module": "numpy.ma.core",
        "scope": "MaskedArray",
        "name": "reshape",
    }

    direct_scoped = make_direct_blocker("pandas.core.frame", "__getitem__", scope="DataFrame")
    assert direct_scoped == "<direct>:pandas.core.frame:DataFrame.__getitem__"
    assert is_blocker_kind(direct_scoped, "direct")
    assert blocker_kind(direct_scoped) == "direct"


def test_oracle_blocker_round_trip():
    import_bid = make_oracle_import_blocker("consumer", "provider", "Foo", "Bar", "Cls")
    assert import_bid == "<oracle-import>:consumer|provider|Foo|Bar|Cls"
    assert parse_blocker_id(import_bid) == {
        "kind": "oracle_import",
        "consumer_module": "consumer",
        "provider_module": "provider",
        "source_name": "Foo",
        "local_name": "Bar",
        "local_scope": "Cls",
    }

    module_bid = make_oracle_module_blocker("consumer", "provider.sub", "provider")
    assert parse_blocker_id(module_bid) == {
        "kind": "oracle_module",
        "consumer_module": "consumer",
        "provider_module": "provider.sub",
        "source_name": "provider",
        "local_scope": "",
    }

    attr_bid = make_oracle_attr_blocker(
        "numpy", "numpy", "flatiter", "__getattr__", consumer_scope="ndarray"
    )
    assert attr_bid == "<oracle-attr>:numpy|ndarray|numpy|flatiter|__getattr__"
    assert parse_blocker_id(attr_bid) == {
        "kind": "oracle_attr",
        "consumer_module": "numpy",
        "consumer_scope": "ndarray",
        "provider_module": "numpy",
        "attr_name": "flatiter",
        "consumer_symbol": "__getattr__",
    }

    name_bid = make_oracle_name_blocker("consumer", "missing", "func", consumer_scope="Cls")
    assert name_bid == "<oracle-name>:consumer|Cls|missing|func"
    assert parse_blocker_id(name_bid) == {
        "kind": "oracle_name",
        "consumer_module": "consumer",
        "consumer_scope": "Cls",
        "missing_name": "missing",
        "consumer_symbol": "func",
    }
    assert is_oracle_blocker(name_bid)


def test_cycle_and_wake_import_keys():
    assert make_cycle_blocker("pkg.a") == "<cycle>:pkg.a"
    assert parse_blocker_id("<cycle>:pkg.a") == {"kind": "cycle", "module": "pkg.a"}
    assert make_import_wake_key("consumer", "Bar") == "<wake-import>:consumer.Bar"
    assert make_import_wake_key("consumer", "Bar", local_scope="Cls") == "<wake-import>:consumer:Cls.Bar"
    assert parse_blocker_id("<wake-import>:consumer.Bar") == {
        "kind": "unknown",
        "raw": "<wake-import>:consumer.Bar",
    }
    assert parse_blocker_id("<wake-import>:consumer:Cls.Bar") == {
        "kind": "unknown",
        "raw": "<wake-import>:consumer:Cls.Bar",
    }


def test_legacy_blocker_forms_are_unknown():
    assert parse_blocker_id("foo") == {"kind": "unknown", "raw": "foo"}
    assert parse_blocker_id("<live>:pkg.foo") == {"kind": "unknown", "raw": "<live>:pkg.foo"}
    assert parse_blocker_id("<static-import>:pkg.foo") == {
        "kind": "unknown",
        "raw": "<static-import>:pkg.foo",
    }
