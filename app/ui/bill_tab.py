"""Monthly Tax Invoice / Bill editor tab with live calculations and Summary Sheet sync."""

from __future__ import annotations

from decimal import Decimal
from typing import List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from app.calculations import (
    SummaryTotals,
    compute_bill_breakdown,
    format_billing_period,
    format_money,
    to_decimal,
)
from app.models import ClientPreset, MonthlyRecord
from app.ui.i18n import UI_TEXT


def _spin_money(max_val: float = 9_999_999.0, decimals: int = 2) -> QDoubleSpinBox:
    s = QDoubleSpinBox()
    s.setRange(0.0, max_val)
    s.setDecimals(decimals)
    s.setSingleStep(1.0)
    s.setGroupSeparatorShown(False)
    return s


class BillEditorTab(QWidget):
    """Form for Monthly Bill editing, linked to Summary Sheet with manual override."""

    data_modified = Signal()
    request_next_bill_no = Signal()
    request_sync_now = Signal()
    request_preview_bill = Signal()
    request_preview_both = Signal()
    request_print_bill = Signal()
    request_export_pdf = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._loading = False
        self._clients: List[ClientPreset] = []
        self._year = 2026
        self._month = 11
        self._lang = "en"
        self._build_ui()

    def _build_ui(self) -> None:
        outer = QHBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)
        outer.setSpacing(14)

        # LEFT SIDE: Scrollable form
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        form_container = QWidget()
        left_col = QVBoxLayout(form_container)
        left_col.setContentsMargins(0, 0, 6, 0)
        left_col.setSpacing(10)

        # --- Link Banner ---
        sync_card = QFrame()
        sync_card.setObjectName("card")
        sync_lay = QHBoxLayout(sync_card)
        sync_lay.setContentsMargins(12, 8, 12, 8)
        self.cb_sync = QCheckBox(
            "Auto-fill Working Days, Total KM && Extra Hours from Daily Summary Sheet"
        )
        self.cb_sync.setChecked(True)
        self.cb_sync.setStyleSheet("font-weight: 600; color: #065f46;")
        self.cb_sync.toggled.connect(self._on_sync_toggled)
        sync_lay.addWidget(self.cb_sync)
        sync_lay.addStretch()
        self.btn_sync_now = QPushButton("Sync Now")
        self.btn_sync_now.clicked.connect(self.request_sync_now.emit)
        sync_lay.addWidget(self.btn_sync_now)
        left_col.addWidget(sync_card)

        # --- Invoice Header Details ---
        hdr_group = QGroupBox("Invoice Details")
        hdr_grid = QGridLayout(hdr_group)
        hdr_grid.setSpacing(8)

        self.ed_bill_no = QLineEdit()
        self.btn_next_no = QPushButton("Auto Next #")
        self.btn_next_no.clicked.connect(self.request_next_bill_no.emit)
        bill_no_row = QHBoxLayout()
        bill_no_row.setContentsMargins(0, 0, 0, 0)
        bill_no_row.addWidget(self.ed_bill_no, stretch=1)
        bill_no_row.addWidget(self.btn_next_no)

        self.ed_bill_date = QLineEdit()
        self.ed_bill_date.setPlaceholderText("DD-MM-YYYY")
        self.cmb_client = QComboBox()
        self.ed_location = QLineEdit()
        self.ed_vehicle_no = QLineEdit()
        self.ed_vehicle_type = QLineEdit()
        self.ed_vehicle_config = QLineEdit()
        self.ed_form_id = QLineEdit()

        hdr_grid.addWidget(QLabel("Bill No."), 0, 0)
        hdr_grid.addLayout(bill_no_row, 0, 1)
        hdr_grid.addWidget(QLabel("Bill Date"), 0, 2)
        hdr_grid.addWidget(self.ed_bill_date, 0, 3)

        hdr_grid.addWidget(QLabel("Client"), 1, 0)
        hdr_grid.addWidget(self.cmb_client, 1, 1)
        hdr_grid.addWidget(QLabel("Location"), 1, 2)
        hdr_grid.addWidget(self.ed_location, 1, 3)

        hdr_grid.addWidget(QLabel("Vehicle No."), 2, 0)
        hdr_grid.addWidget(self.ed_vehicle_no, 2, 1)
        hdr_grid.addWidget(QLabel("Vehicle Type"), 2, 2)
        hdr_grid.addWidget(self.ed_vehicle_type, 2, 3)

        hdr_grid.addWidget(QLabel("Form ID"), 3, 0)
        hdr_grid.addWidget(self.ed_form_id, 3, 1)
        hdr_grid.addWidget(QLabel("Veh Config"), 3, 2)
        hdr_grid.addWidget(self.ed_vehicle_config, 3, 3)
        left_col.addWidget(hdr_group)

        # --- Working Days, KM & Daily Charges (Simple Essential View) ---
        calc_group = QGroupBox("Days, KM && Monthly Charges")
        calc_grid = QGridLayout(calc_group)
        calc_grid.setSpacing(8)

        self.sp_working_days = _spin_money(31.0, decimals=2)
        self.sp_total_km = _spin_money(999_999.0, decimals=2)
        self.sp_extra_hrs = _spin_money(500.0, decimals=2)
        self.sp_no_off = _spin_money()
        self.sp_no_entry = _spin_money()
        self.sp_parking = _spin_money()

        self.lbl_day_calc = QLabel("")
        self.lbl_day_calc.setStyleSheet("color: #1d4ed8; font-weight: 600;")
        self.lbl_km_calc = QLabel("")
        self.lbl_km_calc.setStyleSheet("color: #1d4ed8; font-weight: 600;")
        self.lbl_hr_calc = QLabel("")
        self.lbl_hr_calc.setStyleSheet("color: #1d4ed8; font-weight: 600;")

        calc_grid.addWidget(QLabel("Working Days"), 0, 0)
        calc_grid.addWidget(self.sp_working_days, 0, 1)
        calc_grid.addWidget(self.lbl_day_calc, 0, 2, 1, 2)

        calc_grid.addWidget(QLabel("Total KM"), 1, 0)
        calc_grid.addWidget(self.sp_total_km, 1, 1)
        calc_grid.addWidget(self.lbl_km_calc, 1, 2, 1, 2)

        calc_grid.addWidget(QLabel("Extra Hours"), 2, 0)
        calc_grid.addWidget(self.sp_extra_hrs, 2, 1)
        calc_grid.addWidget(self.lbl_hr_calc, 2, 2, 1, 2)

        calc_grid.addWidget(QLabel("NO OFF (Rs)"), 3, 0)
        calc_grid.addWidget(self.sp_no_off, 3, 1)
        calc_grid.addWidget(QLabel("NO ENTRY PERMISSION (Rs)"), 3, 2)
        calc_grid.addWidget(self.sp_no_entry, 3, 3)

        calc_grid.addWidget(QLabel("PARKING (Rs)"), 4, 0)
        calc_grid.addWidget(self.sp_parking, 4, 1)

        left_col.addWidget(calc_group)

        # --- Collapsible Advanced Rates & GST (hidden by default for Simple Mode!) ---
        self.btn_toggle_adv = QPushButton(UI_TEXT["en"]["more_rates_show"])
        self.btn_toggle_adv.setCheckable(True)
        self.btn_toggle_adv.setChecked(False)
        self.btn_toggle_adv.setStyleSheet("text-align: left; padding: 8px 12px; color: #1d4ed8;")
        self.btn_toggle_adv.toggled.connect(self._on_toggle_advanced)
        left_col.addWidget(self.btn_toggle_adv)

        self.adv_group = QGroupBox("Rate, Fuel, Other && GST Settings")
        adv_grid = QGridLayout(self.adv_group)
        adv_grid.setSpacing(8)

        self.sp_monthly_rate = _spin_money(1_000_000.0, decimals=2)
        self.sp_base_days = QSpinBox()
        self.sp_base_days.setRange(1, 31)
        self.sp_base_days.setValue(26)
        self.cb_custom_day_rate = QCheckBox("Custom Per-Day Rate:")
        self.sp_custom_day_rate = _spin_money(100_000.0, decimals=6)
        self.sp_custom_day_rate.setEnabled(False)
        self.cb_custom_day_rate.toggled.connect(self.sp_custom_day_rate.setEnabled)

        self.sp_mileage = _spin_money(100.0, decimals=2)
        self.sp_mileage.setMinimum(0.01)
        self.sp_fuel_rate = _spin_money(500.0, decimals=2)
        self.cb_fs_diff = QCheckBox("Use FS Diff (Current - Base):")
        self.sp_base_fuel = _spin_money(500.0, decimals=2)
        self.sp_base_fuel.setEnabled(False)
        self.cb_fs_diff.toggled.connect(self.sp_base_fuel.setEnabled)

        self.sp_extra_hr_rate = _spin_money(5000.0, decimals=2)
        self.ed_other_label = QLineEdit()
        self.ed_other_label.setPlaceholderText("Optional extra row label (leave blank to hide)")
        self.sp_other_amt = _spin_money()

        self.cmb_tax_mode = QComboBox()
        self.cmb_tax_mode.addItem("CGST + SGST (Intra-State)", "CGST_SGST")
        self.cmb_tax_mode.addItem("IGST (Inter-State)", "IGST")
        self.cmb_tax_mode.addItem("No GST", "NONE")

        self.sp_cgst = _spin_money(50.0, decimals=2)
        self.sp_sgst = _spin_money(50.0, decimals=2)
        self.sp_igst = _spin_money(50.0, decimals=2)

        adv_grid.addWidget(QLabel("Monthly Rate (Rs)"), 0, 0)
        adv_grid.addWidget(self.sp_monthly_rate, 0, 1)
        adv_grid.addWidget(QLabel("Base Days"), 0, 2)
        adv_grid.addWidget(self.sp_base_days, 0, 3)

        adv_grid.addWidget(self.cb_custom_day_rate, 1, 0, 1, 2)
        adv_grid.addWidget(self.sp_custom_day_rate, 1, 2, 1, 2)

        adv_grid.addWidget(QLabel("Mileage (KM/Unit)"), 2, 0)
        adv_grid.addWidget(self.sp_mileage, 2, 1)
        adv_grid.addWidget(QLabel("Fuel Rate (Rs)"), 2, 2)
        adv_grid.addWidget(self.sp_fuel_rate, 2, 3)

        adv_grid.addWidget(self.cb_fs_diff, 3, 0, 1, 2)
        adv_grid.addWidget(self.sp_base_fuel, 3, 2, 1, 2)

        adv_grid.addWidget(QLabel("Extra Hr Rate (Rs)"), 4, 0)
        adv_grid.addWidget(self.sp_extra_hr_rate, 4, 1)
        adv_grid.addWidget(QLabel("Other Amount (Rs)"), 4, 2)
        adv_grid.addWidget(self.sp_other_amt, 4, 3)

        adv_grid.addWidget(QLabel("Other Label"), 5, 0)
        adv_grid.addWidget(self.ed_other_label, 5, 1, 1, 3)

        adv_grid.addWidget(QLabel("GST Type"), 6, 0)
        adv_grid.addWidget(self.cmb_tax_mode, 6, 1)
        adv_grid.addWidget(QLabel("CGST %"), 6, 2)
        adv_grid.addWidget(self.sp_cgst, 6, 3)

        adv_grid.addWidget(QLabel("SGST %"), 7, 0)
        adv_grid.addWidget(self.sp_sgst, 7, 1)
        adv_grid.addWidget(QLabel("IGST %"), 7, 2)
        adv_grid.addWidget(self.sp_igst, 7, 3)

        self.adv_group.setVisible(False)
        left_col.addWidget(self.adv_group)
        left_col.addStretch()

        scroll.setWidget(form_container)
        outer.addWidget(scroll, stretch=3)

        # RIGHT SIDE: Scrollable Live Summary & Quick Print Card (fits short old monitors cleanly)
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setFrameShape(QFrame.Shape.NoFrame)
        right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        right_scroll.setMinimumWidth(315)
        right_scroll.setMaximumWidth(400)

        right_card = QFrame()
        right_card.setObjectName("card")
        right_lay = QVBoxLayout(right_card)
        right_lay.setContentsMargins(14, 10, 14, 10)
        right_lay.setSpacing(6)

        title = QLabel("Live Bill Summary")
        title.setStyleSheet("font-size: 16px; font-weight: 700; color: #0f172a;")
        right_lay.addWidget(title)

        self.lbl_period = QLabel("")
        self.lbl_period.setWordWrap(True)
        self.lbl_period.setStyleSheet("color: #475569; font-weight: 600; font-size: 12px;")
        right_lay.addWidget(self.lbl_period)

        self.lbl_sync_status = QLabel("Linked to Daily Summary Sheet")
        self.lbl_sync_status.setObjectName("syncBadge")
        right_lay.addWidget(self.lbl_sync_status)

        # Breakdown table inside card
        bd_form = QFormLayout()
        bd_form.setSpacing(3)
        bd_form.setLabelAlignment(Qt.AlignmentFlag.AlignLeft)

        self.val_work = QLabel("0.00")
        self.val_km = QLabel("0.00")
        self.val_extra = QLabel("0.00")
        self.val_no_off = QLabel("0.00")
        self.val_no_entry = QLabel("0.00")
        self.val_parking = QLabel("0.00")
        self.val_other = QLabel("0.00")
        self.val_subtotal = QLabel("0.00")
        self.val_cgst = QLabel("0.00")
        self.val_sgst = QLabel("0.00")
        self.val_igst = QLabel("0.00")

        for lbl in [
            self.val_work,
            self.val_km,
            self.val_extra,
            self.val_no_off,
            self.val_no_entry,
            self.val_parking,
            self.val_other,
            self.val_subtotal,
            self.val_cgst,
            self.val_sgst,
            self.val_igst,
        ]:
            lbl.setAlignment(Qt.AlignmentFlag.AlignRight)
            lbl.setStyleSheet("font-weight: 600;")

        self.val_subtotal.setStyleSheet("font-weight: 800; font-size: 14px; color: #0f172a;")

        bd_form.addRow("Working Days:", self.val_work)
        bd_form.addRow("KM / Fuel:", self.val_km)
        bd_form.addRow("Extra Hours:", self.val_extra)
        bd_form.addRow("No Off:", self.val_no_off)
        bd_form.addRow("No Entry Permission:", self.val_no_entry)
        bd_form.addRow("Parking:", self.val_parking)
        bd_form.addRow("Other:", self.val_other)

        sep1 = QFrame()
        sep1.setFrameShape(QFrame.Shape.HLine)
        sep1.setStyleSheet("color: #cbd5e1;")
        bd_form.addRow(sep1)

        bd_form.addRow("Total Without GST:", self.val_subtotal)
        bd_form.addRow("CGST:", self.val_cgst)
        bd_form.addRow("SGST:", self.val_sgst)
        bd_form.addRow("IGST:", self.val_igst)
        right_lay.addLayout(bd_form)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.Shape.HLine)
        sep2.setStyleSheet("color: #94a3b8;")
        right_lay.addWidget(sep2)

        tot_lbl = QLabel("Total Amount With GST (Rounded)")
        tot_lbl.setStyleSheet("color: #475569; font-weight: 600;")
        right_lay.addWidget(tot_lbl)

        self.val_grand_total = QLabel("Rs. 0")
        self.val_grand_total.setObjectName("grandTotalValue")
        right_lay.addWidget(self.val_grand_total)

        self.val_words = QLabel("Zero Rupees")
        self.val_words.setObjectName("wordsBanner")
        self.val_words.setWordWrap(True)
        right_lay.addWidget(self.val_words)

        right_lay.addStretch()

        self.cb_include_signature = QCheckBox("Include Signature && Stamp on Print")
        self.cb_include_signature.setChecked(True)
        self.cb_include_signature.setStyleSheet("font-weight: 600; color: #0f172a;")
        right_lay.addWidget(self.cb_include_signature)

        # Quick Print buttons
        self.btn_prev_bill = QPushButton("See Preview (Bill Only)")
        self.btn_prev_bill.clicked.connect(self.request_preview_bill.emit)
        right_lay.addWidget(self.btn_prev_bill)

        self.btn_prev_both = QPushButton("See Preview (Bill + Summary Sheet)")
        self.btn_prev_both.setObjectName("primaryBtn")
        self.btn_prev_both.clicked.connect(self.request_preview_both.emit)
        right_lay.addWidget(self.btn_prev_both)

        btn_row = QHBoxLayout()
        self.btn_print = QPushButton("Print Now...")
        self.btn_print.setObjectName("successBtn")
        self.btn_print.clicked.connect(self.request_print_bill.emit)
        self.btn_pdf = QPushButton("Save PDF")
        self.btn_pdf.clicked.connect(self.request_export_pdf.emit)
        btn_row.addWidget(self.btn_print)
        btn_row.addWidget(self.btn_pdf)
        right_lay.addLayout(btn_row)

        right_scroll.setWidget(right_card)
        outer.addWidget(right_scroll, stretch=1)

        # Wire live recalculation signals
        for widget in [
            self.ed_bill_no,
            self.ed_bill_date,
            self.ed_location,
            self.ed_vehicle_no,
            self.ed_vehicle_type,
            self.ed_vehicle_config,
            self.ed_form_id,
            self.ed_other_label,
        ]:
            widget.textChanged.connect(self._on_field_changed)

        for spin in [
            self.sp_working_days,
            self.sp_monthly_rate,
            self.sp_base_days,
            self.sp_custom_day_rate,
            self.sp_total_km,
            self.sp_mileage,
            self.sp_fuel_rate,
            self.sp_base_fuel,
            self.sp_extra_hrs,
            self.sp_extra_hr_rate,
            self.sp_no_off,
            self.sp_no_entry,
            self.sp_parking,
            self.sp_other_amt,
            self.sp_cgst,
            self.sp_sgst,
            self.sp_igst,
        ]:
            spin.valueChanged.connect(self._on_field_changed)

        self.cb_custom_day_rate.toggled.connect(self._on_field_changed)
        self.cb_fs_diff.toggled.connect(self._on_field_changed)
        self.cb_include_signature.toggled.connect(self._on_field_changed)
        self.cmb_tax_mode.currentIndexChanged.connect(self._on_tax_mode_changed)
        self.cmb_client.currentIndexChanged.connect(self._on_client_changed)

    def _on_toggle_advanced(self, checked: bool) -> None:
        self.adv_group.setVisible(checked)
        t = UI_TEXT.get(self._lang, UI_TEXT["en"])
        self.btn_toggle_adv.setText(t["more_rates_hide"] if checked else t["more_rates_show"])

    def apply_language(self, lang: str) -> None:
        self._lang = lang
        t = UI_TEXT.get(lang, UI_TEXT["en"])
        self.cb_sync.setText(t["sync_cb"])
        self.btn_sync_now.setText(t["sync_now"])
        self.btn_toggle_adv.setText(
            t["more_rates_hide"] if self.btn_toggle_adv.isChecked() else t["more_rates_show"]
        )
        self.cb_include_signature.setText(t["include_sig"])
        self.btn_prev_bill.setText(t["prev_bill_btn"])
        self.btn_prev_both.setText(t["prev_both_btn"])
        self.btn_print.setText(t["print_btn"])
        self.btn_pdf.setText(t["pdf_btn"])

    def set_clients(self, clients: List[ClientPreset], selected_id: Optional[int] = None) -> None:
        was_loading = self._loading  # re-entrant: don't clear the guard set by load_record
        self._loading = True
        try:
            self._clients = clients
            self.cmb_client.clear()
            sel_idx = 0
            for idx, c in enumerate(clients):
                self.cmb_client.addItem(c.name, c.id)
                if selected_id is not None and c.id == selected_id:
                    sel_idx = idx
            if clients:
                self.cmb_client.setCurrentIndex(sel_idx)
        finally:
            self._loading = was_loading

    def load_record(self, record: MonthlyRecord, clients: List[ClientPreset]) -> None:
        self._loading = True
        try:
            self._year = record.year
            self._month = record.month
            self.lbl_period.setText(format_billing_period(record.year, record.month))
            self.set_clients(clients, record.client_id)

            self.cb_sync.setChecked(record.sync_from_summary)
            self.cb_include_signature.setChecked(record.include_signature)
            self._apply_sync_ui_state(record.sync_from_summary)

            self.ed_bill_no.setText(record.bill_no)
            self.ed_bill_date.setText(record.bill_date)
            self.ed_location.setText(record.location)
            self.ed_vehicle_no.setText(record.vehicle_no)
            self.ed_vehicle_type.setText(record.vehicle_type)
            self.ed_vehicle_config.setText(record.vehicle_config)
            self.ed_form_id.setText(record.form_id)

            self.sp_working_days.setValue(float(record.working_days))
            self.sp_monthly_rate.setValue(float(record.monthly_rate))
            self.sp_base_days.setValue(int(record.base_days))

            has_custom = record.custom_per_day_rate is not None and record.custom_per_day_rate > 0
            self.cb_custom_day_rate.setChecked(has_custom)
            self.sp_custom_day_rate.setEnabled(has_custom)
            self.sp_custom_day_rate.setValue(float(record.custom_per_day_rate or 0.0))

            self.sp_total_km.setValue(float(record.total_km))
            self.sp_mileage.setValue(max(0.01, float(record.mileage)))
            self.sp_fuel_rate.setValue(float(record.fuel_rate))
            self.cb_fs_diff.setChecked(record.use_fs_diff)
            self.sp_base_fuel.setEnabled(record.use_fs_diff)
            self.sp_base_fuel.setValue(float(record.base_fuel_rate))

            self.sp_extra_hrs.setValue(float(record.extra_hours))
            self.sp_extra_hr_rate.setValue(float(record.extra_hour_rate))

            self.sp_no_off.setValue(float(record.no_off_amount))
            self.sp_no_entry.setValue(float(record.no_entry_amount))
            self.sp_parking.setValue(float(record.parking_amount))
            self.ed_other_label.setText(record.other_label)
            self.sp_other_amt.setValue(float(record.other_amount))

            idx = self.cmb_tax_mode.findData(record.tax_mode)
            self.cmb_tax_mode.setCurrentIndex(idx if idx >= 0 else 0)
            self.sp_cgst.setValue(float(record.cgst_rate))
            self.sp_sgst.setValue(float(record.sgst_rate))
            self.sp_igst.setValue(float(record.igst_rate))
            self._update_tax_spin_state()
        finally:
            self._loading = False
        self.recalculate_preview()

    def apply_summary_totals(self, totals: SummaryTotals, force: bool = False) -> None:
        """Sync Working Days, Total KM, and Extra Hours from Daily Summary Sheet."""
        if not force and not self.cb_sync.isChecked():
            return
        self._loading = True
        try:
            self.sp_working_days.setValue(float(totals.working_days))
            self.sp_total_km.setValue(float(totals.total_km))
            self.sp_extra_hrs.setValue(float(totals.extra_hours))
        finally:
            self._loading = False
        self.recalculate_preview()

    def _apply_sync_ui_state(self, synced: bool) -> None:
        self.sp_working_days.setEnabled(not synced)
        self.sp_total_km.setEnabled(not synced)
        self.sp_extra_hrs.setEnabled(not synced)
        if synced:
            self.lbl_sync_status.setText("Auto-Synced from Summary Sheet")
            self.lbl_sync_status.setStyleSheet(
                "background-color: #ecfdf5; border: 1px solid #a7f3d0; "
                "border-radius: 5px; padding: 4px 10px; color: #065f46; font-weight: 600;"
            )
        else:
            self.lbl_sync_status.setText("Manual Override Mode")
            self.lbl_sync_status.setStyleSheet(
                "background-color: #fffbeb; border: 1px solid #fde68a; "
                "border-radius: 5px; padding: 4px 10px; color: #92400e; font-weight: 600;"
            )

    def _on_sync_toggled(self, checked: bool) -> None:
        self._apply_sync_ui_state(checked)
        if not self._loading:
            if checked:
                self.request_sync_now.emit()
            self.data_modified.emit()

    def _on_tax_mode_changed(self) -> None:
        self._update_tax_spin_state()
        self._on_field_changed()

    def _update_tax_spin_state(self) -> None:
        mode = self.cmb_tax_mode.currentData()
        self.sp_cgst.setEnabled(mode == "CGST_SGST")
        self.sp_sgst.setEnabled(mode == "CGST_SGST")
        self.sp_igst.setEnabled(mode == "IGST")

    def _on_client_changed(self) -> None:
        if self._loading:
            return
        client_id = self.cmb_client.currentData()
        for c in self._clients:
            if c.id == client_id:
                if c.default_form_id and not self.ed_form_id.text().strip():
                    self.ed_form_id.setText(c.default_form_id)
                idx = self.cmb_tax_mode.findData(c.tax_mode)
                if idx >= 0:
                    self.cmb_tax_mode.setCurrentIndex(idx)
                break
        self._on_field_changed()

    def _on_field_changed(self) -> None:
        if self._loading:
            return
        self.recalculate_preview()
        self.data_modified.emit()

    def write_to_record(self, record: MonthlyRecord) -> MonthlyRecord:
        record.client_id = self.cmb_client.currentData()
        record.bill_no = self.ed_bill_no.text().strip()
        record.bill_date = self.ed_bill_date.text().strip()
        record.location = self.ed_location.text().strip()
        record.vehicle_no = self.ed_vehicle_no.text().strip()
        record.vehicle_type = self.ed_vehicle_type.text().strip() or "EECO"
        record.vehicle_config = self.ed_vehicle_config.text().strip()
        record.form_id = self.ed_form_id.text().strip()
        record.sync_from_summary = self.cb_sync.isChecked()
        record.include_signature = self.cb_include_signature.isChecked()

        record.working_days = self.sp_working_days.value()
        record.monthly_rate = self.sp_monthly_rate.value()
        record.base_days = self.sp_base_days.value()
        record.custom_per_day_rate = (
            self.sp_custom_day_rate.value() if self.cb_custom_day_rate.isChecked() else None
        )
        record.total_km = self.sp_total_km.value()
        record.mileage = self.sp_mileage.value()
        record.fuel_rate = self.sp_fuel_rate.value()
        record.use_fs_diff = self.cb_fs_diff.isChecked()
        record.base_fuel_rate = self.sp_base_fuel.value()
        record.extra_hours = self.sp_extra_hrs.value()
        record.extra_hour_rate = self.sp_extra_hr_rate.value()
        record.no_off_amount = self.sp_no_off.value()
        record.no_entry_amount = self.sp_no_entry.value()
        record.parking_amount = self.sp_parking.value()
        record.other_label = self.ed_other_label.text().strip()
        record.other_amount = self.sp_other_amt.value()

        record.tax_mode = self.cmb_tax_mode.currentData() or "CGST_SGST"
        record.cgst_rate = self.sp_cgst.value()
        record.sgst_rate = self.sp_sgst.value()
        record.igst_rate = self.sp_igst.value()

        bd = self._compute_current_breakdown()
        record.total_without_gst = float(bd.subtotal_without_gst)
        record.total_with_gst = bd.rounded_total_with_gst
        return record

    def _compute_current_breakdown(self):
        return compute_bill_breakdown(
            working_days=to_decimal(self.sp_working_days.value()),
            monthly_rate=to_decimal(self.sp_monthly_rate.value()),
            base_days=to_decimal(self.sp_base_days.value()),
            custom_per_day_rate=(
                to_decimal(self.sp_custom_day_rate.value())
                if self.cb_custom_day_rate.isChecked()
                else None
            ),
            total_km=to_decimal(self.sp_total_km.value()),
            mileage=to_decimal(self.sp_mileage.value()),
            fuel_rate=to_decimal(self.sp_fuel_rate.value()),
            use_fs_diff=self.cb_fs_diff.isChecked(),
            base_fuel_rate=to_decimal(self.sp_base_fuel.value()),
            extra_hours=to_decimal(self.sp_extra_hrs.value()),
            extra_hour_rate=to_decimal(self.sp_extra_hr_rate.value()),
            no_off_amount=to_decimal(self.sp_no_off.value()),
            no_entry_amount=to_decimal(self.sp_no_entry.value()),
            parking_amount=to_decimal(self.sp_parking.value()),
            other_amount=to_decimal(self.sp_other_amt.value()),
            tax_mode=self.cmb_tax_mode.currentData() or "CGST_SGST",
            cgst_rate=to_decimal(self.sp_cgst.value()),
            sgst_rate=to_decimal(self.sp_sgst.value()),
            igst_rate=to_decimal(self.sp_igst.value()),
        )

    def recalculate_preview(self) -> None:
        bd = self._compute_current_breakdown()
        self.lbl_day_calc.setText(
            f"{bd.per_day_rate_label}  →  Rs. {format_money(bd.working_day_amount)}"
        )
        self.lbl_km_calc.setText(
            f"{bd.km_formula_label}  →  Rs. {format_money(bd.km_amount)}"
        )
        self.lbl_hr_calc.setText(
            f"{bd.extra_hour_label}  →  Rs. {format_money(bd.extra_hour_amount)}"
        )

        self.val_work.setText(format_money(bd.working_day_amount))
        self.val_km.setText(format_money(bd.km_amount))
        self.val_extra.setText(format_money(bd.extra_hour_amount))
        self.val_no_off.setText(format_money(bd.no_off_amount))
        self.val_no_entry.setText(format_money(bd.no_entry_amount))
        self.val_parking.setText(format_money(bd.parking_amount))
        self.val_other.setText(format_money(bd.other_amount))
        self.val_subtotal.setText(format_money(bd.subtotal_without_gst))
        self.val_cgst.setText(format_money(bd.cgst_amount))
        self.val_sgst.setText(format_money(bd.sgst_amount))
        self.val_igst.setText(format_money(bd.igst_amount))
        self.val_grand_total.setText(f"Rs. {bd.rounded_total_with_gst:,}")
        self.val_words.setText(bd.amount_in_words)
