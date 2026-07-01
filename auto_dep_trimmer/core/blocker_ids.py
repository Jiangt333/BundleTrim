"""Centralized construction and parsing for HDD blocker ids.

Blocker ids remain strings for cache/log compatibility.  This module keeps the
string grammar in one place so HDD logic does not hand-roll f-strings and split
rules throughout the controller.
"""


def make_symbol_blocker(kind, module, name, scope=None):
    """Build a dep/direct blocker for a module-level or scoped symbol."""
    if kind not in {"dep", "direct"}:
        raise ValueError(f"unsupported symbol blocker kind: {kind}")
    if not module or not name:
        raise ValueError("symbol blocker requires module and name")
    if scope:
        return f"<{kind}>:{module}:{scope}.{name}"
    return f"<{kind}>:{module}.{name}"


def make_dep_blocker(module, name, scope=None):
    """Build a dependency-graph blocker id."""
    return make_symbol_blocker("dep", module, name, scope=scope)


def make_direct_blocker(module, name, scope=None):
    """Build a direct traceback/hint blocker id."""
    return make_symbol_blocker("direct", module, name, scope=scope)


def make_oracle_import_blocker(consumer_mod, provider_mod, source_name, local_name, local_scope=""):
    """Build a blocker for a concrete import edge observed from traceback."""
    return (
        f"<oracle-import>:{consumer_mod}|{provider_mod}|{source_name}|"
        f"{local_name}|{local_scope or ''}"
    )


def make_oracle_module_blocker(consumer_mod, provider_mod, source_name, local_scope=""):
    """Build a blocker for a module import observed from traceback."""
    return f"<oracle-module>:{consumer_mod}|{provider_mod}|{source_name}|{local_scope or ''}"


def make_oracle_attr_blocker(consumer_mod, provider_mod, attr_name, consumer_symbol, consumer_scope=""):
    """Build a blocker for a scoped consumer symbol still reading provider.attr."""
    return (
        f"<oracle-attr>:{consumer_mod}|{consumer_scope or ''}|"
        f"{provider_mod or ''}|{attr_name}|{consumer_symbol}"
    )


def make_oracle_name_blocker(consumer_mod, missing_name, consumer_symbol, consumer_scope=""):
    """Build a blocker for a scoped consumer symbol still referencing missing_name."""
    return f"<oracle-name>:{consumer_mod}|{consumer_scope or ''}|{missing_name}|{consumer_symbol}"


def make_cycle_blocker(module):
    """Build a circular-import blocker id."""
    return f"<cycle>:{module or 'unknown'}"


def make_import_wake_key(consumer_mod, local_name, local_scope=""):
    """Build a wake-only key for a scoped import/module oracle blocker."""
    if not consumer_mod or not local_name:
        return None
    if local_scope:
        return f"<wake-import>:{consumer_mod}:{local_scope}.{local_name}"
    return f"<wake-import>:{consumer_mod}.{local_name}"


def parse_symbol_blocker(blocker, expected_kind=None):
    """Parse dep/direct blockers into structured fields.

    Supported forms:
      <dep>:module.name
      <dep>:module:scope.name
      <direct>:module.name
      <direct>:module:scope.name
    """
    if not isinstance(blocker, str) or ">:" not in blocker or not blocker.startswith("<"):
        return {"kind": "unknown", "raw": blocker}
    kind_part, payload = blocker.split(">:", 1)
    kind = kind_part[1:]
    if expected_kind and kind != expected_kind:
        return {"kind": "unknown", "raw": blocker}
    if kind not in {"dep", "direct"}:
        return {"kind": "unknown", "raw": blocker}
    if not payload:
        return {"kind": "unknown", "raw": blocker}
    try:
        if ":" in payload:
            module, rest = payload.split(":", 1)
            scope, name = rest.rsplit(".", 1)
            return {
                "kind": kind,
                "module": module or None,
                "scope": scope or None,
                "name": name or None,
            }
        module, name = payload.rsplit(".", 1)
        return {
            "kind": kind,
            "module": module or None,
            "scope": None,
            "name": name or None,
        }
    except ValueError:
        return {"kind": "unknown", "raw": blocker}


