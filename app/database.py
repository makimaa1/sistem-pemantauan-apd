"""
Operasi SQLite thread-safe dengan mode WAL untuk pencatatan pelanggaran APD,
konfirmasi pihak terlanggar, keputusan & sanksi kantor, serta rekap kepatuhan pekerja.
"""

from datetime import datetime
from pathlib import Path
import sqlite3
from typing import Any, Dict, List, Optional

from app.config import CAPTURES_DIR, DB_PATH

# Pemetaan poin penalti standar K3 berdasarkan tingkat sanksi
SANCTION_POINTS_MAP: Dict[str, int] = {
    "Belum Ditetapkan": 0,
    "Tidak Ada Sanksi": 0,
    "Teguran Lisan": 5,
    "Surat Peringatan 1 (SP-1)": 15,
    "Surat Peringatan 2 (SP-2)": 30,
    "SP-3 / Skorsing": 50,
}

VALID_CONFIRMATION_STATUSES = [
    "Menunggu Konfirmasi",
    "Dikonfirmasi (Mengakui)",
    "Bantahan / Klarifikasi",
    "Dibatalkan Admin",
]

VALID_OFFICE_DECISIONS = [
    "Menunggu Review",
    "Terbukti Melanggar",
    "Bantahan Diterima",
    "Dibatalkan (False Positive)",
]

VALID_PROPOSED_SANCTIONS = [
    "Belum Diusulkan",
    "Teguran Lisan",
    "Surat Peringatan 1 (SP-1)",
    "Surat Peringatan 2 (SP-2)",
    "SP-3 / Skorsing",
    "Usulkan Batal (False Positive)",
]

VALID_SANCTION_LEVELS = list(SANCTION_POINTS_MAP.keys())


def _get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, timeout=10.0)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Menginisialisasi tabel violation_logs dan migrasi kolom konfirmasi & sanksi secara aman."""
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
                confirmed_at TEXT DEFAULT '',
                office_decision TEXT DEFAULT 'Menunggu Review',
                sanction_level TEXT DEFAULT 'Belum Ditetapkan',
                sanction_points INTEGER DEFAULT 0,
                office_notes TEXT DEFAULT '',
                decided_by TEXT DEFAULT '',
                decided_at TEXT DEFAULT '',
                assigned_by TEXT DEFAULT '',
                assigned_at TEXT DEFAULT '',
                proposed_sanction TEXT DEFAULT 'Belum Diusulkan',
                operator_notes TEXT DEFAULT ''
            );
            """
        )

        # Migrasi dinamis bila tabel lama sudah ada sebelumnya
        cursor = conn.execute("PRAGMA table_info(violation_logs);")
        existing_cols = {row["name"] for row in cursor.fetchall()}

        migrations = [
            ("worker_name", "TEXT DEFAULT 'Pekerja Lapangan'"),
            ("confirmation_status", "TEXT DEFAULT 'Menunggu Konfirmasi'"),
            ("clarification", "TEXT DEFAULT ''"),
            ("confirmed_at", "TEXT DEFAULT ''"),
            ("office_decision", "TEXT DEFAULT 'Menunggu Review'"),
            ("sanction_level", "TEXT DEFAULT 'Belum Ditetapkan'"),
            ("sanction_points", "INTEGER DEFAULT 0"),
            ("office_notes", "TEXT DEFAULT ''"),
            ("decided_by", "TEXT DEFAULT ''"),
            ("decided_at", "TEXT DEFAULT ''"),
            ("assigned_by", "TEXT DEFAULT ''"),
            ("assigned_at", "TEXT DEFAULT ''"),
            ("proposed_sanction", "TEXT DEFAULT 'Belum Diusulkan'"),
            ("operator_notes", "TEXT DEFAULT ''"),
        ]
        for col_name, col_def in migrations:
            if col_name not in existing_cols:
                conn.execute(f"ALTER TABLE violation_logs ADD COLUMN {col_name} {col_def};")

        conn.commit()


