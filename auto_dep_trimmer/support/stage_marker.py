"""Stage-specific markers for trimmed files.

Each stage that modifies a .py file appends a '# <stage> done' marker
to the end of the file. Markers accumulate, so a file touched by
multiple stages will have multiple markers in order.

Because ast.unparse() strips all comments (including previous markers),
callers should use strip_markers() before parse and reapply_markers()
after unparse to preserve the marker trail.
"""

import re

_MARKER_RE = re.compile(r"^#\s+(\S+)\s+done\s*$")


def _parse_markers(lines):
    """Extract stage markers from the tail of a line list.

    Returns (markers: list[str], content_lines: list[str]).
    markers are the stage names in order, content_lines excludes the marker lines.
    """
    markers = []
    idx = len(lines) - 1
    # Scan trailing marker lines (skip blank lines between markers)
    while idx >= 0:
        stripped = lines[idx].strip()
        if not stripped:
            idx -= 1
            continue
        m = _MARKER_RE.match(stripped)
        if m:
            markers.append(m.group(1))
            idx -= 1
        else:
            break
    markers.reverse()
    # Content is everything before the first marker line (drop trailing blanks too)
    content_end = idx + 1
    while content_end > 0 and lines[content_end - 1].strip() == "":
        content_end -= 1
    return markers, lines[:content_end]


def strip_markers(source: str) -> tuple[str, list[str]]:
    """Remove trailing stage markers from source.

    Returns (cleaned_source, markers) where markers is a list of stage names.
    """
    lines = source.splitlines()
    markers, content_lines = _parse_markers(lines)
    cleaned = "\n".join(content_lines)
    if source.endswith("\n"):
        cleaned += "\n"
    return cleaned, markers


def reapply_markers(source: str, markers: list[str], new_stage: str = None) -> str:
    """Append accumulated markers + optional new stage marker to source."""
    stages = list(markers)
    if new_stage and new_stage not in stages:
        stages.append(new_stage)
    for stage in stages:
        source = append_stage_marker_to_source(source, stage)
    return source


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
