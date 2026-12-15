"""Pure billing calculation logic, rounding, date helpers, and Indian number-to-words."""

from __future__ import annotations

import calendar
import datetime as dt
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP
from typing import Iterable, Tuple

TWO_DP = Decimal("0.01")
ZERO = Decimal("0")


def to_decimal(value: object, default: Decimal = ZERO) -> Decimal:
    """Safely convert strings, ints, floats, or Decimals to Decimal."""
    if value is None:
        return default
    if isinstance(value, Decimal):
        return value
    text = str(value).strip().replace(",", "")
    if not text:
        return default
    try:
        return Decimal(text)
    except InvalidOperation:
        return default


def round_money(value: Decimal) -> Decimal:
    """Round monetary amount to 2 decimal places using standard half-up rounding."""
    return value.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def round_rupee(value: Decimal) -> int:
    """Round final invoice total to nearest whole rupee using half-up rounding."""
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def format_money(value: Decimal, blank_if_zero: bool = False) -> str:
    """Format a Decimal as 2-decimal currency text, optionally blank if zero."""
    rounded = round_money(value)
    if blank_if_zero and rounded == ZERO:
        return ""
    return f"{rounded:.2f}"


def format_qty(value: Decimal) -> str:
    """Format a quantity without trailing .00 when integral."""
    normalized = value.normalize()
    if normalized == normalized.to_integral_value():
        return str(int(normalized))
    return f"{normalized:f}"


def month_date_range(year: int, month: int) -> Tuple[dt.date, dt.date]:
    """Return (first_day, last_day) for the given year and month."""
    last_day = calendar.monthrange(year, month)[1]
    return dt.date(year, month, 1), dt.date(year, month, last_day)


def format_billing_period(year: int, month: int) -> str:
    """Return e.g. 'MONTH OF NOVEMBER - 01-11-2026 - TO - 30-11-2026'."""
    first_day, last_day = month_date_range(year, month)
    month_name = calendar.month_name[month].upper()
    return (
        f"MONTH OF {month_name} - "
        f"{first_day.strftime('%d-%m-%Y')} - TO - {last_day.strftime('%d-%m-%Y')}"
    )


def format_month_short(year: int, month: int) -> str:
    """Return e.g. '11/26' for the Summary Sheet header."""
    return f"{month:02d}/{str(year)[-2:]}"


def format_summary_date(day_date: dt.date) -> str:
    """Return e.g. '1 Nov 26' matching the Summary Sheet date column."""
    month_abbr = calendar.month_abbr[day_date.month]
    return f"{day_date.day} {month_abbr} {str(day_date.year)[-2:]}"


def indian_financial_year(year: int, month: int) -> Tuple[int, int]:
    """Return Indian financial year tuple (start_year, end_year_2digit), e.g. (2026, 27)."""
    if month >= 4:
        return year, (year + 1) % 100
    return year - 1, year % 100


def suggest_bill_number(year: int, month: int, sequence: int) -> str:
    """Generate a bill number matching the format '2026 ,27 / 063'."""
    fy_start, fy_end = indian_financial_year(year, month)
    return f"{fy_start} ,{fy_end:02d} / {sequence:03d}"


def parse_opening_closing_km(opening_text: str, closing_text: str) -> Tuple[int, bool, bool]:
    """Parse daily opening/closing KM.

    Returns (total_km, is_working_day, has_error).
    Non-numeric opening text like 'SUNDAY', 'OFF', 'HOLIDAY' marks a non-working day.
    """
    op_clean = (opening_text or "").strip().upper()
    cl_clean = (closing_text or "").strip().upper()

    if not op_clean or op_clean in {"SUNDAY", "OFF", "HOLIDAY", "ABSENT", "LEAVE", "-"}:
        return 0, False, False

    try:
        op_val = int(Decimal(op_clean.replace(",", "")))
    except InvalidOperation:
        # Unknown text label -> non-working day, not an error
        return 0, False, False

    if not cl_clean or cl_clean == "0":
        return 0, True, False

    try:
        cl_val = int(Decimal(cl_clean.replace(",", "")))
    except InvalidOperation:
        return 0, True, True

    if cl_val < op_val:
        return 0, True, True

    return cl_val - op_val, True, False


