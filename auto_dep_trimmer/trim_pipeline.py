"""
Backward-compatible shim. Prefer:

  from pipeline import run_trim_passes
  from pipeline.trim import run_trim_passes, run_entry_script_oracle
"""

from pipeline.trim import run_entry_script_oracle, run_trim_passes

__all__ = ["run_trim_passes", "run_entry_script_oracle"]
