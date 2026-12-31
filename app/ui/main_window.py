"""Main desktop window coordinating Summary Sheet, Monthly Bill, History, Presets, and Printing."""

from __future__ import annotations

import calendar
import datetime as dt
import re
from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt, QTimer, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QAbstractSpinBox,
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMenu,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QStatusBar,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from app.calculations import (
    SummaryTotals,
    month_date_range,
    suggest_bill_number,
)
from app.database import BillingDatabase
from app.excel_export import export_to_excel
from app.models import (
    MonthlyRecord,
    VehiclePreset,
    build_default_month_rows,
)
from app.pdf_printer import (
    PrintMode,
    export_to_pdf,
    show_print_dialog,
    show_print_preview,
)
from app.ui.bill_tab import BillEditorTab
from app.ui.history_tab import HistoryTab
from app.ui.i18n import UI_TEXT
from app.ui.presets_tab import PresetsTab
from app.ui.styles import build_stylesheet
from app.ui.summary_tab import SummarySheetTab
from app.updater import check_for_updates_async
from app.version import APP_VERSION


class MainWindow(QMainWindow):
    """Main desktop application window."""

    update_available = Signal(str, str)  # (latest_version, download_url)

    def __init__(self, db: BillingDatabase):
        super().__init__()
        self.db = db
        self.current_record: MonthlyRecord = MonthlyRecord()
        self._dirty = False
        self._suppress_autoload = False
        self._lang = "en"
        self._font_size = 16
        self._vehicles: List[VehiclePreset] = []

        self._autosave_timer = QTimer(self)
        self._autosave_timer.setSingleShot(True)
        self._autosave_timer.setInterval(1200)
        self._autosave_timer.timeout.connect(self._auto_save_now)

        self.setWindowTitle(f"Sai Yatra Cargo Service Billing v{APP_VERSION}")
        self.setMinimumSize(800, 560)
        self.resize(1240, 720)

        self._build_ui()
        self._reload_vehicle_selector()
        self._load_initial_record()

        self.update_available.connect(self._on_update_available)
        QTimer.singleShot(
            3000,
            lambda: check_for_updates_async(
                APP_VERSION,
                lambda ver, url: self.update_available.emit(ver, url),
            ),
        )

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # --- Top Workspace Bar (2 compact rows so it fits even 1024x768 old monitors) ---
        top_bar = QFrame()
        top_bar.setObjectName("topBar")
        top_outer = QVBoxLayout(top_bar)
        top_outer.setContentsMargins(12, 8, 12, 8)
        top_outer.setSpacing(6)

        row1 = QHBoxLayout()
        row1.setSpacing(8)
        self.lbl_brand = QLabel("Sai Yatra Cargo Service Billing")
        self.lbl_brand.setStyleSheet("font-size: 15px; font-weight: 800; color: #1d4ed8;")
        row1.addWidget(self.lbl_brand)
        row1.addStretch()

        self.lbl_save_status = QLabel("✓ Auto-Saved")
        self.lbl_save_status.setObjectName("savedBadge")
        row1.addWidget(self.lbl_save_status)

        # Direct 1-click Print Preview & Print Now (Both Pages: Bill + Summary Sheet)
        self.btn_preview = QPushButton("See Preview")
        self.btn_preview.setObjectName("primaryBtn")
        self.btn_preview.setToolTip("Preview Monthly Bill + Daily Summary Sheet (2 pages)")
        self.btn_preview.clicked.connect(lambda: self._preview_current("both"))
        row1.addWidget(self.btn_preview)

        self.btn_print = QPushButton("Print Now")
        self.btn_print.setObjectName("successBtn")
        self.btn_print.setToolTip("Print Monthly Bill + Daily Summary Sheet (2 pages)")
        self.btn_print.clicked.connect(lambda: self._print_current("both"))
        row1.addWidget(self.btn_print)

        # Export dropdown (PDF / Excel)
        self.btn_export = QPushButton("PDF / Excel ▾")
        export_menu = QMenu(self)
        act_pdf_both = QAction("Save PDF — Both Pages (Bill + Summary Sheet)", self)
        act_pdf_both.triggered.connect(lambda: self._export_current_pdf("both"))
        act_pdf_bill = QAction("Save PDF — Monthly Bill Only", self)
        act_pdf_bill.triggered.connect(lambda: self._export_current_pdf("bill"))
        act_pdf_sum = QAction("Save PDF — Summary Sheet Only", self)
        act_pdf_sum.triggered.connect(lambda: self._export_current_pdf("summary"))
        act_xlsx = QAction("Export Excel Workbook (.xlsx)", self)
        act_xlsx.triggered.connect(self._export_current_excel)
        export_menu.addAction(act_pdf_both)
        export_menu.addAction(act_pdf_bill)
        export_menu.addAction(act_pdf_sum)
        export_menu.addSeparator()
        export_menu.addAction(act_xlsx)
        self.btn_export.setMenu(export_menu)
        row1.addWidget(self.btn_export)

        # Font size A- / A+ and Hindi / English toggle
        self.btn_font_dec = QPushButton("A-")
        self.btn_font_dec.setToolTip("Smaller text")
        self.btn_font_dec.setStyleSheet("padding: 6px 10px;")
        self.btn_font_dec.clicked.connect(lambda: self._adjust_font(-1))
        row1.addWidget(self.btn_font_dec)

        self.btn_font_inc = QPushButton("A+")
        self.btn_font_inc.setToolTip("Larger text")
        self.btn_font_inc.setStyleSheet("padding: 6px 10px;")
        self.btn_font_inc.clicked.connect(lambda: self._adjust_font(1))
        row1.addWidget(self.btn_font_inc)

        self.btn_lang = QPushButton("हिंदी")
        self.btn_lang.setToolTip("Switch app labels between English and Hindi")
        self.btn_lang.clicked.connect(self._toggle_language)
        row1.addWidget(self.btn_lang)
        top_outer.addLayout(row1)

        row2 = QHBoxLayout()
        row2.setSpacing(8)
        self.lbl_veh = QLabel("Vehicle:")
        row2.addWidget(self.lbl_veh)
        self.cmb_vehicle = QComboBox()
        self.cmb_vehicle.setMinimumWidth(175)
        self.cmb_vehicle.currentIndexChanged.connect(self._on_selector_changed)
        row2.addWidget(self.cmb_vehicle)

        self.lbl_month = QLabel("Month:")
        row2.addWidget(self.lbl_month)
        self.cmb_month = QComboBox()
        for m in range(1, 13):
            self.cmb_month.addItem(calendar.month_name[m], m)
        self.cmb_month.setCurrentIndex(dt.date.today().month - 1)
        self.cmb_month.currentIndexChanged.connect(self._on_selector_changed)
        row2.addWidget(self.cmb_month)

        self.cmb_year = QComboBox()
        cur_year = dt.date.today().year
        for y in range(cur_year - 1, cur_year + 8):
            self.cmb_year.addItem(str(y), y)
        y_idx = self.cmb_year.findData(cur_year)
        if y_idx >= 0:
            self.cmb_year.setCurrentIndex(y_idx)
        self.cmb_year.currentIndexChanged.connect(self._on_selector_changed)
        row2.addWidget(self.cmb_year)
        row2.addStretch()
        top_outer.addLayout(row2)

        root.addWidget(top_bar)

        # --- Main Tabs ---
        tab_wrap = QWidget()
        tab_lay = QVBoxLayout(tab_wrap)
        tab_lay.setContentsMargins(10, 10, 10, 10)

        self.tabs = QTabWidget()
        self.summary_tab = SummarySheetTab()
        self.bill_tab = BillEditorTab()
        self.history_tab = HistoryTab(self.db)
        self.presets_tab = PresetsTab(self.db)

        self.tabs.addTab(self.summary_tab, "1. Daily Summary Sheet")
        self.tabs.addTab(self.bill_tab, "2. Monthly Bill / Invoice")
        self.tabs.addTab(self.history_tab, "3. Saved Bills && History")
        self.tabs.addTab(self.presets_tab, "4. Vehicles, Clients && Settings")

        tab_lay.addWidget(self.tabs)
        root.addWidget(tab_wrap, stretch=1)

        # Status bar
        self.status = QStatusBar()
        self.setStatusBar(self.status)
        lbl_copy = QLabel(
            f"v{APP_VERSION}  ·  © 2026 Chaitanya Sharma · Sai Yatra Cargo Services (Personal Use Only)"
        )
        lbl_copy.setStyleSheet("color: #64748b; font-size: 12px; padding-right: 8px;")
        self._update_url = ""
        self.btn_update = QPushButton("")
        self.btn_update.setCursor(Qt.CursorShape.PointingHandCursor)
        self.btn_update.setStyleSheet(
            "QPushButton { background-color: #dcfce7; color: #166534; border: 1px solid #86efac; "
            "border-radius: 4px; padding: 2px 10px; font-size: 12px; font-weight: 700; } "
            "QPushButton:hover { background-color: #bbf7d0; }"
        )
        self.btn_update.setVisible(False)
        self.btn_update.clicked.connect(
            lambda: QDesktopServices.openUrl(QUrl(self._update_url)) if self._update_url else None
        )
        self.status.addPermanentWidget(self.btn_update)
        self.status.addPermanentWidget(lbl_copy)
        self.status.showMessage(f"Database: {self.db.db_path}")

        # Connect signals
        self.summary_tab.summary_changed.connect(self._on_summary_totals_changed)
        self.summary_tab.data_modified.connect(self._mark_dirty)
        self.summary_tab.request_next_step.connect(lambda: self.tabs.setCurrentWidget(self.bill_tab))
        self.bill_tab.data_modified.connect(self._on_bill_modified)
        self.bill_tab.request_next_bill_no.connect(self._assign_next_bill_no)
        self.bill_tab.request_sync_now.connect(self._force_sync_summary_to_bill)
        self.bill_tab.request_preview_bill.connect(lambda: self._preview_current("bill"))
        self.bill_tab.request_preview_both.connect(lambda: self._preview_current("both"))
        self.bill_tab.request_print_bill.connect(lambda: self._print_current("both"))
        self.bill_tab.request_export_pdf.connect(lambda: self._export_current_pdf("both"))

        self.history_tab.open_record_requested.connect(self._open_record_by_id)
        self.history_tab.duplicate_next_month_requested.connect(self._duplicate_to_next_month)
        self.history_tab.preview_record_requested.connect(self._preview_record_by_id)
        self.history_tab.pdf_record_requested.connect(self._pdf_record_by_id)

        self.presets_tab.presets_updated.connect(self._on_presets_updated)

        # Keyboard shortcuts
        QShortcut(QKeySequence("Ctrl+S"), self, activated=self._save_current_record)
        QShortcut(QKeySequence("Ctrl+P"), self, activated=lambda: self._print_current("both"))
        for idx in range(4):
            QShortcut(
                QKeySequence(f"Ctrl+{idx + 1}"),
                self,
                activated=lambda i=idx: self.tabs.setCurrentIndex(i),
            )
            QShortcut(
                QKeySequence(f"Alt+{idx + 1}"),
                self,
                activated=lambda i=idx: self.tabs.setCurrentIndex(i),
            )

    def _on_update_available(self, latest_ver: str, url: str) -> None:
        self._update_url = url
        self.btn_update.setText(f"⬆ New version v{latest_ver} — Download")
        self.btn_update.setToolTip(f"Open download link for version {latest_ver}")
        self.btn_update.setVisible(True)

    # ==============================================================
    # Loading & Presets
    # ==============================================================
    def _reload_vehicle_selector(self) -> None:
        self._suppress_autoload = True
        try:
            prev_id = self.cmb_vehicle.currentData()
            self._vehicles = self.db.list_vehicles()
            self.cmb_vehicle.clear()
            sel_idx = 0
            for idx, v in enumerate(self._vehicles):
                self.cmb_vehicle.addItem(f"{v.vehicle_no}  ({v.location or '-'})", v.id)
                if prev_id is not None and v.id == prev_id:
                    sel_idx = idx
            if self._vehicles:
                self.cmb_vehicle.setCurrentIndex(sel_idx)
        finally:
            self._suppress_autoload = False

    def _on_selector_changed(self) -> None:
        if self._suppress_autoload:
            return
        self._load_or_create_for_selection()

    def _adjust_font(self, delta: int) -> None:
        self._font_size = max(13, min(22, self._font_size + delta))
        app = QApplication.instance()
        if app is not None:
            app.setStyleSheet(build_stylesheet(self._font_size))

    def _toggle_language(self) -> None:
        self._lang = "hi" if self._lang == "en" else "en"
        t = UI_TEXT[self._lang]
        self.lbl_brand.setText(t["brand"])
        self.lbl_veh.setText(t["vehicle"])
        self.lbl_month.setText(t["month"])
        self.btn_preview.setText(t["preview"])
        self.btn_print.setText(t["print_now"])
        self.btn_export.setText(t["export"])
        self.btn_lang.setText(t["lang_btn"])
        self.lbl_save_status.setText(t["saving"] if self._dirty else t["saved"])
        self.tabs.setTabText(0, t["tab_summary"])
        self.tabs.setTabText(1, t["tab_bill"])
        self.tabs.setTabText(2, t["tab_history"])
        self.tabs.setTabText(3, t["tab_settings"])
        self.summary_tab.apply_language(self._lang)
        self.bill_tab.apply_language(self._lang)

    def _on_presets_updated(self) -> None:
        self._reload_vehicle_selector()
        clients = self.db.list_clients()
        self.bill_tab.set_clients(clients, self.current_record.client_id)
        self.status.showMessage("Presets & settings updated.", 4000)

    def _load_initial_record(self) -> None:
        existing = self.db.list_records()
        if existing:
            self._set_active_record(existing[0])
            return
        self._create_new_record_from_selection(confirm_unsaved=False)

    def _confirm_discard_if_dirty(self) -> bool:
        """Auto-save any pending changes instead of interrupting with a popup."""
        if self._autosave_timer.isActive():
            self._autosave_timer.stop()
        if self._dirty:
            self._save_current_record()
        return True

    def _load_or_create_for_selection(self) -> None:
        if not self._confirm_discard_if_dirty():
            return
        veh_id = self.cmb_vehicle.currentData()
        month = self.cmb_month.currentData()
        year = self.cmb_year.currentData() or dt.date.today().year

        vehicle = self.db.get_vehicle(veh_id) if veh_id is not None else None
        if vehicle is not None:
            existing = self.db.find_record(vehicle.vehicle_no, year, month)
            if existing is not None:
                self._set_active_record(existing)
                self.status.showMessage(
                    f"Loaded saved record for {vehicle.vehicle_no} ({calendar.month_abbr[month]} {year}).",
                    4000,
                )
                return

        self._create_new_record_from_selection(confirm_unsaved=False)

    def _create_new_record_from_selection(self, confirm_unsaved: bool = True) -> None:
        if confirm_unsaved and not self._confirm_discard_if_dirty():
            return
        veh_id = self.cmb_vehicle.currentData()
        month = self.cmb_month.currentData() or dt.date.today().month
        year = self.cmb_year.currentData() or dt.date.today().year

        vehicle = self.db.get_vehicle(veh_id) if veh_id is not None else None
        company = self.db.get_company_profile()
        client = self.db.get_client(vehicle.client_id if vehicle else None)

        _, last_day = month_date_range(year, month)
        bill_no = suggest_bill_number(year, month, company.next_bill_seq)

        rec = MonthlyRecord(
            id=None,
            vehicle_preset_id=vehicle.id if vehicle else None,
            client_id=client.id if client else None,
            year=year,
            month=month,
            bill_no=bill_no,
            bill_date=last_day.strftime("%d-%m-%Y"),
            location=vehicle.location if vehicle else "",
            vehicle_no=vehicle.vehicle_no if vehicle else "",
            vehicle_type=vehicle.vehicle_type if vehicle else "EECO",
            vehicle_config=vehicle.vehicle_config if vehicle else "",
            form_id=client.default_form_id if client else "",
            sync_from_summary=True,
            include_signature=company.show_signature,
            working_days=0.0,
            monthly_rate=vehicle.monthly_rate if vehicle else 29500.0,
            base_days=vehicle.base_days if vehicle else 26,
            total_km=0.0,
            mileage=vehicle.mileage if vehicle else 13.0,
            fuel_rate=vehicle.fuel_rate if vehicle else 57.98,
            base_fuel_rate=vehicle.base_fuel_rate if vehicle else 0.0,
            use_fs_diff=vehicle.use_fs_diff if vehicle else False,
            extra_hours=0.0,
            extra_hour_rate=vehicle.extra_hour_rate if vehicle else 25.0,
            no_off_amount=vehicle.default_no_off if vehicle else 1500.0,
            no_entry_amount=vehicle.default_no_entry if vehicle else 592.30,
            parking_amount=vehicle.default_parking if vehicle else 0.0,
            tax_mode=client.tax_mode if client else "CGST_SGST",
            cgst_rate=company.default_cgst_rate,
            sgst_rate=company.default_sgst_rate,
            igst_rate=company.default_igst_rate,
            summary_rows=build_default_month_rows(year, month),
        )
        self._set_active_record(rec)
        self.status.showMessage(
            f"Created new sheet for {rec.vehicle_no} ({calendar.month_abbr[month]} {year}).",
            4000,
        )

    def _set_active_record(self, record: MonthlyRecord) -> None:
        self._autosave_timer.stop()
        self._suppress_autoload = True
        try:
            self.current_record = record
            # Sync top selectors
            m_idx = self.cmb_month.findData(record.month)
            if m_idx >= 0:
                self.cmb_month.setCurrentIndex(m_idx)
            y_idx = self.cmb_year.findData(record.year)
            if y_idx < 0:
                self.cmb_year.addItem(str(record.year), record.year)
                y_idx = self.cmb_year.findData(record.year)
            self.cmb_year.setCurrentIndex(y_idx)
            if record.vehicle_preset_id is not None:
                v_idx = self.cmb_vehicle.findData(record.vehicle_preset_id)
                if v_idx >= 0:
                    self.cmb_vehicle.setCurrentIndex(v_idx)

            clients = self.db.list_clients()
            self.bill_tab.load_record(record, clients)
            self.summary_tab.load_record(record)
            label = f"{record.vehicle_no or 'Vehicle'} ({calendar.month_abbr[record.month]} {record.year})"
            self.summary_tab.set_data_available(
                record.id is not None, label, record.updated_at or ""
            )
            self._dirty = False
            self.lbl_save_status.setText(UI_TEXT[self._lang]["saved"])
            self._update_window_title()
        finally:
            self._suppress_autoload = False

    # ==============================================================
    # Sync, Save, and History Actions
    # ==============================================================
    def _on_summary_totals_changed(self, totals: SummaryTotals) -> None:
        self.bill_tab.apply_summary_totals(totals, force=False)

    def _force_sync_summary_to_bill(self) -> None:
        totals = self.summary_tab.get_totals()
        self.bill_tab.apply_summary_totals(totals, force=True)
        self._mark_dirty()

    def _on_bill_modified(self) -> None:
        self._mark_dirty()
        self.bill_tab.write_to_record(self.current_record)
        self.summary_tab.update_header_banner(self.current_record)

    def _mark_dirty(self) -> None:
        self._dirty = True
        self.lbl_save_status.setText(UI_TEXT[self._lang]["saving"])
        self._update_window_title()
        self._autosave_timer.start()

    def _auto_save_now(self) -> None:
        if self._dirty:
            self._save_current_record()

    def _update_window_title(self) -> None:
        star = " *" if self._dirty else ""
        rec = self.current_record
        self.setWindowTitle(
            f"Sai Yatra Cargo Service Billing — {rec.vehicle_no or 'New Bill'} "
            f"({calendar.month_abbr[rec.month]} {rec.year}){star}"
        )

    def _collect_current_record(self) -> MonthlyRecord:
        self.bill_tab.write_to_record(self.current_record)
        self.current_record.summary_rows = self.summary_tab.collect_rows()
        return self.current_record

    def _assign_next_bill_no(self) -> None:
        company = self.db.get_company_profile()
        next_no = suggest_bill_number(
            self.current_record.year,
            self.current_record.month,
            company.next_bill_seq,
        )
        self.bill_tab.ed_bill_no.setText(next_no)

    def _save_current_record(self) -> None:
        was_new = self.current_record.id is None
        rec = self._collect_current_record()
        self.db.save_record(rec)

        # Auto-bump next bill sequence if this was a brand new bill using >= next_bill_seq
        if was_new:
            company = self.db.get_company_profile()
            m = re.search(r"(\d+)\s*$", rec.bill_no)
            if m:
                used_seq = int(m.group(1))
                if used_seq >= company.next_bill_seq:
                    self.db.increment_bill_seq(used_seq + 1)
                    self.presets_tab.refresh_all()

        self._dirty = False
        self._autosave_timer.stop()
        label = f"{rec.vehicle_no or 'Vehicle'} ({calendar.month_abbr[rec.month]} {rec.year})"
        self.summary_tab.set_data_available(True, label, rec.updated_at or "")
        self.lbl_save_status.setText(UI_TEXT[self._lang]["saved"])
        self._update_window_title()
        self.history_tab.refresh()
        self.status.showMessage(
            f"Auto-saved Bill {rec.bill_no} ({rec.vehicle_no} — Rs. {rec.total_with_gst:,}).",
            4000,
        )

    def _open_record_by_id(self, record_id: int) -> None:
        if not self._confirm_discard_if_dirty():
            return
        rec = self.db.get_record(record_id)
        if rec is None:
            return
        self._set_active_record(rec)
        self.tabs.setCurrentWidget(self.bill_tab)

    def _duplicate_to_next_month(self, record_id: int) -> None:
        if not self._confirm_discard_if_dirty():
            return
        src = self.db.get_record(record_id)
        if src is None:
            return
        next_month = 1 if src.month == 12 else src.month + 1
        next_year = src.year + 1 if src.month == 12 else src.year
        _, last_day = month_date_range(next_year, next_month)
        company = self.db.get_company_profile()

        src.id = None
        src.year = next_year
        src.month = next_month
        src.bill_date = last_day.strftime("%d-%m-%Y")
        src.bill_no = suggest_bill_number(next_year, next_month, company.next_bill_seq)
        src.summary_rows = build_default_month_rows(next_year, next_month)
        if src.sync_from_summary:
            src.working_days = 0.0
            src.total_km = 0.0
            src.extra_hours = 0.0

        self._set_active_record(src)
        self._mark_dirty()
        self.tabs.setCurrentWidget(self.summary_tab)
        self.status.showMessage(
            f"Copied settings to {calendar.month_name[next_month]} {next_year}. Ready to fill!",
            5000,
        )

    # ==============================================================
    # Print, Print Preview, PDF, and Excel Export
    # ==============================================================
    def _preview_current(self, mode: PrintMode) -> None:
        rec = self._collect_current_record()
        company = self.db.get_company_profile()
        client = self.db.get_client(rec.client_id)
        show_print_preview(self, rec, company, client, mode=mode)

    def _print_current(self, mode: PrintMode) -> None:
        rec = self._collect_current_record()
        company = self.db.get_company_profile()
        client = self.db.get_client(rec.client_id)
        if show_print_dialog(self, rec, company, client, mode=mode):
            self.status.showMessage("Document sent to printer.", 4000)

    def _default_filename(self, rec: MonthlyRecord, suffix: str, ext: str) -> str:
        safe_veh = re.sub(r"[^A-Za-z0-9_-]+", "", rec.vehicle_no or "Vehicle")
        return f"{safe_veh}_{rec.year}-{rec.month:02d}_{suffix}.{ext}"

    def _export_current_pdf(self, mode: PrintMode) -> None:
        rec = self._collect_current_record()
        self._export_record_pdf_dialog(rec, mode)

    def _export_record_pdf_dialog(self, rec: MonthlyRecord, mode: PrintMode) -> None:
        suffix = {"bill": "Bill", "summary": "SummarySheet", "both": "Bill_and_Summary"}[mode]
        default_name = self._default_filename(rec, suffix, "pdf")
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save A4 PDF",
            default_name,
            "PDF Files (*.pdf)",
        )
        if not out_path:
            return
        company = self.db.get_company_profile()
        client = self.db.get_client(rec.client_id)
        export_to_pdf(Path(out_path), rec, company, client, mode=mode)
        self.status.showMessage(f"Saved PDF: {out_path}", 5000)
        QMessageBox.information(self, "PDF Saved", f"PDF exported successfully:\n{out_path}")

    def _export_current_excel(self) -> None:
        rec = self._collect_current_record()
        default_name = self._default_filename(rec, "Billing", "xlsx")
        out_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export Excel Workbook",
            default_name,
            "Excel Files (*.xlsx)",
        )
        if not out_path:
            return
        company = self.db.get_company_profile()
        client = self.db.get_client(rec.client_id)
        export_to_excel(Path(out_path), rec, company, client)
        self.status.showMessage(f"Saved Excel: {out_path}", 5000)
        QMessageBox.information(self, "Excel Exported", f"Excel file saved:\n{out_path}")

    def _preview_record_by_id(self, record_id: int) -> None:
        rec = self.db.get_record(record_id)
        if rec is None:
            return
        company = self.db.get_company_profile()
        client = self.db.get_client(rec.client_id)
        show_print_preview(self, rec, company, client, mode="both")

    def _pdf_record_by_id(self, record_id: int) -> None:
        rec = self.db.get_record(record_id)
        if rec is None:
            return
        self._export_record_pdf_dialog(rec, mode="both")

    def keyPressEvent(self, event) -> None:
        """Allow bare 1/2/3/4 keys to switch tabs when NOT typing inside an input/table editor."""
        if (
            event.modifiers() == Qt.KeyboardModifier.NoModifier
            and event.key() in (Qt.Key.Key_1, Qt.Key.Key_2, Qt.Key.Key_3, Qt.Key.Key_4)
        ):
            fw = QApplication.focusWidget()
            is_typing = isinstance(
                fw, (QLineEdit, QAbstractSpinBox, QTextEdit, QPlainTextEdit)
            ) or (
                fw is not None
                and self.summary_tab.table.isAncestorOf(fw)
            )
            if not is_typing:
                self.tabs.setCurrentIndex(event.key() - Qt.Key.Key_1)
                event.accept()
                return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        if self._confirm_discard_if_dirty():
            event.accept()
        else:
            event.ignore()
