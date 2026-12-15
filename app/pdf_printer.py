"""Exact A4 print, Print Preview, and PDF renderer matching both Excel sheet layouts."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path
from typing import Literal, Optional

from PySide6.QtCore import QMarginsF, QRectF, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QImage,
    QPageLayout,
    QPageSize,
    QPainter,
    QPen,
    QPixmap,
)
from PySide6.QtPrintSupport import QPrintDialog, QPrintPreviewDialog, QPrinter
from PySide6.QtWidgets import QWidget

from app.calculations import (
    compute_bill_breakdown,
    compute_summary_totals,
    format_billing_period,
    format_money,
    format_month_short,
    format_qty,
    to_decimal,
)
from app.models import ClientPreset, CompanyProfile, MonthlyRecord
from app.resources import resolve_signature

PrintMode = Literal["bill", "summary", "both"]

CANVAS_W = 1000
CANVAS_H = 1414


def _make_font(pixel_size: int, bold: bool = False, underline: bool = False) -> QFont:
    font = QFont("Calibri")
    font.setStyleHint(QFont.StyleHint.SansSerif)
    font.setPixelSize(pixel_size)
    font.setBold(bold)
    font.setUnderline(underline)
    return font


def _draw_cell(
    painter: QPainter,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str = "",
    *,
    font: Optional[QFont] = None,
    align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignCenter,
    pad_x: float = 6.0,
    pad_y: float = 2.0,
    border: bool = True,
    pen_width: float = 1.2,
    fill_color: Optional[QColor] = None,
) -> None:
    rect = QRectF(x, y, w, h)
    if fill_color is not None:
        painter.fillRect(rect, fill_color)
    if border:
        painter.setPen(QPen(Qt.GlobalColor.black, pen_width))
        painter.drawRect(rect)
    if text:
        if font is not None:
            painter.setFont(font)
        painter.setPen(Qt.GlobalColor.black)
        text_rect = rect.adjusted(pad_x, pad_y, -pad_x, -pad_y)
        painter.drawText(text_rect, int(align | Qt.TextFlag.TextWordWrap), text)


def _draw_signature_image(
    painter: QPainter,
    image_path: str,
    target_rect: QRectF,
) -> None:
    if not image_path:
        return
    p = Path(resolve_signature(image_path))
    if not p.exists():
        return
    pixmap = QPixmap(str(p))
    if pixmap.isNull():
        return
    scaled = pixmap.scaled(
        int(target_rect.width()),
        int(target_rect.height()),
        Qt.AspectRatioMode.KeepAspectRatio,
        Qt.TransformationMode.SmoothTransformation,
    )
    dx = target_rect.x() + (target_rect.width() - scaled.width()) / 2.0
    dy = target_rect.y() + (target_rect.height() - scaled.height()) / 2.0
    painter.drawPixmap(int(dx), int(dy), scaled)


def draw_bill_page(
    painter: QPainter,
    record: MonthlyRecord,
    company: CompanyProfile,
    client: Optional[ClientPreset],
) -> None:
    """Draw the Monthly Tax Invoice / Bill onto a 1000x1414 logical A4 canvas."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    client_obj = client or ClientPreset()

    breakdown = compute_bill_breakdown(
        working_days=to_decimal(record.working_days),
        monthly_rate=to_decimal(record.monthly_rate),
        base_days=to_decimal(record.base_days),
        custom_per_day_rate=(
            to_decimal(record.custom_per_day_rate)
            if record.custom_per_day_rate is not None
            else None
        ),
        total_km=to_decimal(record.total_km),
        mileage=to_decimal(record.mileage),
        fuel_rate=to_decimal(record.fuel_rate),
        use_fs_diff=record.use_fs_diff,
        base_fuel_rate=to_decimal(record.base_fuel_rate),
        extra_hours=to_decimal(record.extra_hours),
        extra_hour_rate=to_decimal(record.extra_hour_rate),
        no_off_amount=to_decimal(record.no_off_amount),
        no_entry_amount=to_decimal(record.no_entry_amount),
        parking_amount=to_decimal(record.parking_amount),
        other_amount=to_decimal(record.other_amount),
        tax_mode=record.tax_mode,
        cgst_rate=to_decimal(record.cgst_rate),
        sgst_rate=to_decimal(record.sgst_rate),
        igst_rate=to_decimal(record.igst_rate),
    )

    x0 = 60.0
    x1 = 940.0
    total_w = x1 - x0  # 880

    # --- Header Block ---
    painter.setPen(Qt.GlobalColor.black)

    painter.setFont(_make_font(31, bold=False))
    painter.drawText(
        QRectF(x0, 62, total_w, 40),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
        company.name,
    )

    painter.setFont(_make_font(16, bold=True))
    painter.drawText(
        QRectF(x0, 106, total_w, 24),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
        company.address_line1,
    )
    painter.drawText(
        QRectF(x0, 130, total_w, 24),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
        company.address_line2,
    )
    painter.drawText(
        QRectF(x0, 154, total_w, 24),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
        client_obj.header_name or client_obj.name,
    )
    painter.drawText(
        QRectF(x0, 178, total_w, 24),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
        format_billing_period(record.year, record.month),
    )

    painter.setFont(_make_font(16, bold=True))
    painter.drawText(
        QRectF(x0 + 4, 210, total_w, 26),
        int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
        f"BILL NO - {record.bill_no}",
    )

    # --- Main Table Coordinates ---
    table_top = 248.0
    y = table_top

    # Column widths summing to 880:
    # c0 (S.NO): 60 | c1 (VEH NO): 210 | c2 (PARTICULARS label): 180
    # c3 (QTY): 68 | c4 (RATE/FORMULA): 172 | c5 (AMOUNT): 190
    c_sno = 60.0
    c_veh = 210.0
    c_lbl = 180.0
    c_qty = 68.0
    c_rat = 172.0
    c_amt = 190.0

    x_sno = x0
    x_veh = x_sno + c_sno
    x_lbl = x_veh + c_veh
    x_qty = x_lbl + c_lbl
    x_rat = x_qty + c_qty
    x_amt = x_rat + c_rat

    f_hdr = _make_font(16, bold=True)
    f_cell = _make_font(16, bold=True)
    f_rate = _make_font(13, bold=True)
    f_small_bold = _make_font(14, bold=True)
    f_addr = _make_font(13, bold=True)

    # Top Location / Date row
    h_loc = 34.0
    _draw_cell(
        painter,
        x0,
        y,
        150.0,
        h_loc,
        "LOCATION:",
        font=f_hdr,
        align=Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
    )
    _draw_cell(painter, x0 + 150.0, y, 290.0, h_loc, record.location, font=f_hdr)
    _draw_cell(painter, x0 + 440.0, y, 250.0, h_loc, "", font=f_hdr)
    _draw_cell(painter, x_amt, y, 76.0, h_loc, "Date", font=f_hdr)
    _draw_cell(painter, x_amt + 76.0, y, c_amt - 76.0, h_loc, record.bill_date, font=f_hdr)
    y += h_loc

    # Column Header row
    h_colhdr = 44.0
    veh_header = f"{(record.vehicle_type or 'VEHICLE').upper()} NUMBER"
    _draw_cell(painter, x_sno, y, c_sno, h_colhdr, "S.NO", font=f_hdr)
    _draw_cell(painter, x_veh, y, c_veh, h_colhdr, veh_header, font=f_hdr)
    _draw_cell(painter, x_lbl, y, c_lbl + c_qty + c_rat, h_colhdr, "PARTICULARS", font=f_hdr)
    _draw_cell(painter, x_amt, y, c_amt, h_colhdr, "AMOUNT", font=f_hdr)
    y += h_colhdr

    # Line Item 1: WORKING DAY
    h_row = 31.0
    _draw_cell(painter, x_sno, y, c_sno, h_row, "1", font=f_cell)
    _draw_cell(painter, x_veh, y, c_veh, h_row, record.vehicle_no, font=f_cell)
    _draw_cell(painter, x_lbl, y, c_lbl, h_row, "WORKING DAY", font=f_cell)
    _draw_cell(
        painter,
        x_qty,
        y,
        c_qty,
        h_row,
        format_qty(to_decimal(record.working_days)),
        font=f_cell,
    )
    _draw_cell(painter, x_rat, y, c_rat, h_row, breakdown.per_day_rate_label, font=f_rate)
    _draw_cell(
        painter,
        x_amt,
        y,
        c_amt,
        h_row,
        format_money(breakdown.working_day_amount),
        font=f_cell,
    )
    y += h_row

    # Line Item 2: KM
    _draw_cell(painter, x_sno, y, c_sno, h_row, "", font=f_cell)
    _draw_cell(painter, x_veh, y, c_veh, h_row, "", font=f_cell)
    _draw_cell(painter, x_lbl, y, c_lbl, h_row, "KM", font=f_cell)
    _draw_cell(
        painter,
        x_qty,
        y,
        c_qty,
        h_row,
        format_qty(to_decimal(record.total_km)),
        font=f_cell,
    )
    _draw_cell(painter, x_rat, y, c_rat, h_row, breakdown.km_formula_label, font=f_rate)
    _draw_cell(
        painter,
        x_amt,
        y,
        c_amt,
        h_row,
        format_money(breakdown.km_amount),
        font=f_cell,
    )
    y += h_row

    # Line Item 3: EXTRA HOUR
    extra_amt_text = (
        "0"
        if breakdown.extra_hour_amount == Decimal("0")
        else format_money(breakdown.extra_hour_amount)
    )
    _draw_cell(painter, x_sno, y, c_sno, h_row, "", font=f_cell)
    _draw_cell(painter, x_veh, y, c_veh, h_row, "", font=f_cell)
    _draw_cell(painter, x_lbl, y, c_lbl, h_row, "EXTRA HOUR", font=f_cell)
    _draw_cell(
        painter,
        x_qty,
        y,
        c_qty,
        h_row,
        format_qty(to_decimal(record.extra_hours)),
        font=f_cell,
    )
    _draw_cell(painter, x_rat, y, c_rat, h_row, breakdown.extra_hour_label, font=f_rate)
    _draw_cell(painter, x_amt, y, c_amt, h_row, extra_amt_text, font=f_cell)
    y += h_row

    merged_w = c_veh + c_lbl + c_qty + c_rat  # 630

    # Line Item 4: NO OFF
    _draw_cell(painter, x_sno, y, c_sno, h_row, "", font=f_cell)
    _draw_cell(painter, x_veh, y, merged_w, h_row, "NO OFF", font=f_cell)
    _draw_cell(
        painter,
        x_amt,
        y,
        c_amt,
        h_row,
        format_money(breakdown.no_off_amount, blank_if_zero=True),
        font=f_cell,
    )
    y += h_row

    # Line Item 5: NO ENTRY PERMISSION
    _draw_cell(painter, x_sno, y, c_sno, h_row, "", font=f_cell)
    _draw_cell(
        painter,
        x_veh,
        y,
        merged_w,
        h_row,
        "NO ENTRY PERMISSION",
        font=_make_font(13, bold=True),
    )
    _draw_cell(
        painter,
        x_amt,
        y,
        c_amt,
        h_row,
        format_money(breakdown.no_entry_amount, blank_if_zero=True),
        font=f_cell,
    )
    y += h_row

    # Line Item 6: PARKING
    _draw_cell(painter, x_sno, y, c_sno, h_row, "", font=f_cell)
    _draw_cell(painter, x_veh, y, merged_w, h_row, "PARKING", font=f_cell)
    _draw_cell(
        painter,
        x_amt,
        y,
        c_amt,
        h_row,
        format_money(breakdown.parking_amount, blank_if_zero=True),
        font=f_cell,
    )
    y += h_row

    # Optional extra line / spacer row
    if (record.other_label or "").strip() or breakdown.other_amount != Decimal("0"):
        _draw_cell(painter, x_sno, y, c_sno, h_row, "", font=f_cell)
        _draw_cell(
            painter,
            x_veh,
            y,
            merged_w,
            h_row,
            (record.other_label or "OTHER CHARGES").upper(),
            font=f_small_bold,
        )
        _draw_cell(
            painter,
            x_amt,
            y,
            c_amt,
            h_row,
            format_money(breakdown.other_amount, blank_if_zero=True),
            font=f_cell,
        )
        y += h_row
    else:
        _draw_cell(painter, x_sno, y, c_sno, 28.0, "")
        _draw_cell(painter, x_veh, y, merged_w, 28.0, "")
        _draw_cell(painter, x_amt, y, c_amt, 28.0, "")
        y += 28.0

    # --- Client GSTIN & Address Block ---
    h_client = 96.0
    _draw_cell(painter, x_sno, y, c_sno, h_client, "")
    _draw_cell(painter, x_veh, y, merged_w, h_client, "")
    _draw_cell(painter, x_amt, y, c_amt, h_client, "")

    painter.setPen(Qt.GlobalColor.black)
    painter.setFont(_make_font(16, bold=True))
    client_title = (
        f"{client_obj.name} - GSTIN #: {client_obj.gstin}"
        if client_obj.gstin
        else client_obj.name
    )
    painter.drawText(
        QRectF(x_veh + 8, y + 12, merged_w - 16, 26),
        int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
        client_title,
    )
    painter.setFont(f_addr)
    if client_obj.address_line1:
        painter.drawText(
            QRectF(x_veh + 8, y + 40, merged_w - 16, 22),
            int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
            f"Address : {client_obj.address_line1}",
        )
    if client_obj.address_line2:
        painter.drawText(
            QRectF(x_veh + 8, y + 62, merged_w - 16, 22),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            f"            {client_obj.address_line2}",
        )
    y += h_client

    # Spacer row
    _draw_cell(painter, x_sno, y, c_sno, 24.0, "")
    _draw_cell(painter, x_veh, y, merged_w, 24.0, "")
    _draw_cell(painter, x_amt, y, c_amt, 24.0, "")
    y += 24.0

    # --- Vendor GSTIN & HSN/PAN Block ---
    h_vendor = 104.0
    _draw_cell(painter, x_sno, y, c_sno, h_vendor, "")
    _draw_cell(painter, x_veh, y, merged_w, h_vendor, "")
    _draw_cell(painter, x_amt, y, c_amt, h_vendor, "")

    painter.setPen(Qt.GlobalColor.black)
    painter.setFont(_make_font(15, bold=True))
    painter.drawText(
        QRectF(x_veh + 8, y + 10, merged_w - 16, 22),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
        f"{company.short_name} - GSTIN #: {company.gstin}",
    )
    painter.drawText(
        QRectF(x_veh + 8, y + 32, merged_w - 16, 22),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
        f"HSN CODE : {company.hsn_code} , PAN # : {company.pan}",
    )
    painter.drawText(
        QRectF(x_veh + 8, y + 54, merged_w - 16, 22),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
        f"ADDRESS : {company.table_address_line1}",
    )
    painter.drawText(
        QRectF(x_veh + 8, y + 76, merged_w - 16, 22),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignVCenter),
        company.table_address_line2,
    )
    y += h_vendor

    # Spacer row
    _draw_cell(painter, x_sno, y, c_sno, 26.0, "")
    _draw_cell(painter, x_veh, y, merged_w, 26.0, "")
    _draw_cell(painter, x_amt, y, c_amt, 26.0, "")
    y += 26.0

    # --- Total Amount Without GST ---
    h_tot = 32.0
    _draw_cell(painter, x_sno, y, c_sno, h_tot, "")
    _draw_cell(
        painter, x_veh, y, merged_w, h_tot, "Total Amount Without GST", font=f_cell
    )
    _draw_cell(
        painter,
        x_amt,
        y,
        c_amt,
        h_tot,
        format_money(breakdown.subtotal_without_gst),
        font=f_cell,
    )
    y += h_tot

    # --- GST Rows ---
    if record.tax_mode == "IGST":
        _draw_cell(painter, x_sno, y, c_sno, h_row, "")
        _draw_cell(painter, x_veh, y, c_veh, h_row, "IGST", font=f_cell)
        _draw_cell(painter, x_lbl, y, c_lbl, h_row, "RATE", font=f_cell)
        _draw_cell(
            painter,
            x_qty,
            y,
            c_qty + c_rat,
            h_row,
            f"{format_qty(to_decimal(record.igst_rate))}%",
            font=f_cell,
        )
        _draw_cell(
            painter,
            x_amt,
            y,
            c_amt,
            h_row,
            format_money(breakdown.igst_amount),
            font=f_cell,
        )
        y += h_row
    elif record.tax_mode != "NONE":
        # CGST
        _draw_cell(painter, x_sno, y, c_sno, h_row, "")
        _draw_cell(painter, x_veh, y, c_veh, h_row, "CGST", font=f_cell)
        _draw_cell(painter, x_lbl, y, c_lbl, h_row, "RATE", font=f_cell)
        _draw_cell(
            painter,
            x_qty,
            y,
            c_qty + c_rat,
            h_row,
            f"{format_qty(to_decimal(record.cgst_rate))}%",
            font=f_cell,
        )
        _draw_cell(
            painter,
            x_amt,
            y,
            c_amt,
            h_row,
            format_money(breakdown.cgst_amount),
            font=f_cell,
        )
        y += h_row

        # SGST
        _draw_cell(painter, x_sno, y, c_sno, h_row, "")
        _draw_cell(painter, x_veh, y, c_veh, h_row, "SGST", font=f_cell)
        _draw_cell(painter, x_lbl, y, c_lbl, h_row, "RATE", font=f_cell)
        _draw_cell(
            painter,
            x_qty,
            y,
            c_qty + c_rat,
            h_row,
            f"{format_qty(to_decimal(record.sgst_rate))}%",
            font=f_cell,
        )
        _draw_cell(
            painter,
            x_amt,
            y,
            c_amt,
            h_row,
            format_money(breakdown.sgst_amount),
            font=f_cell,
        )
        y += h_row

    # --- Total Amount With GST ---
    _draw_cell(painter, x_sno, y, c_sno, h_tot, "")
    _draw_cell(
        painter, x_veh, y, merged_w, h_tot, "Total Amount With GST", font=f_cell
    )
    _draw_cell(
        painter,
        x_amt,
        y,
        c_amt,
        h_tot,
        str(breakdown.rounded_total_with_gst),
        font=f_cell,
    )
    y += h_tot

    # --- Bottom Amount in Words & Authorised Signature ---
    h_bottom = 138.0
    words_w = c_sno + merged_w  # 690
    _draw_cell(
        painter,
        x0,
        y,
        words_w,
        h_bottom,
        breakdown.amount_in_words,
        font=_make_font(16, bold=True, underline=True),
        align=Qt.AlignmentFlag.AlignCenter,
        pad_x=18.0,
    )
    _draw_cell(painter, x_amt, y, c_amt, h_bottom, "")
    painter.setFont(_make_font(14, bold=True))
    painter.setPen(Qt.GlobalColor.black)
    painter.drawText(
        QRectF(x_amt + 4, y + 6, c_amt - 8, 22),
        int(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop),
        "Authorised Signature",
    )
    if record.include_signature:
        _draw_signature_image(
            painter,
            company.signature_image_path,
            QRectF(x_amt + 8, y + 30, c_amt - 16, h_bottom - 38),
        )
    y += h_bottom

    # Outer bold table frame
    painter.setPen(QPen(Qt.GlobalColor.black, 2.2))
    painter.drawRect(QRectF(x0, table_top, total_w, y - table_top))

    # --- FORM ID footer outside box ---
    if (record.form_id or "").strip():
        painter.setFont(_make_font(16, bold=True))
        painter.setPen(Qt.GlobalColor.black)
        painter.drawText(
            QRectF(x0 + 140, y + 26, 400, 28),
            int(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter),
            f"FORM ID      {record.form_id.strip()}",
        )

    painter.restore()


