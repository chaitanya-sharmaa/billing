# Changelog — Sai Yatra Cargo Service Billing

All notable releases of the Desktop App and Web App are tracked here.
Every release is also tagged in Git (`v1.0.0`, `v1.1.0`, ...) so you can roll back anytime:

```powershell
# Example: roll back to an earlier version
git tag -l
git checkout v1.0.0
```

---

## v1.2.1 (2026-12-31)
- **Even Larger A4 Summary Sheet Print Font:** Increased Summary Sheet fonts and table width further (title `28 px` / ~16 pt, meta & headers `21 px` / ~12 pt, daily rows `23 px` / ~13.1 pt, totals `24 px` / ~13.7 pt, footer `23 px` / ~13.1 pt; Excel `17/13/12 pt`) while keeping 28–31 day months cleanly on a single A4 portrait page with signature.

## v1.2.0 (2026-12-31)
- **Larger A4 Summary Sheet Print Font:** Increased Summary Sheet font sizes and table/row spacing in both Direct Print / Preview / PDF (`app/pdf_printer.py`) and Excel export (`app/excel_export.py`) while keeping 28–31 day months cleanly on a single A4 portrait page.
- **Simplified Print Controls:** Direct 1-click **See Preview** and **Print Now** buttons (Bill + Summary Sheet).
- **UI Improvements:** Always open app maximized on every monitor, dynamic Year dropdown (-1 to +7 years), and removed `FS DIFF` / `CALCULATION` lines from Summary Sheet printout and Excel export.

## v1.1.0 (2026-12-15)
- **Web App + Free Cloud Sync (`web/`):** Added browser version with Firebase Auth + Firestore cloud sync across PC and phone (hosted free on Cloudflare Pages / GitHub Pages).
- **Signature & Stamp Support:** Extracted signature/stamp from the original sheet, prints on both Bill and Summary Sheet, with per-bill ON/OFF toggle and default toggle in Settings.
- **Senior-Friendly Workflow (Desktop & Web):**
  - **Auto-Save** (~1.2s after any edit) + green `✓ Auto-Saved` badge.
  - **Auto-Load** on selecting Vehicle, Month, or Year (removed redundant Load button).
  - Clear green **"Showing saved data ... Last saved: DD-MM-YYYY HH:MM"** banner and amber **"Data not available"** banner.
  - **16px** high-contrast default font with **`A-` / `A+`** font-size buttons (13px–22px).
  - **1-click `हिंदी / English` UI toggle** (printed A4 invoices remain in official English).
  - Big **`Next: Open Monthly Bill →`** button and double-confirmation on Clear Month.
- **Older Desktop Compatibility:** Lowered minimum window size to `800×560`, 2-row compact top bar, auto-maximize on `<= 1366×768` screens.
- **Easy Downloads & Docs:** Added `.zip` installer for Chrome/Edge downloads, visual English README, Hindi Written Guide (`docs/USER_GUIDE_HINDI.md`), Hindi Video Runbook (`docs/SaiYatraCargoBilling_Hindi_Runbook.mp4`), and Copyright / `LICENSE`.

## v1.0.0 (2026-12-15)
- Initial Windows Desktop App (Python + PySide6 + SQLite) matching Monthly Tax Invoice and Daily Summary Sheet A4 formats, PDF/Excel export, and Inno Setup installer.
