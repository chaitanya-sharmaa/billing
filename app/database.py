"""SQLite persistence layer for Company Profile, Clients, Vehicle Presets, and Monthly Records."""

from __future__ import annotations

import contextlib
import datetime as dt
import json
import sqlite3
from pathlib import Path
from typing import Iterator, List, Optional

from app.models import (
    ClientPreset,
    CompanyProfile,
    MonthlyRecord,
    SummaryRow,
    VehiclePreset,
    build_default_month_rows,
)


class BillingDatabase:
    """Lightweight SQLite store with automatic schema creation and default seed data."""

    def __init__(self, db_path: Path | str):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._migrate()
        self._seed_defaults_if_empty()

    def _migrate(self) -> None:
        """Apply incremental schema migrations safely for existing user databases."""
        with self._connect() as conn:
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version < 1:
                conn.execute(
                    "UPDATE company_profile SET signature_image_path = 'builtin' "
                    "WHERE signature_image_path = ''"
                )
                conn.execute("PRAGMA user_version = 1")
            if version < 2:
                co_cols = {
                    r["name"]
                    for r in conn.execute("PRAGMA table_info(company_profile)").fetchall()
                }
                if "show_signature" not in co_cols:
                    conn.execute(
                        "ALTER TABLE company_profile ADD COLUMN show_signature INTEGER NOT NULL DEFAULT 1"
                    )
                rec_cols = {
                    r["name"]
                    for r in conn.execute("PRAGMA table_info(monthly_records)").fetchall()
                }
                if "include_signature" not in rec_cols:
                    conn.execute(
                        "ALTER TABLE monthly_records ADD COLUMN include_signature INTEGER NOT NULL DEFAULT 1"
                    )
                conn.execute("PRAGMA user_version = 2")

    @contextlib.contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            with conn:
                yield conn
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS company_profile (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    name TEXT NOT NULL,
                    short_name TEXT NOT NULL,
                    address_line1 TEXT NOT NULL,
                    address_line2 TEXT NOT NULL,
                    table_address_line1 TEXT NOT NULL,
                    table_address_line2 TEXT NOT NULL,
                    gstin TEXT NOT NULL,
                    hsn_code TEXT NOT NULL,
                    pan TEXT NOT NULL,
                    default_cgst_rate REAL NOT NULL DEFAULT 9.0,
                    default_sgst_rate REAL NOT NULL DEFAULT 9.0,
                    default_igst_rate REAL NOT NULL DEFAULT 18.0,
                    signature_image_path TEXT NOT NULL DEFAULT 'builtin',
                    show_signature INTEGER NOT NULL DEFAULT 1,
                    next_bill_seq INTEGER NOT NULL DEFAULT 64
                );

                CREATE TABLE IF NOT EXISTS clients (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    header_name TEXT NOT NULL,
                    gstin TEXT NOT NULL DEFAULT '',
                    address_line1 TEXT NOT NULL DEFAULT '',
                    address_line2 TEXT NOT NULL DEFAULT '',
                    default_form_id TEXT NOT NULL DEFAULT '',
                    tax_mode TEXT NOT NULL DEFAULT 'CGST_SGST'
                );

                CREATE TABLE IF NOT EXISTS vehicles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vehicle_no TEXT NOT NULL,
                    vehicle_type TEXT NOT NULL DEFAULT 'EECO',
                    vehicle_config TEXT NOT NULL DEFAULT '',
                    location TEXT NOT NULL DEFAULT '',
                    client_id INTEGER REFERENCES clients(id) ON DELETE SET NULL,
                    monthly_rate REAL NOT NULL DEFAULT 29500.0,
                    base_days INTEGER NOT NULL DEFAULT 26,
                    mileage REAL NOT NULL DEFAULT 13.0,
                    fuel_rate REAL NOT NULL DEFAULT 57.98,
                    base_fuel_rate REAL NOT NULL DEFAULT 0.0,
                    use_fs_diff INTEGER NOT NULL DEFAULT 0,
                    extra_hour_rate REAL NOT NULL DEFAULT 25.0,
                    default_no_off REAL NOT NULL DEFAULT 1500.0,
                    default_no_entry REAL NOT NULL DEFAULT 592.30,
                    default_parking REAL NOT NULL DEFAULT 0.0
                );

                CREATE TABLE IF NOT EXISTS monthly_records (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    vehicle_preset_id INTEGER REFERENCES vehicles(id) ON DELETE SET NULL,
                    client_id INTEGER REFERENCES clients(id) ON DELETE SET NULL,
                    year INTEGER NOT NULL,
                    month INTEGER NOT NULL,
                    bill_no TEXT NOT NULL DEFAULT '',
                    bill_date TEXT NOT NULL DEFAULT '',
                    location TEXT NOT NULL DEFAULT '',
                    vehicle_no TEXT NOT NULL DEFAULT '',
                    vehicle_type TEXT NOT NULL DEFAULT 'EECO',
                    vehicle_config TEXT NOT NULL DEFAULT '',
                    form_id TEXT NOT NULL DEFAULT '',
                    sync_from_summary INTEGER NOT NULL DEFAULT 1,
                    include_signature INTEGER NOT NULL DEFAULT 1,
                    working_days REAL NOT NULL DEFAULT 0,
                    monthly_rate REAL NOT NULL DEFAULT 29500.0,
                    base_days INTEGER NOT NULL DEFAULT 26,
                    custom_per_day_rate REAL,
                    total_km REAL NOT NULL DEFAULT 0,
                    mileage REAL NOT NULL DEFAULT 13.0,
                    fuel_rate REAL NOT NULL DEFAULT 57.98,
                    base_fuel_rate REAL NOT NULL DEFAULT 0.0,
                    use_fs_diff INTEGER NOT NULL DEFAULT 0,
                    extra_hours REAL NOT NULL DEFAULT 0,
                    extra_hour_rate REAL NOT NULL DEFAULT 25.0,
                    no_off_amount REAL NOT NULL DEFAULT 0,
                    no_entry_amount REAL NOT NULL DEFAULT 0,
                    parking_amount REAL NOT NULL DEFAULT 0,
                    other_label TEXT NOT NULL DEFAULT '',
                    other_amount REAL NOT NULL DEFAULT 0,
                    tax_mode TEXT NOT NULL DEFAULT 'CGST_SGST',
                    cgst_rate REAL NOT NULL DEFAULT 9.0,
                    sgst_rate REAL NOT NULL DEFAULT 9.0,
                    igst_rate REAL NOT NULL DEFAULT 18.0,
                    total_without_gst REAL NOT NULL DEFAULT 0,
                    total_with_gst INTEGER NOT NULL DEFAULT 0,
                    summary_rows_json TEXT NOT NULL DEFAULT '[]',
                    updated_at TEXT NOT NULL DEFAULT ''
                );
                """
            )

    def _seed_defaults_if_empty(self) -> None:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM company_profile").fetchone()
            if row["cnt"] == 0:
                p = CompanyProfile()
                conn.execute(
                    """
                    INSERT INTO company_profile (
                        id, name, short_name, address_line1, address_line2,
                        table_address_line1, table_address_line2, gstin, hsn_code, pan,
                        default_cgst_rate, default_sgst_rate, default_igst_rate,
                        signature_image_path, show_signature, next_bill_seq
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        1,
                        p.name,
                        p.short_name,
                        p.address_line1,
                        p.address_line2,
                        p.table_address_line1,
                        p.table_address_line2,
                        p.gstin,
                        p.hsn_code,
                        p.pan,
                        p.default_cgst_rate,
                        p.default_sgst_rate,
                        p.default_igst_rate,
                        p.signature_image_path,
                        int(p.show_signature),
                        p.next_bill_seq,
                    ),
                )

            c_cnt = conn.execute("SELECT COUNT(*) AS cnt FROM clients").fetchone()["cnt"]
            client_id = None
            if c_cnt == 0:
                c = ClientPreset()
                cur = conn.execute(
                    """
                    INSERT INTO clients (
                        name, header_name, gstin, address_line1, address_line2,
                        default_form_id, tax_mode
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        c.name,
                        c.header_name,
                        c.gstin,
                        c.address_line1,
                        c.address_line2,
                        c.default_form_id,
                        c.tax_mode,
                    ),
                )
                client_id = cur.lastrowid
            else:
                client_id = conn.execute("SELECT id FROM clients ORDER BY id LIMIT 1").fetchone()["id"]

            v_cnt = conn.execute("SELECT COUNT(*) AS cnt FROM vehicles").fetchone()["cnt"]
            if v_cnt == 0:
                defaults = [
                    VehiclePreset(
                        vehicle_no="DL1LS- 8693",
                        vehicle_type="EECO",
                        vehicle_config="",
                        location="D C T",
                        client_id=client_id,
                        monthly_rate=29500.0,
                        base_days=26,
                        mileage=13.0,
                        fuel_rate=57.98,
                        extra_hour_rate=25.0,
                        default_no_off=1500.0,
                        default_no_entry=592.30,
                        default_parking=0.0,
                    ),
                    VehiclePreset(
                        vehicle_no="DL1LS-9121",
                        vehicle_type="EECO",
                        vehicle_config="",
                        location="V E D",
                        client_id=client_id,
                        monthly_rate=29500.0,
                        base_days=26,
                        mileage=13.0,
                        fuel_rate=57.98,
                        extra_hour_rate=25.0,
                        default_no_off=1500.0,
                        default_no_entry=592.30,
                        default_parking=0.0,
                    ),
                ]
                for v in defaults:
                    conn.execute(
                        """
                        INSERT INTO vehicles (
                            vehicle_no, vehicle_type, vehicle_config, location, client_id,
                            monthly_rate, base_days, mileage, fuel_rate, base_fuel_rate,
                            use_fs_diff, extra_hour_rate, default_no_off, default_no_entry,
                            default_parking
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            v.vehicle_no,
                            v.vehicle_type,
                            v.vehicle_config,
                            v.location,
                            v.client_id,
                            v.monthly_rate,
                            v.base_days,
                            v.mileage,
                            v.fuel_rate,
                            v.base_fuel_rate,
                            int(v.use_fs_diff),
                            v.extra_hour_rate,
                            v.default_no_off,
                            v.default_no_entry,
                            v.default_parking,
                        ),
                    )

    # --- Company Profile ---
    def get_company_profile(self) -> CompanyProfile:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM company_profile WHERE id = 1").fetchone()
            d = dict(row)
            d["show_signature"] = bool(d.get("show_signature", 1))
            return CompanyProfile(**d)

    def save_company_profile(self, profile: CompanyProfile) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE company_profile SET
                    name = ?, short_name = ?, address_line1 = ?, address_line2 = ?,
                    table_address_line1 = ?, table_address_line2 = ?,
                    gstin = ?, hsn_code = ?, pan = ?,
                    default_cgst_rate = ?, default_sgst_rate = ?, default_igst_rate = ?,
                    signature_image_path = ?, show_signature = ?, next_bill_seq = ?
                WHERE id = 1
                """,
                (
                    profile.name,
                    profile.short_name,
                    profile.address_line1,
                    profile.address_line2,
                    profile.table_address_line1,
                    profile.table_address_line2,
                    profile.gstin,
                    profile.hsn_code,
                    profile.pan,
                    profile.default_cgst_rate,
                    profile.default_sgst_rate,
                    profile.default_igst_rate,
                    profile.signature_image_path,
                    int(profile.show_signature),
                    profile.next_bill_seq,
                ),
            )

    def increment_bill_seq(self, new_next_seq: int) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE company_profile SET next_bill_seq = ? WHERE id = 1",
                (new_next_seq,),
            )

    # --- Clients ---
    def list_clients(self) -> List[ClientPreset]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM clients ORDER BY name").fetchall()
            return [ClientPreset(**dict(r)) for r in rows]

    def get_client(self, client_id: Optional[int]) -> Optional[ClientPreset]:
        if client_id is None:
            clients = self.list_clients()
            return clients[0] if clients else None
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM clients WHERE id = ?", (client_id,)).fetchone()
            return ClientPreset(**dict(row)) if row else None

    def save_client(self, client: ClientPreset) -> int:
        with self._connect() as conn:
            if client.id is None:
                cur = conn.execute(
                    """
                    INSERT INTO clients (
                        name, header_name, gstin, address_line1, address_line2,
                        default_form_id, tax_mode
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        client.name,
                        client.header_name,
                        client.gstin,
                        client.address_line1,
                        client.address_line2,
                        client.default_form_id,
                        client.tax_mode,
                    ),
                )
                return int(cur.lastrowid)
            conn.execute(
                """
                UPDATE clients SET
                    name = ?, header_name = ?, gstin = ?, address_line1 = ?,
                    address_line2 = ?, default_form_id = ?, tax_mode = ?
                WHERE id = ?
                """,
                (
                    client.name,
                    client.header_name,
                    client.gstin,
                    client.address_line1,
                    client.address_line2,
                    client.default_form_id,
                    client.tax_mode,
                    client.id,
                ),
            )
            return client.id

    def delete_client(self, client_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM clients WHERE id = ?", (client_id,))

    # --- Vehicles ---
    def list_vehicles(self) -> List[VehiclePreset]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM vehicles ORDER BY vehicle_no").fetchall()
            result = []
            for r in rows:
                d = dict(r)
                d["use_fs_diff"] = bool(d["use_fs_diff"])
                result.append(VehiclePreset(**d))
            return result

    def get_vehicle(self, vehicle_id: int) -> Optional[VehiclePreset]:
        with self._connect() as conn:
            row = conn.execute("SELECT * FROM vehicles WHERE id = ?", (vehicle_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["use_fs_diff"] = bool(d["use_fs_diff"])
            return VehiclePreset(**d)

    def save_vehicle(self, vehicle: VehiclePreset) -> int:
        with self._connect() as conn:
            if vehicle.id is None:
                cur = conn.execute(
                    """
                    INSERT INTO vehicles (
                        vehicle_no, vehicle_type, vehicle_config, location, client_id,
                        monthly_rate, base_days, mileage, fuel_rate, base_fuel_rate,
                        use_fs_diff, extra_hour_rate, default_no_off, default_no_entry,
                        default_parking
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        vehicle.vehicle_no,
                        vehicle.vehicle_type,
                        vehicle.vehicle_config,
                        vehicle.location,
                        vehicle.client_id,
                        vehicle.monthly_rate,
                        vehicle.base_days,
                        vehicle.mileage,
                        vehicle.fuel_rate,
                        vehicle.base_fuel_rate,
                        int(vehicle.use_fs_diff),
                        vehicle.extra_hour_rate,
                        vehicle.default_no_off,
                        vehicle.default_no_entry,
                        vehicle.default_parking,
                    ),
                )
                return int(cur.lastrowid)
            conn.execute(
                """
                UPDATE vehicles SET
                    vehicle_no = ?, vehicle_type = ?, vehicle_config = ?, location = ?,
                    client_id = ?, monthly_rate = ?, base_days = ?, mileage = ?,
                    fuel_rate = ?, base_fuel_rate = ?, use_fs_diff = ?,
                    extra_hour_rate = ?, default_no_off = ?, default_no_entry = ?,
                    default_parking = ?
                WHERE id = ?
                """,
                (
                    vehicle.vehicle_no,
                    vehicle.vehicle_type,
                    vehicle.vehicle_config,
                    vehicle.location,
                    vehicle.client_id,
                    vehicle.monthly_rate,
                    vehicle.base_days,
                    vehicle.mileage,
                    vehicle.fuel_rate,
                    vehicle.base_fuel_rate,
                    int(vehicle.use_fs_diff),
                    vehicle.extra_hour_rate,
                    vehicle.default_no_off,
                    vehicle.default_no_entry,
                    vehicle.default_parking,
                    vehicle.id,
                ),
            )
            return vehicle.id

    def delete_vehicle(self, vehicle_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM vehicles WHERE id = ?", (vehicle_id,))

    # --- Monthly Records ---
    def _row_to_record(self, row: sqlite3.Row) -> MonthlyRecord:
        d = dict(row)
        raw_json = d.pop("summary_rows_json", "[]")
        try:
            parsed = json.loads(raw_json)
            summary_rows = [SummaryRow.from_dict(item) for item in parsed]
        except Exception:
            summary_rows = build_default_month_rows(d["year"], d["month"])
        d["sync_from_summary"] = bool(d["sync_from_summary"])
        d["include_signature"] = bool(d.get("include_signature", 1))
        d["use_fs_diff"] = bool(d["use_fs_diff"])
        return MonthlyRecord(**d, summary_rows=summary_rows)

    def list_records(self, search: str = "") -> List[MonthlyRecord]:
        with self._connect() as conn:
            if search.strip():
                like = f"%{search.strip()}%"
                rows = conn.execute(
                    """
                    SELECT * FROM monthly_records
                    WHERE bill_no LIKE ? OR vehicle_no LIKE ? OR location LIKE ? OR bill_date LIKE ?
                    ORDER BY year DESC, month DESC, id DESC
                    """,
                    (like, like, like, like),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM monthly_records ORDER BY year DESC, month DESC, id DESC"
                ).fetchall()
            return [self._row_to_record(r) for r in rows]

    def get_record(self, record_id: int) -> Optional[MonthlyRecord]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM monthly_records WHERE id = ?", (record_id,)
            ).fetchone()
            return self._row_to_record(row) if row else None

    def find_record(self, vehicle_no: str, year: int, month: int) -> Optional[MonthlyRecord]:
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT * FROM monthly_records
                WHERE vehicle_no = ? AND year = ? AND month = ?
                ORDER BY id DESC LIMIT 1
                """,
                (vehicle_no, year, month),
            ).fetchone()
            return self._row_to_record(row) if row else None

    def save_record(self, record: MonthlyRecord) -> int:
        now_str = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        record.updated_at = now_str
        rows_json = json.dumps([r.to_dict() for r in record.summary_rows])

        with self._connect() as conn:
            if record.id is None:
                cur = conn.execute(
                    """
                    INSERT INTO monthly_records (
                        vehicle_preset_id, client_id, year, month, bill_no, bill_date,
                        location, vehicle_no, vehicle_type, vehicle_config, form_id,
                        sync_from_summary, include_signature, working_days, monthly_rate, base_days,
                        custom_per_day_rate, total_km, mileage, fuel_rate,
                        base_fuel_rate, use_fs_diff, extra_hours, extra_hour_rate,
                        no_off_amount, no_entry_amount, parking_amount,
                        other_label, other_amount, tax_mode, cgst_rate, sgst_rate,
                        igst_rate, total_without_gst, total_with_gst,
                        summary_rows_json, updated_at
                    ) VALUES (
                        ?, ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?,
                        ?, ?, ?, ?, ?,
                        ?, ?, ?, ?,
                        ?, ?, ?, ?,
                        ?, ?, ?,
                        ?, ?, ?, ?, ?,
                        ?, ?, ?,
                        ?, ?
                    )
                    """,
                    (
                        record.vehicle_preset_id,
                        record.client_id,
                        record.year,
                        record.month,
                        record.bill_no,
                        record.bill_date,
                        record.location,
                        record.vehicle_no,
                        record.vehicle_type,
                        record.vehicle_config,
                        record.form_id,
                        int(record.sync_from_summary),
                        int(record.include_signature),
                        record.working_days,
                        record.monthly_rate,
                        record.base_days,
                        record.custom_per_day_rate,
                        record.total_km,
                        record.mileage,
                        record.fuel_rate,
                        record.base_fuel_rate,
                        int(record.use_fs_diff),
                        record.extra_hours,
                        record.extra_hour_rate,
                        record.no_off_amount,
                        record.no_entry_amount,
                        record.parking_amount,
                        record.other_label,
                        record.other_amount,
                        record.tax_mode,
                        record.cgst_rate,
                        record.sgst_rate,
                        record.igst_rate,
                        record.total_without_gst,
                        record.total_with_gst,
                        rows_json,
                        now_str,
                    ),
                )
                record.id = int(cur.lastrowid)
                return record.id

            conn.execute(
                """
                UPDATE monthly_records SET
                    vehicle_preset_id = ?, client_id = ?, year = ?, month = ?,
                    bill_no = ?, bill_date = ?, location = ?, vehicle_no = ?,
                    vehicle_type = ?, vehicle_config = ?, form_id = ?,
                    sync_from_summary = ?, include_signature = ?, working_days = ?, monthly_rate = ?,
                    base_days = ?, custom_per_day_rate = ?, total_km = ?,
                    mileage = ?, fuel_rate = ?, base_fuel_rate = ?, use_fs_diff = ?,
                    extra_hours = ?, extra_hour_rate = ?, no_off_amount = ?,
                    no_entry_amount = ?, parking_amount = ?, other_label = ?,
                    other_amount = ?, tax_mode = ?, cgst_rate = ?, sgst_rate = ?,
                    igst_rate = ?, total_without_gst = ?, total_with_gst = ?,
                    summary_rows_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    record.vehicle_preset_id,
                    record.client_id,
                    record.year,
                    record.month,
                    record.bill_no,
                    record.bill_date,
                    record.location,
                    record.vehicle_no,
                    record.vehicle_type,
                    record.vehicle_config,
                    record.form_id,
                    int(record.sync_from_summary),
                    int(record.include_signature),
                    record.working_days,
                    record.monthly_rate,
                    record.base_days,
                    record.custom_per_day_rate,
                    record.total_km,
                    record.mileage,
                    record.fuel_rate,
                    record.base_fuel_rate,
                    int(record.use_fs_diff),
                    record.extra_hours,
                    record.extra_hour_rate,
                    record.no_off_amount,
                    record.no_entry_amount,
                    record.parking_amount,
                    record.other_label,
                    record.other_amount,
                    record.tax_mode,
                    record.cgst_rate,
                    record.sgst_rate,
                    record.igst_rate,
                    record.total_without_gst,
                    record.total_with_gst,
                    rows_json,
                    now_str,
                    record.id,
                ),
            )
            return record.id

    def delete_record(self, record_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM monthly_records WHERE id = ?", (record_id,))
