"""Persistent configuration stored in ~/.config/blender-manager/config.json"""

import json
import os
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "blender-manager"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULTS = {
    "releases_dir": str(Path.home() / "Documents" / "blender" / "releases"),
    "last_used": None,
}


def load() -> dict:
    if CONFIG_FILE.exists():
        try:
            with CONFIG_FILE.open() as f:
                data = json.load(f)
            # Fill in any keys added in newer versions
            for k, v in DEFAULTS.items():
                data.setdefault(k, v)
            return data
        except (json.JSONDecodeError, OSError):
            pass
    return dict(DEFAULTS)


def save(cfg: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    with CONFIG_FILE.open("w") as f:
        json.dump(cfg, f, indent=2)
