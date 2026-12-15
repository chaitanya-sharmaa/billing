"""Spreadsheet-like Daily Summary Sheet editor tab."""

from __future__ import annotations

from typing import List

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from app.calculations import (
    SummaryTotals,
    compute_summary_totals,
    format_month_short,
    parse_opening_closing_km,
)
from app.models import MonthlyRecord, SummaryRow, build_default_month_rows
from app.ui.i18n import UI_TEXT

COL_DATE = 0
COL_OPEN_KM = 1
COL_CLOSE_KM = 2
COL_TOTAL_KM = 3
COL_OPEN_TIME = 4
COL_CLOSE_TIME = 5
COL_TOTAL_HRS = 6

COLOR_SUNDAY = QBrush(QColor("#f1f5f9"))
COLOR_WORKED_SUNDAY = QBrush(QColor("#fef9c3"))
COLOR_ERROR = QBrush(QColor("#fee2e2"))
COLOR_NORMAL = QBrush(QColor("#ffffff"))
COLOR_CALC_COL = QBrush(QColor("#f8fafc"))


class SummarySheetTab(QWidget):
    """Interactive daily logbook matching the Summary Sheet Excel format."""

    summary_changed = Signal(object)  # emits SummaryTotals
    data_modified = Signal()
    request_next_step = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._loading = False
        self._year = 2026
        self._month = 11
        self._is_sunday_flags: List[bool] = []
        self._lang = "en"
        self._has_saved_data = True
        self._active_label = ""
        self._saved_at = ""
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Header info + helper buttons (2 compact rows so nothing clips on 1024px monitors)
        top_row1 = QHBoxLayout()
        self.header_info_lbl = QLabel("SUMMARY SHEET")
        self.header_info_lbl.setStyleSheet("font-size: 14px; font-weight: 700; color: #0f172a;")
        top_row1.addWidget(self.header_info_lbl)
        top_row1.addStretch()

        self.auto_carry_cb = QCheckBox("Auto-fill next day's Opening KM")
        self.auto_carry_cb.setToolTip(
            "When you enter Closing KM, automatically fill the next working day's blank Opening KM."
        )
        self.auto_carry_cb.setChecked(True)
        top_row1.addWidget(self.auto_carry_cb)
        layout.addLayout(top_row1)

        top_row2 = QHBoxLayout()
        self.btn_mark_off = QPushButton("Mark Row OFF / SUNDAY")
        self.btn_mark_off.clicked.connect(self._mark_selected_off)
        top_row2.addWidget(self.btn_mark_off)

        self.btn_mark_work = QPushButton("Mark Row Working")
        self.btn_mark_work.clicked.connect(self._mark_selected_working)
        top_row2.addWidget(self.btn_mark_work)

        self.btn_fill_times = QPushButton("Fill Default Times (8.45–19.00)")
        self.btn_fill_times.setToolTip(
            "Fill 8.45 / 19.00 on working rows that have KM entered but blank times."
        )
        self.btn_fill_times.clicked.connect(self._fill_default_times)
        top_row2.addWidget(self.btn_fill_times)

        top_row2.addStretch()

        self.btn_reset_month = QPushButton("Reset Month")
        self.btn_reset_month.setObjectName("dangerBtn")
        self.btn_reset_month.clicked.connect(self._reset_month)
        top_row2.addWidget(self.btn_reset_month)
        layout.addLayout(top_row2)

        # Clear notice banner when no saved data exists for selected Vehicle + Month + Year
        self.lbl_no_data = QLabel("")
        self.lbl_no_data.setWordWrap(True)
        self.lbl_no_data.setStyleSheet(
            "background-color: #fffbeb; border: 1.5px solid #f59e0b; border-radius: 6px; "
            "padding: 7px 12px; color: #92400e; font-weight: 700;"
        )
        self.lbl_no_data.setVisible(False)
        layout.addWidget(self.lbl_no_data)

        # Spreadsheet Table
        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            [
                "DATE",
                "OPENING KM",
                "CLOSING KM",
                "TOTAL K.M.",
                "OPENING TIME",
                "CLOSING TIME",
                "TOTAL HRS / REMARK",
            ]
        )
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(34)
        self.table.setAlternatingRowColors(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(COL_DATE, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(COL_TOTAL_KM, QHeaderView.ResizeMode.ResizeToContents)
        self.table.cellChanged.connect(self._on_cell_changed)
        layout.addWidget(self.table, stretch=1)

        # Bottom KPI summary strip
        kpi_row = QHBoxLayout()
        self.lbl_days = QLabel("Total Working Days: 0")
        self.lbl_days.setObjectName("kpiLabel")
        self.lbl_km = QLabel("Total KM: 0")
        self.lbl_km.setObjectName("kpiLabel")
        self.lbl_sundays = QLabel("Sundays Worked: 0")
        self.lbl_sundays.setObjectName("kpiLabel")
        self.lbl_hrs = QLabel("Extra Hours: 0")
        self.lbl_hrs.setObjectName("kpiLabel")
        self.lbl_warn = QLabel("")
        self.lbl_warn.setStyleSheet("color: #b91c1c; font-weight: 700;")

        kpi_row.addWidget(self.lbl_days)
        kpi_row.addWidget(self.lbl_km)
        kpi_row.addWidget(self.lbl_sundays)
        kpi_row.addWidget(self.lbl_hrs)
        kpi_row.addSpacing(12)
        kpi_row.addWidget(self.lbl_warn)
        kpi_row.addStretch()

        self.btn_next_bill = QPushButton("Next: Open Monthly Bill  →")
        self.btn_next_bill.setObjectName("primaryBtn")
        self.btn_next_bill.clicked.connect(self.request_next_step.emit)
        kpi_row.addWidget(self.btn_next_bill)
        layout.addLayout(kpi_row)

    def apply_language(self, lang: str) -> None:
        self._lang = lang
        t = UI_TEXT.get(lang, UI_TEXT["en"])
        self.auto_carry_cb.setText(t["auto_carry"])
        self.btn_mark_off.setText(t["mark_off"])
        self.btn_mark_work.setText(t["mark_work"])
        self.btn_fill_times.setText(t["fill_times"])
        self.btn_reset_month.setText(t["reset_month"])
        self.btn_next_bill.setText(t["next_bill"])
        self._refresh_no_data_banner()

    def set_data_available(
        self, available: bool, label: str = "", saved_at: str = ""
    ) -> None:
        self._has_saved_data = available
        if label:
            self._active_label = label
        if saved_at or not available:
            self._saved_at = saved_at
        self._refresh_no_data_banner()

    def _format_saved_date(self, raw: str) -> str:
        raw = (raw or "").strip()
        if len(raw) >= 16 and raw[4] == "-" and raw[7] == "-":
            # YYYY-MM-DD HH:MM:SS -> DD-MM-YYYY HH:MM
            return f"{raw[8:10]}-{raw[5:7]}-{raw[0:4]} {raw[11:16]}"
        return raw

    def _refresh_no_data_banner(self) -> None:
        if self._has_saved_data:
            ts = self._format_saved_date(self._saved_at)
            self.lbl_no_data.setStyleSheet(
                "background-color: #ecfdf5; border: 1.5px solid #10b981; border-radius: 6px; "
                "padding: 7px 12px; color: #065f46; font-weight: 700;"
            )
            if self._lang == "hi":
                date_part = f" — अंतिम सेव: {ts}" if ts else ""
                self.lbl_no_data.setText(
                    f"✓ सेव किया गया डेटा दिख रहा है: {self._active_label}{date_part}"
                )
            else:
                date_part = f" — Last saved: {ts}" if ts else ""
                self.lbl_no_data.setText(
                    f"✓ Showing saved data for {self._active_label}{date_part}"
                )
            self.lbl_no_data.setVisible(bool(self._active_label))
            return

        self.lbl_no_data.setStyleSheet(
            "background-color: #fffbeb; border: 1.5px solid #f59e0b; border-radius: 6px; "
            "padding: 7px 12px; color: #92400e; font-weight: 700;"
        )
        if self._lang == "hi":
            self.lbl_no_data.setText(
                f"डेटा उपलब्ध नहीं है: {self._active_label} के लिए कोई पुराना डेटा सेव नहीं है — भरने के लिए नई खाली शीट खुली है।"
            )
        else:
            self.lbl_no_data.setText(
                f"Data not available for {self._active_label} — showing a blank sheet ready to fill."
            )
        self.lbl_no_data.setVisible(True)

    def load_record(self, record: MonthlyRecord) -> None:
        self._loading = True
        try:
            self._year = record.year
            self._month = record.month
            self.update_header_banner(record)

            rows = record.summary_rows or build_default_month_rows(record.year, record.month)
            self._is_sunday_flags = [r.is_sunday for r in rows]
            self.table.setRowCount(len(rows))

            for r_idx, row in enumerate(rows):
                self._set_row_items(r_idx, row)
                self._recalculate_row(r_idx, propagate_next=False)
        finally:
            self._loading = False
        self._emit_totals(notify_modified=False)

    def update_header_banner(self, record: MonthlyRecord) -> None:
        self.header_info_lbl.setText(
            f"SUMMARY SHEET  •  {record.vehicle_no}  •  {format_month_short(record.year, record.month)}"
        )

    def _make_item(self, text: str, editable: bool = True) -> QTableWidgetItem:
        item = QTableWidgetItem(text)
        item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        if not editable:
            item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
        return item

    def _set_row_items(self, r_idx: int, row: SummaryRow) -> None:
        self.table.setItem(r_idx, COL_DATE, self._make_item(row.date_label, editable=False))
        self.table.setItem(r_idx, COL_OPEN_KM, self._make_item(row.opening_km))
        self.table.setItem(r_idx, COL_CLOSE_KM, self._make_item(row.closing_km))
        self.table.setItem(r_idx, COL_TOTAL_KM, self._make_item(str(row.total_km), editable=False))
        self.table.setItem(r_idx, COL_OPEN_TIME, self._make_item(row.opening_time))
        self.table.setItem(r_idx, COL_CLOSE_TIME, self._make_item(row.closing_time))
        self.table.setItem(r_idx, COL_TOTAL_HRS, self._make_item(row.total_hrs))

    def _cell_text(self, row: int, col: int) -> str:
        item = self.table.item(row, col)
        return item.text().strip() if item else ""

    def _set_cell_text(self, row: int, col: int, text: str) -> None:
        item = self.table.item(row, col)
        if item is None:
            item = self._make_item(text, editable=(col not in (COL_DATE, COL_TOTAL_KM)))
            self.table.setItem(row, col, item)
        else:
            item.setText(text)

    def _on_cell_changed(self, row: int, col: int) -> None:
        if self._loading or col in (COL_DATE, COL_TOTAL_KM):
            return
        self._loading = True
        try:
            # Auto-flag EXTRA if a numeric KM is typed on a Sunday
            if col == COL_OPEN_KM and self._is_sunday_flags[row]:
                op_text = self._cell_text(row, COL_OPEN_KM)
                _, is_working, _ = parse_opening_closing_km(op_text, self._cell_text(row, COL_CLOSE_KM))
                if is_working and not self._cell_text(row, COL_TOTAL_HRS):
                    self._set_cell_text(row, COL_TOTAL_HRS, "EXTRA")
                    if self._cell_text(row, COL_CLOSE_KM) == "0":
                        self._set_cell_text(row, COL_CLOSE_KM, "")
                    if self._cell_text(row, COL_OPEN_TIME) == "0.00":
                        self._set_cell_text(row, COL_OPEN_TIME, "")
                    if self._cell_text(row, COL_CLOSE_TIME) == "0.00":
                        self._set_cell_text(row, COL_CLOSE_TIME, "")

            propagate = col == COL_CLOSE_KM and self.auto_carry_cb.isChecked()
            self._recalculate_row(row, propagate_next=propagate)
        finally:
            self._loading = False
        self._emit_totals(notify_modified=True)

    def _recalculate_row(self, row: int, propagate_next: bool) -> None:
        op_text = self._cell_text(row, COL_OPEN_KM)
        cl_text = self._cell_text(row, COL_CLOSE_KM)
        km, is_working, has_error = parse_opening_closing_km(op_text, cl_text)

        self._set_cell_text(row, COL_TOTAL_KM, str(km) if (op_text or cl_text) else "")

        # Row background styling
        is_sun = self._is_sunday_flags[row] if row < len(self._is_sunday_flags) else False
        if has_error:
            bg = COLOR_ERROR
        elif is_sun and is_working:
            bg = COLOR_WORKED_SUNDAY
        elif not is_working and op_text.upper() in {"SUNDAY", "OFF", "HOLIDAY", "ABSENT", "LEAVE"}:
            bg = COLOR_SUNDAY
        else:
            bg = COLOR_NORMAL

        for c in range(7):
            item = self.table.item(row, c)
            if item is not None:
                if c == COL_TOTAL_KM and bg == COLOR_NORMAL:
                    item.setBackground(COLOR_CALC_COL)
                else:
                    item.setBackground(bg)

        # Carry Closing KM to next working day's blank Opening KM
        if propagate_next and is_working and not has_error and cl_text and cl_text != "0":
            next_row = row + 1
            while next_row < self.table.rowCount():
                next_op = self._cell_text(next_row, COL_OPEN_KM)
                if next_op.upper() in {"SUNDAY", "OFF", "HOLIDAY"}:
                    next_row += 1
                    continue
                if not next_op:
                    self._set_cell_text(next_row, COL_OPEN_KM, cl_text)
                    self._recalculate_row(next_row, propagate_next=False)
                break

    def _mark_selected_off(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            return
        self._loading = True
        try:
            label = "SUNDAY" if self._is_sunday_flags[row] else "OFF"
            self._set_cell_text(row, COL_OPEN_KM, label)
            self._set_cell_text(row, COL_CLOSE_KM, "0")
            self._set_cell_text(row, COL_OPEN_TIME, "0.00")
            self._set_cell_text(row, COL_CLOSE_TIME, "0.00")
            self._set_cell_text(row, COL_TOTAL_HRS, "")
            self._recalculate_row(row, propagate_next=False)
        finally:
            self._loading = False
        self._emit_totals(notify_modified=True)

    def _mark_selected_working(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            return
        self._loading = True
        try:
            if self._cell_text(row, COL_OPEN_KM).upper() in {"SUNDAY", "OFF", "HOLIDAY"}:
                self._set_cell_text(row, COL_OPEN_KM, "")
            if self._cell_text(row, COL_CLOSE_KM) == "0":
                self._set_cell_text(row, COL_CLOSE_KM, "")
            if self._cell_text(row, COL_OPEN_TIME) == "0.00":
                self._set_cell_text(row, COL_OPEN_TIME, "")
            if self._cell_text(row, COL_CLOSE_TIME) == "0.00":
                self._set_cell_text(row, COL_CLOSE_TIME, "")
            if self._is_sunday_flags[row] and not self._cell_text(row, COL_TOTAL_HRS):
                self._set_cell_text(row, COL_TOTAL_HRS, "EXTRA")
            self._recalculate_row(row, propagate_next=False)
        finally:
            self._loading = False
        self._emit_totals(notify_modified=True)

    def _fill_default_times(self) -> None:
        self._loading = True
        try:
            for row in range(self.table.rowCount()):
                _, is_working, _ = parse_opening_closing_km(
                    self._cell_text(row, COL_OPEN_KM),
                    self._cell_text(row, COL_CLOSE_KM),
                )
                if is_working:
                    if not self._cell_text(row, COL_OPEN_TIME):
                        self._set_cell_text(row, COL_OPEN_TIME, "8.45")
                    if not self._cell_text(row, COL_CLOSE_TIME):
                        self._set_cell_text(row, COL_CLOSE_TIME, "19.00")
        finally:
            self._loading = False
        self._emit_totals(notify_modified=True)

    def _reset_month(self) -> None:
        reply = QMessageBox.warning(
            self,
            "Clear Entire Month?",
            "WARNING: This will erase all daily KM and time entries for this month.\n\n"
            "Are you sure you want to clear the whole month?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        confirm2 = QMessageBox.question(
            self,
            "Confirm Clear Month",
            "Please confirm once more: erase all daily rows for this month?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if confirm2 != QMessageBox.StandardButton.Yes:
            return
        self._loading = True
        try:
            rows = build_default_month_rows(self._year, self._month)
            self._is_sunday_flags = [r.is_sunday for r in rows]
            self.table.setRowCount(len(rows))
            for idx, r in enumerate(rows):
                self._set_row_items(idx, r)
                self._recalculate_row(idx, propagate_next=False)
        finally:
            self._loading = False
        self._emit_totals(notify_modified=True)

    def collect_rows(self) -> List[SummaryRow]:
        rows: List[SummaryRow] = []
        for idx in range(self.table.rowCount()):
            op = self._cell_text(idx, COL_OPEN_KM)
            cl = self._cell_text(idx, COL_CLOSE_KM)
            km, _, _ = parse_opening_closing_km(op, cl)
            rows.append(
                SummaryRow(
                    day=idx + 1,
                    date_label=self._cell_text(idx, COL_DATE),
                    is_sunday=self._is_sunday_flags[idx] if idx < len(self._is_sunday_flags) else False,
                    opening_km=op,
                    closing_km=cl,
                    total_km=km,
                    opening_time=self._cell_text(idx, COL_OPEN_TIME),
                    closing_time=self._cell_text(idx, COL_CLOSE_TIME),
                    total_hrs=self._cell_text(idx, COL_TOTAL_HRS),
                )
            )
        return rows

    def get_totals(self) -> SummaryTotals:
        return compute_summary_totals([r.to_dict() for r in self.collect_rows()])

    def _emit_totals(self, notify_modified: bool) -> None:
        totals = self.get_totals()
        self.lbl_days.setText(f"Total Working Days: {totals.working_days}")
        self.lbl_km.setText(f"Total KM: {totals.total_km:,}")
        self.lbl_sundays.setText(f"Sundays Worked: {totals.sunday_worked_days}")
        self.lbl_hrs.setText(f"Extra Hours: {totals.extra_hours:g}")
        if totals.error_rows:
            self.lbl_warn.setText(
                f"Warning: {totals.error_rows} row(s) have Closing KM < Opening KM!"
            )
        else:
            self.lbl_warn.setText("")
        self.summary_changed.emit(totals)
        if notify_modified:
            self.data_modified.emit()
