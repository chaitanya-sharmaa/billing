"""Vehicles, Clients, and Company Profile presets management tab."""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from app.database import BillingDatabase
from app.models import ClientPreset, CompanyProfile, VehiclePreset
from app.resources import BUILTIN_SIGNATURE, resolve_signature


def _dspin(max_val: float = 9_999_999.0, decimals: int = 2) -> QDoubleSpinBox:
    s = QDoubleSpinBox()
    s.setRange(0.0, max_val)
    s.setDecimals(decimals)
    return s


def _wrap_scroll(widget: QWidget) -> QScrollArea:
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    scroll.setWidget(widget)
    return scroll


class PresetsTab(QWidget):
    """Master data manager for Vehicles/Rate Presets, Clients, and Company Profile."""

    presets_updated = Signal()

    def __init__(self, db: BillingDatabase, parent: QWidget | None = None):
        super().__init__(parent)
        self.db = db
        self._vehicles: List[VehiclePreset] = []
        self._clients: List[ClientPreset] = []
        self._current_vehicle_id: Optional[int] = None
        self._current_client_id: Optional[int] = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)

        self.subtabs = QTabWidget()
        self.subtabs.addTab(self._build_vehicles_tab(), "Vehicles && Rate Presets")
        self.subtabs.addTab(self._build_clients_tab(), "Clients")
        self.subtabs.addTab(self._build_company_tab(), "Company Profile && Signature")
        layout.addWidget(self.subtabs)

        self.refresh_all()

    # ==============================================================
    # 1. Vehicles & Rate Presets
    # ==============================================================
    def _build_vehicles_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(14)

        left = QVBoxLayout()
        self.veh_list = QListWidget()
        self.veh_list.currentRowChanged.connect(self._on_vehicle_selected)
        left.addWidget(self.veh_list, stretch=1)

        lbtns = QHBoxLayout()
        btn_new = QPushButton("+ Add Vehicle")
        btn_new.clicked.connect(self._new_vehicle)
        btn_del = QPushButton("Delete")
        btn_del.setObjectName("dangerBtn")
        btn_del.clicked.connect(self._delete_vehicle)
        lbtns.addWidget(btn_new)
        lbtns.addWidget(btn_del)
        left.addLayout(lbtns)
        lay.addLayout(left, stretch=1)

        card = QFrame()
        card.setObjectName("card")
        form_wrap = QVBoxLayout(card)
        form = QFormLayout()
        form.setSpacing(8)

        self.v_no = QLineEdit()
        self.v_type = QLineEdit()
        self.v_config = QLineEdit()
        self.v_loc = QLineEdit()
        self.v_client = QComboBox()
        self.v_monthly = _dspin()
        self.v_base_days = QSpinBox()
        self.v_base_days.setRange(1, 31)
        self.v_mileage = _dspin(200.0, 2)
        self.v_mileage.setMinimum(0.01)
        self.v_fuel = _dspin(500.0, 2)
        self.v_use_fs = QCheckBox("Use FS Diff (Current Fuel Rate - Base Fuel Rate)")
        self.v_base_fuel = _dspin(500.0, 2)
        self.v_hr_rate = _dspin(5000.0, 2)
        self.v_no_off = _dspin()
        self.v_no_entry = _dspin()
        self.v_parking = _dspin()

        form.addRow("Vehicle No. *", self.v_no)
        form.addRow("Vehicle Type (e.g. EECO)", self.v_type)
        form.addRow("Vehicle Config", self.v_config)
        form.addRow("Location", self.v_loc)
        form.addRow("Default Client", self.v_client)
        form.addRow("Monthly Fixed Rate (Rs)", self.v_monthly)
        form.addRow("Standard Base Days", self.v_base_days)
        form.addRow("Mileage (KM / Litre or KG)", self.v_mileage)
        form.addRow("Fuel Rate (Rs)", self.v_fuel)
        form.addRow("", self.v_use_fs)
        form.addRow("Base Fuel Rate (for FS Diff)", self.v_base_fuel)
        form.addRow("Extra Hour Rate (Rs/Hr)", self.v_hr_rate)
        form.addRow("Default NO OFF (Rs)", self.v_no_off)
        form.addRow("Default NO ENTRY PERMISSION (Rs)", self.v_no_entry)
        form.addRow("Default PARKING (Rs)", self.v_parking)

        form_wrap.addLayout(form)
        form_wrap.addStretch()

        btn_save = QPushButton("Save Vehicle Preset")
        btn_save.setObjectName("primaryBtn")
        btn_save.clicked.connect(self._save_vehicle)
        form_wrap.addWidget(btn_save, alignment=Qt.AlignmentFlag.AlignRight)

        lay.addWidget(_wrap_scroll(card), stretch=2)
        return page

    # ==============================================================
    # 2. Clients
    # ==============================================================
    def _build_clients_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(14)

        left = QVBoxLayout()
        self.cli_list = QListWidget()
        self.cli_list.currentRowChanged.connect(self._on_client_selected)
        left.addWidget(self.cli_list, stretch=1)

        lbtns = QHBoxLayout()
        btn_new = QPushButton("+ Add Client")
        btn_new.clicked.connect(self._new_client)
        btn_del = QPushButton("Delete")
        btn_del.setObjectName("dangerBtn")
        btn_del.clicked.connect(self._delete_client)
        lbtns.addWidget(btn_new)
        lbtns.addWidget(btn_del)
        left.addLayout(lbtns)
        lay.addLayout(left, stretch=1)

        card = QFrame()
        card.setObjectName("card")
        form_wrap = QVBoxLayout(card)
        form = QFormLayout()
        form.setSpacing(8)

        self.c_name = QLineEdit()
        self.c_header_name = QLineEdit()
        self.c_gstin = QLineEdit()
        self.c_addr1 = QLineEdit()
        self.c_addr2 = QLineEdit()
        self.c_form_id = QLineEdit()
        self.c_tax_mode = QComboBox()
        self.c_tax_mode.addItem("CGST + SGST (Intra-State)", "CGST_SGST")
        self.c_tax_mode.addItem("IGST (Inter-State)", "IGST")
        self.c_tax_mode.addItem("No GST", "NONE")

        form.addRow("Client Name (in GST box) *", self.c_name)
        form.addRow("Header Name (e.g. M/S ...)", self.c_header_name)
        form.addRow("Client GSTIN", self.c_gstin)
        form.addRow("Address Line 1", self.c_addr1)
        form.addRow("Address Line 2", self.c_addr2)
        form.addRow("Default FORM ID", self.c_form_id)
        form.addRow("Default GST Type", self.c_tax_mode)

        form_wrap.addLayout(form)
        form_wrap.addStretch()

        btn_save = QPushButton("Save Client")
        btn_save.setObjectName("primaryBtn")
        btn_save.clicked.connect(self._save_client)
        form_wrap.addWidget(btn_save, alignment=Qt.AlignmentFlag.AlignRight)

        lay.addWidget(_wrap_scroll(card), stretch=2)
        return page

    # ==============================================================
    # 3. Company Profile & Signature
    # ==============================================================
    def _build_company_tab(self) -> QWidget:
        page = QWidget()
        lay = QHBoxLayout(page)
        lay.setContentsMargins(12, 12, 12, 12)
        lay.setSpacing(14)

        card = QFrame()
        card.setObjectName("card")
        form_wrap = QVBoxLayout(card)
        form = QFormLayout()
        form.setSpacing(8)

        self.co_name = QLineEdit()
        self.co_short = QLineEdit()
        self.co_addr1 = QLineEdit()
        self.co_addr2 = QLineEdit()
        self.co_taddr1 = QLineEdit()
        self.co_taddr2 = QLineEdit()
        self.co_gstin = QLineEdit()
        self.co_hsn = QLineEdit()
        self.co_pan = QLineEdit()
        self.co_cgst = _dspin(50.0, 2)
        self.co_sgst = _dspin(50.0, 2)
        self.co_igst = _dspin(50.0, 2)
        self.co_next_seq = QSpinBox()
        self.co_next_seq.setRange(1, 999999)

        form.addRow("Company Header Title", self.co_name)
        form.addRow("Company Name (in GST box)", self.co_short)
        form.addRow("Header Address Line 1", self.co_addr1)
        form.addRow("Header Address Line 2 (City && Mobile)", self.co_addr2)
        form.addRow("GST Box Address Line 1", self.co_taddr1)
        form.addRow("GST Box Address Line 2", self.co_taddr2)
        form.addRow("Company GSTIN", self.co_gstin)
        form.addRow("HSN / SAC Code", self.co_hsn)
        form.addRow("PAN Number", self.co_pan)
        form.addRow("Default CGST %", self.co_cgst)
        form.addRow("Default SGST %", self.co_sgst)
        form.addRow("Default IGST %", self.co_igst)
        form.addRow("Next Bill Sequence Number", self.co_next_seq)

        form_wrap.addLayout(form)
        form_wrap.addStretch()

        btn_save = QPushButton("Save Company Profile")
        btn_save.setObjectName("primaryBtn")
        btn_save.clicked.connect(self._save_company)
        form_wrap.addWidget(btn_save, alignment=Qt.AlignmentFlag.AlignRight)
        lay.addWidget(_wrap_scroll(card), stretch=2)

        # Signature / Stamp side card
        sig_card = QFrame()
        sig_card.setObjectName("card")
        sig_lay = QVBoxLayout(sig_card)
        sig_lay.setContentsMargins(14, 14, 14, 14)
        sig_lay.setSpacing(10)

        sig_title = QLabel("Optional Signature / Stamp Image")
        sig_title.setStyleSheet("font-size: 14px; font-weight: 700;")
        sig_lay.addWidget(sig_title)

        sig_desc = QLabel(
            "Your signature & stamp from the original sheet is used by default and prints in the "
            "'Authorised Signature' box. You can upload another PNG/JPG, or remove it to sign by hand."
        )
        sig_desc.setWordWrap(True)
        sig_desc.setStyleSheet("color: #475569; font-size: 12px;")
        sig_lay.addWidget(sig_desc)

        self.co_show_sig = QCheckBox("Print Signature && Stamp by Default")
        self.co_show_sig.setChecked(True)
        self.co_show_sig.setStyleSheet("font-weight: 600; color: #0f172a;")
        sig_lay.addWidget(self.co_show_sig)

        self.co_sig_path = QLineEdit()
        self.co_sig_path.setReadOnly(True)
        sig_lay.addWidget(self.co_sig_path)

        self.sig_preview = QLabel("No signature image selected")
        self.sig_preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sig_preview.setMinimumHeight(140)
        self.sig_preview.setStyleSheet(
            "background-color: #f8fafc; border: 1px dashed #cbd5e1; border-radius: 6px; color: #64748b;"
        )
        sig_lay.addWidget(self.sig_preview)

        sbtns1 = QHBoxLayout()
        btn_browse = QPushButton("Choose Image...")
        btn_browse.clicked.connect(self._browse_signature)
        btn_clear = QPushButton("Remove")
        btn_clear.setObjectName("dangerBtn")
        btn_clear.clicked.connect(self._clear_signature)
        sbtns1.addWidget(btn_browse)
        sbtns1.addWidget(btn_clear)
        sig_lay.addLayout(sbtns1)

        btn_default = QPushButton("Use Sheet Signature")
        btn_default.setToolTip("Use the signature & stamp taken from your original sheet")
        btn_default.clicked.connect(self._use_builtin_signature)
        sig_lay.addWidget(btn_default)
        sig_lay.addStretch()

        sig_scroll = _wrap_scroll(sig_card)
        sig_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lay.addWidget(sig_scroll, stretch=1)
        return page

    # ==============================================================
    # Data Loading & Saving
    # ==============================================================
    def refresh_all(self) -> None:
        self._load_clients()
        self._load_vehicles()
        self._load_company()

    def _load_clients(self) -> None:
        self._clients = self.db.list_clients()
        self.cli_list.clear()
        self.v_client.clear()
        for c in self._clients:
            self.cli_list.addItem(QListWidgetItem(c.name))
            self.v_client.addItem(c.name, c.id)
        if self._clients:
            self.cli_list.setCurrentRow(0)

    def _load_vehicles(self) -> None:
        self._vehicles = self.db.list_vehicles()
        self.veh_list.clear()
        for v in self._vehicles:
            label = f"{v.vehicle_no}  ({v.location or 'No Location'})"
            self.veh_list.addItem(QListWidgetItem(label))
        if self._vehicles:
            self.veh_list.setCurrentRow(0)

    def _load_company(self) -> None:
        p = self.db.get_company_profile()
        self.co_name.setText(p.name)
        self.co_short.setText(p.short_name)
        self.co_addr1.setText(p.address_line1)
        self.co_addr2.setText(p.address_line2)
        self.co_taddr1.setText(p.table_address_line1)
        self.co_taddr2.setText(p.table_address_line2)
        self.co_gstin.setText(p.gstin)
        self.co_hsn.setText(p.hsn_code)
        self.co_pan.setText(p.pan)
        self.co_cgst.setValue(p.default_cgst_rate)
        self.co_sgst.setValue(p.default_sgst_rate)
        self.co_igst.setValue(p.default_igst_rate)
        self.co_next_seq.setValue(p.next_bill_seq)
        self.co_sig_path.setText(p.signature_image_path)
        self.co_show_sig.setChecked(p.show_signature)
        self._refresh_sig_preview(p.signature_image_path)

    def _on_vehicle_selected(self, row: int) -> None:
        if row < 0 or row >= len(self._vehicles):
            return
        v = self._vehicles[row]
        self._current_vehicle_id = v.id
        self.v_no.setText(v.vehicle_no)
        self.v_type.setText(v.vehicle_type)
        self.v_config.setText(v.vehicle_config)
        self.v_loc.setText(v.location)
        idx = self.v_client.findData(v.client_id)
        if idx >= 0:
            self.v_client.setCurrentIndex(idx)
        self.v_monthly.setValue(v.monthly_rate)
        self.v_base_days.setValue(v.base_days)
        self.v_mileage.setValue(max(0.01, v.mileage))
        self.v_fuel.setValue(v.fuel_rate)
        self.v_use_fs.setChecked(v.use_fs_diff)
        self.v_base_fuel.setValue(v.base_fuel_rate)
        self.v_hr_rate.setValue(v.extra_hour_rate)
        self.v_no_off.setValue(v.default_no_off)
        self.v_no_entry.setValue(v.default_no_entry)
        self.v_parking.setValue(v.default_parking)

    def _new_vehicle(self) -> None:
        self._current_vehicle_id = None
        self.veh_list.clearSelection()
        self.v_no.clear()
        self.v_type.setText("EECO")
        self.v_config.clear()
        self.v_loc.clear()
        self.v_monthly.setValue(29500.0)
        self.v_base_days.setValue(26)
        self.v_mileage.setValue(13.0)
        self.v_fuel.setValue(57.98)
        self.v_use_fs.setChecked(False)
        self.v_base_fuel.setValue(0.0)
        self.v_hr_rate.setValue(25.0)
        self.v_no_off.setValue(1500.0)
        self.v_no_entry.setValue(592.30)
        self.v_parking.setValue(0.0)
        self.v_no.setFocus()

    def _save_vehicle(self) -> None:
        veh_no = self.v_no.text().strip()
        if not veh_no:
            QMessageBox.warning(self, "Missing Vehicle No.", "Please enter a Vehicle Number.")
            return
        v = VehiclePreset(
            id=self._current_vehicle_id,
            vehicle_no=veh_no,
            vehicle_type=self.v_type.text().strip() or "EECO",
            vehicle_config=self.v_config.text().strip(),
            location=self.v_loc.text().strip(),
            client_id=self.v_client.currentData(),
            monthly_rate=self.v_monthly.value(),
            base_days=self.v_base_days.value(),
            mileage=self.v_mileage.value(),
            fuel_rate=self.v_fuel.value(),
            base_fuel_rate=self.v_base_fuel.value(),
            use_fs_diff=self.v_use_fs.isChecked(),
            extra_hour_rate=self.v_hr_rate.value(),
            default_no_off=self.v_no_off.value(),
            default_no_entry=self.v_no_entry.value(),
            default_parking=self.v_parking.value(),
        )
        self.db.save_vehicle(v)
        self._load_vehicles()
        self.presets_updated.emit()
        QMessageBox.information(self, "Saved", f"Vehicle preset '{veh_no}' saved.")

    def _delete_vehicle(self) -> None:
        if self._current_vehicle_id is None:
            return
        reply = QMessageBox.question(
            self,
            "Delete Vehicle Preset",
            "Delete this vehicle preset? Existing saved bills will not be deleted.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_vehicle(self._current_vehicle_id)
            self._current_vehicle_id = None
            self._load_vehicles()
            self.presets_updated.emit()

    def _on_client_selected(self, row: int) -> None:
        if row < 0 or row >= len(self._clients):
            return
        c = self._clients[row]
        self._current_client_id = c.id
        self.c_name.setText(c.name)
        self.c_header_name.setText(c.header_name)
        self.c_gstin.setText(c.gstin)
        self.c_addr1.setText(c.address_line1)
        self.c_addr2.setText(c.address_line2)
        self.c_form_id.setText(c.default_form_id)
        idx = self.c_tax_mode.findData(c.tax_mode)
        self.c_tax_mode.setCurrentIndex(idx if idx >= 0 else 0)

    def _new_client(self) -> None:
        self._current_client_id = None
        self.cli_list.clearSelection()
        self.c_name.clear()
        self.c_header_name.clear()
        self.c_gstin.clear()
        self.c_addr1.clear()
        self.c_addr2.clear()
        self.c_form_id.clear()
        self.c_tax_mode.setCurrentIndex(0)
        self.c_name.setFocus()

    def _save_client(self) -> None:
        name = self.c_name.text().strip()
        if not name:
            QMessageBox.warning(self, "Missing Client Name", "Please enter a Client Name.")
            return
        c = ClientPreset(
            id=self._current_client_id,
            name=name,
            header_name=self.c_header_name.text().strip() or f"M/S {name}.",
            gstin=self.c_gstin.text().strip(),
            address_line1=self.c_addr1.text().strip(),
            address_line2=self.c_addr2.text().strip(),
            default_form_id=self.c_form_id.text().strip(),
            tax_mode=self.c_tax_mode.currentData() or "CGST_SGST",
        )
        self.db.save_client(c)
        self._load_clients()
        self.presets_updated.emit()
        QMessageBox.information(self, "Saved", f"Client '{name}' saved.")

    def _delete_client(self) -> None:
        if self._current_client_id is None:
            return
        if len(self._clients) <= 1:
            QMessageBox.warning(self, "Cannot Delete", "At least one client must remain.")
            return
        reply = QMessageBox.question(
            self,
            "Delete Client",
            "Delete this client preset?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.db.delete_client(self._current_client_id)
            self._current_client_id = None
            self._load_clients()
            self.presets_updated.emit()

    def _save_company(self) -> None:
        profile = CompanyProfile(
            id=1,
            name=self.co_name.text().strip(),
            short_name=self.co_short.text().strip(),
            address_line1=self.co_addr1.text().strip(),
            address_line2=self.co_addr2.text().strip(),
            table_address_line1=self.co_taddr1.text().strip(),
            table_address_line2=self.co_taddr2.text().strip(),
            gstin=self.co_gstin.text().strip(),
            hsn_code=self.co_hsn.text().strip(),
            pan=self.co_pan.text().strip(),
            default_cgst_rate=self.co_cgst.value(),
            default_sgst_rate=self.co_sgst.value(),
            default_igst_rate=self.co_igst.value(),
            signature_image_path=self.co_sig_path.text().strip(),
            show_signature=self.co_show_sig.isChecked(),
            next_bill_seq=self.co_next_seq.value(),
        )
        self.db.save_company_profile(profile)
        self.presets_updated.emit()
        QMessageBox.information(self, "Saved", "Company profile updated.")

    def _browse_signature(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Signature / Stamp Image",
            "",
            "Images (*.png *.jpg *.jpeg *.bmp)",
        )
        if path:
            self.co_sig_path.setText(path)
            self._refresh_sig_preview(path)

    def _clear_signature(self) -> None:
        self.co_sig_path.clear()
        self._refresh_sig_preview("")

    def _use_builtin_signature(self) -> None:
        self.co_sig_path.setText(BUILTIN_SIGNATURE)
        self._refresh_sig_preview(BUILTIN_SIGNATURE)

    def _refresh_sig_preview(self, path: str) -> None:
        path = resolve_signature(path)
        if path and Path(path).exists():
            pm = QPixmap(path)
            if not pm.isNull():
                self.sig_preview.setPixmap(
                    pm.scaled(
                        240,
                        130,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                )
                return
        self.sig_preview.setPixmap(QPixmap())
        self.sig_preview.setText("No signature image selected")
