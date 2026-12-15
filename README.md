# Cargo Billing & Summary Sheet Desktop App

A Windows desktop application (Python + PySide6 + SQLite) built to automate filling, calculating, saving, and printing your **Daily Summary Sheet** and **Monthly Tax Invoice / Bill** in your exact A4 format.

## Quick Start (Double-Click)
1. Double-click **`Launch_Billing_App.bat`** inside `billing-app/`.
   *(Or run `.venv\Scripts\python.exe main.py` from a terminal.)*
2. Your app opens with **Sai Yatra Cargo Services**, **Blue Dart Express Limited**, and sample vehicles (**DL1LS- 8693 / D C T** and **DL1LS-9121 / V E D**) pre-configured.

## Daily Workflow
1. **Pick Vehicle & Month** at the top bar and click **Load / New Month**.
2. **Tab 1 — Daily Summary Sheet**:
   - Sundays are automatically marked `SUNDAY`.
   - Enter daily Opening KM, Closing KM, and Times (optional **Auto-fill next day's Opening KM** speeds up entry).
   - If a vehicle worked on a Sunday, just type the Opening KM on that row — it automatically highlights and marks `EXTRA`.
   - Total Working Days and Total KM calculate live and highlight any row where Closing KM < Opening KM.
3. **Tab 2 — Monthly Bill / Invoice**:
   - **Working Days, Total KM, and Extra Hours** automatically sync from the Summary Sheet.
   - Uncheck **"Auto-fill from Daily Summary Sheet"** anytime if you want to override values manually or create a bill directly.
   - Rate calculations, CGST/SGST (or IGST), rounded Total With GST, and Amount in Words update live.
4. **Save & Print**:
   - Click **Save (Ctrl+S)** to store the month in your local SQLite database (`data/billing.db`).
   - Click **Print Preview** to inspect the exact A4 Bill, Summary Sheet, or both pages together.
   - Click **Print... (Ctrl+P)** to send directly to any Windows printer, or **Export** to save as **PDF** or **Excel (.xlsx)**.
5. **Tab 3 — Saved Bills & History**: Search, reopen, reprint, or click **Copy to Next Month**.
6. **Tab 4 — Vehicles, Clients & Settings**: Add more vehicles with custom rates/mileages, add clients, edit GSTIN/HSN/PAN, or upload an optional **Authorised Signature / Stamp** image.

## Windows Installer
Double-click **`Build_Installer.bat`** (needs [Inno Setup 6](https://jrsoftware.org/isdl.php)). It generates the logo, builds the app with PyInstaller and produces
`installer_output\SaiYatraCargoBilling_Setup_1.0.0.exe` — a normal Windows setup wizard with Start Menu / Desktop shortcuts and an uninstaller.
No Python is needed on the target PC. When installed, your data is stored per-user in `%LOCALAPPDATA%\SaiYatraCargoBilling\data\billing.db`
(it is kept when you uninstall or upgrade).

The logo is drawn by `tools/make_logo.py` (outputs in `assets/`).

## Download & Learn
- **Installer:** [releases/SaiYatraCargoBilling_Setup_1.0.0.exe](releases/SaiYatraCargoBilling_Setup_1.0.0.exe) - just download and run it.
- **Hindi video guide (all sections):** [docs/SaiYatraCargoBilling_Hindi_Runbook.mp4](docs/SaiYatraCargoBilling_Hindi_Runbook.mp4)