def parse_oracle_import_blocker(blocker):
    """Parse an oracle-import blocker string."""
    payload = blocker[len("<oracle-import>:"):]
    parts = payload.split("|")
    if len(parts) != 5:
        return {"kind": "unknown", "raw": blocker}
    consumer_mod, provider_mod, source_name, local_name, local_scope = parts
    return {
        "kind": "oracle_import",
        "consumer_module": consumer_mod or None,
        "provider_module": provider_mod or None,
        "source_name": source_name or None,
        "local_name": local_name or None,
        "local_scope": local_scope or "",
    }


def parse_oracle_module_blocker(blocker):
    """Parse an oracle-module blocker string."""
    payload = blocker[len("<oracle-module>:"):]
    parts = payload.split("|")
    if len(parts) != 4:
        return {"kind": "unknown", "raw": blocker}
    consumer_mod, provider_mod, source_name, local_scope = parts
    return {
        "kind": "oracle_module",
        "consumer_module": consumer_mod or None,
        "provider_module": provider_mod or None,
        "source_name": source_name or None,
        "local_scope": local_scope or "",
    }


def parse_oracle_attr_blocker(blocker):
    """Parse an oracle-attr blocker string."""
    payload = blocker[len("<oracle-attr>:"):]
    parts = payload.split("|")
    if len(parts) != 5:
        return {"kind": "unknown", "raw": blocker}
    consumer_mod, consumer_scope, provider_mod, attr_name, consumer_symbol = parts
    return {
        "kind": "oracle_attr",
        "consumer_module": consumer_mod or None,
        "consumer_scope": consumer_scope or "",
        "provider_module": provider_mod or None,
        "attr_name": attr_name or None,
        "consumer_symbol": consumer_symbol or None,
    }


def parse_oracle_name_blocker(blocker):
    """Parse an oracle-name blocker string."""
    payload = blocker[len("<oracle-name>:"):]
    parts = payload.split("|")
    if len(parts) != 4:
        return {"kind": "unknown", "raw": blocker}
    consumer_mod, consumer_scope, missing_name, consumer_symbol = parts
    return {
        "kind": "oracle_name",
        "consumer_module": consumer_mod or None,
        "consumer_scope": consumer_scope or "",
        "missing_name": missing_name or None,
        "consumer_symbol": consumer_symbol or None,
    }


def parse_cycle_blocker(blocker):
    """Parse a cycle blocker string."""
    module = blocker[len("<cycle>:"):]
    return {"kind": "cycle", "module": module or None}


def parse_blocker_id(blocker):
    """Parse any supported blocker id into a small dict."""
    if not isinstance(blocker, str):
        return {"kind": "unknown", "raw": blocker}
    if blocker.startswith("<dep>:"):
        return parse_symbol_blocker(blocker, "dep")
    if blocker.startswith("<direct>:"):
        return parse_symbol_blocker(blocker, "direct")
    if blocker.startswith("<oracle-import>:"):
        return parse_oracle_import_blocker(blocker)
    if blocker.startswith("<oracle-module>:"):
        return parse_oracle_module_blocker(blocker)
    if blocker.startswith("<oracle-attr>:"):
        return parse_oracle_attr_blocker(blocker)
    if blocker.startswith("<oracle-name>:"):
        return parse_oracle_name_blocker(blocker)
    if blocker.startswith("<cycle>:"):
        return parse_cycle_blocker(blocker)
    return {"kind": "unknown", "raw": blocker}


def blocker_kind(blocker):
    """Return the parsed blocker kind."""
    return parse_blocker_id(blocker).get("kind", "unknown")


def is_blocker_kind(blocker, *kinds):
    """Return whether blocker parses as one of kinds."""
    return blocker_kind(blocker) in set(kinds)


def is_oracle_blocker(blocker):
    """Return whether blocker is one of the oracle-guided blocker kinds."""
    return blocker_kind(blocker) in {
        "oracle_import",
        "oracle_module",
        "oracle_attr",
        "oracle_name",
    }
