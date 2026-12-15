/**
 * Main interactive controller for Sai Yatra Cargo Service Billing Web App.
 */

import {
  MONTH_ABBR,
  MONTH_NAMES,
  buildDefaultMonthRows,
  computeBillBreakdown,
  computeSummaryTotals,
  formatBillDateEndOfMonth,
  formatBillingPeriod,
  formatMoney,
  formatMonthShort,
  parseOpeningClosingKm,
  suggestBillNumber,
  toNum,
} from "./calculations.js";
import { buildPrintPagesHtml, resolveSignatureUrl } from "./print.js";
import {
  BillingStore,
  getActiveFirebaseConfig,
  saveCustomFirebaseConfig,
} from "./storage.js";

const store = new BillingStore();
let currentRecord = null;
let selectedVehId = null;
let selectedCliId = null;
let previewMode = "both";
let autoSaveTimer = null;
let isDirty = false;
let currentLang = localStorage.getItem("sai_yatra_lang") || "en";
let currentFont = Number(localStorage.getItem("sai_yatra_font") || 16);

const UI_TEXT = {
  en: {
    brand: "Sai Yatra Cargo Service Billing",
    vehicle: "Vehicle:",
    month: "Month:",
    load: "Load / New Month",
    saved: "✓ Auto-Saved",
    saving: "Saving...",
    preview: "See Preview",
    print: "Print Now",
    langBtn: "हिंदी",
    tab_summary: "1. Daily Summary Sheet",
    tab_bill: "2. Monthly Bill / Invoice",
    tab_history: "3. Saved Bills & History",
    tab_settings: "4. Vehicles, Clients & Settings",
    next_bill: "Next: Open Monthly Bill →",
    adv: "Rate & GST Settings",
  },
  hi: {
    brand: "साई यात्रा कार्गो बिलिंग",
    vehicle: "गाड़ी:",
    month: "महीना:",
    load: "महीना खोलें",
    saved: "✓ सेव हो गया",
    saving: "सेव हो रहा है...",
    preview: "प्रिंट देखें",
    print: "प्रिंट करें",
    langBtn: "English",
    tab_summary: "1. रोज़ की शीट (Summary)",
    tab_bill: "2. महीने का बिल (Bill)",
    tab_history: "3. पुराने बिल (History)",
    tab_settings: "4. सेटिंग्स (Settings)",
    next_bill: "अगला: महीने का बिल खोलें →",
    adv: "रेट और GST सेटिंग्स",
  },
};

function setSaveStatus(saving) {
  const pill = $("save-pill");
  if (!pill) return;
  const t = UI_TEXT[currentLang] || UI_TEXT.en;
  pill.textContent = saving ? t.saving : t.saved;
  pill.classList.toggle("saving", Boolean(saving));
}

function scheduleAutoSave() {
  if (!currentRecord) return;
  isDirty = true;
  setSaveStatus(true);
  clearTimeout(autoSaveTimer);
  autoSaveTimer = setTimeout(() => {
    saveCurrentBill(true);
  }, 1200);
}

async function flushAutoSave() {
  if (autoSaveTimer) {
    clearTimeout(autoSaveTimer);
    autoSaveTimer = null;
  }
  if (isDirty && currentRecord) {
    await saveCurrentBill(true);
  }
}

function applyFontSize(px) {
  currentFont = Math.max(13, Math.min(22, px));
  document.documentElement.style.setProperty("--app-font", `${currentFont}px`);
  localStorage.setItem("sai_yatra_font", String(currentFont));
}

function applyLanguage(lang) {
  currentLang = lang === "hi" ? "hi" : "en";
  localStorage.setItem("sai_yatra_lang", currentLang);
  const t = UI_TEXT[currentLang];
  $("txt-brand").textContent = t.brand;
  $("lbl-vehicle").textContent = t.vehicle;
  $("lbl-month").textContent = t.month;
  $("btn-preview-both").textContent = t.preview;
  $("btn-print-now").textContent = t.print;
  $("btn-lang").textContent = t.langBtn;
  $("btn-next-bill").textContent = t.next_bill;
  $("txt-adv-summary").textContent = t.adv;
  document.querySelector('[data-tab="summary"]').textContent = t.tab_summary;
  document.querySelector('[data-tab="bill"]').textContent = t.tab_bill;
  document.querySelector('[data-tab="history"]').textContent = t.tab_history;
  document.querySelector('[data-tab="settings"]').textContent = t.tab_settings;
  setSaveStatus(isDirty);
  updateNoDataBanner();
}

function formatSavedDate(raw) {
  const s = String(raw || "").trim();
  if (s.length >= 16 && s[4] === "-" && s[7] === "-") {
    return `${s.slice(8, 10)}-${s.slice(5, 7)}-${s.slice(0, 4)} ${s.slice(11, 16)}`;
  }
  return s;
}

function updateNoDataBanner() {
  const el = $("no-data-banner");
  if (!el || !currentRecord) return;
  const lbl = `${currentRecord.vehicle_no || "Vehicle"} (${MONTH_ABBR[(currentRecord.month || 1) - 1]} ${currentRecord.year})`;
  if (currentRecord.id) {
    const ts = formatSavedDate(currentRecord.updated_at);
    el.style.background = "#ecfdf5";
    el.style.borderColor = "#10b981";
    el.style.color = "#065f46";
    el.textContent = currentLang === "hi"
      ? `✓ सेव किया गया डेटा दिख रहा है: ${lbl}${ts ? ` — अंतिम सेव: ${ts}` : ""}`
      : `✓ Showing saved data for ${lbl}${ts ? ` — Last saved: ${ts}` : ""}`;
    el.style.display = "block";
    return;
  }
  el.style.background = "#fffbeb";
  el.style.borderColor = "#f59e0b";
  el.style.color = "#92400e";
  el.textContent = currentLang === "hi"
    ? `डेटा उपलब्ध नहीं है: ${lbl} के लिए कोई पुराना डेटा सेव नहीं है — भरने के लिए नई खाली शीट खुली है।`
    : `Data not available for ${lbl} — showing a blank sheet ready to fill.`;
  el.style.display = "block";
}