def draw_summary_page(
    painter: QPainter,
    record: MonthlyRecord,
    company: CompanyProfile,
) -> None:
    """Draw the Daily Summary Sheet onto a 1000x1414 logical A4 canvas."""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing, True)

    totals = compute_summary_totals([r.to_dict() for r in record.summary_rows])

    x0 = 65.0
    x1 = 935.0
    total_w = x1 - x0  # 870

    # 7 columns summing to 870:
    widths = [125.0, 125.0, 125.0, 105.0, 125.0, 125.0, 140.0]
    xs = [x0]
    for w in widths[:-1]:
        xs.append(xs[-1] + w)

    f_title = _make_font(17, bold=True)
    f_meta = _make_font(14, bold=True)
    f_hdr = _make_font(14, bold=True)
    f_row = _make_font(14, bold=True)
    f_foot = _make_font(14, bold=True)

    table_top = 60.0
    y = table_top

    # Banner Row: SUMMARY SHEET
    h_banner = 32.0
    _draw_cell(painter, x0, y, total_w, h_banner, "SUMMARY SHEET", font=f_title)
    y += h_banner

    # Metadata 3 rows
    h_meta = 27.0
    meta_rows = [
        ["", "LOCATION", record.location, "", "VEH CONFIG", record.vehicle_config, ""],
        ["", "VEH NO.", record.vehicle_no, "", "VEH TYPE", record.vehicle_type, ""],
        ["", "MONTH", format_month_short(record.year, record.month), "", "", "", ""],
    ]
    for mrow in meta_rows:
        for i, val in enumerate(mrow):
            _draw_cell(painter, xs[i], y, widths[i], h_meta, val, font=f_meta)
        y += h_meta

    # Column Headers
    h_hdr = 44.0
    headers = [
        "DATE",
        "OPENING\nKM",
        "CLOSING\nKM",
        "TOTAL\nK.M.",
        "OPENING\nTIME",
        "CLOSING\nTIME",
        "TOTAL HRS",
    ]
    for i, htext in enumerate(headers):
        _draw_cell(painter, xs[i], y, widths[i], h_hdr, htext, font=f_hdr)
    y += h_hdr

    # Daily Rows (28..31 days)
    rows = record.summary_rows
    h_day = 28.0 if len(rows) <= 30 else 27.0
    for row in rows:
        vals = [
            row.date_label,
            row.opening_km,
            row.closing_km,
            str(row.total_km) if (row.opening_km or row.closing_km) else "",
            row.opening_time,
            row.closing_time,
            row.total_hrs,
        ]
        for i, val in enumerate(vals):
            _draw_cell(painter, xs[i], y, widths[i], h_day, val, font=f_row)
        y += h_day

    # Blank separator + Total KM Row
    h_tot = 30.0
    for i in range(7):
        val = str(totals.total_km) if i == 3 else ""
        _draw_cell(painter, xs[i], y, widths[i], h_tot, val, font=f_title)
    y += h_tot

    # Outer thick border around whole Summary Sheet table
    painter.setPen(QPen(Qt.GlobalColor.black, 2.2))
    painter.drawRect(QRectF(x0, table_top, total_w, y - table_top))

    # --- Footer below table ---
    fy = y + 26.0
    painter.setPen(Qt.GlobalColor.black)
    painter.setFont(f_foot)

    fs_diff_val = ""
    if record.use_fs_diff:
        diff = to_decimal(record.fuel_rate) - to_decimal(record.base_fuel_rate)
        fs_diff_val = f"  ({format_qty(to_decimal(record.fuel_rate))} - {format_qty(to_decimal(record.base_fuel_rate))} = {format_qty(diff)})"

    painter.drawText(QRectF(x0 + 10, fy, 200, 24), int(Qt.AlignmentFlag.AlignLeft), "FS DIFF =")
    painter.drawText(
        QRectF(x0 + 270, fy, 360, 24),
        int(Qt.AlignmentFlag.AlignLeft),
        f"CURRENT RATE - BASE RATE{fs_diff_val}",
    )

    painter.drawText(
        QRectF(x0 + 10, fy + 26, 200, 24),
        int(Qt.AlignmentFlag.AlignLeft),
        "CALCULATION",
    )
    mileage_info = ""
    if record.mileage and record.mileage > 0 and totals.total_km > 0:
        litres = to_decimal(totals.total_km) / to_decimal(record.mileage)
        mileage_info = f"  ({totals.total_km} / {format_qty(to_decimal(record.mileage))} = {litres:.2f})"
    painter.drawText(
        QRectF(x0 + 270, fy + 26, 360, 24),
        int(Qt.AlignmentFlag.AlignLeft),
        f"TOTAL KM / MILEAGE{mileage_info}",
    )

    painter.drawText(
        QRectF(x0 + 625, fy + 26, 240, 24),
        int(Qt.AlignmentFlag.AlignLeft),
        f"TOTAL K.M -    {totals.total_km}",
    )

    painter.drawText(
        QRectF(x0 + 10, fy + 52, 260, 24),
        int(Qt.AlignmentFlag.AlignLeft),
        f"TOTAL DAYS -     {totals.working_days}",
    )

    # Optional signature / stamp in bottom area
    if record.include_signature:
        _draw_signature_image(
            painter,
            company.signature_image_path,
            QRectF(x0 + 420, fy + 54, 240, 95),
        )

    painter.restore()