def _select_columns_sql() -> str:
    return """
        SELECT id, created_at, violation_type, confidence, source_name, image_url,
               COALESCE(NULLIF(TRIM(worker_name), ''), 'Pekerja Lapangan') AS worker_name,
               COALESCE(NULLIF(TRIM(confirmation_status), ''), 'Menunggu Konfirmasi') AS confirmation_status,
               COALESCE(clarification, '') AS clarification,
               COALESCE(confirmed_at, '') AS confirmed_at,
               COALESCE(NULLIF(TRIM(office_decision), ''), 'Menunggu Review') AS office_decision,
               COALESCE(NULLIF(TRIM(sanction_level), ''), 'Belum Ditetapkan') AS sanction_level,
               COALESCE(sanction_points, 0) AS sanction_points,
               COALESCE(office_notes, '') AS office_notes,
               COALESCE(decided_by, '') AS decided_by,
               COALESCE(decided_at, '') AS decided_at,
               COALESCE(assigned_by, '') AS assigned_by,
               COALESCE(assigned_at, '') AS assigned_at,
               COALESCE(NULLIF(TRIM(proposed_sanction), ''), 'Belum Diusulkan') AS proposed_sanction,
               COALESCE(operator_notes, '') AS operator_notes
        FROM violation_logs
    """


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
                worker_name, confirmation_status, clarification, confirmed_at,
                office_decision, sanction_level, sanction_points, office_notes, decided_by, decided_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 'Menunggu Konfirmasi', '', '', 'Menunggu Review', 'Belum Ditetapkan', 0, '', '', '');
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
    limit: int = 100,
    worker_name: Optional[str] = None,
    status: Optional[str] = None,
    office_decision: Optional[str] = None,
    exact_worker: bool = False,
) -> List[Dict[str, Any]]:
    """Mengambil daftar pelanggaran terbaru dengan filter opsional."""
    query = _select_columns_sql() + " WHERE 1=1"
    params: List[Any] = []

    if worker_name:
        if exact_worker:
            query += " AND LOWER(COALESCE(NULLIF(TRIM(worker_name), ''), 'Pekerja Lapangan')) = LOWER(?)"
            params.append(worker_name.strip())
        else:
            query += " AND worker_name LIKE ?"
            params.append(f"%{worker_name}%")
    if status and status != "Semua":
        query += " AND confirmation_status = ?"
        params.append(status)
    if office_decision and office_decision != "Semua":
        query += " AND COALESCE(NULLIF(TRIM(office_decision), ''), 'Menunggu Review') = ?"
        params.append(office_decision)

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
            _select_columns_sql() + " WHERE id = ?;",
            (violation_id,),
        )
        row = cursor.fetchone()
        return dict(row) if row else None