const $ = (id) => document.getElementById(id);

function toast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(el._t);
  el._t = setTimeout(() => el.classList.remove("show"), 3000);
}

// =====================================================================
// Initialization
// =====================================================================
async function init() {
  // Populate Month selector
  const mSel = $("top-month");
  MONTH_NAMES.forEach((name, idx) => {
    const opt = document.createElement("option");
    opt.value = String(idx + 1);
    opt.textContent = name;
    mSel.appendChild(opt);
  });
  const now = new Date();
  mSel.value = String(now.getMonth() + 1);
  $("top-year").value = String(now.getFullYear());

  bindEvents();
  applyFontSize(currentFont);
  applyLanguage(currentLang);

  const fbReady = await store.initFirebaseIfAvailable(() => {
    refreshAllUI();
    updateCloudBadge();
  });
  if (!fbReady) {
    refreshAllUI();
    updateCloudBadge();
  }
}

function refreshAllUI() {
  populateVehicleDropdown();
  populateClientDropdowns();
  renderVehiclesSettings();
  renderClientsSettings();
  renderCompanySettings();
  renderHistory();

  if (!currentRecord) {
    if (store.data.records.length > 0) {
      loadRecordIntoEditor(structuredClone(store.data.records[0]));
    } else {
      createNewRecordForSelection();
    }
  } else {
    renderBillLiveSummary();
  }
}

function updateCloudBadge() {
  const btn = $("btn-cloud");
  const cfg = getActiveFirebaseConfig();
  if (store.mode === "cloud" && store.user) {
    btn.textContent = `Cloud Synced · ${store.user.email}`;
    btn.classList.add("connected");
  } else if (cfg) {
    btn.textContent = "Sign In to Sync";
    btn.classList.remove("connected");
  } else {
    btn.textContent = "Local Mode · Connect Cloud";
    btn.classList.remove("connected");
  }
}

// =====================================================================
// Record Creation & Loading
// =====================================================================
function populateVehicleDropdown() {
  const sel = $("top-vehicle");
  const prev = sel.value;
  sel.innerHTML = "";
  for (const v of store.data.vehicles) {
    const opt = document.createElement("option");
    opt.value = v.id;
    opt.textContent = `${v.vehicle_no} (${v.location || "-"})`;
    sel.appendChild(opt);
  }
  if (prev && store.data.vehicles.some((v) => v.id === prev)) {
    sel.value = prev;
  }
}

function populateClientDropdowns() {
  for (const id of ["b-client", "v-client"]) {
    const sel = $(id);
    const prev = sel.value;
    sel.innerHTML = "";
    for (const c of store.data.clients) {
      const opt = document.createElement("option");
      opt.value = c.id;
      opt.textContent = c.name;
      sel.appendChild(opt);
    }
    if (prev && store.data.clients.some((c) => c.id === prev)) sel.value = prev;
  }
}

function loadOrCreateForSelection() {
  const vehId = $("top-vehicle").value;
  const month = Number($("top-month").value);
  const year = Number($("top-year").value);
  const veh = store.data.vehicles.find((v) => v.id === vehId);

  if (veh) {
    const existing = store.data.records.find(
      (r) => r.vehicle_no === veh.vehicle_no && Number(r.year) === year && Number(r.month) === month
    );
    if (existing) {
      loadRecordIntoEditor(structuredClone(existing));
      toast(`Loaded saved bill for ${veh.vehicle_no} (${MONTH_ABBR[month - 1]} ${year})`);
      return;
    }
  }
  createNewRecordForSelection();
}

function createNewRecordForSelection() {
  const vehId = $("top-vehicle").value;
  const month = Number($("top-month").value) || (new Date().getMonth() + 1);
  const year = Number($("top-year").value) || new Date().getFullYear();
  const veh = store.data.vehicles.find((v) => v.id === vehId) || store.data.vehicles[0];
  const co = store.data.company;
  const cli = store.data.clients.find((c) => c.id === veh?.client_id) || store.data.clients[0];

  const rec = {
    id: null,
    vehicle_preset_id: veh?.id || "",
    client_id: cli?.id || "",
    year,
    month,
    bill_no: suggestBillNumber(year, month, co.next_bill_seq || 1),
    bill_date: formatBillDateEndOfMonth(year, month),
    location: veh?.location || "",
    vehicle_no: veh?.vehicle_no || "",
    vehicle_type: veh?.vehicle_type || "EECO",
    vehicle_config: veh?.vehicle_config || "",
    form_id: cli?.default_form_id || "",
    sync_from_summary: true,
    include_signature: co.show_signature !== false,
    working_days: 0,
    monthly_rate: veh?.monthly_rate ?? 29500,
    base_days: veh?.base_days ?? 26,
    custom_per_day_rate: 0,
    total_km: 0,
    mileage: veh?.mileage ?? 13,
    fuel_rate: veh?.fuel_rate ?? 57.98,
    base_fuel_rate: veh?.base_fuel_rate ?? 0,
    use_fs_diff: Boolean(veh?.use_fs_diff),
    extra_hours: 0,
    extra_hour_rate: veh?.extra_hour_rate ?? 25,
    no_off_amount: veh?.default_no_off ?? 1500,
    no_entry_amount: veh?.default_no_entry ?? 592.3,
    parking_amount: veh?.default_parking ?? 0,
    other_label: "",
    other_amount: 0,
    tax_mode: cli?.tax_mode || "CGST_SGST",
    cgst_rate: co.default_cgst_rate ?? 9,
    sgst_rate: co.default_sgst_rate ?? 9,
    igst_rate: co.default_igst_rate ?? 18,
    summary_rows: buildDefaultMonthRows(year, month),
  };
  loadRecordIntoEditor(rec);
}

