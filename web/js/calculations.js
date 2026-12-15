/**
 * Pure billing calculation logic, half-up rounding, date helpers, and Indian number-to-words.
 * Matches app/calculations.py to the exact paisa.
 */

export const MONTH_NAMES = [
  "January", "February", "March", "April", "May", "June",
  "July", "August", "September", "October", "November", "December",
];

export const MONTH_ABBR = [
  "Jan", "Feb", "Mar", "Apr", "May", "Jun",
  "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
];

export function toNum(val, fallback = 0) {
  if (val === null || val === undefined || val === "") return fallback;
  const n = Number(String(val).replace(/,/g, "").trim());
  return Number.isFinite(n) ? n : fallback;
}

export function roundMoney(val) {
  // Standard half-up rounding to 2 decimal places
  const sign = val < 0 ? -1 : 1;
  return (sign * Math.floor(Math.abs(val) * 100 + 0.5 + 1e-9)) / 100;
}

export function roundRupee(val) {
  const sign = val < 0 ? -1 : 1;
  return sign * Math.floor(Math.abs(val) + 0.5 + 1e-9);
}

export function formatMoney(val, blankIfZero = false) {
  const r = roundMoney(toNum(val));
  if (blankIfZero && r === 0) return "";
  return r.toFixed(2);
}

export function formatQty(val) {
  const n = toNum(val);
  if (Math.abs(n - Math.round(n)) < 1e-9) return String(Math.round(n));
  return String(Number(n.toFixed(4)));
}

export function daysInMonth(year, month) {
  return new Date(year, month, 0).getDate();
}

export function formatBillingPeriod(year, month) {
  const last = daysInMonth(year, month);
  const mm = String(month).padStart(2, "0");
  const dd = String(last).padStart(2, "0");
  return `MONTH OF ${MONTH_NAMES[month - 1].toUpperCase()} - 01-${mm}-${year} - TO - ${dd}-${mm}-${year}`;
}

export function formatMonthShort(year, month) {
  return `${String(month).padStart(2, "0")}/${String(year).slice(-2)}`;
}

export function formatBillDateEndOfMonth(year, month) {
  const last = daysInMonth(year, month);
  return `${String(last).padStart(2, "0")}-${String(month).padStart(2, "0")}-${year}`;
}

export function formatSummaryDate(year, month, day) {
  return `${day} ${MONTH_ABBR[month - 1]} ${String(year).slice(-2)}`;
}

export function indianFinancialYear(year, month) {
  if (month >= 4) return [year, (year + 1) % 100];
  return [year - 1, year % 100];
}

export function suggestBillNumber(year, month, seq) {
  const [fyStart, fyEnd] = indianFinancialYear(year, month);
  return `${fyStart} ,${String(fyEnd).padStart(2, "0")} / ${String(seq).padStart(3, "0")}`;
}

export function buildDefaultMonthRows(year, month) {
  const total = daysInMonth(year, month);
  const rows = [];
  for (let day = 1; day <= total; day++) {
    const isSunday = new Date(year, month - 1, day).getDay() === 0;
    rows.push({
      day,
      date_label: formatSummaryDate(year, month, day),
      is_sunday: isSunday,
      opening_km: isSunday ? "SUNDAY" : "",
      closing_km: isSunday ? "0" : "",
      total_km: 0,
      opening_time: isSunday ? "0.00" : "",
      closing_time: isSunday ? "0.00" : "",
      total_hrs: "",
    });
  }
  return rows;
}

const OFF_LABELS = new Set(["SUNDAY", "OFF", "HOLIDAY", "ABSENT", "LEAVE", "-"]);

export function parseOpeningClosingKm(openingText, closingText) {
  const opClean = String(openingText || "").trim().toUpperCase();
  const clClean = String(closingText || "").trim().toUpperCase();

  if (!opClean || OFF_LABELS.has(opClean)) {
    return { totalKm: 0, isWorking: false, hasError: false };
  }

  const opVal = Number(opClean.replace(/,/g, ""));
  if (!Number.isFinite(opVal)) {
    return { totalKm: 0, isWorking: false, hasError: false };
  }

  if (!clClean || clClean === "0") {
    return { totalKm: 0, isWorking: true, hasError: false };
  }

  const clVal = Number(clClean.replace(/,/g, ""));
  if (!Number.isFinite(clVal) || clVal < opVal) {
    return { totalKm: 0, isWorking: true, hasError: true };
  }

  return { totalKm: Math.round(clVal - opVal), isWorking: true, hasError: false };
}

export function parseExtraHours(text) {
  const clean = String(text || "").trim().toUpperCase();
  if (!clean || clean === "EXTRA" || OFF_LABELS.has(clean)) return 0;
  const n = Number(clean);
  return Number.isFinite(n) && n > 0 ? n : 0;
}

export function computeSummaryTotals(rows) {
  let working_days = 0;
  let total_km = 0;
  let extra_hours = 0;
  let sunday_worked_days = 0;
  let error_rows = 0;

  for (const row of rows || []) {
    const { totalKm, isWorking, hasError } = parseOpeningClosingKm(row.opening_km, row.closing_km);
    if (hasError) error_rows++;
    if (isWorking) {
      working_days++;
      total_km += totalKm;
      if (row.is_sunday) sunday_worked_days++;
    }
    extra_hours += parseExtraHours(row.total_hrs);
  }
  return { working_days, total_km, extra_hours, sunday_worked_days, error_rows };
}

