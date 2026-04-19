# Blender Manager

A lightweight desktop application to browse, download, and launch Blender
versions on Linux.

## Requirements

- Python 3.10+
- No global packages needed — everything runs in a virtual environment

## Setup

```bash
cd /path/to/blender/manager

# Create venv and install dependencies
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

## Run

```bash
./blender-manager
```

## Install desktop shortcut

```bash
bash install-shortcut.sh
```

This creates a `.desktop` entry in `~/.local/share/applications/` and, if
`~/Desktop` exists, places a shortcut there too.

## Configuration

Settings are stored in `~/.config/blender-manager/config.json`:

| Key | Default | Description |
|---|---|---|
| `releases_dir` | `~/Documents/blender/releases` | Where Blender installs live |
| `last_used` | `null` | Version string of the last launched Blender |

## How it works

- **Startup**: scans `releases_dir` for installed versions (directories
  matching `blender-X.Y.Z-linux*` that contain a `blender` binary).
- **Launch**: runs Blender fully detached — closing the manager won't kill it.
- **Browse online**: on user request only, scrapes `https://download.blender.org/release/`
  for available Linux x86_64 builds, then downloads and extracts the chosen `.tar.xz`.
