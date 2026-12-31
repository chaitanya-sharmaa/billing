<p align="center">
  <img src="assets/logo.png" alt="Sai Yatra Cargo Service Billing Logo" width="260" />
</p>

# Sai Yatra Cargo Service Billing

A lightweight Windows desktop app to fill your **Daily Summary Sheet**, automatically generate your **Monthly Tax Invoice / Bill**, and **Print or Export to PDF / Excel** in your exact A4 format.

## Download Latest Version (`v1.2.1`)

<p align="center">
  <a href="https://github.com/chaitanya-sharmaa/billing/releases/latest/download/SaiYatraCargoBilling_Setup.zip">
    <img src="https://img.shields.io/badge/⬇_Download_for_Windows-Latest_Release_(ZIP)-16a34a?style=for-the-badge&logo=windows&logoColor=white" alt="Download Sai Yatra Cargo Service Billing for Windows" height="44" />
  </a>
</p>

<p align="center">
  <a href="https://github.com/chaitanya-sharmaa/billing/releases/latest/download/SaiYatraCargoBilling_Setup.exe">Direct EXE Download</a> ·
  <a href="https://github.com/chaitanya-sharmaa/billing/releases/latest">Release Notes</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

- **हिंदी में गाइड पढ़ें (Hindi Written Guide with Screenshots):** [docs/USER_GUIDE_HINDI.md](docs/USER_GUIDE_HINDI.md)
- **हिंदी वीडियो गाइड देखें (Hindi Video Runbook):** [docs/SaiYatraCargoBilling_Hindi_Runbook.mp4](docs/SaiYatraCargoBilling_Hindi_Runbook.mp4)

---

## 1. How to Install (Windows)

No Python or Excel is needed on the target PC.

1. Click **[Download Windows ZIP](https://github.com/chaitanya-sharmaa/billing/releases/latest/download/SaiYatraCargoBilling_Setup.zip)**, right-click → **Extract All**, and double-click the `.exe` installer (or use the [Direct EXE](https://github.com/chaitanya-sharmaa/billing/releases/latest/download/SaiYatraCargoBilling_Setup.exe) link).
   - *If Chrome/Edge warns about the download*, click the arrow / **`...`** next to the download → **Keep → Keep anyway**.
2. Click **Next → Next → Install → Finish**.
   - *If Windows shows "Windows protected your PC"*, click **More info → Run anyway** (normal for unsigned installers).
   - Tick **Create a desktop shortcut** so you can open it easily from your Desktop.
3. Open **Sai Yatra Cargo Service Billing** from your Desktop or Start Menu.
   - *Updates:* When a newer version is published, the app shows an **Update Available** button in the bottom-right corner.

> **Where is your data saved?**
> All your bills and settings are saved locally in `%LOCALAPPDATA%\SaiYatraCargoBilling\data\billing.db` (kept safe even if you upgrade or reinstall).

---

## 2. Step-by-Step Guide (All Sections)

### Step A: Select Vehicle & Month (Top Bar)
At the top of the app:
1. Pick a **Vehicle** (e.g., `DL1LS- 8693 (D C T)`).
2. Pick the **Month** and **Year**.
3. Click **Load / New Month** — opens the saved bill if it exists, or creates a fresh sheet.

---

### Step B: Tab 1 — Daily Summary Sheet
Enter daily Opening KM, Closing KM, and Times just like your Excel logbook:

![Daily Summary Sheet](docs/screenshots/01_summary_sheet.png)

- **Auto-Sundays:** Sundays are automatically marked `SUNDAY`.
- **Worked on a Sunday?** Just type the Opening KM on that row — it highlights yellow and marks `EXTRA` automatically.
- **Auto-fill next day's Opening KM:** Keep this ticked to auto-carry Closing KM to the next day.
- **Error check:** If Closing KM is smaller than Opening KM, the row turns **red** so typos don't get printed.
- **Live Totals:** Total Working Days and Total KM update at the bottom as you type.

---

### Step C: Tab 2 — Monthly Bill / Invoice
Switch to **2. Monthly Bill / Invoice** — Working Days, Total KM, and Extra Hours fill in automatically from the Summary Sheet:

![Monthly Bill / Invoice](docs/screenshots/02_monthly_bill.png)

- **Auto-Sync or Manual Override:** Keep **"Auto-fill Working Days, Total KM & Extra Hours from Daily Summary Sheet"** ticked, or untick it anytime to type numbers manually.
- **Live Calculation:** Working day rate, KM/fuel charge, CGST/SGST (or IGST), rounded Grand Total, and **Amount in Words** calculate automatically.
- **Signature & Stamp Toggle:** Tick or untick **"Include Signature & Stamp on Print"** right above the print buttons on the right side depending on whether you want your digital signature/stamp printed on that bill or want to sign by hand.
- **Save & Print:**
  - Click **Save (Ctrl+S)** to save the month.
  - Click **Print Preview** to check **Monthly Bill Only**, **Summary Sheet Only**, or **Both Pages**.
  - Click **Print... (Ctrl+P)** to send to your printer, or **Export** to save **PDF** or **Excel (.xlsx)**.

---

### Step D: Sample Printed A4 Output
Both pages print cleanly on A4 matching your exact format:

| Monthly Tax Invoice (Page 1) | Daily Summary Sheet (Page 2) |
| :---: | :---: |
| ![Sample Bill Printout](docs/screenshots/06_print_bill_sample.png) | ![Sample Summary Sheet Printout](docs/screenshots/07_print_summary_sample.png) |

---

### Step E: Tab 3 — Saved Bills & History
Find, reopen, reprint, or copy any previous month's bill:

![Saved Bills & History](docs/screenshots/03_saved_history.png)

- Use **Search Bills** to filter by Bill No, Vehicle No, Location, or Date.
- Click **Copy to Next Month** to create next month's sheet with all rates and settings pre-filled.

---

### Step F: Tab 4 — Vehicles, Clients & Settings
Manage your fleet rates, clients, company GSTIN/PAN/HSN, and digital signature:

![Vehicles & Rate Presets](docs/screenshots/04_settings_vehicles.png)

- **Vehicles & Rate Presets:** Add new vehicles with their Location, Monthly Rate, Base Days, Mileage, Fuel Rate, Extra Hour Rate, and default No Off / No Entry charges.
- **Clients:** Add or edit client names, GSTIN, address, Form ID, and GST type (CGST+SGST / IGST / No GST).
- **Company Profile & Signature:**

![Company Profile & Signature](docs/screenshots/05_settings_company_signature.png)

  - Edit company header, address, GSTIN, HSN, PAN, default GST %, and Next Bill Sequence number.
  - Tick or untick **"Print Signature & Stamp by Default"** to control whether new bills include your signature by default.
  - Click **Choose Image...** to upload a different signature/stamp, **Use Sheet Signature** to restore the built-in signature from your sheet, or **Remove** to clear it.

---

## 3. Running from Source / Rebuilding the Installer (Optional)

- **Run from source:** Double-click `Launch_Billing_App.bat` (or run `pip install -r requirements.txt` and `python main.py`).
- **Rebuild the Windows Installer:** Double-click `Build_Installer.bat` (requires [Inno Setup 6](https://jrsoftware.org/isdl.php)).

---

## Copyright & Notice
© 2026 **Chaitanya Sharma — Sai Yatra Cargo Services**. All Rights Reserved.  
This app is a private utility created solely for personal / internal billing data entry and printing — not for commercial resale, redistribution, or rebranding. See [LICENSE](LICENSE).
