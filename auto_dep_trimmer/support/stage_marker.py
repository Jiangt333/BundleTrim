"""Stage-specific markers for trimmed files.

Each stage that modifies a .py file appends a '# <stage> done' marker
to the end of the file. Markers accumulate, so a file touched by
multiple stages will have multiple markers in order.
"""


def append_stage_marker_to_source(source: str, stage: str) -> str:
    """Append a '# <stage> done' marker to source code string.

    Returns the modified source. Deduplicates: if the last non-empty line
    is already exactly '# <stage> done', no marker is added.
    """
    tag = f"# {stage} done"
    lines = source.splitlines()
    last_nonempty_idx = None
    for idx in range(len(lines) - 1, -1, -1):
        if lines[idx].strip():
            last_nonempty_idx = idx
            break
    last_line_stripped = lines[last_nonempty_idx].strip() if last_nonempty_idx is not None else ""
    if last_line_stripped == tag:
        return source
    if not source.endswith("\n"):
        source += "\n"
    source += tag + "\n"
    return source


def append_stage_marker_to_file(filepath: str, stage: str) -> None:
    """Read file, append '# <stage> done' marker, write back."""
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            content = f.read()
    except Exception:
        return
    content = append_stage_marker_to_source(content, stage)
    try:
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
    except Exception:
        return
