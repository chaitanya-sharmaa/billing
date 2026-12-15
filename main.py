"""Entry point for Sai Yatra Cargo Billing & Summary Sheet Desktop App."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from app.database import BillingDatabase
from app.ui.main_window import MainWindow
from app.ui.styles import APP_STYLESHEET


def resource_path(relative: str) -> Path:
    """Resolve bundled resources both from source and from a PyInstaller build."""
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / relative


def get_data_dir() -> Path:
    """Per-user data folder (works when installed under Program Files)."""
    if getattr(sys, "frozen", False):
        root = os.environ.get("LOCALAPPDATA") or str(Path.home())
        data_dir = Path(root) / "SaiYatraCargoBilling" / "data"
    else:
        data_dir = Path(__file__).resolve().parent / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Sai Yatra Cargo Service Billing")
    app.setWindowIcon(QIcon(str(resource_path("assets/app.ico"))))
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    db_path = get_data_dir() / "billing.db"
    db = BillingDatabase(db_path)

    window = MainWindow(db)
    screen = app.primaryScreen()
    if screen is not None:
        avail = screen.availableGeometry()
        # On smaller / older desktop monitors, open maximized so all borders fit immediately
        if avail.width() <= 1366 or avail.height() <= 768:
            window.showMaximized()
        else:
            window.resize(min(1260, avail.width() - 60), min(760, avail.height() - 60))
            window.show()
    else:
        window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
