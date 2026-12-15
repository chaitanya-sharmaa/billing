/**
 * Exact A4 HTML renderer for Monthly Tax Invoice and Daily Summary Sheet.
 * Used both for the in-app Print Preview modal and browser window.print() / Save as PDF.
 */

import {
  computeBillBreakdown,
  computeSummaryTotals,
  formatBillingPeriod,
  formatMoney,
  formatMonthShort,
  formatQty,
  toNum,
} from "./calculations.js";

function esc(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export function resolveSignatureUrl(sigValue) {
  const v = String(sigValue || "").trim();
  if (!v) return "";
  if (v === "builtin") return "assets/signature.png";
  return v;
}

export function renderBillHtml(record, company, client) {
  const cli = client || {
    name: "BLUE DART EXPRESS LIMITED",
    header_name: "M/S BLUE DART EXPRESS LIMITED.",
    gstin: "",
    address_line1: "",
    address_line2: "",
  };
  const bd = computeBillBreakdown(record);
  const vehHeader = `${(record.vehicle_type || "VEHICLE").toUpperCase()} NUMBER`;
  const sigUrl = record.include_signature ? resolveSignatureUrl(company.signature_image) : "";
  const extraAmtText = bd.extra_hour_amount === 0 ? "0" : formatMoney(bd.extra_hour_amount);

  const otherRow = (record.other_label || "").trim() || bd.other_amount !== 0
    ? `<tr>
         <td></td>
         <td colspan="4" class="small-label">${esc((record.other_label || "OTHER CHARGES").toUpperCase())}</td>
         <td>${esc(formatMoney(bd.other_amount, true))}</td>
       </tr>`
    : `<tr class="spacer-row"><td></td><td colspan="4"></td><td></td></tr>`;

  let taxRows = "";
  if (record.tax_mode === "IGST") {
    taxRows = `
      <tr>
        <td></td>
        <td>IGST</td>
        <td>RATE</td>
        <td colspan="2">${esc(formatQty(record.igst_rate))}%</td>
        <td>${esc(formatMoney(bd.igst_amount))}</td>
      </tr>`;
  } else if (record.tax_mode !== "NONE") {
    taxRows = `
      <tr>
        <td></td>
        <td>CGST</td>
        <td>RATE</td>
        <td colspan="2">${esc(formatQty(record.cgst_rate))}%</td>
        <td>${esc(formatMoney(bd.cgst_amount))}</td>
      </tr>
      <tr>
        <td></td>
        <td>SGST</td>
        <td>RATE</td>
        <td colspan="2">${esc(formatQty(record.sgst_rate))}%</td>
        <td>${esc(formatMoney(bd.sgst_amount))}</td>
      </tr>`;
  }

  return `
    <div class="a4-page">
      <div class="bill-header">
        <div class="co-title">${esc(company.name)}</div>
        <div class="co-line">${esc(company.address_line1)}</div>
        <div class="co-line">${esc(company.address_line2)}</div>
        <div class="co-line">${esc(cli.header_name || cli.name)}</div>
        <div class="co-line">${esc(formatBillingPeriod(record.year, record.month))}</div>
      </div>
      <div class="bill-no-line">BILL NO - ${esc(record.bill_no)}</div>

      <table class="print-bill">
        <colgroup>
          <col style="width: 7%">
          <col style="width: 24%">
          <col style="width: 20%">
          <col style="width: 8%">
          <col style="width: 20%">
          <col style="width: 21%">
        </colgroup>
        <tr>
          <td colspan="2" style="text-align:left; padding-left:8px;">LOCATION:</td>
          <td colspan="2">${esc(record.location)}</td>
          <td>Date</td>
          <td>${esc(record.bill_date)}</td>
        </tr>
        <tr>
          <th>S.NO</th>
          <th>${esc(vehHeader)}</th>
          <th colspan="3">PARTICULARS</th>
          <th>AMOUNT</th>
        </tr>
        <tr>
          <td>1</td>
          <td>${esc(record.vehicle_no)}</td>
          <td>WORKING DAY</td>
          <td>${esc(formatQty(record.working_days))}</td>
          <td class="rate-cell">${esc(bd.per_day_rate_label)}</td>
          <td>${esc(formatMoney(bd.working_day_amount))}</td>
        </tr>
        <tr>
          <td></td>
          <td></td>
          <td>KM</td>
          <td>${esc(formatQty(record.total_km))}</td>
          <td class="rate-cell">${esc(bd.km_formula_label)}</td>
          <td>${esc(formatMoney(bd.km_amount))}</td>
        </tr>
        <tr>
          <td></td>
          <td></td>
          <td>EXTRA HOUR</td>
          <td>${esc(formatQty(record.extra_hours))}</td>
          <td class="rate-cell">${esc(bd.extra_hour_label)}</td>
          <td>${esc(extraAmtText)}</td>
        </tr>
        <tr>
          <td></td>
          <td colspan="4">NO OFF</td>
          <td>${esc(formatMoney(bd.no_off_amount, true))}</td>
        </tr>
        <tr>
          <td></td>
          <td colspan="4" class="small-label">NO ENTRY PERMISSION</td>
          <td>${esc(formatMoney(bd.no_entry_amount, true))}</td>
        </tr>
        <tr>
          <td></td>
          <td colspan="4">PARKING</td>
          <td>${esc(formatMoney(bd.parking_amount, true))}</td>
        </tr>
        ${otherRow}
        <tr>
          <td></td>
          <td colspan="4" class="gst-block client">
            <div class="gst-title">${esc(cli.name)}${cli.gstin ? ` - GSTIN #: ${esc(cli.gstin)}` : ""}</div>
            ${cli.address_line1 ? `<div style="text-align:center;">Address : ${esc(cli.address_line1)}</div>` : ""}
            ${cli.address_line2 ? `<div style="padding-left:24px;">${esc(cli.address_line2)}</div>` : ""}
          </td>
          <td></td>
        </tr>
        <tr class="spacer-row"><td></td><td colspan="4"></td><td></td></tr>
        <tr>
          <td></td>
          <td colspan="4" class="gst-block">
            <div>${esc(company.short_name)} - GSTIN #: ${esc(company.gstin)}</div>
            <div>HSN CODE : ${esc(company.hsn_code)} , PAN # : ${esc(company.pan)}</div>
            <div>ADDRESS : ${esc(company.table_address_line1)}</div>
            <div>${esc(company.table_address_line2)}</div>
          </td>
          <td></td>
        </tr>
        <tr class="spacer-row"><td></td><td colspan="4"></td><td></td></tr>
        <tr>
          <td></td>
          <td colspan="4">Total Amount Without GST</td>
          <td>${esc(formatMoney(bd.subtotal_without_gst))}</td>
        </tr>
        ${taxRows}
        <tr>
          <td></td>
          <td colspan="4">Total Amount With GST</td>
          <td>${esc(bd.rounded_total_with_gst)}</td>
        </tr>
        <tr>
          <td colspan="5" class="words-cell">${esc(bd.amount_in_words)}</td>
          <td class="sig-cell">
            <div>Authorised Signature</div>
            ${sigUrl ? `<img src="${esc(sigUrl)}" alt="Signature" />` : ""}
          </td>
        </tr>
      </table>
      ${record.form_id ? `<div class="form-id-line">FORM ID &nbsp;&nbsp;&nbsp;&nbsp; ${esc(record.form_id)}</div>` : ""}
    </div>
  `;
}

export function renderSummaryHtml(record, company) {
  const totals = computeSummaryTotals(record.summary_rows);
  const sigUrl = record.include_signature ? resolveSignatureUrl(company.signature_image) : "";
  const mileage = toNum(record.mileage);
  const mileageInfo = mileage > 0 && totals.total_km > 0
    ? ` (${totals.total_km} / ${formatQty(mileage)} = ${(totals.total_km / mileage).toFixed(2)})`
    : "";
  const fsDiffInfo = record.use_fs_diff
    ? ` (${formatQty(record.fuel_rate)} - ${formatQty(record.base_fuel_rate)} = ${formatQty(toNum(record.fuel_rate) - toNum(record.base_fuel_rate))})`
    : "";

  const rowsHtml = (record.summary_rows || []).map((row) => `
    <tr>
      <td>${esc(row.date_label)}</td>
      <td>${esc(row.opening_km)}</td>
      <td>${esc(row.closing_km)}</td>
      <td>${row.opening_km || row.closing_km ? esc(row.total_km) : ""}</td>
      <td>${esc(row.opening_time)}</td>
      <td>${esc(row.closing_time)}</td>
      <td>${esc(row.total_hrs)}</td>
    </tr>
  `).join("");

  return `
    <div class="a4-page">
      <table class="print-summary">
        <colgroup>
          <col style="width: 14%">
          <col style="width: 14%">
          <col style="width: 14%">
          <col style="width: 12%">
          <col style="width: 15%">
          <col style="width: 15%">
          <col style="width: 16%">
        </colgroup>
        <tr><th colspan="7" class="banner">SUMMARY SHEET</th></tr>
        <tr>
          <td></td><td>LOCATION</td><td>${esc(record.location)}</td><td></td>
          <td>VEH CONFIG</td><td>${esc(record.vehicle_config)}</td><td></td>
        </tr>
        <tr>
          <td></td><td>VEH NO.</td><td>${esc(record.vehicle_no)}</td><td></td>
          <td>VEH TYPE</td><td>${esc(record.vehicle_type)}</td><td></td>
        </tr>
        <tr>
          <td></td><td>MONTH</td><td>${esc(formatMonthShort(record.year, record.month))}</td>
          <td></td><td></td><td></td><td></td>
        </tr>
        <tr>
          <th>DATE</th>
          <th>OPENING<br/>KM</th>
          <th>CLOSING<br/>KM</th>
          <th>TOTAL<br/>K.M.</th>
          <th>OPENING<br/>TIME</th>
          <th>CLOSING<br/>TIME</th>
          <th>TOTAL HRS</th>
        </tr>
        ${rowsHtml}
        <tr>
          <td></td><td></td><td></td>
          <td style="font-size:13px;">${esc(totals.total_km)}</td>
          <td></td><td></td><td></td>
        </tr>
      </table>

      <div class="summary-footer">
        <div>
          <div>FS DIFF =</div>
          <div>CALCULATION</div>
          <div>TOTAL DAYS - &nbsp;&nbsp;${esc(totals.working_days)}</div>
        </div>
        <div>
          <div>CURRENT RATE - BASE RATE${esc(fsDiffInfo)}</div>
          <div>TOTAL KM / MILEAGE${esc(mileageInfo)}</div>
        </div>
        <div style="padding-top: 20px;">
          TOTAL K.M - &nbsp;&nbsp;${esc(totals.total_km)}
        </div>
      </div>

      ${sigUrl ? `<div class="summary-sig"><img src="${esc(sigUrl)}" alt="Signature" /></div>` : ""}
    </div>
  `;
}

export function buildPrintPagesHtml(record, company, client, mode = "both") {
  if (mode === "bill") return renderBillHtml(record, company, client);
  if (mode === "summary") return renderSummaryHtml(record, company);
  return renderBillHtml(record, company, client) + renderSummaryHtml(record, company);
}
