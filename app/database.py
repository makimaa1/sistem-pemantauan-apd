"""
Operasi SQLite thread-safe dengan mode WAL untuk pencatatan pelanggaran APD
dan sistem konfirmasi insiden oleh pihak terlanggar.
"""

from datetime import datetime
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional

from app.config import CAPTURES_DIR, DB_PATH


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Menginisialisasi tabel violation_logs dan migrasi kolom konfirmasi secara aman."""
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
                image_url TEXT NOT NULL,
                worker_name TEXT DEFAULT 'Pekerja Lapangan',
                confirmation_status TEXT DEFAULT 'Menunggu Konfirmasi',
                clarification TEXT DEFAULT '',
                confirmed_at TEXT DEFAULT ''
            );
            """
        )

        # Migrasi dinamis bila tabel lama sudah ada sebelumnya
        cursor = conn.execute("PRAGMA table_info(violation_logs);")
        existing_cols = {row["name"] for row in cursor.fetchall()}

        if "worker_name" not in existing_cols:
            conn.execute("ALTER TABLE violation_logs ADD COLUMN worker_name TEXT DEFAULT 'Pekerja Lapangan';")
        if "confirmation_status" not in existing_cols:
            conn.execute("ALTER TABLE violation_logs ADD COLUMN confirmation_status TEXT DEFAULT 'Menunggu Konfirmasi';")
        if "clarification" not in existing_cols:
            conn.execute("ALTER TABLE violation_logs ADD COLUMN clarification TEXT DEFAULT '';")
        if "confirmed_at" not in existing_cols:
            conn.execute("ALTER TABLE violation_logs ADD COLUMN confirmed_at TEXT DEFAULT '';")

        conn.commit()


