from __future__ import annotations

import os
import sys
from pathlib import Path


def main() -> int:
    """Launch the GUI application."""
    os.environ.setdefault("QT_ENABLE_HIGHDPI_SCALING", "1")
    os.environ.setdefault("QT_AUTO_SCREEN_SCALE_FACTOR", "1")

    try:
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QApplication, QMessageBox
    except Exception as exc:  # pragma: no cover - environment dependent
        print("PySide6 is required to launch the GUI.")
        print(f"Import error: {exc}")
        print("Run: python -m pip install -r requirements.txt")
        return 2

    # Qt requires this policy to be set before the QApplication/QGuiApplication
    # instance is created.  Calling it afterward produces a runtime warning/error
    # on some PySide6 builds.
    try:
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    except Exception:
        pass

    try:
        from .main_window import MainWindow
    except Exception as exc:  # pragma: no cover - environment dependent
        app = QApplication.instance() or QApplication(sys.argv)
        QMessageBox.critical(None, "Startup Error", f"Failed to import MainWindow:\n{exc}")
        return 3

    app = QApplication.instance() or QApplication(sys.argv)
    app.setApplicationName("PDF Corpus Analysis Workstation")
    app.setOrganizationName("LocalTools")

    window = MainWindow()
    window.show()
    return int(app.exec())
