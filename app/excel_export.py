"""Excel (.xlsx) export matching the Monthly Bill and Daily Summary Sheet formats."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side

from app.calculations import (
    compute_bill_breakdown,
    compute_summary_totals,
    format_billing_period,
    format_month_short,
    to_decimal,
)
from app.models import ClientPreset, CompanyProfile, MonthlyRecord


def export_to_excel(
    output_path: Path | str,
    record: MonthlyRecord,
    company: CompanyProfile,
    client: Optional[ClientPreset],
) -> Path:
    """Write a two-sheet Excel workbook ('Monthly Bill' + 'Summary Sheet') ready to print."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    client_obj = client or ClientPreset()
    wb = Workbook()

    thin = Side(border_style="thin", color="000000")
    box_border = Border(left=thin, right=thin, top=thin, bottom=thin)
    center = Alignment(horizontal="center", vertical="center", wrap_text=True)
    left_align = Alignment(horizontal="left", vertical="center", wrap_text=True)

    f_title = Font(name="Calibri", size=16, bold=False)
    f_bold = Font(name="Calibri", size=11, bold=True)
    f_small = Font(name="Calibri", size=10, bold=True)
    f_words = Font(name="Calibri", size=11, bold=True, underline="single")

    # ==========================================================
    # SHEET 1: Monthly Bill
    # ==========================================================
    ws = wb.active
    ws.title = "Monthly Bill"
    ws.page_setup.paperSize = ws.PAPERSIZE_A4
    ws.page_setup.orientation = ws.ORIENTATION_PORTRAIT
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 1
    ws.sheet_properties.pageSetUpPr.fitToPage = True

    col_widths = {"A": 8, "B": 22, "C": 20, "D": 9, "E": 22, "F": 18}
    for col, width in col_widths.items():
        ws.column_dimensions[col].width = width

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

    header_lines = [
        (1, company.name, f_title, center),
        (2, company.address_line1, f_bold, center),
        (3, company.address_line2, f_bold, center),
        (4, client_obj.header_name or client_obj.name, f_bold, center),
        (5, format_billing_period(record.year, record.month), f_bold, center),
        (6, f"BILL NO - {record.bill_no}", f_bold, left_align),
    ]
    for r_idx, text, font, align in header_lines:
        ws.merge_cells(start_row=r_idx, start_column=1, end_row=r_idx, end_column=6)
        c = ws.cell(r_idx, 1, text)
        c.font = font
        c.alignment = align

    # Row 8: LOCATION / Date
    r = 8
    ws.cell(r, 1, "LOCATION:").font = f_bold
    ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=2)
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=4)
    ws.cell(r, 3, record.location).font = f_bold
    ws.cell(r, 5, "Date").font = f_bold
    ws.cell(r, 6, record.bill_date).font = f_bold
    for col in range(1, 7):
        ws.cell(r, col).border = box_border
        ws.cell(r, col).alignment = center

    # Row 9: Table Header
    r = 9
    ws.cell(r, 1, "S.NO")
    ws.cell(r, 2, f"{(record.vehicle_type or 'VEHICLE').upper()} NUMBER")
    ws.merge_cells(start_row=r, start_column=3, end_row=r, end_column=5)
    ws.cell(r, 3, "PARTICULARS")
    ws.cell(r, 6, "AMOUNT")
    for col in range(1, 7):
        cell = ws.cell(r, col)
        cell.font = f_bold
        cell.alignment = center
        cell.border = box_border

    # Row 10: WORKING DAY
    r = 10
    ws.cell(r, 1, 1)
    ws.cell(r, 2, record.vehicle_no)
    ws.cell(r, 3, "WORKING DAY")
    ws.cell(r, 4, float(record.working_days))
    ws.cell(r, 5, breakdown.per_day_rate_label)
    ws.cell(r, 6, float(breakdown.working_day_amount)).number_format = "0.00"
    for col in range(1, 7):
        ws.cell(r, col).font = f_bold if col != 5 else f_small
        ws.cell(r, col).alignment = center
        ws.cell(r, col).border = box_border

    # Row 11: KM
    r = 11
    ws.cell(r, 3, "KM")
    ws.cell(r, 4, float(record.total_km))
    ws.cell(r, 5, breakdown.km_formula_label)
    ws.cell(r, 6, float(breakdown.km_amount)).number_format = "0.00"
    for col in range(1, 7):
        ws.cell(r, col).font = f_bold if col != 5 else f_small
        ws.cell(r, col).alignment = center
        ws.cell(r, col).border = box_border

    # Row 12: EXTRA HOUR
    r = 12
    ws.cell(r, 3, "EXTRA HOUR")
    ws.cell(r, 4, float(record.extra_hours))
    ws.cell(r, 5, breakdown.extra_hour_label)
    ws.cell(r, 6, float(breakdown.extra_hour_amount)).number_format = "0.00"
    for col in range(1, 7):
        ws.cell(r, col).font = f_bold if col != 5 else f_small
        ws.cell(r, col).alignment = center
        ws.cell(r, col).border = box_border

    # Rows 13-15: NO OFF, NO ENTRY PERMISSION, PARKING (+ optional Other)
    flat_items = [
        ("NO OFF", float(breakdown.no_off_amount)),
        ("NO ENTRY PERMISSION", float(breakdown.no_entry_amount)),
        ("PARKING", float(breakdown.parking_amount)),
    ]
    if (record.other_label or "").strip() or float(breakdown.other_amount) != 0:
        flat_items.append(
            ((record.other_label or "OTHER CHARGES").upper(), float(breakdown.other_amount))
        )

    for label, amt in flat_items:
        r += 1
        ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
        ws.cell(r, 2, label)
        if amt != 0:
            ws.cell(r, 6, amt).number_format = "0.00"
        for col in range(1, 7):
            ws.cell(r, col).font = f_bold
            ws.cell(r, col).alignment = center
            ws.cell(r, col).border = box_border

    # Client block
    r += 2
    ws.merge_cells(start_row=r, start_column=2, end_row=r + 2, end_column=5)
    ws.merge_cells(start_row=r, start_column=1, end_row=r + 2, end_column=1)
    ws.merge_cells(start_row=r, start_column=6, end_row=r + 2, end_column=6)
    client_block = (
        f"{client_obj.name} - GSTIN #: {client_obj.gstin}\n"
        f"Address : {client_obj.address_line1}\n{client_obj.address_line2}"
    )
    ws.cell(r, 2, client_block).font = f_bold
    for rr in range(r, r + 3):
        ws.row_dimensions[rr].height = 18
        for col in range(1, 7):
            ws.cell(rr, col).border = box_border
            ws.cell(rr, col).alignment = center
    r += 3

    # Vendor block
    ws.merge_cells(start_row=r, start_column=2, end_row=r + 3, end_column=5)
    ws.merge_cells(start_row=r, start_column=1, end_row=r + 3, end_column=1)
    ws.merge_cells(start_row=r, start_column=6, end_row=r + 3, end_column=6)
    vendor_block = (
        f"{company.short_name} - GSTIN #: {company.gstin}\n"
        f"HSN CODE : {company.hsn_code} , PAN # : {company.pan}\n"
        f"ADDRESS : {company.table_address_line1}\n{company.table_address_line2}"
    )
    ws.cell(r, 2, vendor_block).font = f_bold
    for rr in range(r, r + 4):
        ws.row_dimensions[rr].height = 18
        for col in range(1, 7):
            ws.cell(rr, col).border = box_border
            ws.cell(rr, col).alignment = center
    r += 4

    # Subtotal
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
    ws.cell(r, 2, "Total Amount Without GST")
    ws.cell(r, 6, float(breakdown.subtotal_without_gst)).number_format = "0.00"
    for col in range(1, 7):
        ws.cell(r, col).font = f_bold
        ws.cell(r, col).alignment = center
        ws.cell(r, col).border = box_border
    r += 1

    # GST
    if record.tax_mode == "IGST":
        ws.cell(r, 2, "IGST")
        ws.cell(r, 3, "RATE")
        ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=5)
        ws.cell(r, 4, f"{record.igst_rate:g}%")
        ws.cell(r, 6, float(breakdown.igst_amount)).number_format = "0.00"
        for col in range(1, 7):
            ws.cell(r, col).font = f_bold
            ws.cell(r, col).alignment = center
            ws.cell(r, col).border = box_border
        r += 1
    elif record.tax_mode != "NONE":
        for tax_name, rate_val, amt_val in [
            ("CGST", record.cgst_rate, float(breakdown.cgst_amount)),
            ("SGST", record.sgst_rate, float(breakdown.sgst_amount)),
        ]:
            ws.cell(r, 2, tax_name)
            ws.cell(r, 3, "RATE")
            ws.merge_cells(start_row=r, start_column=4, end_row=r, end_column=5)
            ws.cell(r, 4, f"{rate_val:g}%")
            ws.cell(r, 6, amt_val).number_format = "0.00"
            for col in range(1, 7):
                ws.cell(r, col).font = f_bold
                ws.cell(r, col).alignment = center
                ws.cell(r, col).border = box_border
            r += 1

    # Grand total
    ws.merge_cells(start_row=r, start_column=2, end_row=r, end_column=5)
    ws.cell(r, 2, "Total Amount With GST")
    ws.cell(r, 6, breakdown.rounded_total_with_gst)
    for col in range(1, 7):
        ws.cell(r, col).font = f_bold
        ws.cell(r, col).alignment = center
        ws.cell(r, col).border = box_border
    r += 1

    # Words + Signature
    ws.merge_cells(start_row=r, start_column=1, end_row=r + 3, end_column=5)
    ws.merge_cells(start_row=r, start_column=6, end_row=r + 3, end_column=6)
    ws.cell(r, 1, breakdown.amount_in_words).font = f_words
    ws.cell(r, 6, "Authorised Signature").font = f_small
    for rr in range(r, r + 4):
        ws.row_dimensions[rr].height = 20
        for col in range(1, 7):
            ws.cell(rr, col).border = box_border
            ws.cell(rr, col).alignment = (
                Alignment(horizontal="center", vertical="top") if col == 6 else center
            )

    if record.form_id:
        r += 5
        ws.cell(r, 2, f"FORM ID   {record.form_id}").font = f_bold

    # ==========================================================
    # SHEET 2: Summary Sheet
    # ==========================================================
    ws2 = wb.create_sheet("Summary Sheet")
    ws2.page_setup.paperSize = ws2.PAPERSIZE_A4
    ws2.page_setup.orientation = ws2.ORIENTATION_PORTRAIT
    ws2.page_setup.fitToWidth = 1
    ws2.page_setup.fitToHeight = 1
    ws2.sheet_properties.pageSetUpPr.fitToPage = True
    ws2.page_margins.left = 0.2
    ws2.page_margins.right = 0.2
    ws2.page_margins.top = 0.25
    ws2.page_margins.bottom = 0.25
    ws2.page_margins.header = 0.1
    ws2.page_margins.footer = 0.1

    f_sum_title = Font(name="Calibri", size=17, bold=True)
    f_sum_bold = Font(name="Calibri", size=13, bold=True)
    f_sum_row = Font(name="Calibri", size=12, bold=True)

    for col, width in {"A": 15, "B": 15, "C": 15, "D": 13, "E": 15, "F": 15, "G": 16}.items():
        ws2.column_dimensions[col].width = width

    ws2.merge_cells("A1:G1")
    ws2["A1"] = "SUMMARY SHEET"
    ws2["A1"].font = f_sum_title
    ws2["A1"].alignment = center
    ws2.row_dimensions[1].height = 24
    for col in range(1, 8):
        ws2.cell(1, col).border = box_border

    meta = [
        ["", "LOCATION", record.location, "", "VEH CONFIG", record.vehicle_config, ""],
        ["", "VEH NO.", record.vehicle_no, "", "VEH TYPE", record.vehicle_type, ""],
        ["", "MONTH", format_month_short(record.year, record.month), "", "", "", ""],
    ]
    for idx, mrow in enumerate(meta, start=2):
        ws2.row_dimensions[idx].height = 20
        for col, val in enumerate(mrow, start=1):
            c = ws2.cell(idx, col, val)
            c.font = f_sum_bold
            c.alignment = center
            c.border = box_border

    hdrs = ["DATE", "OPENING KM", "CLOSING KM", "TOTAL K.M.", "OPENING TIME", "CLOSING TIME", "TOTAL HRS"]
    for col, val in enumerate(hdrs, start=1):
        c = ws2.cell(5, col, val)
        c.font = f_sum_bold
        c.alignment = center
        c.border = box_border
    ws2.row_dimensions[5].height = 32

    start_row = 6
    for i, row in enumerate(record.summary_rows):
        rr = start_row + i
        ws2.row_dimensions[rr].height = 19
        ws2.cell(rr, 1, row.date_label)
        ws2.cell(rr, 2, int(row.opening_km) if row.opening_km.isdigit() else row.opening_km)
        ws2.cell(rr, 3, int(row.closing_km) if row.closing_km.isdigit() else row.closing_km)
        ws2.cell(rr, 4, row.total_km if (row.opening_km or row.closing_km) else "")
        ws2.cell(rr, 5, row.opening_time)
        ws2.cell(rr, 6, row.closing_time)
        ws2.cell(rr, 7, row.total_hrs)
        for col in range(1, 8):
            ws2.cell(rr, col).font = f_sum_row
            ws2.cell(rr, col).alignment = center
            ws2.cell(rr, col).border = box_border

    totals = compute_summary_totals([row.to_dict() for row in record.summary_rows])
    tot_r = start_row + len(record.summary_rows)
    ws2.row_dimensions[tot_r].height = 22
    ws2.cell(tot_r, 4, f"=SUM(D{start_row}:D{tot_r - 1})")
    for col in range(1, 8):
        ws2.cell(tot_r, col).font = f_sum_bold
        ws2.cell(tot_r, col).alignment = center
        ws2.cell(tot_r, col).border = box_border

    ws2.cell(tot_r + 2, 1, f"TOTAL DAYS - {totals.working_days}").font = f_sum_bold
    ws2.cell(tot_r + 2, 6, f"TOTAL K.M - {totals.total_km}").font = f_sum_bold

    wb.save(str(out))
    return out
