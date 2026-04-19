"""Scan a local releases directory for installed Blender versions."""

import re
from pathlib import Path

# Matches directory names like blender-2.83.0-linux64 or blender-3.6.19-linux-x64
_VERSION_RE = re.compile(r"blender-(\d+\.\d+(?:\.\d+)?)[-.]", re.IGNORECASE)


def _parse_version_tuple(version_str: str) -> tuple:
    """Return a tuple of ints for sorting, e.g. '3.6.19' -> (3, 6, 19)."""
    return tuple(int(x) for x in version_str.split("."))


def scan(releases_dir: str) -> list[dict]:
    """
    Return a list of installed version dicts, newest first.

    Each dict has:
        version   : str  e.g. '3.6.19'
        path      : str  absolute path to the install directory
        executable: str  absolute path to the blender binary
    """
    root = Path(releases_dir)
    if not root.is_dir():
        return []

    results = []
    for entry in root.iterdir():
        if not entry.is_dir():
            continue
        m = _VERSION_RE.search(entry.name)
        if not m:
            continue
        binary = entry / "blender"
        if not binary.exists():
            continue
        results.append(
            {
                "version": m.group(1),
                "path": str(entry),
                "executable": str(binary),
            }
        )

    results.sort(key=lambda x: _parse_version_tuple(x["version"]), reverse=True)
    return results