def parse_extra_hours(text: str) -> Decimal:
    """Extract numeric extra hours from the TOTAL HRS column (ignores labels like 'EXTRA')."""
    clean = (text or "").strip().upper()
    if not clean or clean in {"EXTRA", "SUNDAY", "OFF", "-"}:
        return ZERO
    try:
        val = Decimal(clean)
        return val if val > ZERO else ZERO
    except InvalidOperation:
        return ZERO


@dataclass
class SummaryTotals:
    working_days: int
    total_km: int
    extra_hours: Decimal
    sunday_worked_days: int
    error_rows: int


def compute_summary_totals(rows: Iterable[dict]) -> SummaryTotals:
    """Aggregate working days, total KM, numeric extra hours, and worked Sundays."""
    working_days = 0
    total_km = 0
    extra_hours = ZERO
    sunday_worked_days = 0
    error_rows = 0

    for row in rows:
        km, is_working, has_error = parse_opening_closing_km(
            row.get("opening_km", ""),
            row.get("closing_km", ""),
        )
        if has_error:
            error_rows += 1
        if is_working:
            working_days += 1
            total_km += km
            if row.get("is_sunday"):
                sunday_worked_days += 1
        extra_hours += parse_extra_hours(row.get("total_hrs", ""))

    return SummaryTotals(
        working_days=working_days,
        total_km=total_km,
        extra_hours=extra_hours,
        sunday_worked_days=sunday_worked_days,
        error_rows=error_rows,
    )


@dataclass
class BillBreakdown:
    per_day_rate: Decimal
    per_day_rate_label: str
    working_day_amount: Decimal
    km_formula_label: str
    km_amount: Decimal
    extra_hour_label: str
    extra_hour_amount: Decimal
    no_off_amount: Decimal
    no_entry_amount: Decimal
    parking_amount: Decimal
    other_amount: Decimal
    subtotal_without_gst: Decimal
    cgst_amount: Decimal
    sgst_amount: Decimal
    igst_amount: Decimal
    exact_total_with_gst: Decimal
    rounded_total_with_gst: int
    amount_in_words: str