def configure_a4_printer(printer: QPrinter) -> None:
    """Configure QPrinter for clean A4 Portrait full-page printing."""
    layout = QPageLayout(
        QPageSize(QPageSize.PageSizeId.A4),
        QPageLayout.Orientation.Portrait,
        QMarginsF(4, 4, 4, 4),
        QPageLayout.Unit.Millimeter,
    )
    printer.setPageLayout(layout)
    printer.setFullPage(False)


def render_to_printer(
    printer: QPrinter,
    record: MonthlyRecord,
    company: CompanyProfile,
    client: Optional[ClientPreset],
    mode: PrintMode = "both",
) -> None:
    """Render selected page(s) to a QPrinter (physical printer, preview, or PDF)."""
    painter = QPainter()
    if not painter.begin(printer):
        raise RuntimeError("Failed to start QPainter on printer.")
    try:
        page_rect = printer.pageRect(QPrinter.Unit.DevicePixel)
        painter.setViewport(
            int(page_rect.x()),
            int(page_rect.y()),
            int(page_rect.width()),
            int(page_rect.height()),
        )
        painter.setWindow(0, 0, CANVAS_W, CANVAS_H)

        if mode == "bill":
            draw_bill_page(painter, record, company, client)
        elif mode == "summary":
            draw_summary_page(painter, record, company)
        else:
            draw_bill_page(painter, record, company, client)
            printer.newPage()
            draw_summary_page(painter, record, company)
    finally:
        painter.end()