function loadRecordIntoEditor(rec) {
  currentRecord = rec;
  if (!Array.isArray(rec.summary_rows) || !rec.summary_rows.length) {
    rec.summary_rows = buildDefaultMonthRows(rec.year, rec.month);
  }
  if (rec.include_signature === undefined) rec.include_signature = true;

  $("top-month").value = String(rec.month);
  $("top-year").value = String(rec.year);
  if (rec.vehicle_preset_id) $("top-vehicle").value = rec.vehicle_preset_id;

  // Populate Bill Form
  $("cb-sync-summary").checked = Boolean(rec.sync_from_summary);
  $("cb-include-sig").checked = Boolean(rec.include_signature);
  $("b-bill-no").value = rec.bill_no || "";
  $("b-bill-date").value = rec.bill_date || "";
  if (rec.client_id) $("b-client").value = rec.client_id;
  $("b-location").value = rec.location || "";
  $("b-veh-no").value = rec.vehicle_no || "";
  $("b-veh-type").value = rec.vehicle_type || "EECO";
  $("b-form-id").value = rec.form_id || "";

  $("b-working-days").value = rec.working_days ?? 0;
  $("b-monthly-rate").value = rec.monthly_rate ?? 29500;
  $("b-base-days").value = rec.base_days ?? 26;
  $("b-total-km").value = rec.total_km ?? 0;
  $("b-mileage").value = rec.mileage ?? 13;
  $("b-fuel-rate").value = rec.fuel_rate ?? 57.98;
  $("b-use-fs-diff").checked = Boolean(rec.use_fs_diff);
  $("b-base-fuel").value = rec.base_fuel_rate ?? 0;
  $("b-extra-hrs").value = rec.extra_hours ?? 0;
  $("b-extra-rate").value = rec.extra_hour_rate ?? 25;

  $("b-no-off").value = rec.no_off_amount ?? 0;
  $("b-no-entry").value = rec.no_entry_amount ?? 0;
  $("b-parking").value = rec.parking_amount ?? 0;
  $("b-other-label").value = rec.other_label || "";
  $("b-other-amt").value = rec.other_amount ?? 0;

  $("b-tax-mode").value = rec.tax_mode || "CGST_SGST";
  $("b-cgst").value = rec.cgst_rate ?? 9;
  $("b-sgst").value = rec.sgst_rate ?? 9;
  $("b-igst").value = rec.igst_rate ?? 18;

  renderSummaryTable();
  updateNoDataBanner();
  applySyncUIState();
  applyTaxUIState();
  renderBillLiveSummary();
}

// =====================================================================
// Tab 1: Daily Summary Sheet
// =====================================================================
function renderSummaryTable() {
  const rec = currentRecord;
  $("summary-banner").textContent =
    `SUMMARY SHEET · ${rec.vehicle_no || "-"} · ${rec.location || "-"} · ${formatMonthShort(rec.year, rec.month)}`;

  const tbody = $("summary-tbody");
  tbody.innerHTML = "";

  rec.summary_rows.forEach((row, idx) => {
    const tr = document.createElement("tr");
    tr.dataset.idx = String(idx);
    tr.innerHTML = `
      <td style="font-weight:700;">${row.date_label}</td>
      <td><input type="text" data-col="opening_km" value="${row.opening_km ?? ""}" /></td>
      <td><input type="text" data-col="closing_km" value="${row.closing_km ?? ""}" /></td>
      <td class="calc-col" data-calc="total_km">${row.opening_km || row.closing_km ? row.total_km : ""}</td>
      <td><input type="text" data-col="opening_time" value="${row.opening_time ?? ""}" /></td>
      <td><input type="text" data-col="closing_time" value="${row.closing_time ?? ""}" /></td>
      <td><input type="text" data-col="total_hrs" value="${row.total_hrs ?? ""}" /></td>
      <td><button class="btn btn-sm" data-toggle-off="${idx}">${row.opening_km === "SUNDAY" || row.opening_km === "OFF" ? "Work" : "OFF"}</button></td>
    `;
    styleSummaryRow(tr, row);
    tbody.appendChild(tr);
  });

  updateSummaryKPIs(false);
}

function styleSummaryRow(tr, row) {
  const { totalKm, isWorking, hasError } = parseOpeningClosingKm(row.opening_km, row.closing_km);
  row.total_km = totalKm;
  const calcCell = tr.querySelector('[data-calc="total_km"]');
  if (calcCell) calcCell.textContent = row.opening_km || row.closing_km ? String(totalKm) : "";

  tr.classList.remove("row-sunday", "row-worked-sunday", "row-error");
  if (hasError) tr.classList.add("row-error");
  else if (row.is_sunday && isWorking) tr.classList.add("row-worked-sunday");
  else if (!isWorking && ["SUNDAY", "OFF", "HOLIDAY"].includes(String(row.opening_km || "").toUpperCase())) {
    tr.classList.add("row-sunday");
  }
}

function updateSummaryKPIs(syncToBill = true) {
  const totals = computeSummaryTotals(currentRecord.summary_rows);
  $("kpi-days").textContent = `Total Working Days: ${totals.working_days}`;
  $("kpi-km").textContent = `Total KM: ${totals.total_km.toLocaleString("en-IN")}`;
  $("kpi-sundays").textContent = `Sundays Worked: ${totals.sunday_worked_days}`;
  $("kpi-hrs").textContent = `Extra Hours: ${totals.extra_hours}`;
  $("kpi-warn").textContent = totals.error_rows
    ? `Warning: ${totals.error_rows} row(s) have Closing KM < Opening KM!`
    : "";

  if (syncToBill && currentRecord.sync_from_summary) {
    currentRecord.working_days = totals.working_days;
    currentRecord.total_km = totals.total_km;
    currentRecord.extra_hours = totals.extra_hours;
    $("b-working-days").value = totals.working_days;
    $("b-total-km").value = totals.total_km;
    $("b-extra-hrs").value = totals.extra_hours;
    renderBillLiveSummary();
  }
}

// =====================================================================
// Tab 2: Monthly Bill Live Sync & Calculation
// =====================================================================
function applySyncUIState() {
  const synced = $("cb-sync-summary").checked;
  $("b-working-days").disabled = synced;
  $("b-total-km").disabled = synced;
  $("b-extra-hrs").disabled = synced;
  $("sync-bar").classList.toggle("manual", !synced);
}

