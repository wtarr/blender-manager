"""
Blender Manager — main window.

Layout:
  ┌──────────────────────────────────────┐
  │  [▶ Launch Last Used: 3.6.19]        │
  ├──────────────────────────────────────┤
  │  Installed versions list             │
  │    3.6.19  [Launch] [Remove]         │
  │    2.83.0  [Launch] [Remove]         │
  ├──────────────────────────────────────┤
  │  [🌐 Browse & Download Online...]    │
  │  ░░░░░░░░░░░  progress bar           │
  └──────────────────────────────────────┘
"""

import shutil
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QStatusBar,
    QVBoxLayout,
    QWidget,
)

from blender_manager import config, downloader, launcher, scanner


# ---------------------------------------------------------------------------
# Background workers
# ---------------------------------------------------------------------------

class FetchWorker(QThread):
    finished = Signal(list)   # list of version dicts
    error = Signal(str)

    def run(self):
        try:
            versions = downloader.fetch_available_versions()
            self.finished.emit(versions)
        except Exception as e:
            self.error.emit(str(e))


class DownloadWorker(QThread):
    progress = Signal(int, int)   # bytes_done, total
    extracting = Signal()         # fired when extraction begins
    finished = Signal(str)        # extracted path
    error = Signal(str)

    def __init__(self, url: str, filename: str, releases_dir: str):
        super().__init__()
        self._url = url
        self._filename = filename
        self._releases_dir = releases_dir

    def run(self):
        try:
            path = downloader.download_and_extract(
                self._url,
                self._filename,
                self._releases_dir,
                progress_callback=lambda done, total: self.progress.emit(done, total),
                extract_callback=lambda: self.extracting.emit(),
            )
            self.finished.emit(path)
        except Exception as e:
            self.error.emit(str(e))


# ---------------------------------------------------------------------------
# Browse / download dialog
# ---------------------------------------------------------------------------

class BrowseDialog(QDialog):
    def __init__(self, releases_dir: str, installed_versions: set, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Browse Blender Versions")
        self.setMinimumWidth(480)
        self._releases_dir = releases_dir
        self._installed_versions = installed_versions
        self._download_worker = None

        layout = QVBoxLayout(self)

        self._status_label = QLabel("Fetching version list from download.blender.org…")
        layout.addWidget(self._status_label)

        self._list = QListWidget()
        layout.addWidget(self._list)

        self._progress = QProgressBar()
        self._progress.setVisible(False)
        layout.addWidget(self._progress)

        self._dl_label = QLabel("")
        self._dl_label.setVisible(False)
        layout.addWidget(self._dl_label)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)

        # Start fetching
        self._fetch_worker = FetchWorker()
        self._fetch_worker.finished.connect(self._on_fetched)
        self._fetch_worker.error.connect(self._on_fetch_error)
        self._fetch_worker.start()

    def _on_fetched(self, versions: list):
        self._status_label.setText(f"{len(versions)} Linux versions found.")
        self._versions = versions
        self._list.clear()
        for v in versions:
            label = v["version"]
            if v["version"] in self._installed_versions:
                label += "  ✓ installed"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, v)
            self._list.addItem(item)
        self._list.itemDoubleClicked.connect(self._on_item_double_clicked)
        self._status_label.setText(
            f"{len(versions)} Linux versions found. Double-click to download."
        )

    def _on_fetch_error(self, msg: str):
        self._status_label.setText(f"Error: {msg}")

    def _on_item_double_clicked(self, item: QListWidgetItem):
        v = item.data(Qt.UserRole)
        if v["version"] in self._installed_versions:
            QMessageBox.information(self, "Already Installed",
                                    f"Blender {v['version']} is already installed.")
            return
        reply = QMessageBox.question(
            self, "Download",
            f"Download Blender {v['version']}?\n{v['filename']}",
            QMessageBox.Yes | QMessageBox.No,
        )
        if reply != QMessageBox.Yes:
            return
        self._start_download(v)

    def _start_download(self, v: dict):
        self._progress.setVisible(True)
        self._progress.setValue(0)
        self._dl_label.setVisible(True)
        self._dl_label.setText(f"Downloading {v['filename']}…")
        self._list.setEnabled(False)

        self._download_worker = DownloadWorker(
            v["url"], v["filename"], self._releases_dir
        )
        self._download_worker.progress.connect(self._on_progress)
        self._download_worker.extracting.connect(self._on_extracting)
        self._download_worker.finished.connect(self._on_download_done)
        self._download_worker.error.connect(self._on_download_error)
        self._download_worker.start()

    def _on_progress(self, done: int, total: int):
        if total > 0:
            self._progress.setMaximum(100)
            self._progress.setValue(int(done * 100 / total))
        self._dl_label.setText(
            f"Downloading… {done // 1024 // 1024} MB"
            + (f" / {total // 1024 // 1024} MB" if total else "")
        )

    def _on_extracting(self):
        # Switch to indeterminate (pulsing) mode while tar extraction runs
        self._progress.setMaximum(0)
        self._progress.setValue(0)
        self._dl_label.setText("Unpacking archive… this may take a moment")

    def _on_download_done(self, path: str):
        self._progress.setMaximum(100)
        self._progress.setValue(100)
        self._dl_label.setText(f"✓ Installed to {path}")
        self._list.setEnabled(True)
        # Signal parent to refresh
        self.parent()._refresh_installed()  # type: ignore[union-attr]

    def _on_download_error(self, msg: str):
        self._dl_label.setText(f"Download failed: {msg}")
        self._list.setEnabled(True)


