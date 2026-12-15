"""Entry point for Sai Yatra Cargo Billing & Summary Sheet Desktop App."""

from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from app.database import BillingDatabase
from app.ui.main_window import MainWindow
from app.ui.styles import APP_STYLESHEET


def get_data_dir() -> Path:
    """Store the SQLite database alongside the exe/script in a 'data' folder."""
    if getattr(sys, "frozen", False):
        base = Path(sys.executable).resolve().parent
    else:
        base = Path(__file__).resolve().parent
    data_dir = base / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("Cargo Billing Studio")
    app.setStyle("Fusion")
    app.setStyleSheet(APP_STYLESHEET)

    db_path = get_data_dir() / "billing.db"
    db = BillingDatabase(db_path)

    window = MainWindow(db)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