function applyTaxUIState() {
  const mode = $("b-tax-mode").value;
  $("b-cgst").disabled = mode !== "CGST_SGST";
  $("b-sgst").disabled = mode !== "CGST_SGST";
  $("b-igst").disabled = mode !== "IGST";
  $("b-base-fuel").disabled = !$("b-use-fs-diff").checked;
}

function readBillFormIntoRecord() {
  const r = currentRecord;
  r.sync_from_summary = $("cb-sync-summary").checked;
  r.include_signature = $("cb-include-sig").checked;
  r.bill_no = $("b-bill-no").value.trim();
  r.bill_date = $("b-bill-date").value.trim();
  r.client_id = $("b-client").value;
  r.location = $("b-location").value.trim();
  r.vehicle_no = $("b-veh-no").value.trim();
  r.vehicle_type = $("b-veh-type").value.trim() || "EECO";
  r.form_id = $("b-form-id").value.trim();

  r.working_days = toNum($("b-working-days").value);
  r.monthly_rate = toNum($("b-monthly-rate").value);
  r.base_days = Math.max(1, Math.round(toNum($("b-base-days").value, 26)));
  r.total_km = toNum($("b-total-km").value);
  r.mileage = Math.max(0.01, toNum($("b-mileage").value, 13));
  r.fuel_rate = toNum($("b-fuel-rate").value);
  r.use_fs_diff = $("b-use-fs-diff").checked;
  r.base_fuel_rate = toNum($("b-base-fuel").value);
  r.extra_hours = toNum($("b-extra-hrs").value);
  r.extra_hour_rate = toNum($("b-extra-rate").value);

  r.no_off_amount = toNum($("b-no-off").value);
  r.no_entry_amount = toNum($("b-no-entry").value);
  r.parking_amount = toNum($("b-parking").value);
  r.other_label = $("b-other-label").value.trim();
  r.other_amount = toNum($("b-other-amt").value);

  r.tax_mode = $("b-tax-mode").value;
  r.cgst_rate = toNum($("b-cgst").value);
  r.sgst_rate = toNum($("b-sgst").value);
  r.igst_rate = toNum($("b-igst").value);

  const bd = computeBillBreakdown(r);
  r.total_without_gst = bd.subtotal_without_gst;
  r.total_with_gst = bd.rounded_total_with_gst;
  return bd;
}

function renderBillLiveSummary() {
  const bd = readBillFormIntoRecord();
  $("live-period").textContent = formatBillingPeriod(currentRecord.year, currentRecord.month);
  $("hint-day-calc").textContent = `${bd.per_day_rate_label} → Rs. ${formatMoney(bd.working_day_amount)}`;
  $("hint-km-calc").textContent = `${bd.km_formula_label} → Rs. ${formatMoney(bd.km_amount)}`;

  $("s-work").textContent = formatMoney(bd.working_day_amount);
  $("s-km").textContent = formatMoney(bd.km_amount);
  $("s-extra").textContent = formatMoney(bd.extra_hour_amount);
  $("s-no-off").textContent = formatMoney(bd.no_off_amount);
  $("s-no-entry").textContent = formatMoney(bd.no_entry_amount);
  $("s-parking").textContent = formatMoney(bd.parking_amount);
  $("s-other").textContent = formatMoney(bd.other_amount);
  $("s-subtotal").textContent = formatMoney(bd.subtotal_without_gst);
  $("s-cgst").textContent = formatMoney(bd.cgst_amount);
  $("s-sgst").textContent = formatMoney(bd.sgst_amount);
  $("s-igst").textContent = formatMoney(bd.igst_amount);
  $("s-grand").textContent = `Rs. ${bd.rounded_total_with_gst.toLocaleString("en-IN")}`;
  $("s-words").textContent = bd.amount_in_words;
  $("summary-banner").textContent =
    `SUMMARY SHEET · ${currentRecord.vehicle_no || "-"} · ${currentRecord.location || "-"} · ${formatMonthShort(currentRecord.year, currentRecord.month)}`;
}

async function saveCurrentBill(silent = false) {
  clearTimeout(autoSaveTimer);
  autoSaveTimer = null;
  const wasNew = !currentRecord.id;
  renderBillLiveSummary();
  await store.saveRecord(currentRecord);
  if (wasNew) {
    const m = String(currentRecord.bill_no || "").match(/(\d+)\s*$/);
    if (m) {
      const used = Number(m[1]);
      if (used >= (store.data.company.next_bill_seq || 1)) {
        store.data.company.next_bill_seq = used + 1;
        await store.saveSettings();
        renderCompanySettings();
      }
    }
  }
  isDirty = false;
  setSaveStatus(false);
  updateNoDataBanner();
  renderHistory();
  if (!silent) {
    toast(
      store.mode === "cloud"
        ? `Saved & Synced to Cloud — Bill ${currentRecord.bill_no}`
        : `Saved Locally — Bill ${currentRecord.bill_no}`
    );
  }
}

// =====================================================================
// Printing & A4 Preview
// =====================================================================
function getActiveClient() {
  return store.data.clients.find((c) => c.id === currentRecord.client_id) || store.data.clients[0];
}

function openPrintPreview(mode = "both") {
  previewMode = mode;
  renderBillLiveSummary();
  const html = buildPrintPagesHtml(currentRecord, store.data.company, getActiveClient(), mode);
  $("preview-pages").innerHTML = html;
  $("print-root").innerHTML = html;
  $("modal-preview").classList.add("open");
}

function triggerPrint(mode = "both") {
  renderBillLiveSummary();
  $("print-root").innerHTML = buildPrintPagesHtml(currentRecord, store.data.company, getActiveClient(), mode);
  window.print();
}

