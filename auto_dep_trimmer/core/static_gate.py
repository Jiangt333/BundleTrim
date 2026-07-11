from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Any


def _truthy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"1", "true", "yes", "on"}


def _falsy(value: str | None) -> bool:
    return (value or "").strip().lower() in {"0", "false", "no", "off"}


@dataclass
class StaticGateProfile:
    """Static protection used when the risk analyzer disables aggressive trim."""

    active: bool
    reason: str = ""
    protected_symbols: dict[str, set[str]] = field(default_factory=dict)
    protected_scoped_symbols: dict[str, set[tuple[str, str]]] = field(default_factory=dict)
    path_to_module: dict[str, str] = field(default_factory=dict)
    allow_preslim: bool = True
    strategy: str = "auto"

    def module_for_path(self, filepath: str) -> str:
        return self.path_to_module.get(os.path.abspath(filepath), "")

    def add_symbol(self, module: str | None, name: str | None, scope: str = "") -> None:
        if not module or not name:
            return
        scoped = (scope or "", name)
        self.protected_scoped_symbols.setdefault(module, set()).add(scoped)
        self.protected_symbols.setdefault(module, set()).add(name)

    def add_resolved_symbol(self, symbol_graph: Any, module: str | None, name: str | None, scope: str = "") -> None:
        self.add_symbol(module, name, scope)

    def reason_for_candidate(self, filepath: str, name: str | None, scope: str = "") -> str:
        if not self.active or not name:
            return ""
        module = self.module_for_path(filepath)
        scoped = (scope or "", name)
        if module and scoped in self.protected_scoped_symbols.get(module, set()):
            suffix = f"{scope}.{name}" if scope else name
            return f"static-gate:{module}.{suffix}"
        return ""

    def allow_preslim_stub(self, module: str | None, name: str | None, kind: str = "function", scope: str = "") -> bool:
        if not self.active:
            return True
        if not self.allow_preslim:
            return False
        if self.strategy == "conservative" and kind in {"class", "method"}:
            return False
        if module and name and (scope or "", name) in self.protected_scoped_symbols.get(module, set()):
            return False
        return True

    def to_jsonable(self) -> dict[str, Any]:
        return {
            "active": self.active,
            "reason": self.reason,
            "allow_preslim": self.allow_preslim,
            "strategy": self.strategy,
            "protected_symbols": {
                module: sorted(names)
                for module, names in sorted(self.protected_symbols.items())
            },
            "protected_scoped_symbols": {
                module: [
                    {"scope": scope, "name": name}
                    for scope, name in sorted(symbols)
                ]
                for module, symbols in sorted(self.protected_scoped_symbols.items())
            },
            "path_to_module": dict(sorted(self.path_to_module.items())),
        }


def _usage_names(usage: Any) -> set[str]:
    if usage is None:
        return set()
    if isinstance(usage, dict):
        names = set()
        for value in usage.values():
            if isinstance(value, (set, list, tuple)):
                names.update(str(item) for item in value)
            elif value:
                names.add(str(value))
        return names
    if isinstance(usage, (set, list, tuple)):
        return {str(item) for item in usage}
    root_attrs = getattr(usage, "root_attrs", None)
    if root_attrs is not None:
        return {str(item) for item in root_attrs}
    return set()


def build_static_gate(
    library_paths: list[str],
    symbol_graph: Any,
    risk_profile: Any,
    logger: Any = None,
    strategy: str | None = None,
) -> StaticGateProfile:
    strategy = (strategy or "auto").strip().lower()
    override = os.getenv("AUTO_TRIMMER_STATIC_GATE")
    if _truthy(override):
        active = True
        reason = "env-force"
    elif _falsy(override):
        active = False
        reason = "env-off"
    elif strategy == "aggressive":
        active = False
        reason = "strategy-aggressive"
    elif strategy == "conservative":
        active = True
        reason = "strategy-conservative"
    else:
        if risk_profile is None:
            active = True
            reason = "risk-profile-missing"
        else:
            active = not bool(getattr(risk_profile, "allow_aggressive", True))
            reason = "risk-high" if active else "risk-low"

    gate = StaticGateProfile(
        active=active,
        reason=reason,
        allow_preslim=True,
        strategy=strategy,
    )

    if symbol_graph is None:
        return gate

    gate.path_to_module = {
        os.path.abspath(path): module
        for path, module in getattr(symbol_graph, "path_to_module", {}).items()
    }

    if not active:
        if logger:
            logger.info("[StaticGate] inactive (%s)", reason)
        return gate

    # Old Agent-Slicer/Agent-FaaS static gatekeeper: seed from target_usage
    # only, then propagate through the static symbol graph. Coverage-derived
    # live symbols are deliberately not added here.
    for module, scope, name in sorted(getattr(symbol_graph, "static_gatekeeper_graph_symbols", set())):
        gate.add_symbol(module, name, scope)

    protected_count = sum(len(names) for names in gate.protected_symbols.values())
    if logger:
        logger.info(
            "[StaticGate] active reason=%s modules=%d symbols=%d allow_preslim=%s",
            reason,
            len(gate.protected_symbols),
            protected_count,
            gate.allow_preslim,
        )
    return gate
