import sqlite3
import os
from datetime import datetime

class HistoryDatabase:
    def __init__(self, db_path="data/taskmanager.db"):
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self.db_path = db_path
        self.init_db()

    def get_connection(self):
        return sqlite3.connect(self.db_path)

    def init_db(self):
        with self.get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS system_metrics (
                    timestamp REAL PRIMARY KEY,
                    cpu_pct REAL,
                    ram_pct REAL,
                    ram_used_mb REAL,
                    ram_total_mb REAL,
                    disk_read_mb REAL,
                    disk_write_mb REAL,
                    net_sent_mb REAL,
                    net_recv_mb REAL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp REAL,
                    level TEXT,
                    title TEXT,
                    detail TEXT
                )
            """)
            conn.commit()

    def log_snapshot(self, data: dict):
        try:
            with self.get_connection() as conn:
                conn.execute("""
                    OR REPLACE INTO system_metrics VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    data["t"],
                    data["cpu"],
                    data["ram"],
                    data["ram_used"],
                    data["ram_total"],
                    data["disk"][0],
                    data["disk"][1],
                    data["net"][0],
                    data["net"][1]
                ))
                conn.commit()
        except Exception:
            pass

    def get_history(self, seconds=300):
        cutoff = datetime.now().timestamp() - seconds
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT timestamp, cpu_pct, ram_pct, ram_used_mb, disk_read_mb, disk_write_mb, net_sent_mb, net_recv_mb
                FROM system_metrics WHERE timestamp >= ? ORDER BY timestamp ASC
            """, (cutoff,))
            return cursor.fetchall()