// =====================================================================
// Tab 3: Saved Bills History
// =====================================================================
function renderHistory() {
  const q = ($("history-search").value || "").trim().toLowerCase();
  const tbody = $("history-tbody");
  tbody.innerHTML = "";
  const list = store.data.records.filter((r) => {
    if (!q) return true;
    return [r.bill_no, r.vehicle_no, r.location, r.bill_date]
      .some((x) => String(x || "").toLowerCase().includes(q));
  });

  if (!list.length) {
    tbody.innerHTML = `<tr><td colspan="9" style="padding:18px;color:#64748b;">No saved bills yet. Fill a month and click Save.</td></tr>`;
    return;
  }

  for (const r of list) {
    const tr = document.createElement("tr");
    tr.innerHTML = `
      <td><strong>${r.bill_no || "-"}</strong></td>
      <td>${MONTH_ABBR[(r.month || 1) - 1]} ${r.year}</td>
      <td>${r.vehicle_no || "-"}</td>
      <td>${r.location || "-"}</td>
      <td>${r.working_days ?? 0}</td>
      <td>${r.total_km ?? 0}</td>
      <td><strong>Rs. ${Number(r.total_with_gst || 0).toLocaleString("en-IN")}</strong></td>
      <td style="font-size:11.5px;color:#475569;">${r.updated_at || ""}</td>
      <td>
        <button class="btn btn-sm btn-primary" data-h-open="${r.id}">Open</button>
        <button class="btn btn-sm" data-h-dup="${r.id}">Next Month</button>
        <button class="btn btn-sm" data-h-print="${r.id}">Print</button>
        <button class="btn btn-sm btn-danger" data-h-del="${r.id}">Del</button>
      </td>
    `;
    tbody.appendChild(tr);
  }
}

// =====================================================================
// Tab 4: Settings (Vehicles, Clients, Company + Signature)
// =====================================================================
function renderVehiclesSettings() {
  const box = $("veh-list");
  box.innerHTML = "";
  if (!selectedVehId && store.data.vehicles.length) selectedVehId = store.data.vehicles[0].id;
  for (const v of store.data.vehicles) {
    const div = document.createElement("div");
    div.className = "list-item" + (v.id === selectedVehId ? " active" : "");
    div.textContent = `${v.vehicle_no} (${v.location || "-"})`;
    div.onclick = () => { selectedVehId = v.id; renderVehiclesSettings(); };
    box.appendChild(div);
  }
  const cur = store.data.vehicles.find((v) => v.id === selectedVehId);
  if (cur) {
    $("v-no").value = cur.vehicle_no || "";
    $("v-type").value = cur.vehicle_type || "EECO";
    $("v-loc").value = cur.location || "";
    if (cur.client_id) $("v-client").value = cur.client_id;
    $("v-monthly").value = cur.monthly_rate ?? 29500;
    $("v-base-days").value = cur.base_days ?? 26;
    $("v-mileage").value = cur.mileage ?? 13;
    $("v-fuel").value = cur.fuel_rate ?? 57.98;
    $("v-hr-rate").value = cur.extra_hour_rate ?? 25;
    $("v-no-off").value = cur.default_no_off ?? 1500;
    $("v-no-entry").value = cur.default_no_entry ?? 592.3;
    $("v-parking").value = cur.default_parking ?? 0;
  }
}

function renderClientsSettings() {
  const box = $("cli-list");
  box.innerHTML = "";
  if (!selectedCliId && store.data.clients.length) selectedCliId = store.data.clients[0].id;
  for (const c of store.data.clients) {
    const div = document.createElement("div");
    div.className = "list-item" + (c.id === selectedCliId ? " active" : "");
    div.textContent = c.name;
    div.onclick = () => { selectedCliId = c.id; renderClientsSettings(); };
    box.appendChild(div);
  }
  const cur = store.data.clients.find((c) => c.id === selectedCliId);
  if (cur) {
    $("c-name").value = cur.name || "";
    $("c-header").value = cur.header_name || "";
    $("c-gstin").value = cur.gstin || "";
    $("c-form-id").value = cur.default_form_id || "";
    $("c-tax-mode").value = cur.tax_mode || "CGST_SGST";
    $("c-addr1").value = cur.address_line1 || "";
    $("c-addr2").value = cur.address_line2 || "";
  }
}

function renderCompanySettings() {
  const co = store.data.company;
  $("co-name").value = co.name || "";
  $("co-short").value = co.short_name || "";
  $("co-addr1").value = co.address_line1 || "";
  $("co-addr2").value = co.address_line2 || "";
  $("co-taddr1").value = co.table_address_line1 || "";
  $("co-taddr2").value = co.table_address_line2 || "";
  $("co-gstin").value = co.gstin || "";
  $("co-hsn").value = co.hsn_code || "";
  $("co-pan").value = co.pan || "";
  $("co-cgst").value = co.default_cgst_rate ?? 9;
  $("co-sgst").value = co.default_sgst_rate ?? 9;
  $("co-igst").value = co.default_igst_rate ?? 18;
  $("co-seq").value = co.next_bill_seq ?? 64;
  $("co-show-sig").checked = co.show_signature !== false;
  renderSigPreview();
}

function renderSigPreview() {
  const url = resolveSignatureUrl(store.data.company.signature_image);
  const box = $("co-sig-preview");
  box.innerHTML = url ? `<img src="${url}" alt="Signature Preview" />` : `<span style="color:#64748b;">No signature selected</span>`;
}

// =====================================================================
// Cloud Modal
// =====================================================================
function openCloudModal() {
  const cfg = getActiveFirebaseConfig();
  $("fb-config-input").value = cfg ? JSON.stringify(cfg, null, 2) : "";
  if (store.mode === "cloud" && store.user) {
    $("cloud-status-box").innerHTML = `<strong style="color:#065f46;">Connected to Firebase Cloud</strong>`;
    $("cloud-auth-section").style.display = "none";
    $("cloud-signedin-section").style.display = "block";
    $("signedin-email").textContent = `Signed in as: ${store.user.email}`;
  } else if (cfg) {
    $("cloud-status-box").innerHTML = `<strong>Firebase is configured.</strong> Sign in or create your account to sync bills across PC &amp; Phone.`;
    $("cloud-auth-section").style.display = "block";
    $("cloud-signedin-section").style.display = "none";
  } else {
    $("cloud-status-box").innerHTML = `<strong>Currently in Local Mode.</strong> Your bills save in this browser. Paste your free Firebase config below to enable Cloud Sync &amp; Login.`;
    $("cloud-auth-section").style.display = "none";
    $("cloud-signedin-section").style.display = "none";
  }
  $("modal-cloud").classList.add("open");
}

