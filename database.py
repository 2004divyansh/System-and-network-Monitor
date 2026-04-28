"""
database.py – SQLite persistence for monitoring data & alerts
"""

import sqlite3
import pandas as pd
from datetime import datetime, timedelta
from pathlib import Path

DB_PATH = Path(__file__).parent / "mis_monitoring.db"


class DatabaseManager:
    def __init__(self):
        self._init_db()

    # ─────────────────────────────────────────
    # Schema
    # ─────────────────────────────────────────
    def _init_db(self):
        with self._conn() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS system_logs (
                    id               INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp        TEXT,
                    cpu_pct          REAL,
                    cpu_cores        INTEGER,
                    cpu_freq_mhz     REAL,
                    ram_pct          REAL,
                    ram_total_gb     REAL,
                    ram_used_gb      REAL,
                    ram_free_gb      REAL,
                    disk_pct         REAL,
                    disk_total_gb    REAL,
                    disk_used_gb     REAL,
                    disk_free_gb     REAL,
                    net_upload_mb    REAL,
                    net_download_mb  REAL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    level     TEXT,
                    message   TEXT
                )
            """)

    def _conn(self):
        return sqlite3.connect(DB_PATH, check_same_thread=False)

    # ─────────────────────────────────────────
    # Write
    # ─────────────────────────────────────────
    def log(self, data: dict):
        cols = [
            "timestamp", "cpu_pct", "cpu_cores", "cpu_freq_mhz",
            "ram_pct", "ram_total_gb", "ram_used_gb", "ram_free_gb",
            "disk_pct", "disk_total_gb", "disk_used_gb", "disk_free_gb",
            "net_upload_mb", "net_download_mb",
        ]
        values = [data.get(c) for c in cols]
        placeholders = ",".join(["?"] * len(cols))
        sql = f"INSERT INTO system_logs ({','.join(cols)}) VALUES ({placeholders})"
        with self._conn() as conn:
            conn.execute(sql, values)

    def log_alert(self, level: str, message: str):
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._conn() as conn:
            conn.execute(
                "INSERT INTO alerts (timestamp, level, message) VALUES (?,?,?)",
                (ts, level, message),
            )

    # ─────────────────────────────────────────
    # Read
    # ─────────────────────────────────────────
    def get_recent(self, n: int = 60) -> pd.DataFrame:
        sql = f"SELECT * FROM system_logs ORDER BY id DESC LIMIT {n}"
        with self._conn() as conn:
            df = pd.read_sql_query(sql, conn)
        return df.sort_values("timestamp").reset_index(drop=True)

    def get_last_hours(self, hours: int = 24) -> pd.DataFrame:
        since = (datetime.now() - timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")
        sql = "SELECT * FROM system_logs WHERE timestamp >= ? ORDER BY timestamp"
        with self._conn() as conn:
            df = pd.read_sql_query(sql, conn, params=(since,))
        return df

    def get_alerts(self, n: int = 100) -> pd.DataFrame:
        sql = f"SELECT timestamp, level, message FROM alerts ORDER BY id DESC LIMIT {n}"
        with self._conn() as conn:
            df = pd.read_sql_query(sql, conn)
        return df

    def row_count(self) -> int:
        with self._conn() as conn:
            return conn.execute("SELECT COUNT(*) FROM system_logs").fetchone()[0]

    # ─────────────────────────────────────────
    # Maintenance
    # ─────────────────────────────────────────
    def prune(self, keep_hours: int = 24):
        cutoff = (datetime.now() - timedelta(hours=keep_hours)).strftime("%Y-%m-%d %H:%M:%S")
        with self._conn() as conn:
            conn.execute("DELETE FROM system_logs WHERE timestamp < ?", (cutoff,))
            conn.execute("DELETE FROM alerts     WHERE timestamp < ?", (cutoff,))
