"""
Operasi SQLite thread-safe dengan mode WAL untuk pencatatan pelanggaran APD.
"""

from datetime import datetime
from pathlib import Path
import sqlite3
from typing import Any, Dict, List

from app.config import CAPTURES_DIR, DB_PATH


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Menginisialisasi tabel violation_logs dan mengaktifkan WAL mode."""
    with _get_connection() as conn:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS violation_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                violation_type TEXT NOT NULL,
                confidence REAL NOT NULL,
                source_name TEXT NOT NULL,
                image_url TEXT NOT NULL
            );
            """
        )
        conn.commit()


def insert_violation(
    violation_type: str,
    confidence: float,
    source_name: str,
    image_url: str
) -> int:
    """Menyimpan catatan pelanggaran baru ke database."""
    # Pastikan format path URL menggunakan slash maju (forward-slash)
    clean_image_url = str(Path(image_url).as_posix())
    if not clean_image_url.startswith("/"):
        clean_image_url = f"/{clean_image_url}"

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO violation_logs (created_at, violation_type, confidence, source_name, image_url)
            VALUES (?, ?, ?, ?, ?);
            """,
            (created_at, violation_type, round(float(confidence), 2), source_name, clean_image_url),
        )
        conn.commit()
        return cursor.lastrowid or 0


def get_recent_violations(limit: int = 50) -> List[Dict[str, Any]]:
    """Mengambil daftar pelanggaran terbaru terurut dari yang paling akhir."""
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT id, created_at, violation_type, confidence, source_name, image_url
            FROM violation_logs
            ORDER BY id DESC
            LIMIT ?;
            """,
            (limit,),
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_violation_stats() -> Dict[str, int]:
    """
    Menghitung statistik total pelanggaran, tanpa helm, dan tanpa rompi.
    Catatan: 'Tanpa Helm & Rompi' menambah total +1, no_helmet +1, dan no_vest +1.
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN violation_type LIKE '%Helm%' THEN 1 ELSE 0 END) AS no_helmet,
                SUM(CASE WHEN violation_type LIKE '%Rompi%' THEN 1 ELSE 0 END) AS no_vest
            FROM violation_logs;
            """
        )
        row = cursor.fetchone()
        if row:
            return {
                "total": int(row["total"] or 0),
                "no_helmet": int(row["no_helmet"] or 0),
                "no_vest": int(row["no_vest"] or 0),
            }
        return {"total": 0, "no_helmet": 0, "no_vest": 0}


def clear_all_violations() -> Dict[str, str]:
    """Menghapus seluruh baris riwayat di SQLite dan menghapus file tangkapan layar."""
    with _get_connection() as conn:
        conn.execute("DELETE FROM violation_logs;")
        conn.commit()

    # Bersihkan file .jpg di static/captures
    if CAPTURES_DIR.exists():
        for file in CAPTURES_DIR.glob("*.jpg"):
            try:
                file.unlink(missing_ok=True)
            except OSError:
                pass

    return {"status": "cleared"}