// =====================================================================
// Event Bindings
// =====================================================================
function bindEvents() {
  // Main tabs
  document.querySelectorAll(".tab-btn").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
      document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
      btn.classList.add("active");
      $(`tab-${btn.dataset.tab}`).classList.add("active");
    };
  });

  // Settings subtabs
  document.querySelectorAll(".subtab-btn").forEach((btn) => {
    btn.onclick = () => {
      document.querySelectorAll(".subtab-btn").forEach((b) => b.classList.remove("btn-primary"));
      document.querySelectorAll(".subtab-panel").forEach((p) => (p.style.display = "none"));
      btn.classList.add("btn-primary");
      $(`subtab-${btn.dataset.subtab}`).style.display = "block";
    };
  });

  // Top bar actions + Auto-Load on dropdown change
  const switchMonth = async () => { await flushAutoSave(); loadOrCreateForSelection(); };
  $("top-vehicle").onchange = switchMonth;
  $("top-month").onchange = switchMonth;
  $("top-year").onchange = switchMonth;
  $("btn-save-card").onclick = () => saveCurrentBill(false);
  $("btn-font-dec").onclick = () => applyFontSize(currentFont - 1);
  $("btn-font-inc").onclick = () => applyFontSize(currentFont + 1);
  $("btn-lang").onclick = () => applyLanguage(currentLang === "en" ? "hi" : "en");
  $("btn-next-bill").onclick = () => {
    flushAutoSave();
    document.querySelector('[data-tab="bill"]').click();
  };
  $("btn-preview-both").onclick = () => { flushAutoSave(); openPrintPreview("both"); };
  $("btn-prev-both-card").onclick = () => { flushAutoSave(); openPrintPreview("both"); };
  $("btn-prev-bill-only").onclick = () => { flushAutoSave(); openPrintPreview("bill"); };
  $("btn-prev-summary-only").onclick = () => { flushAutoSave(); openPrintPreview("summary"); };
  $("btn-print-now").onclick = () => { flushAutoSave(); triggerPrint("both"); };
  $("btn-print-card").onclick = () => { flushAutoSave(); triggerPrint("both"); };
  $("btn-modal-print").onclick = () => triggerPrint(previewMode);
  $("btn-close-preview").onclick = () => $("modal-preview").classList.remove("open");

  // Summary Sheet editing
  $("summary-tbody").addEventListener("input", (e) => {
    const inp = e.target;
    if (!inp.dataset.col) return;
    const tr = inp.closest("tr");
    const idx = Number(tr.dataset.idx);
    const col = inp.dataset.col;
    const row = currentRecord.summary_rows[idx];
    row[col] = inp.value;

    // Auto-mark EXTRA if numeric KM entered on a Sunday
    if (col === "opening_km" && row.is_sunday) {
      const { isWorking } = parseOpeningClosingKm(row.opening_km, row.closing_km);
      if (isWorking && !row.total_hrs) {
        row.total_hrs = "EXTRA";
        tr.querySelector('[data-col="total_hrs"]').value = "EXTRA";
        if (row.closing_km === "0") { row.closing_km = ""; tr.querySelector('[data-col="closing_km"]').value = ""; }
        if (row.opening_time === "0.00") { row.opening_time = ""; tr.querySelector('[data-col="opening_time"]').value = ""; }
        if (row.closing_time === "0.00") { row.closing_time = ""; tr.querySelector('[data-col="closing_time"]').value = ""; }
      }
    }

    styleSummaryRow(tr, row);

    // Carry Closing KM to next working day's blank Opening KM
    if (col === "closing_km" && $("cb-auto-carry").checked) {
      const { isWorking, hasError } = parseOpeningClosingKm(row.opening_km, row.closing_km);
      if (isWorking && !hasError && row.closing_km && row.closing_km !== "0") {
        for (let next = idx + 1; next < currentRecord.summary_rows.length; next++) {
          const nr = currentRecord.summary_rows[next];
          if (["SUNDAY", "OFF", "HOLIDAY"].includes(String(nr.opening_km || "").toUpperCase())) continue;
          if (!nr.opening_km) {
            nr.opening_km = row.closing_km;
            const ntr = $("summary-tbody").querySelector(`tr[data-idx="${next}"]`);
            if (ntr) {
              ntr.querySelector('[data-col="opening_km"]').value = nr.opening_km;
              styleSummaryRow(ntr, nr);
            }
          }
          break;
        }
      }
    }

    updateSummaryKPIs(true);
    scheduleAutoSave();
  });

  $("summary-tbody").addEventListener("click", (e) => {
    const btn = e.target.closest("[data-toggle-off]");
    if (!btn) return;
    const idx = Number(btn.dataset.toggleOff);
    const row = currentRecord.summary_rows[idx];
    const isOff = ["SUNDAY", "OFF", "HOLIDAY"].includes(String(row.opening_km || "").toUpperCase());
    if (isOff) {
      row.opening_km = "";
      row.closing_km = "";
      row.opening_time = "";
      row.closing_time = "";
      if (row.is_sunday && !row.total_hrs) row.total_hrs = "EXTRA";
    } else {
      row.opening_km = row.is_sunday ? "SUNDAY" : "OFF";
      row.closing_km = "0";
      row.opening_time = "0.00";
      row.closing_time = "0.00";
      row.total_hrs = "";
    }
    renderSummaryTable();
    updateSummaryKPIs(true);
    scheduleAutoSave();
  });

  $("btn-fill-times").onclick = () => {
    for (const row of currentRecord.summary_rows) {
      const { isWorking } = parseOpeningClosingKm(row.opening_km, row.closing_km);
      if (isWorking) {
        if (!row.opening_time) row.opening_time = "8.45";
        if (!row.closing_time) row.closing_time = "19.00";
      }
    }
    renderSummaryTable();
    scheduleAutoSave();
    toast("Filled default times on working rows.");
  };

  $("btn-reset-month").onclick = () => {
    if (!confirm("WARNING: Erase all daily KM and time entries for this month?")) return;
    if (!confirm("Please confirm once more: clear the entire month?")) return;
    currentRecord.summary_rows = buildDefaultMonthRows(currentRecord.year, currentRecord.month);
    renderSummaryTable();
    updateSummaryKPIs(true);
    scheduleAutoSave();
  };

  // Bill Form events
  $("cb-sync-summary").onchange = () => {
    currentRecord.sync_from_summary = $("cb-sync-summary").checked;
    applySyncUIState();
    if (currentRecord.sync_from_summary) updateSummaryKPIs(true);
    scheduleAutoSave();
  };
  $("btn-sync-now").onclick = () => {
    const totals = computeSummaryTotals(currentRecord.summary_rows);
    $("b-working-days").value = totals.working_days;
    $("b-total-km").value = totals.total_km;
    $("b-extra-hrs").value = totals.extra_hours;
    renderBillLiveSummary();
    scheduleAutoSave();
    toast("Synced from Summary Sheet.");
  };
  $("btn-next-bill-no").onclick = () => {
    $("b-bill-no").value = suggestBillNumber(
      currentRecord.year,
      currentRecord.month,
      store.data.company.next_bill_seq || 1
    );
    renderBillLiveSummary();
    scheduleAutoSave();
  };

  [
    "b-bill-no", "b-bill-date", "b-client", "b-location", "b-veh-no", "b-veh-type", "b-form-id",
    "b-working-days", "b-monthly-rate", "b-base-days", "b-total-km", "b-mileage", "b-fuel-rate",
    "b-use-fs-diff", "b-base-fuel", "b-extra-hrs", "b-extra-rate", "b-no-off", "b-no-entry",
    "b-parking", "b-other-label", "b-other-amt", "b-tax-mode", "b-cgst", "b-sgst", "b-igst", "cb-include-sig",
  ].forEach((id) => {
    $(id).addEventListener("input", () => { applyTaxUIState(); renderBillLiveSummary(); scheduleAutoSave(); });
    $(id).addEventListener("change", () => { applyTaxUIState(); renderBillLiveSummary(); scheduleAutoSave(); });
  });

  // History actions
  $("history-search").oninput = renderHistory;
  $("history-tbody").addEventListener("click", async (e) => {
    const openId = e.target.dataset.hOpen;
    const dupId = e.target.dataset.hDup;
    const printId = e.target.dataset.hPrint;
    const delId = e.target.dataset.hDel;

    if (openId) {
      const rec = store.data.records.find((r) => r.id === openId);
      if (rec) {
        loadRecordIntoEditor(structuredClone(rec));
        document.querySelector('[data-tab="bill"]').click();
      }
    } else if (dupId) {
      const src = store.data.records.find((r) => r.id === dupId);
      if (src) {
        const copy = structuredClone(src);
        const nm = copy.month === 12 ? 1 : copy.month + 1;
        const ny = copy.month === 12 ? copy.year + 1 : copy.year;
        copy.id = null;
        copy.year = ny;
        copy.month = nm;
        copy.bill_date = formatBillDateEndOfMonth(ny, nm);
        copy.bill_no = suggestBillNumber(ny, nm, store.data.company.next_bill_seq || 1);
        copy.summary_rows = buildDefaultMonthRows(ny, nm);
        if (copy.sync_from_summary) { copy.working_days = 0; copy.total_km = 0; copy.extra_hours = 0; }
        loadRecordIntoEditor(copy);
        document.querySelector('[data-tab="summary"]').click();
        toast(`Copied settings to ${MONTH_NAMES[nm - 1]} ${ny}`);
      }
    } else if (printId) {
      const rec = store.data.records.find((r) => r.id === printId);
      if (rec) {
        loadRecordIntoEditor(structuredClone(rec));
        openPrintPreview("both");
      }
    } else if (delId) {
      if (confirm("Delete this saved bill permanently?")) {
        await store.deleteRecord(delId);
        renderHistory();
        toast("Bill deleted.");
      }
    }
  });

  // Backup / Restore JSON
  $("btn-export-backup").onclick = () => {
    const blob = new Blob([store.exportBackupJson()], { type: "application/json" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `SaiYatra_Billing_Backup_${new Date().toISOString().slice(0, 10)}.json`;
    a.click();
  };
  $("btn-import-backup").onclick = () => $("file-import-backup").click();
  $("file-import-backup").onchange = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    try {
      await store.importBackupJson(await file.text());
      refreshAllUI();
      toast("Backup restored!");
    } catch (err) {
      alert("Failed to restore backup: " + err.message);
    }
  };

  // Vehicles Settings
  $("btn-add-veh").onclick = () => {
    selectedVehId = null;
    $("v-no").value = "";
    $("v-type").value = "EECO";
    $("v-loc").value = "";
    $("v-monthly").value = 29500;
    $("v-base-days").value = 26;
    $("v-mileage").value = 13;
    $("v-fuel").value = 57.98;
    $("v-hr-rate").value = 25;
    $("v-no-off").value = 1500;
    $("v-no-entry").value = 592.3;
    $("v-parking").value = 0;
    $("v-no").focus();
  };
  $("btn-save-veh").onclick = async () => {
    const no = $("v-no").value.trim();
    if (!no) return alert("Please enter a Vehicle Number.");
    const item = {
      id: selectedVehId || `veh_${Date.now()}`,
      vehicle_no: no,
      vehicle_type: $("v-type").value.trim() || "EECO",
      vehicle_config: "",
      location: $("v-loc").value.trim(),
      client_id: $("v-client").value,
      monthly_rate: toNum($("v-monthly").value),
      base_days: Math.max(1, Math.round(toNum($("v-base-days").value, 26))),
      mileage: Math.max(0.01, toNum($("v-mileage").value, 13)),
      fuel_rate: toNum($("v-fuel").value),
      base_fuel_rate: 0,
      use_fs_diff: false,
      extra_hour_rate: toNum($("v-hr-rate").value),
      default_no_off: toNum($("v-no-off").value),
      default_no_entry: toNum($("v-no-entry").value),
      default_parking: toNum($("v-parking").value),
    };
    const idx = store.data.vehicles.findIndex((v) => v.id === item.id);
    if (idx >= 0) store.data.vehicles[idx] = item;
    else store.data.vehicles.push(item);
    selectedVehId = item.id;
    await store.saveSettings();
    populateVehicleDropdown();
    renderVehiclesSettings();
    toast(`Saved vehicle ${no}`);
  };
  $("btn-del-veh").onclick = async () => {
    if (!selectedVehId || store.data.vehicles.length <= 1) return;
    if (!confirm("Delete this vehicle preset?")) return;
    store.data.vehicles = store.data.vehicles.filter((v) => v.id !== selectedVehId);
    selectedVehId = store.data.vehicles[0]?.id || null;
    await store.saveSettings();
    populateVehicleDropdown();
    renderVehiclesSettings();
  };

  // Clients Settings
  $("btn-add-cli").onclick = () => {
    selectedCliId = null;
    ["c-name", "c-header", "c-gstin", "c-form-id", "c-addr1", "c-addr2"].forEach((id) => ($(id).value = ""));
    $("c-tax-mode").value = "CGST_SGST";
    $("c-name").focus();
  };
  $("btn-save-cli").onclick = async () => {
    const name = $("c-name").value.trim();
    if (!name) return alert("Please enter a Client Name.");
    const item = {
      id: selectedCliId || `cli_${Date.now()}`,
      name,
      header_name: $("c-header").value.trim() || `M/S ${name}.`,
      gstin: $("c-gstin").value.trim(),
      default_form_id: $("c-form-id").value.trim(),
      tax_mode: $("c-tax-mode").value,
      address_line1: $("c-addr1").value.trim(),
      address_line2: $("c-addr2").value.trim(),
    };
    const idx = store.data.clients.findIndex((c) => c.id === item.id);
    if (idx >= 0) store.data.clients[idx] = item;
    else store.data.clients.push(item);
    selectedCliId = item.id;
    await store.saveSettings();
    populateClientDropdowns();
    renderClientsSettings();
    toast(`Saved client ${name}`);
  };
  $("btn-del-cli").onclick = async () => {
    if (!selectedCliId || store.data.clients.length <= 1) return alert("At least one client must remain.");
    if (!confirm("Delete this client?")) return;
    store.data.clients = store.data.clients.filter((c) => c.id !== selectedCliId);
    selectedCliId = store.data.clients[0]?.id || null;
    await store.saveSettings();
    populateClientDropdowns();
    renderClientsSettings();
  };

  // Company & Signature Settings
  $("btn-save-co").onclick = async () => {
    const co = store.data.company;
    co.name = $("co-name").value.trim();
    co.short_name = $("co-short").value.trim();
    co.address_line1 = $("co-addr1").value.trim();
    co.address_line2 = $("co-addr2").value.trim();
    co.table_address_line1 = $("co-taddr1").value.trim();
    co.table_address_line2 = $("co-taddr2").value.trim();
    co.gstin = $("co-gstin").value.trim();
    co.hsn_code = $("co-hsn").value.trim();
    co.pan = $("co-pan").value.trim();
    co.default_cgst_rate = toNum($("co-cgst").value, 9);
    co.default_sgst_rate = toNum($("co-sgst").value, 9);
    co.default_igst_rate = toNum($("co-igst").value, 18);
    co.next_bill_seq = Math.max(1, Math.round(toNum($("co-seq").value, 1)));
    co.show_signature = $("co-show-sig").checked;
    await store.saveSettings();
    toast("Company profile saved.");
  };

  $("btn-sig-upload").onclick = () => $("file-sig-upload").click();
  $("file-sig-upload").onchange = (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = async () => {
      store.data.company.signature_image = String(reader.result);
      await store.saveSettings();
      renderSigPreview();
      toast("Signature image updated.");
    };
    reader.readAsDataURL(file);
  };
  $("btn-sig-builtin").onclick = async () => {
    store.data.company.signature_image = "builtin";
    await store.saveSettings();
    renderSigPreview();
    toast("Restored built-in sheet signature.");
  };
  $("btn-sig-remove").onclick = async () => {
    store.data.company.signature_image = "";
    await store.saveSettings();
    renderSigPreview();
    toast("Signature removed.");
  };

  // Cloud Sync Modal
  $("btn-cloud").onclick = openCloudModal;
  $("btn-close-cloud").onclick = () => $("modal-cloud").classList.remove("open");

  $("btn-signin").onclick = async () => {
    try {
      await store.signIn($("auth-email").value.trim(), $("auth-pass").value);
      $("modal-cloud").classList.remove("open");
      toast("Signed in — Cloud Sync active!");
    } catch (err) {
      alert("Sign-in failed: " + err.message);
    }
  };
  $("btn-signup").onclick = async () => {
    try {
      await store.signUp($("auth-email").value.trim(), $("auth-pass").value);
      $("modal-cloud").classList.remove("open");
      toast("Account created — Cloud Sync active!");
    } catch (err) {
      alert("Account creation failed: " + err.message);
    }
  };
  $("btn-signout").onclick = async () => {
    await store.signOut();
    $("modal-cloud").classList.remove("open");
    refreshAllUI();
    updateCloudBadge();
    toast("Signed out (switched to Local Mode).");
  };
  $("btn-save-fb-cfg").onclick = () => {
    try {
      const parsed = JSON.parse($("fb-config-input").value.trim());
      if (!parsed.apiKey || !parsed.projectId) throw new Error("Missing apiKey or projectId");
      saveCustomFirebaseConfig(parsed);
      location.reload();
    } catch (err) {
      alert("Invalid Firebase JSON config: " + err.message);
    }
  };
  $("btn-clear-fb-cfg").onclick = () => {
    saveCustomFirebaseConfig(null);
    location.reload();
  };
}

init();
