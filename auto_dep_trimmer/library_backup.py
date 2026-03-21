"""Snapshot/restore library trees for trim rollback (safe when main runs as __main__)."""

import os
import shutil
from typing import List


def original_backup_path(library_path: str) -> str:
    return library_path + ".origbak"


def backup_original_libraries(library_paths: List[str]) -> None:
    for path in library_paths:
        backup_path = original_backup_path(path)
        if os.path.exists(backup_path):
            continue
        if os.path.isdir(path):
            shutil.copytree(path, backup_path, dirs_exist_ok=True)
        elif os.path.isfile(path):
            shutil.copy2(path, backup_path)


def restore_original_libraries(library_paths: List[str]) -> None:
    for path in library_paths:
        backup_path = original_backup_path(path)
        if not os.path.exists(backup_path):
            continue
        if os.path.isdir(backup_path):
            if os.path.exists(path):
                shutil.rmtree(path)
            shutil.copytree(backup_path, path, dirs_exist_ok=True)
        else:
            shutil.copy2(backup_path, path)


def cleanup_original_backups(library_paths: List[str]) -> None:
    for path in library_paths:
        backup_path = original_backup_path(path)
        if os.path.isdir(backup_path):
            shutil.rmtree(backup_path)
        elif os.path.exists(backup_path):
            os.remove(backup_path)