const ONES = [
  "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine",
  "Ten", "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen",
  "Seventeen", "Eighteen", "Nineteen",
];
const TENS = ["", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"];

function belowThousand(n) {
  const parts = [];
  if (n >= 100) {
    parts.push(`${ONES[Math.floor(n / 100)]} Hundred`);
    n %= 100;
  }
  if (n >= 20) {
    parts.push(TENS[Math.floor(n / 10)]);
    if (n % 10) parts.push(ONES[n % 10]);
  } else if (n > 0) {
    parts.push(ONES[n]);
  }
  return parts.join(" ");
}

export function numberToIndianWords(n) {
  n = Math.trunc(n);
  if (n === 0) return "Zero";
  if (n < 0) return `Minus ${numberToIndianWords(-n)}`;

  const parts = [];
  const crore = Math.floor(n / 10000000);
  n %= 10000000;
  if (crore) parts.push(`${numberToIndianWords(crore)} Crore`);

  const lakh = Math.floor(n / 100000);
  n %= 100000;
  if (lakh) parts.push(`${belowThousand(lakh)} Lakh`);

  const thousand = Math.floor(n / 1000);
  n %= 1000;
  if (thousand) parts.push(`${belowThousand(thousand)} Thousand`);

  if (n) parts.push(belowThousand(n));
  return parts.join(" ");
}

export function amountToIndianWords(amount) {
  return `${numberToIndianWords(amount)} Rupees`;
}

export function computeBillBreakdown(rec) {
  const workingDays = toNum(rec.working_days);
  const monthlyRate = toNum(rec.monthly_rate);
  const baseDays = toNum(rec.base_days, 26);
  const customRate = rec.custom_per_day_rate ? toNum(rec.custom_per_day_rate) : 0;

  const perDayRate = customRate > 0 ? customRate : (baseDays > 0 ? monthlyRate / baseDays : 0);
  const perDayStr = Math.abs(perDayRate - Math.round(perDayRate)) < 1e-9
    ? String(Math.round(perDayRate))
    : perDayRate.toFixed(6).replace(/0+$/, "").replace(/\.$/, "");
  const per_day_rate_label = `${perDayStr} Rs Per Day`;

  const working_day_amount = roundMoney(workingDays * perDayRate);

  const totalKm = toNum(rec.total_km);
  const mileage = toNum(rec.mileage, 13);
  const fuelRate = toNum(rec.fuel_rate);
  const baseFuelRate = toNum(rec.base_fuel_rate);
  const effectiveFuel = rec.use_fs_diff ? (fuelRate - baseFuelRate) : fuelRate;
  const km_amount = mileage > 0 ? roundMoney((totalKm / mileage) * effectiveFuel) : 0;
  const km_formula_label = `${formatQty(totalKm)} /${formatQty(mileage)} *${formatQty(effectiveFuel)}`;

  const extraHours = toNum(rec.extra_hours);
  const extraHourRate = toNum(rec.extra_hour_rate, 25);
  const extra_hour_amount = roundMoney(extraHours * extraHourRate);
  const extra_hour_label = `${formatQty(extraHourRate)} Rs Per Hour`;

  const no_off_amount = roundMoney(toNum(rec.no_off_amount));
  const no_entry_amount = roundMoney(toNum(rec.no_entry_amount));
  const parking_amount = roundMoney(toNum(rec.parking_amount));
  const other_amount = roundMoney(toNum(rec.other_amount));

  const subtotal_without_gst = roundMoney(
    working_day_amount + km_amount + extra_hour_amount +
    no_off_amount + no_entry_amount + parking_amount + other_amount
  );

  const taxMode = rec.tax_mode || "CGST_SGST";
  let cgst_amount = 0, sgst_amount = 0, igst_amount = 0;
  if (taxMode === "IGST") {
    igst_amount = roundMoney((subtotal_without_gst * toNum(rec.igst_rate, 18)) / 100);
  } else if (taxMode !== "NONE") {
    cgst_amount = roundMoney((subtotal_without_gst * toNum(rec.cgst_rate, 9)) / 100);
    sgst_amount = roundMoney((subtotal_without_gst * toNum(rec.sgst_rate, 9)) / 100);
  }

  const exact_total_with_gst = roundMoney(subtotal_without_gst + cgst_amount + sgst_amount + igst_amount);
  const rounded_total_with_gst = roundRupee(exact_total_with_gst);
  const amount_in_words = amountToIndianWords(rounded_total_with_gst);

  return {
    per_day_rate: perDayRate,
    per_day_rate_label,
    working_day_amount,
    km_formula_label,
    km_amount,
    extra_hour_label,
    extra_hour_amount,
    no_off_amount,
    no_entry_amount,
    parking_amount,
    other_amount,
    subtotal_without_gst,
    cgst_amount,
    sgst_amount,
    igst_amount,
    exact_total_with_gst,
    rounded_total_with_gst,
    amount_in_words,
  };
}
