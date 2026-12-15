"""Automated verification suite matching both uploaded Excel formats and rendering outputs."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

# Ensure headless Qt works reliably in CI / automated tests
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

APP_ROOT = Path(__file__).resolve().parents[1]
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from PySide6.QtWidgets import QApplication

from app.calculations import (
    amount_to_indian_words,
    compute_bill_breakdown,
    compute_summary_totals,
    format_billing_period,
    format_month_short,
    suggest_bill_number,
)
from app.database import BillingDatabase
from app.excel_export import export_to_excel
from app.models import MonthlyRecord, build_default_month_rows
from app.pdf_printer import export_to_pdf, render_page_to_png
from app.ui.main_window import MainWindow

# Exact November 2026 readings from Image 2 (DL1LS-9121, V E D)
IMAGE2_DAILY_DATA = {
    2: ("389759", "389823", "8.40", "19.00", ""),
    3: ("389836", "389897", "8.40", "18.50", ""),
    4: ("389911", "390005", "8.45", "19.00", ""),
    5: ("390018", "390085", "8.45", "18.50", ""),
    6: ("390099", "390170", "8.40", "18.50", ""),
    7: ("390183", "390245", "8.40", "5.00", ""),
    8: ("390257", "390307", "10.25", "16.30", "EXTRA"),
    9: ("390322", "390365", "8.50", "16.15", ""),
    10: ("390379", "390420", "8.40", "17.25", ""),
    11: ("390435", "390490", "8.45", "19.00", ""),
    12: ("390504", "390546", "8.40", "18.35", ""),
    13: ("390560", "390630", "8.30", "19.00", ""),
    14: ("390642", "390685", "8.20", "17.10", ""),
    16: ("390695", "390725", "8.45", "18.50", ""),
    17: ("390738", "390799", "8.45", "18.50", ""),
    18: ("390814", "390885", "8.30", "19.39", ""),
    19: ("390899", "390963", "8.35", "19.35", ""),
    20: ("390976", "391059", "8.25", "19.15", ""),
    21: ("391071", "391135", "8.45", "18.50", ""),
    23: ("391150", "391215", "8.35", "19.00", ""),
    24: ("391228", "391290", "8.20", "20.15", ""),
    25: ("391303", "391358", "8.30", "19.39", ""),
    26: ("391371", "391415", "8.45", "18.50", ""),
    27: ("391428", "391487", "8.45", "18.50", ""),
    28: ("391499", "391550", "8.40", "19.00", ""),
    30: ("391644", "391718", "8.50", "20.45", ""),
}


class BillingAppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.qt_app = QApplication.instance() or QApplication([])

    def test_image1_exact_invoice_calculation(self) -> None:
        """Verify exact match with Image 1 (Sai Yatra -> Blue Dart, Nov 2026)."""
        bd = compute_bill_breakdown(
            working_days=Decimal("22"),
            monthly_rate=Decimal("29500"),
            base_days=Decimal("26"),
            custom_per_day_rate=None,
            total_km=Decimal("1834"),
            mileage=Decimal("13"),
            fuel_rate=Decimal("57.98"),
            extra_hours=Decimal("0"),
            extra_hour_rate=Decimal("25"),
            no_off_amount=Decimal("1500.00"),
            no_entry_amount=Decimal("592.30"),
            parking_amount=Decimal("0"),
            tax_mode="CGST_SGST",
            cgst_rate=Decimal("9"),
            sgst_rate=Decimal("9"),
        )
        self.assertEqual(bd.working_day_amount, Decimal("24961.54"))
        self.assertEqual(bd.km_amount, Decimal("8179.64"))
        self.assertEqual(bd.extra_hour_amount, Decimal("0.00"))
        self.assertEqual(bd.subtotal_without_gst, Decimal("35233.48"))
        self.assertEqual(bd.cgst_amount, Decimal("3171.01"))
        self.assertEqual(bd.sgst_amount, Decimal("3171.01"))
        self.assertEqual(bd.rounded_total_with_gst, 41576)
        self.assertEqual(
            bd.amount_in_words,
            "Forty One Thousand Five Hundred Seventy Six Rupees",
        )
        self.assertEqual(
            format_billing_period(2026, 11),
            "MONTH OF NOVEMBER - 01-11-2026 - TO - 30-11-2026",
        )
        self.assertEqual(suggest_bill_number(2026, 11, 63), "2026 ,27 / 063")

    def test_indian_number_words_lakhs_and_crores(self) -> None:
        self.assertEqual(
            amount_to_indian_words(125430),
            "One Lakh Twenty Five Thousand Four Hundred Thirty Rupees",
        )
        self.assertEqual(
            amount_to_indian_words(10000000),
            "One Crore Rupees",
        )

    def test_image2_exact_summary_sheet_totals(self) -> None:
        """Verify exact match with Image 2 (DL1LS-9121, Nov 2026 -> 26 days, 1546 KM)."""
        rows = build_default_month_rows(2026, 11)
        self.assertEqual(len(rows), 30)
        self.assertEqual(format_month_short(2026, 11), "11/26")

        # Sundays in Nov 2026: 1, 8, 15, 22, 29
        sundays = [r.day for r in rows if r.is_sunday]
        self.assertEqual(sundays, [1, 8, 15, 22, 29])

        for row in rows:
            if row.day in IMAGE2_DAILY_DATA:
                op, cl, ot, ct, hrs = IMAGE2_DAILY_DATA[row.day]
                row.opening_km = op
                row.closing_km = cl
                row.total_km = int(cl) - int(op)
                row.opening_time = ot
                row.closing_time = ct
                row.total_hrs = hrs

        totals = compute_summary_totals([r.to_dict() for r in rows])
        self.assertEqual(totals.working_days, 26)
        self.assertEqual(totals.total_km, 1546)
        self.assertEqual(totals.sunday_worked_days, 1)
        self.assertEqual(totals.error_rows, 0)

    def test_database_pdf_excel_and_gui_integration(self) -> None:
        """Verify SQLite persistence, GUI linking, PDF/PNG rendering, and Excel export."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            db = BillingDatabase(tmp / "test_billing.db")
            company = db.get_company_profile()
            clients = db.list_clients()
            vehicles = db.list_vehicles()
            self.assertEqual(company.name, "SAI YATRA CARGO SERVICES")
            self.assertEqual(company.signature_image_path, "builtin")
            from app.resources import resolve_signature
            self.assertTrue(Path(resolve_signature("builtin")).exists())
            self.assertEqual(len(clients), 1)
            self.assertEqual(len(vehicles), 2)

            # Build record matching Image 1 & Image 2
            rows = build_default_month_rows(2026, 11)
            for row in rows:
                if row.day in IMAGE2_DAILY_DATA:
                    op, cl, ot, ct, hrs = IMAGE2_DAILY_DATA[row.day]
                    row.opening_km = op
                    row.closing_km = cl
                    row.total_km = int(cl) - int(op)
                    row.opening_time = ot
                    row.closing_time = ct
                    row.total_hrs = hrs

            rec = MonthlyRecord(
                vehicle_preset_id=vehicles[0].id,
                client_id=clients[0].id,
                year=2026,
                month=11,
                bill_no="2026 ,27 / 063",
                bill_date="30-11-2026",
                location="D C T",
                vehicle_no="DL1LS- 8693",
                vehicle_type="EECO",
                form_id="1083399",
                sync_from_summary=False,
                working_days=22,
                monthly_rate=29500.0,
                base_days=26,
                total_km=1834,
                mileage=13.0,
                fuel_rate=57.98,
                extra_hours=0,
                extra_hour_rate=25.0,
                no_off_amount=1500.0,
                no_entry_amount=592.30,
                parking_amount=0.0,
                summary_rows=rows,
            )
            rec_id = db.save_record(rec)
            loaded = db.get_record(rec_id)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.bill_no, "2026 ,27 / 063")
            self.assertEqual(len(loaded.summary_rows), 30)

            # Export PDF (both pages)
            pdf_path = export_to_pdf(tmp / "test_output.pdf", loaded, company, clients[0], mode="both")
            self.assertTrue(pdf_path.exists())
            self.assertGreater(pdf_path.stat().st_size, 5000)

            # Render PNG previews (with and without signature toggle)
            bill_png = render_page_to_png(tmp / "bill.png", loaded, company, clients[0], page="bill")
            loaded.include_signature = False
            bill_nosig_png = render_page_to_png(tmp / "bill_nosig.png", loaded, company, clients[0], page="bill")
            loaded.include_signature = True
            sum_png = render_page_to_png(tmp / "summary.png", loaded, company, clients[0], page="summary")
            self.assertTrue(bill_png.exists() and bill_png.stat().st_size > 5000)
            self.assertTrue(bill_nosig_png.exists() and bill_nosig_png.stat().st_size > 5000)
            self.assertNotEqual(bill_png.read_bytes(), bill_nosig_png.read_bytes())
            self.assertTrue(sum_png.exists() and sum_png.stat().st_size > 5000)

            # Export Excel workbook
            xlsx_path = export_to_excel(tmp / "test_output.xlsx", loaded, company, clients[0])
            self.assertTrue(xlsx_path.exists() and xlsx_path.stat().st_size > 3000)

            # Instantiate MainWindow offscreen and verify live Summary -> Bill sync
            win = MainWindow(db)
            win.bill_tab.cb_sync.setChecked(True)
            win._force_sync_summary_to_bill()
            self.assertEqual(win.bill_tab.sp_working_days.value(), 26.0)
            self.assertEqual(win.bill_tab.sp_total_km.value(), 1546.0)
            # Regression: loading a record must not wipe vehicle no./location etc.
            win._set_active_record(loaded)
            self.assertEqual(win.current_record.vehicle_no, "DL1LS- 8693")
            self.assertEqual(win.bill_tab.ed_vehicle_no.text(), "DL1LS- 8693")
            self.assertEqual(win.current_record.location, "D C T")
            self.assertEqual(win._collect_current_record().vehicle_no, "DL1LS- 8693")
            win._dirty = False  # avoid the modal "unsaved changes" prompt
            win.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