def assign_violation_worker(
    violation_id: int,
    worker_name: str,
    assigned_by: str = "",
    proposed_sanction: str = "Belum Diusulkan",
    operator_notes: str = "",
) -> bool:
    """
    Menugaskan nama pekerja & usulan sanksi oleh Operator CCTV tanpa mengubah konfirmasi pekerja
    dan tanpa mengesahkan keputusan final (Segregation of Duties).
    """
    assigned_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            UPDATE violation_logs
            SET worker_name = ?,
                assigned_by = ?,
                assigned_at = ?,
                proposed_sanction = ?,
                operator_notes = ?
            WHERE id = ?;
            """,
            (
                worker_name.strip(),
                assigned_by.strip(),
                assigned_at,
                proposed_sanction.strip() or "Belum Diusulkan",
                operator_notes.strip(),
                violation_id,
            ),
        )
        conn.commit()
        return cursor.rowcount > 0


def update_violation_confirmation(
    violation_id: int,
    status: str,
    clarification: str = "",
    worker_name: Optional[str] = None,
) -> bool:
    """Memperbarui status konfirmasi dan klarifikasi oleh pihak terlanggar / operator."""
    confirmed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with _get_connection() as conn:
        if status == "Dibatalkan Admin":
            # Jika dibatalkan admin, otomatis tutup review kantor tanpa sanksi
            if worker_name:
                cursor = conn.execute(
                    """
                    UPDATE violation_logs
                    SET confirmation_status = ?,
                        clarification = ?,
                        confirmed_at = ?,
                        worker_name = ?,
                        office_decision = 'Bantahan Diterima',
                        sanction_level = 'Tidak Ada Sanksi',
                        sanction_points = 0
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
                        confirmed_at = ?,
                        office_decision = 'Bantahan Diterima',
                        sanction_level = 'Tidak Ada Sanksi',
                        sanction_points = 0
                    WHERE id = ?;
                    """,
                    (status, clarification, confirmed_at, violation_id),
                )
        elif worker_name:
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


def update_violation_sanction(
    violation_id: int,
    office_decision: str,
    sanction_level: str,
    sanction_points: int,
    office_notes: str,
    decided_by: str,
    worker_name: Optional[str] = None,
) -> bool:
    """Menetapkan keputusan final pihak kantor/pemberi kerja dan sanksi K3."""
    decided_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # Jika bantahan diterima / false positive, pastikan sanksi 0 dan Tidak Ada Sanksi
    if office_decision in ("Bantahan Diterima", "Dibatalkan (False Positive)"):
        sanction_level = "Tidak Ada Sanksi"
        sanction_points = 0
    elif office_decision == "Menunggu Review":
        sanction_level = "Belum Ditetapkan"
        sanction_points = 0
        decided_at = ""

    with _get_connection() as conn:
        if worker_name:
            cursor = conn.execute(
                """
                UPDATE violation_logs
                SET office_decision = ?,
                    sanction_level = ?,
                    sanction_points = ?,
                    office_notes = ?,
                    decided_by = ?,
                    decided_at = ?,
                    worker_name = ?
                WHERE id = ?;
                """,
                (
                    office_decision,
                    sanction_level,
                    int(sanction_points),
                    office_notes,
                    decided_by,
                    decided_at,
                    worker_name,
                    violation_id,
                ),
            )
        else:
            cursor = conn.execute(
                """
                UPDATE violation_logs
                SET office_decision = ?,
                    sanction_level = ?,
                    sanction_points = ?,
                    office_notes = ?,
                    decided_by = ?,
                    decided_at = ?
                WHERE id = ?;
                """,
                (
                    office_decision,
                    sanction_level,
                    int(sanction_points),
                    office_notes,
                    decided_by,
                    decided_at,
                    violation_id,
                ),
            )
        conn.commit()
        return cursor.rowcount > 0


def get_violation_stats() -> Dict[str, int]:
    """
    Menghitung statistik total pelanggaran, tanpa helm, tanpa rompi,
    status konfirmasi, serta keputusan & sanksi kantor.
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
                SUM(CASE WHEN confirmation_status LIKE '%Bantahan%' OR confirmation_status LIKE '%Klarifikasi%' THEN 1 ELSE 0 END) AS dispute_conf,
                SUM(CASE WHEN COALESCE(NULLIF(TRIM(office_decision), ''), 'Menunggu Review') = 'Menunggu Review' THEN 1 ELSE 0 END) AS pending_review,
                SUM(CASE WHEN office_decision = 'Terbukti Melanggar' THEN 1 ELSE 0 END) AS proven_violations,
                SUM(CASE WHEN COALESCE(sanction_points, 0) > 0 THEN 1 ELSE 0 END) AS sanctioned_count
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
                "pending_review": int(row["pending_review"] or 0),
                "proven_violations": int(row["proven_violations"] or 0),
                "sanctioned_count": int(row["sanctioned_count"] or 0),
            }
        return {
            "total": 0,
            "no_helmet": 0,
            "no_vest": 0,
            "pending_conf": 0,
            "confirmed_conf": 0,
            "dispute_conf": 0,
            "pending_review": 0,
            "proven_violations": 0,
            "sanctioned_count": 0,
        }


