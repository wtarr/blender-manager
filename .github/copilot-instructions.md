# Blender Manager — Copilot Instructions

## Project overview
A PySide6 desktop application that lets the user browse, download, and launch
Blender versions. Downloads happen only on user request — the app never hits
`download.blender.org` in the background.

## Environment
All dependencies are isolated in `.venv/`. Never install packages globally.

```bash
# First-time setup
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt

# Run the app
./blender-manager          # uses the venv automatically
# or directly:
.venv/bin/python -m blender_manager
```

## Module layout

| Module | Responsibility |
|---|---|
| `blender_manager/config.py` | Read/write `~/.config/blender-manager/config.json` |
| `blender_manager/scanner.py` | Scan the releases directory for installed versions |
| `blender_manager/downloader.py` | Scrape release index + download/extract archives |
| `blender_manager/launcher.py` | Launch Blender detached from this process |
| `blender_manager/ui.py` | All PySide6 UI — `MainWindow` + `BrowseDialog` |
| `blender_manager/__main__.py` | `python -m blender_manager` entry point |

## Key conventions

- **On-demand scraping only** — `downloader.fetch_available_versions()` is called
  only when the user opens the Browse dialog. Never call it at startup.
- **Config keys**: `releases_dir` (path to installs), `last_used` (version string).
- **Version detection**: `scanner.py` uses `_VERSION_RE` to parse directory names
  (`blender-X.Y.Z-linux...`). A directory is only counted if the `blender` binary
  exists inside it.
- **Detached launch**: `launcher.launch()` uses `start_new_session=True` so Blender
  survives the manager being closed.
- **Background threads**: Network and download operations run in `QThread` subclasses
  (`FetchWorker`, `DownloadWorker`) with `Signal`s for progress/completion. Never
  do I/O on the main (Qt) thread.
- **Releases directory**: default is `~/Documents/blender/releases`. Already-unpacked
  installs there are detected automatically on startup.

## Install desktop shortcut
```bash
bash install-shortcut.sh
```
Creates `~/.local/share/applications/blender-manager.desktop` (and
`~/Desktop/blender-manager.desktop` if `~/Desktop` exists).
