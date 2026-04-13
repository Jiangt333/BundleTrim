"""Trim pipeline: Tracer → … → HDD → DCE."""

from .trim import run_entry_script_oracle, run_trim_passes

__all__ = ["run_trim_passes", "run_entry_script_oracle"]
