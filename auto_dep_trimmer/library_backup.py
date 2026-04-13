"""Backward-compatible shim. Prefer: ``from support.library_backup import ...``."""

from support.library_backup import (
    backup_original_libraries,
    cleanup_original_backups,
    original_backup_path,
    restore_original_libraries,
)

__all__ = [
    "backup_original_libraries",
    "cleanup_original_backups",
    "original_backup_path",
    "restore_original_libraries",
]