def insert_violation(
    violation_type: str,
    confidence: float,
    source_name: str,
    image_url: str,
    worker_name: str = "Pekerja Lapangan",
) -> int:
    """Menyimpan catatan pelanggaran baru ke database."""
    clean_image_url = str(Path(image_url).as_posix())
    if not clean_image_url.startswith("/"):
        clean_image_url = f"/{clean_image_url}"

    created_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO violation_logs (
                created_at, violation_type, confidence, source_name, image_url,
                worker_name, confirmation_status, clarification, confirmed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'Menunggu Konfirmasi', '', '');
            """,
            (
                created_at,
                violation_type,
                round(float(confidence), 2),
                source_name,
                clean_image_url,
                worker_name,
            ),
        )
        conn.commit()
        return cursor.lastrowid or 0


def get_recent_violations(
    limit: int = 50,
    worker_name: Optional[str] = None,
    status: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Mengambil daftar pelanggaran terbaru dengan filter opsional."""
    query = """
        SELECT id, created_at, violation_type, confidence, source_name, image_url,
               COALESCE(worker_name, 'Pekerja Lapangan') AS worker_name,
               COALESCE(confirmation_status, 'Menunggu Konfirmasi') AS confirmation_status,
               COALESCE(clarification, '') AS clarification,
               COALESCE(confirmed_at, '') AS confirmed_at
        FROM violation_logs
        WHERE 1=1
    """
    params: List[Any] = []

    if worker_name:
        query += " AND worker_name LIKE ?"
        params.append(f"%{worker_name}%")
    if status and status != "Semua":
        query += " AND confirmation_status = ?"
        params.append(status)

    query += " ORDER BY id DESC LIMIT ?;"
    params.append(limit)

    with _get_connection() as conn:
        cursor = conn.execute(query, tuple(params))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def get_violation_by_id(violation_id: int) -> Optional[Dict[str, Any]]:
    """Mengambil 1 detail insiden pelanggaran berdasarkan ID."""
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT id, created_at, violation_type, confidence, source_name, image_url,
                   COALESCE(worker_name, 'Pekerja Lapangan') AS worker_name,
                   COALESCE(confirmation_status, 'Menunggu Konfirmasi') AS confirmation_status,
                   COALESCE(clarification, '') AS clarification,
                   COALESCE(confirmed_at, '') AS confirmed_at
            FROM violation_logs
            WHERE id = ?;
            """,
            (violation_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None


def update_violation_confirmation(
    violation_id: int,
    status: str,
    clarification: str = "",
    worker_name: Optional[str] = None,
) -> bool:
    """Memperbarui status konfirmasi dan klarifikasi oleh pihak terlanggar / operator."""
    confirmed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        if worker_name:
            cursor = conn.execute(
                """
                UPDATE violation_logs
                SET confirmation_status = ?,
                    clarification = ?,
                    confirmed_at = ?,
                    worker_name = ?
                WHERE id = ?;
                """,
                (status, clarification, confirmed_at, worker_name, violation_id),
            )
        else:
            cursor = conn.execute(
                """
                UPDATE violation_logs
                SET confirmation_status = ?,
                    clarification = ?,
                    confirmed_at = ?
                WHERE id = ?;
                """,
                (status, clarification, confirmed_at, violation_id),
            )
        conn.commit()
        return cursor.rowcount > 0


def get_violation_stats() -> Dict[str, int]:
    """
    Menghitung statistik total pelanggaran, tanpa helm, tanpa rompi,
    serta total status konfirmasi.
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                SUM(CASE WHEN violation_type LIKE '%Helm%' THEN 1 ELSE 0 END) AS no_helmet,
                SUM(CASE WHEN violation_type LIKE '%Rompi%' THEN 1 ELSE 0 END) AS no_vest,
                SUM(CASE WHEN confirmation_status = 'Menunggu Konfirmasi' OR confirmation_status IS NULL THEN 1 ELSE 0 END) AS pending_conf,
                SUM(CASE WHEN confirmation_status LIKE '%Mengakui%' OR confirmation_status = 'Dikonfirmasi (Valid)' THEN 1 ELSE 0 END) AS confirmed_conf,
                SUM(CASE WHEN confirmation_status LIKE '%Bantahan%' OR confirmation_status LIKE '%Klarifikasi%' THEN 1 ELSE 0 END) AS dispute_conf
            FROM violation_logs;
            """
        )
        row = cursor.fetchone()
        if row:
            return {
                "total": int(row["total"] or 0),
                "no_helmet": int(row["no_helmet"] or 0),
                "no_vest": int(row["no_vest"] or 0),
                "pending_conf": int(row["pending_conf"] or 0),
                "confirmed_conf": int(row["confirmed_conf"] or 0),
                "dispute_conf": int(row["dispute_conf"] or 0),
            }
        return {
            "total": 0,
            "no_helmet": 0,
            "no_vest": 0,
            "pending_conf": 0,
            "confirmed_conf": 0,
            "dispute_conf": 0,
        }


def get_all_violations_for_export() -> List[Dict[str, Any]]:
    """Mengambil seluruh data pelanggaran untuk keperluan ekspor laporan Excel/CSV."""
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT id, created_at, violation_type, confidence, source_name,
                   COALESCE(worker_name, 'Pekerja Lapangan') AS worker_name,
                   COALESCE(confirmation_status, 'Menunggu Konfirmasi') AS confirmation_status,
                   COALESCE(clarification, '-') AS clarification,
                   COALESCE(confirmed_at, '-') AS confirmed_at
            FROM violation_logs
            ORDER BY id ASC;
            """
        )
        rows = cursor.fetchall()
        return [dict(row) for row in rows]


def delete_violation_by_id(violation_id: int) -> bool:
    """Menghapus 1 catatan pelanggaran berdasarkan ID beserta file bukti fotonya."""
    violation = get_violation_by_id(violation_id)
    if not violation:
        return False

    image_url = violation.get("image_url", "")
    with _get_connection() as conn:
        cursor = conn.execute("DELETE FROM violation_logs WHERE id = ?;", (violation_id,))
        conn.commit()
        deleted = cursor.rowcount > 0

    # Hapus file gambar jika ada
    if deleted and image_url:
        filename = Path(image_url).name
        target_file = CAPTURES_DIR / filename
        try:
            target_file.unlink(missing_ok=True)
        except OSError:
            pass

    return deleted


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

