"""Saved Bills & Monthly Records History tab."""

from __future__ import annotations

import calendar
from typing import List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.database import BillingDatabase
from app.models import MonthlyRecord


class HistoryTab(QWidget):
    """Searchable archive of saved monthly bills & summary sheets."""

    open_record_requested = Signal(int)
    duplicate_next_month_requested = Signal(int)
    preview_record_requested = Signal(int)
    pdf_record_requested = Signal(int)

    def __init__(self, db: BillingDatabase, parent: QWidget | None = None):
        super().__init__(parent)
        self.db = db
        self._records: List[MonthlyRecord] = []
        self._build_ui()
        self.refresh()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        bar = QHBoxLayout()
        bar.addWidget(QLabel("Search Bills:"))
        self.ed_search = QLineEdit()
        self.ed_search.setPlaceholderText("Filter by Bill No, Vehicle No, Location, or Date...")
        self.ed_search.textChanged.connect(self.refresh)
        bar.addWidget(self.ed_search, stretch=1)

        btn_open = QPushButton("Open in Editor")
        btn_open.setObjectName("primaryBtn")
        btn_open.clicked.connect(self._open_selected)
        bar.addWidget(btn_open)

        btn_dup = QPushButton("Copy to Next Month")
        btn_dup.clicked.connect(self._dup_selected)
        bar.addWidget(btn_dup)

        btn_prev = QPushButton("Print Preview")
        btn_prev.clicked.connect(self._preview_selected)
        bar.addWidget(btn_prev)

        btn_pdf = QPushButton("Save PDF")
        btn_pdf.clicked.connect(self._pdf_selected)
        bar.addWidget(btn_pdf)

        btn_del = QPushButton("Delete")
        btn_del.setObjectName("dangerBtn")
        btn_del.clicked.connect(self._delete_selected)
        bar.addWidget(btn_del)

        layout.addLayout(bar)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            [
                "Bill No",
                "Month",
                "Vehicle No",
                "Location",
                "Days",
                "Total KM",
                "Total With GST (Rs)",
                "Last Updated",
            ]
        )
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableWidget.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.cellDoubleClicked.connect(lambda _r, _c: self._open_selected())
        layout.addWidget(self.table, stretch=1)

        self.lbl_count = QLabel("0 saved bill(s)")
        self.lbl_count.setStyleSheet("color: #64748b; font-weight: 600;")
        layout.addWidget(self.lbl_count)

    def refresh(self) -> None:
        self._records = self.db.list_records(self.ed_search.text())
        self.table.setRowCount(len(self._records))
        for r_idx, rec in enumerate(self._records):
            month_str = f"{calendar.month_abbr[rec.month]} {rec.year}"
            values = [
                rec.bill_no,
                month_str,
                rec.vehicle_no,
                rec.location,
                f"{rec.working_days:g}",
                f"{rec.total_km:g}",
                f"Rs. {rec.total_with_gst:,}",
                rec.updated_at,
            ]
            for c_idx, val in enumerate(values):
                item = QTableWidgetItem(val)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(r_idx, c_idx, item)
        self.lbl_count.setText(f"{len(self._records)} saved bill(s)")

    def _selected_record_id(self) -> Optional[int]:
        row = self.table.currentRow()
        if row < 0 or row >= len(self._records):
            return None
        return self._records[row].id

    def _open_selected(self) -> None:
        rec_id = self._selected_record_id()
        if rec_id is not None:
            self.open_record_requested.emit(rec_id)

    def _dup_selected(self) -> None:
        rec_id = self._selected_record_id()
        if rec_id is not None:
            self.duplicate_next_month_requested.emit(rec_id)

    def _preview_selected(self) -> None:
        rec_id = self._selected_record_id()
        if rec_id is not None:
            self.preview_record_requested.emit(rec_id)

    def _pdf_selected(self) -> None:
        rec_id = self._selected_record_id()
        if rec_id is not None:
            self.pdf_record_requested.emit(rec_id)

    def _delete_selected(self) -> None:
        rec_id = self._selected_record_id()
        if rec_id is None:
            return
        reply = QMessageBox.question(
            self,
            "Delete Saved Bill",
            "Are you sure you want to permanently delete this saved monthly bill and summary sheet?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_record(rec_id)
            self.refresh()