def export_to_pdf(
    output_path: Path | str,
    record: MonthlyRecord,
    company: CompanyProfile,
    client: Optional[ClientPreset],
    mode: PrintMode = "both",
) -> Path:
    """Export Bill, Summary Sheet, or Both to an A4 PDF file."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(out))
    configure_a4_printer(printer)
    render_to_printer(printer, record, company, client, mode=mode)
    return out


def render_page_to_png(
    output_path: Path | str,
    record: MonthlyRecord,
    company: CompanyProfile,
    client: Optional[ClientPreset],
    page: Literal["bill", "summary"] = "bill",
    width: int = 1240,
    height: int = 1754,
) -> Path:
    """Render a single page to PNG (used for live previews or visual verification)."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    img = QImage(width, height, QImage.Format.Format_ARGB32)
    img.fill(Qt.GlobalColor.white)
    painter = QPainter(img)
    painter.setViewport(0, 0, width, height)
    painter.setWindow(0, 0, CANVAS_W, CANVAS_H)
    try:
        if page == "bill":
            draw_bill_page(painter, record, company, client)
        else:
            draw_summary_page(painter, record, company)
    finally:
        painter.end()
    img.save(str(out), "PNG")
    return out


def show_print_preview(
    parent: QWidget,
    record: MonthlyRecord,
    company: CompanyProfile,
    client: Optional[ClientPreset],
    mode: PrintMode = "both",
) -> None:
    """Open Qt's native interactive Print Preview dialog with Print button built in."""
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    configure_a4_printer(printer)
    preview = QPrintPreviewDialog(printer, parent)
    titles = {
        "bill": "Print Preview — Monthly Tax Invoice",
        "summary": "Print Preview — Daily Summary Sheet",
        "both": "Print Preview — Monthly Bill + Summary Sheet (2 Pages)",
    }
    preview.setWindowTitle(titles[mode])
    preview.resize(980, 760)
    preview.paintRequested.connect(
        lambda p: render_to_printer(p, record, company, client, mode=mode)
    )
    preview.exec()


def show_print_dialog(
    parent: QWidget,
    record: MonthlyRecord,
    company: CompanyProfile,
    client: Optional[ClientPreset],
    mode: PrintMode = "both",
) -> bool:
    """Open the native Windows Print Dialog and send directly to the chosen printer."""
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    configure_a4_printer(printer)
    dialog = QPrintDialog(printer, parent)
    dialog.setWindowTitle("Print Document")
    if dialog.exec() == QPrintDialog.DialogCode.Accepted:
        render_to_printer(printer, record, company, client, mode=mode)
        return True
    return False