def compute_bill_breakdown(
    *,
    working_days: Decimal,
    monthly_rate: Decimal,
    base_days: Decimal,
    custom_per_day_rate: Decimal | None,
    total_km: Decimal,
    mileage: Decimal,
    fuel_rate: Decimal,
    use_fs_diff: bool = False,
    base_fuel_rate: Decimal = ZERO,
    extra_hours: Decimal = ZERO,
    extra_hour_rate: Decimal = Decimal("25"),
    no_off_amount: Decimal = ZERO,
    no_entry_amount: Decimal = ZERO,
    parking_amount: Decimal = ZERO,
    other_amount: Decimal = ZERO,
    tax_mode: str = "CGST_SGST",
    cgst_rate: Decimal = Decimal("9"),
    sgst_rate: Decimal = Decimal("9"),
    igst_rate: Decimal = Decimal("18"),
) -> BillBreakdown:
    """Compute every line item, tax, rounded grand total, and Indian words string."""
    if custom_per_day_rate is not None and custom_per_day_rate > ZERO:
        per_day_rate = custom_per_day_rate
    elif base_days > ZERO:
        per_day_rate = monthly_rate / base_days
    else:
        per_day_rate = ZERO

    # Format per-day rate neatly (up to 6 decimals, like '1134.615384 Rs Per Day')
    if per_day_rate == per_day_rate.to_integral_value():
        per_day_rate_str = str(int(per_day_rate))
    else:
        # Match Excel's 6 decimal places without trailing zeros when exact
        quantized_6 = per_day_rate.quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
        per_day_rate_str = f"{quantized_6:f}".rstrip("0").rstrip(".")
    per_day_rate_label = f"{per_day_rate_str} Rs Per Day"

    working_day_amount = round_money(working_days * per_day_rate)

    effective_fuel_rate = (fuel_rate - base_fuel_rate) if use_fs_diff else fuel_rate
    if mileage > ZERO:
        km_amount = round_money((total_km / mileage) * effective_fuel_rate)
    else:
        km_amount = ZERO

    km_str = format_qty(total_km)
    mileage_str = format_qty(mileage)
    rate_str = format_qty(effective_fuel_rate)
    km_formula_label = f"{km_str} /{mileage_str} *{rate_str}"

    extra_hour_amount = round_money(extra_hours * extra_hour_rate)
    extra_hour_label = f"{format_qty(extra_hour_rate)} Rs Per Hour"

    no_off_r = round_money(no_off_amount)
    no_entry_r = round_money(no_entry_amount)
    parking_r = round_money(parking_amount)
    other_r = round_money(other_amount)

    subtotal = round_money(
        working_day_amount
        + km_amount
        + extra_hour_amount
        + no_off_r
        + no_entry_r
        + parking_r
        + other_r
    )

    if tax_mode == "IGST":
        cgst_amt = ZERO
        sgst_amt = ZERO
        igst_amt = round_money(subtotal * igst_rate / Decimal("100"))
    elif tax_mode == "NONE":
        cgst_amt = ZERO
        sgst_amt = ZERO
        igst_amt = ZERO
    else:
        cgst_amt = round_money(subtotal * cgst_rate / Decimal("100"))
        sgst_amt = round_money(subtotal * sgst_rate / Decimal("100"))
        igst_amt = ZERO

    exact_total = subtotal + cgst_amt + sgst_amt + igst_amt
    rounded_total = round_rupee(exact_total)
    words = amount_to_indian_words(rounded_total)

    return BillBreakdown(
        per_day_rate=per_day_rate,
        per_day_rate_label=per_day_rate_label,
        working_day_amount=working_day_amount,
        km_formula_label=km_formula_label,
        km_amount=km_amount,
        extra_hour_label=extra_hour_label,
        extra_hour_amount=extra_hour_amount,
        no_off_amount=no_off_r,
        no_entry_amount=no_entry_r,
        parking_amount=parking_r,
        other_amount=other_r,
        subtotal_without_gst=subtotal,
        cgst_amount=cgst_amt,
        sgst_amount=sgst_amt,
        igst_amount=igst_amt,
        exact_total_with_gst=exact_total,
        rounded_total_with_gst=rounded_total,
        amount_in_words=words,
    )


_ONES = [
    "",
    "One",
    "Two",
    "Three",
    "Four",
    "Five",
    "Six",
    "Seven",
    "Eight",
    "Nine",
    "Ten",
    "Eleven",
    "Twelve",
    "Thirteen",
    "Fourteen",
    "Fifteen",
    "Sixteen",
    "Seventeen",
    "Eighteen",
    "Nineteen",
]

_TENS = [
    "",
    "",
    "Twenty",
    "Thirty",
    "Forty",
    "Fifty",
    "Sixty",
    "Seventy",
    "Eighty",
    "Ninety",
]


def _below_thousand(n: int) -> str:
    parts = []
    if n >= 100:
        parts.append(f"{_ONES[n // 100]} Hundred")
        n %= 100
    if n >= 20:
        parts.append(_TENS[n // 10])
        if n % 10:
            parts.append(_ONES[n % 10])
    elif n > 0:
        parts.append(_ONES[n])
    return " ".join(parts)


def number_to_indian_words(n: int) -> str:
    """Convert non-negative integer to Indian numbering words (Thousand, Lakh, Crore)."""
    if n == 0:
        return "Zero"
    if n < 0:
        return f"Minus {number_to_indian_words(-n)}"

    parts = []
    crore = n // 10_000_000
    n %= 10_000_000
    if crore:
        parts.append(f"{number_to_indian_words(crore)} Crore")

    lakh = n // 100_000
    n %= 100_000
    if lakh:
        parts.append(f"{_below_thousand(lakh)} Lakh")

    thousand = n // 1_000
    n %= 1_000
    if thousand:
        parts.append(f"{_below_thousand(thousand)} Thousand")

    if n:
        parts.append(_below_thousand(n))

    return " ".join(parts)


def amount_to_indian_words(amount: int) -> str:
    """Format integer rupee amount as e.g. 'Forty One Thousand Five Hundred Seventy Six Rupees'."""
    return f"{number_to_indian_words(amount)} Rupees"