def get_worker_compliance_summary(registered_workers: List[str]) -> List[Dict[str, Any]]:
    """
    Menghitung rekap kepatuhan, total pelanggaran terbukti, akumulasi poin penalti,
    serta rekomendasi eskalasi sanksi untuk setiap pekerja.
    """
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT
                COALESCE(NULLIF(TRIM(worker_name), ''), 'Pekerja Lapangan') AS worker_name,
                COUNT(*) AS total_incidents,
                SUM(CASE WHEN confirmation_status = 'Menunggu Konfirmasi' OR confirmation_status IS NULL THEN 1 ELSE 0 END) AS pending_confirmation,
                SUM(CASE WHEN office_decision = 'Terbukti Melanggar' THEN 1 ELSE 0 END) AS proven_violations,
                SUM(CASE WHEN office_decision IN ('Bantahan Diterima', 'Dibatalkan (False Positive)') OR confirmation_status = 'Dibatalkan Admin' THEN 1 ELSE 0 END) AS dismissed_count,
                SUM(CASE WHEN office_decision = 'Terbukti Melanggar' THEN COALESCE(sanction_points, 0) ELSE 0 END) AS total_points,
                MAX(CASE WHEN office_decision = 'Terbukti Melanggar' THEN decided_at ELSE '' END) AS last_sanction_at
            FROM violation_logs
            GROUP BY COALESCE(NULLIF(TRIM(worker_name), ''), 'Pekerja Lapangan');
            """
        )
        db_rows = {row["worker_name"]: dict(row) for row in cursor.fetchall()}

    # Gabungkan daftar pekerja terdaftar + pekerja yang muncul di DB
    all_names = list(dict.fromkeys(list(registered_workers) + list(db_rows.keys())))
    results: List[Dict[str, Any]] = []

    for name in all_names:
        row = db_rows.get(name, {})
        total_incidents = int(row.get("total_incidents") or 0)
        pending_conf = int(row.get("pending_confirmation") or 0)
        proven = int(row.get("proven_violations") or 0)
        dismissed = int(row.get("dismissed_count") or 0)
        points = int(row.get("total_points") or 0)
        last_sanction_at = row.get("last_sanction_at") or ""

        # Rekomendasi eskalasi sanksi otomatis berbasis jumlah pelanggaran terbukti / poin
        if proven == 0 and points == 0:
            recommended = "Aman / Patuh"
            compliance_status = "Patuh"
        elif proven == 1 and points < 15:
            recommended = "Teguran Lisan"
            compliance_status = "Pembinaan"
        elif proven == 2 or (15 <= points < 30):
            recommended = "Surat Peringatan 1 (SP-1)"
            compliance_status = "Peringatan"
        elif proven == 3 or (30 <= points < 50):
            recommended = "Surat Peringatan 2 (SP-2)"
            compliance_status = "Peringatan Keras"
        else:
            recommended = "SP-3 / Skorsing"
            compliance_status = "Kritis"

        results.append({
            "worker_name": name,
            "total_incidents": total_incidents,
            "pending_confirmation": pending_conf,
            "proven_violations": proven,
            "dismissed_count": dismissed,
            "total_points": points,
            "last_sanction_at": last_sanction_at,
            "recommended_sanction": recommended,
            "compliance_status": compliance_status,
        })

    # Urutkan dari poin tertinggi -> pelanggaran terbukti terbanyak -> nama
    results.sort(key=lambda x: (-x["total_points"], -x["proven_violations"], -x["total_incidents"], x["worker_name"]))
    return results


def get_all_violations_for_export() -> List[Dict[str, Any]]:
    """Mengambil seluruh data pelanggaran untuk keperluan ekspor laporan Excel/CSV."""
    with _get_connection() as conn:
        cursor = conn.execute(
            """
            SELECT id, created_at, violation_type, confidence, source_name,
                   COALESCE(NULLIF(TRIM(worker_name), ''), 'Pekerja Lapangan') AS worker_name,
                   COALESCE(NULLIF(TRIM(confirmation_status), ''), 'Menunggu Konfirmasi') AS confirmation_status,
                   COALESCE(NULLIF(TRIM(clarification), ''), '-') AS clarification,
                   COALESCE(NULLIF(TRIM(confirmed_at), ''), '-') AS confirmed_at,
                   COALESCE(NULLIF(TRIM(office_decision), ''), 'Menunggu Review') AS office_decision,
                   COALESCE(NULLIF(TRIM(sanction_level), ''), 'Belum Ditetapkan') AS sanction_level,
                   COALESCE(sanction_points, 0) AS sanction_points,
                   COALESCE(NULLIF(TRIM(office_notes), ''), '-') AS office_notes,
                   COALESCE(NULLIF(TRIM(decided_by), ''), '-') AS decided_by,
                   COALESCE(NULLIF(TRIM(decided_at), ''), '-') AS decided_at,
                   COALESCE(NULLIF(TRIM(assigned_by), ''), '-') AS assigned_by,
                   COALESCE(NULLIF(TRIM(assigned_at), ''), '-') AS assigned_at,
                   COALESCE(NULLIF(TRIM(proposed_sanction), ''), 'Belum Diusulkan') AS proposed_sanction,
                   COALESCE(NULLIF(TRIM(operator_notes), ''), '-') AS operator_notes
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

    if CAPTURES_DIR.exists():
        for file in CAPTURES_DIR.glob("*.jpg"):
            try:
                file.unlink(missing_ok=True)
            except OSError:
                pass

    return {"status": "cleared"}
