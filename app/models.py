"""Data models for company profile, clients, vehicle presets, summary rows, and monthly records."""

from __future__ import annotations

import calendar
import datetime as dt
from dataclasses import dataclass, field
from typing import List, Optional

from app.calculations import format_summary_date


@dataclass
class CompanyProfile:
    id: int = 1
    name: str = "SAI YATRA CARGO SERVICES"
    short_name: str = "SAI YATRA CARGO SERVICE"
    address_line1: str = "Plot No 101 A , Pratap Nagar , Jail Road"
    address_line2: str = "New Delhi -110064 ,Mobile :8010191096"
    table_address_line1: str = "PLOT NO 101 A PRATAP NAGAR"
    table_address_line2: str = "JAIL ROAD NEW DELHI 110064"
    gstin: str = "07AOFPS7020 F1Z1"
    hsn_code: str = "996601"
    pan: str = "AOFPS7020F"
    default_cgst_rate: float = 9.0
    default_sgst_rate: float = 9.0
    default_igst_rate: float = 18.0
    signature_image_path: str = "builtin"  # 'builtin' = signature taken from the user's sheet
    show_signature: bool = True
    next_bill_seq: int = 64


@dataclass
class ClientPreset:
    id: Optional[int] = None
    name: str = "BLUE DART EXPRESS LIMITED"
    header_name: str = "M/S BLUE DART EXPRESS LIMITED."
    gstin: str = "07AAACB0446L1ZU"
    address_line1: str = "4TH FLOOR ELEGENCE TOWER DISTRICT CENTRE"
    address_line2: str = "JASOLA NEW DELHI - 110025"
    default_form_id: str = "1083399"
    tax_mode: str = "CGST_SGST"  # CGST_SGST, IGST, NONE


@dataclass
class VehiclePreset:
    id: Optional[int] = None
    vehicle_no: str = "DL1LS-8693"
    vehicle_type: str = "EECO"
    vehicle_config: str = ""
    location: str = "D C T"
    client_id: Optional[int] = None
    monthly_rate: float = 29500.0
    base_days: int = 26
    mileage: float = 13.0
    fuel_rate: float = 57.98
    base_fuel_rate: float = 0.0
    use_fs_diff: bool = False
    extra_hour_rate: float = 25.0
    default_no_off: float = 1500.0
    default_no_entry: float = 592.30
    default_parking: float = 0.0


@dataclass
class SummaryRow:
    day: int
    date_label: str
    is_sunday: bool = False
    opening_km: str = ""
    closing_km: str = ""
    total_km: int = 0
    opening_time: str = ""
    closing_time: str = ""
    total_hrs: str = ""

    def to_dict(self) -> dict:
        return {
            "day": self.day,
            "date_label": self.date_label,
            "is_sunday": self.is_sunday,
            "opening_km": self.opening_km,
            "closing_km": self.closing_km,
            "total_km": self.total_km,
            "opening_time": self.opening_time,
            "closing_time": self.closing_time,
            "total_hrs": self.total_hrs,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SummaryRow":
        return cls(
            day=int(data["day"]),
            date_label=str(data.get("date_label", "")),
            is_sunday=bool(data.get("is_sunday", False)),
            opening_km=str(data.get("opening_km", "")),
            closing_km=str(data.get("closing_km", "")),
            total_km=int(data.get("total_km", 0) or 0),
            opening_time=str(data.get("opening_time", "")),
            closing_time=str(data.get("closing_time", "")),
            total_hrs=str(data.get("total_hrs", "")),
        )


def build_default_month_rows(year: int, month: int) -> List[SummaryRow]:
    """Build blank rows for every calendar day of (year, month), auto-marking Sundays."""
    days_in_month = calendar.monthrange(year, month)[1]
    rows: List[SummaryRow] = []
    for day in range(1, days_in_month + 1):
        d = dt.date(year, month, day)
        is_sun = d.weekday() == 6
        rows.append(
            SummaryRow(
                day=day,
                date_label=format_summary_date(d),
                is_sunday=is_sun,
                opening_km="SUNDAY" if is_sun else "",
                closing_km="0" if is_sun else "",
                total_km=0,
                opening_time="0.00" if is_sun else "",
                closing_time="0.00" if is_sun else "",
                total_hrs="",
            )
        )
    return rows


@dataclass
class MonthlyRecord:
    id: Optional[int] = None
    vehicle_preset_id: Optional[int] = None
    client_id: Optional[int] = None
    year: int = 2026
    month: int = 11
    bill_no: str = "2026 ,27 / 063"
    bill_date: str = "30-11-2026"
    location: str = "D C T"
    vehicle_no: str = "DL1LS- 8693"
    vehicle_type: str = "EECO"
    vehicle_config: str = ""
    form_id: str = "1083399"

    # Link mode: when True, working_days / total_km / extra_hours follow Summary Sheet
    sync_from_summary: bool = True
    include_signature: bool = True

    # Bill fields (auto-populated from Summary Sheet if sync_from_summary=True, else manual)
    working_days: float = 22.0
    monthly_rate: float = 29500.0
    base_days: int = 26
    custom_per_day_rate: Optional[float] = None
    total_km: float = 1834.0
    mileage: float = 13.0
    fuel_rate: float = 57.98
    base_fuel_rate: float = 0.0
    use_fs_diff: bool = False
    extra_hours: float = 0.0
    extra_hour_rate: float = 25.0
    no_off_amount: float = 1500.0
    no_entry_amount: float = 592.30
    parking_amount: float = 0.0
    other_label: str = ""
    other_amount: float = 0.0

    tax_mode: str = "CGST_SGST"
    cgst_rate: float = 9.0
    sgst_rate: float = 9.0
    igst_rate: float = 18.0

    # Cached summary metrics for History table
    total_without_gst: float = 0.0
    total_with_gst: int = 0
    updated_at: str = ""

    summary_rows: List[SummaryRow] = field(default_factory=list)
