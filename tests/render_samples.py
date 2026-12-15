"""Render sample bill + summary PNGs for visual comparison."""
import os, sys, tempfile
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from PySide6.QtWidgets import QApplication
from app.database import BillingDatabase
from app.models import MonthlyRecord, build_default_month_rows
from app.pdf_printer import render_page_to_png
from test_billing import IMAGE2_DAILY_DATA

app = QApplication([])
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
db = BillingDatabase(Path(tempfile.mkdtemp()) / "t.db")
company, client, veh = db.get_company_profile(), db.list_clients()[0], db.list_vehicles()
rows = build_default_month_rows(2026, 11)
for r in rows:
    if r.day in IMAGE2_DAILY_DATA:
        op, cl, ot, ct, h = IMAGE2_DAILY_DATA[r.day]
        r.opening_km, r.closing_km, r.total_km = op, cl, int(cl) - int(op)
        r.opening_time, r.closing_time, r.total_hrs = ot, ct, h
rec = MonthlyRecord(year=2026, month=11, bill_no="2026 ,27 / 063", bill_date="30-11-2026",
    location="D C T", vehicle_no="DL1LS- 8693", form_id="1083399", sync_from_summary=False,
    working_days=22, total_km=1834, no_off_amount=1500, no_entry_amount=592.30, summary_rows=rows)
render_page_to_png(out / "bill.png", rec, company, client, "bill")
render_page_to_png(out / "summary.png", rec, company, client, "summary")
print("ok")