# ---------------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Blender Manager")
        self.setMinimumWidth(420)
        self._cfg = config.load()
        self._installed = []

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        # --- Launch Last Used button ---
        self._launch_btn = QPushButton()
        self._launch_btn.setMinimumHeight(52)
        font = self._launch_btn.font()
        font.setPointSize(13)
        self._launch_btn.setFont(font)
        self._launch_btn.clicked.connect(self._launch_last_used)
        layout.addWidget(self._launch_btn)

        # --- Installed versions ---
        layout.addWidget(QLabel("Installed versions:"))
        self._list = QListWidget()
        layout.addWidget(self._list)

        # --- Browse online ---
        browse_btn = QPushButton("🌐  Browse & Download Online…")
        browse_btn.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        browse_btn.clicked.connect(self._open_browse)
        layout.addWidget(browse_btn)

        self.setStatusBar(QStatusBar())
        self._refresh_installed()

    # ------------------------------------------------------------------

    def _refresh_installed(self):
        self._installed = scanner.scan(self._cfg["releases_dir"])
        self._list.clear()

        last = self._cfg.get("last_used")

        for v in self._installed:
            row = QWidget()
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(4, 2, 4, 2)
            lbl = QLabel(f"Blender {v['version']}")
            lbl.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
            row_layout.addWidget(lbl)

            launch_btn = QPushButton("▶ Launch")
            launch_btn.setFixedWidth(90)
            launch_btn.clicked.connect(
                lambda checked, ver=v: self._launch_version(ver)
            )
            row_layout.addWidget(launch_btn)

            del_btn = QPushButton("🗑")
            del_btn.setFixedWidth(36)
            del_btn.setToolTip(f"Delete Blender {v['version']}")
            del_btn.clicked.connect(
                lambda checked, ver=v: self._delete_version(ver)
            )
            row_layout.addWidget(del_btn)

            item = QListWidgetItem()
            item.setSizeHint(row.sizeHint())
            self._list.addItem(item)
            self._list.setItemWidget(item, row)

        # Update the "last used" button
        if last:
            match = next((v for v in self._installed if v["version"] == last), None)
            if match:
                self._launch_btn.setText(f"▶  Launch Blender {last}")
                self._launch_btn.setEnabled(True)
                self._launch_btn._data = match
                return

        if self._installed:
            newest = self._installed[0]
            self._launch_btn.setText(f"▶  Launch Blender {newest['version']}")
            self._launch_btn.setEnabled(True)
            self._launch_btn._data = newest
        else:
            self._launch_btn.setText("No Blender installed — browse online to download")
            self._launch_btn.setEnabled(False)
            self._launch_btn._data = None

    def _delete_version(self, v: dict):
        reply = QMessageBox.warning(
            self,
            "Delete Blender Version",
            f"Permanently delete Blender {v['version']}?\n\n{v['path']}\n\nThis cannot be undone.",
            QMessageBox.Yes | QMessageBox.Cancel,
            QMessageBox.Cancel,
        )
        if reply != QMessageBox.Yes:
            return
        try:
            shutil.rmtree(v["path"])
        except OSError as e:
            QMessageBox.critical(self, "Delete Failed", str(e))
            return
        # Clear last_used if it was this version
        if self._cfg.get("last_used") == v["version"]:
            self._cfg["last_used"] = None
            config.save(self._cfg)
        self.statusBar().showMessage(f"Deleted Blender {v['version']}", 4000)
        self._refresh_installed()

    def _launch_version(self, v: dict):
        self._cfg["last_used"] = v["version"]
        config.save(self._cfg)
        launcher.launch(v["executable"])
        self.statusBar().showMessage(f"Launched Blender {v['version']}", 4000)
        self._refresh_installed()

    def _launch_last_used(self):
        v = getattr(self._launch_btn, "_data", None)
        if v:
            self._launch_version(v)

    def _open_browse(self):
        installed_set = {v["version"] for v in self._installed}
        dlg = BrowseDialog(self._cfg["releases_dir"], installed_set, parent=self)
        dlg.exec()
        self._refresh_installed()


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    app = QApplication(sys.argv)
    app.setApplicationName("Blender Manager")
    win = MainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
