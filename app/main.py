"""
Aplikasi Utama FastAPI untuk Sistem Pemantauan Kepatuhan APD.
Menyediakan route MJPEG streaming, REST API kontrol berbasis RBAC,
alur konfirmasi pekerja, keputusan & sanksi pihak kantor, rekap kepatuhan pekerja,
surat berita acara siap cetak, dan ekspor laporan CSV kompatibel Excel.
"""

import asyncio
from contextlib import asynccontextmanager
import csv
from datetime import datetime
import io
from pathlib import Path
import secrets
import shutil
from typing import Any, Dict, List, Optional

from fastapi import Depends, FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.config import STATIC_DIR, TEMPLATES_DIR, UPLOADS_DIR
from app.database import (
    SANCTION_POINTS_MAP,
    VALID_CONFIRMATION_STATUSES,
    VALID_OFFICE_DECISIONS,
    VALID_PROPOSED_SANCTIONS,
    VALID_SANCTION_LEVELS,
    assign_violation_worker,
    clear_all_violations,
    delete_violation_by_id,
    get_all_violations_for_export,
    get_recent_violations,
    get_violation_by_id,
    get_worker_compliance_summary,
    init_db,
    update_violation_confirmation,
    update_violation_sanction,
)
from app.detector import VideoStreamManager

# Inisialisasi Single Instance Video Stream Manager & Shutdown Signal
stream_manager = VideoStreamManager()
server_shutdown_event = asyncio.Event()

# Database pengguna statis untuk demonstrasi 3 role Segregation of Duties (Kata sandi: 123)
USERS_DB: Dict[str, Dict[str, str]] = {
    "operator": {"password": "123", "role": "operator", "name": "Operator CCTV K3"},
    "manager": {"password": "123", "role": "manager", "name": "Manajer K3 (Validator)"},
    "admin": {"password": "123", "role": "operator", "name": "Operator CCTV K3"},
    "staff": {"password": "123", "role": "staff", "name": "Staff Lapangan"},
    "agung": {"password": "123", "role": "staff", "name": "Sofyan Agung"},
    "abid": {"password": "123", "role": "staff", "name": "Abid"},
    "jeremy": {"password": "123", "role": "staff", "name": "Jeremy"},
}

REGISTERED_STAFF_NAMES: List[str] = [
    u["name"] for u in USERS_DB.values() if u["role"] == "staff"
]

# Penyimpanan sesi token in-memory (offline-safe)
ACTIVE_SESSIONS: Dict[str, Dict[str, str]] = {}


class LoginRequest(BaseModel):
    username: str
    password: str


class AssignWorkerRequest(BaseModel):
    worker_name: str
    proposed_sanction: str = "Belum Diusulkan"
    operator_notes: str = ""


class ConfirmationRequest(BaseModel):
    status: str
    clarification: str = ""
    worker_name: Optional[str] = None


class SanctionRequest(BaseModel):
    office_decision: str
    sanction_level: str = "Belum Ditetapkan"
    sanction_points: Optional[int] = None
    office_notes: str = ""
    worker_name: Optional[str] = None


def require_user(request: Request) -> Dict[str, str]:
    """Memvalidasi token sesi dari header X-Auth-Token atau query ?token= (untuk tab cetak/ekspor)."""
    token = (request.headers.get("X-Auth-Token") or request.query_params.get("token") or "").strip()
    user = ACTIVE_SESSIONS.get(token)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Sesi tidak valid atau telah berakhir. Silakan masuk kembali.",
        )
    return user


def require_operator(user: Dict[str, str] = Depends(require_user)) -> Dict[str, str]:
    """Khusus Operator CCTV K3: kontrol kamera, identifikasi pekerja & usulan sanksi."""
    if user.get("role") != "operator":
        raise HTTPException(
            status_code=403,
            detail="Akses ditolak. Fitur ini hanya tersedia untuk Operator CCTV K3.",
        )
    return user


def require_manager(user: Dict[str, str] = Depends(require_user)) -> Dict[str, str]:
    """Khusus Atasan / Manajer K3 (Validator Pihak Ketiga): pengesahan sanksi final & audit log."""
    if user.get("role") != "manager":
        raise HTTPException(
            status_code=403,
            detail="Akses ditolak. Pengesahan sanksi & tata kelola log khusus untuk Manajer K3 (Validator).",
        )
    return user


def require_staff(user: Dict[str, str] = Depends(require_user)) -> Dict[str, str]:
    """Khusus Pekerja Lapangan (Terlapor): konfirmasi & klarifikasi atas insiden miliknya."""
    if user.get("role") != "staff":
        raise HTTPException(
            status_code=403,
            detail="Akses ditolak. Hanya Pekerja Lapangan (terlapor) yang dapat mengisi konfirmasi & klarifikasi.",
        )
    return user


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Inisialisasi Database SQLite WAL & Migrasi
    server_shutdown_event.clear()
    init_db()
    try:
        yield
    finally:
        # Shutdown: Lepas generator MJPEG dan hentikan background video thread
        server_shutdown_event.set()
        stream_manager.stop()


app = FastAPI(title="Sistem Pemantauan Kepatuhan APD", lifespan=lifespan)

# Static Files dan Template
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
templates = Jinja2Templates(directory=str(TEMPLATES_DIR))


@app.get("/", response_class=HTMLResponse)
async def index_page(request: Request):
    """Menampilkan antarmuka ruang kontrol utama."""
    return templates.TemplateResponse(request=request, name="index.html")


@app.get("/api/violations/{violation_id}/print", response_class=HTMLResponse)
async def print_violation_report(
    request: Request,
    violation_id: int,
    user: Dict[str, str] = Depends(require_user),
):
    """Menghasilkan halaman Berita Acara & Surat Sanksi K3 siap cetak (dengan isolasi privasi Staff)."""
    item = get_violation_by_id(violation_id)
    if not item:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")

    if user.get("role") == "staff":
        worker_name = (item.get("worker_name") or "").strip()
        user_name = (user.get("name") or "").strip()
        unassigned_names = {"", "Pekerja Lapangan", "Staff Lapangan"}
        if worker_name not in unassigned_names and worker_name.lower() != user_name.lower():
            raise HTTPException(
                status_code=403,
                detail="Akses ditolak. Berita Acara & Surat Peringatan ini bersifat rahasia milik pekerja lain.",
            )

    reg_code = f"K3-APD-{str(item['id']).zfill(4)}"
    accuracy_pct = int(round(float(item.get("confidence", 0)) * 100))
    printed_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    return templates.TemplateResponse(
        request=request,
        name="print_report.html",
        context={
            "item": item,
            "reg_code": reg_code,
            "accuracy_pct": accuracy_pct,
            "printed_at": printed_at,
        },
    )


@app.get("/video_feed")
async def video_feed(request: Request):
    """Stream MJPEG non-blocking dari VideoStreamManager dengan penanganan disconnect rapi."""
    async def frame_generator():
        while not server_shutdown_event.is_set():
            if await request.is_disconnected():
                break

            frame_bytes = stream_manager.get_jpeg_frame()
            yield (
                b"--frame\r\n"
                b"Content-Type: image/jpeg\r\n\r\n" + frame_bytes + b"\r\n"
            )
            try:
                await asyncio.sleep(0.03)
            except (asyncio.CancelledError, GeneratorExit):
                break

    return StreamingResponse(
        frame_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


# Daftar label & prioritas video sampel terkalibrasi (berdasarkan hasil benchmark akurasi best.pt)
CURATED_SAMPLE_META: Dict[str, Dict[str, Any]] = {
    "sample_konstruksi.mp4": {
        "priority": 1,
        "label": "Rekomendasi: Simulasi Pelanggaran Helm & Rompi",
    },
    "sample_proyek_resmi.mp4": {
        "priority": 2,
        "label": "Akurasi 77%: Proyek & Pelanggaran Rompi",
    },
    "sample_ppe_walkway.mp4": {
        "priority": 3,
        "label": "Akurasi 76%: Pekerja Patuh APD Lengkap",
    },
    "_Construction Site Safety Rules & Proper APD (PPE) Compliance _ K3 Konstruksi.mp4": {
        "priority": 4,
        "label": "Akurasi 75%: K3 Konstruksi Patuh APD",
    },
    "sample_patroli_apd.mp4": {
        "priority": 5,
        "label": "Akurasi 75%: Patroli Area Patuh APD",
    },
}

# Video dengan akurasi rendah/codec bermasalah disembunyikan dari preset default
HIDDEN_LOW_ACCURACY_SAMPLES = {
    "Mining Safety Series Part #1 _ Safety First di Area Tambang ! _ Wajib Pakai Alat Pelindung Diri !.mp4",
    "sample_inspeksi_lapangan.mp4",
}


@app.get("/api/stream/samples")
async def list_sample_videos():
    """Mengembalikan daftar video sampel akurat terurut prioritas dari static/uploads."""
    files = []
    if UPLOADS_DIR.exists():
        for p in UPLOADS_DIR.iterdir():
            if p.is_file() and p.suffix.lower() in [".mp4", ".avi", ".mov"]:
                if p.name in HIDDEN_LOW_ACCURACY_SAMPLES:
                    continue
                meta = CURATED_SAMPLE_META.get(p.name, {})
                files.append({
                    "filename": p.name,
                    "label": meta.get("label", p.name),
                    "priority": meta.get("priority", 50),
                    "size_mb": round(p.stat().st_size / (1024 * 1024), 2),
                })
    files.sort(key=lambda x: (x["priority"], x["filename"].lower()))
    return {"items": files}


@app.post("/api/stream/upload")
async def upload_video(
    file: UploadFile = File(...),
    _operator: Dict[str, str] = Depends(require_operator),
):
    """Menerima file video MP4/AVI/MOV dan langsung memulai stream (Khusus Admin)."""
    raw_name = file.filename or "uploaded_video.mp4"
    filename = Path(raw_name).name  # Mencegah path traversal atau prefix fakepath
    ext = Path(filename).suffix.lower()

    if ext not in [".mp4", ".avi", ".mov"]:
        raise HTTPException(
            status_code=400,
            detail="Format file tidak didukung. Gunakan format MP4, AVI, atau MOV.",
        )

    # Hentikan stream aktif dulu agar file dengan nama sama tidak ter-lock di Windows
    stream_manager.stop()

    target_path = UPLOADS_DIR / filename
    try:
        with open(target_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    except OSError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Gagal menyimpan file video: {exc}",
        )

    success = stream_manager.start_stream(target_path, filename)
    if not success:
        try:
            target_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise HTTPException(
            status_code=400,
            detail="File yang diunggah bukan video yang valid atau tidak memiliki track video (misal: file audio atau file rusak).",
        )

    return {"status": "ok", "source": filename, "active": True}


@app.post("/api/stream/sample")
async def start_sample_video(
    filename: Optional[str] = None,
    _operator: Dict[str, str] = Depends(require_operator),
):
    """Memulai streaming menggunakan video sampel dari folder static/uploads (Khusus Operator CCTV)."""
    if filename:
        safe_name = Path(filename).name
        sample_path = UPLOADS_DIR / safe_name
    else:
        sample_path = UPLOADS_DIR / "sample_konstruksi.mp4"
        if not sample_path.exists():
            # Fallback ke video .mp4 pertama yang tersedia
            candidates = sorted(UPLOADS_DIR.glob("*.mp4"))
            if candidates:
                sample_path = candidates[0]

    if not sample_path.exists() or not sample_path.is_file():
        raise HTTPException(status_code=404, detail="File video sampel tidak ditemukan.")

    success = stream_manager.start_stream(sample_path, sample_path.name)
    if not success:
        raise HTTPException(status_code=500, detail="Gagal memulai video sampel.")
    return {"status": "ok", "source": sample_path.name, "active": True}


@app.post("/api/stream/webcam")
async def start_webcam(_operator: Dict[str, str] = Depends(require_operator)):
    """Membuka kamera lokal indeks 0 (Khusus Operator CCTV)."""
    success = stream_manager.start_stream(0, "Webcam Lokal")
    if not success:
        raise HTTPException(
            status_code=400,
            detail="Kamera lokal tidak terdeteksi atau sedang dipakai aplikasi lain.",
        )
    return {"status": "ok", "source": "Webcam Lokal", "active": True}


@app.post("/api/stream/stop")
async def stop_stream(_operator: Dict[str, str] = Depends(require_operator)):
    """Menghentikan streaming aktif dan melepaskan resource (Khusus Operator CCTV)."""
    stream_manager.stop()
    return {"status": "ok", "active": False}


@app.get("/api/status")
async def get_status():
    """Mengembalikan status operasional dan ringkasan metrik statistik real-time."""
    return stream_manager.get_status()


@app.get("/api/logs")
async def get_logs(
    limit: int = 100,
    worker_name: Optional[str] = None,
    status: Optional[str] = None,
    office_decision: Optional[str] = None,
    user: Dict[str, str] = Depends(require_user),
):
    """Mengembalikan riwayat pelanggaran terbaru dengan isolasi privasi ketat untuk role Staff."""
    effective_worker = worker_name
    if user.get("role") == "staff":
        user_name = (user.get("name") or "").strip()
        # Staff hanya boleh melihat insiden miliknya sendiri atau yang belum diidentifikasi (untuk klaim)
        if effective_worker and effective_worker.strip() == "Pekerja Lapangan":
            effective_worker = "Pekerja Lapangan"
        else:
            effective_worker = user_name

    items = get_recent_violations(
        limit=limit,
        worker_name=effective_worker,
        status=status,
        office_decision=office_decision,
        exact_worker=(user.get("role") == "staff"),
    )
    return {"items": items}


@app.get("/api/workers/summary")
async def get_workers_summary(user: Dict[str, str] = Depends(require_user)):
    """Mengembalikan rekap kepatuhan & poin penalti (Staff hanya melihat rekap pribadinya)."""
    items = get_worker_compliance_summary(REGISTERED_STAFF_NAMES)
    if user.get("role") == "staff":
        user_name = (user.get("name") or "").strip().lower()
        items = [i for i in items if (i.get("worker_name") or "").strip().lower() == user_name]
    return {"items": items, "sanction_points_map": SANCTION_POINTS_MAP}


@app.post("/api/violations/{violation_id}/assign")
async def assign_worker_to_violation(
    violation_id: int,
    payload: AssignWorkerRequest,
    operator: Dict[str, str] = Depends(require_operator),
):
    """
    Tahap 1 (Operator CCTV): Mengidentifikasi nama pekerja & mengajukan usulan sanksi
    tanpa memalsukan konfirmasi pekerja dan tanpa mengesahkan SP final.
    """
    target_name = payload.worker_name.strip()
    if not target_name:
        raise HTTPException(status_code=400, detail="Nama pekerja tidak boleh kosong.")

    proposed = (payload.proposed_sanction or "Belum Diusulkan").strip()
    if proposed not in VALID_PROPOSED_SANCTIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Usulan sanksi tidak valid. Pilihan: {', '.join(VALID_PROPOSED_SANCTIONS)}",
        )

    existing = get_violation_by_id(violation_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")

    existing_decision = (existing.get("office_decision") or "Menunggu Review").strip()
    if existing_decision != "Menunggu Review":
        raise HTTPException(
            status_code=403,
            detail="Berita acara ini sudah disahkan oleh Manajer K3 sehingga tidak dapat diubah lagi oleh Operator.",
        )

    existing_worker = (existing.get("worker_name") or "").strip()
    existing_conf = (existing.get("confirmation_status") or "Menunggu Konfirmasi").strip()
    unassigned_names = {"", "Pekerja Lapangan", "Staff Lapangan"}
    if (
        existing_conf != "Menunggu Konfirmasi"
        and existing_worker not in unassigned_names
        and existing_worker.lower() != target_name.lower()
    ):
        raise HTTPException(
            status_code=403,
            detail=f"Pekerja ({existing_worker}) sudah mengirim konfirmasi. Nama terlapor tidak dapat diganti oleh Operator demi integritas bukti.",
        )

    success = assign_violation_worker(
        violation_id=violation_id,
        worker_name=target_name,
        assigned_by=operator.get("name", "Operator CCTV K3"),
        proposed_sanction=proposed,
        operator_notes=payload.operator_notes.strip(),
    )
    if not success:
        raise HTTPException(status_code=500, detail="Gagal menyimpan laporan & penugasan pekerja.")

    updated = get_violation_by_id(violation_id)
    return {"status": "ok", "item": updated}


@app.post("/api/violations/{violation_id}/confirm")
async def confirm_violation(
    violation_id: int,
    payload: ConfirmationRequest,
    user: Dict[str, str] = Depends(require_staff),
):
    """
    Tahap 2 (Pekerja Lapangan / Terlapor): Mengisi konfirmasi & klarifikasi atas insiden miliknya.
    Operator dan Manajer tidak diizinkan mengubah pernyataan pekerja (Segregation of Duties).
    """
    staff_allowed = ["Dikonfirmasi (Mengakui)", "Bantahan / Klarifikasi"]
    if payload.status not in staff_allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Pekerja hanya dapat memilih status: {', '.join(staff_allowed)}",
        )

    existing = get_violation_by_id(violation_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")

    user_name = user.get("name", "")
    existing_worker = (existing.get("worker_name") or "").strip()
    existing_decision = (existing.get("office_decision") or "Menunggu Review").strip()

    # Tidak boleh mengubah konfirmasi jika Manajer K3 sudah mengeluarkan putusan final
    if existing_decision != "Menunggu Review":
        raise HTTPException(
            status_code=403,
            detail="Berita acara ini sudah disahkan final oleh Manajer K3 sehingga konfirmasi tidak dapat diubah lagi.",
        )

    # Pekerja hanya boleh mengonfirmasi insiden miliknya atau yang belum di-assign
    unassigned_names = {"", "Pekerja Lapangan", "Staff Lapangan"}
    if existing_worker not in unassigned_names and existing_worker.lower() != user_name.lower():
        raise HTTPException(
            status_code=403,
            detail=f"Insiden ini ditujukan untuk {existing_worker}. Anda hanya dapat mengonfirmasi insiden atas nama Anda sendiri.",
        )

    success = update_violation_confirmation(
        violation_id=violation_id,
        status=payload.status,
        clarification=payload.clarification.strip(),
        worker_name=user_name,
    )
    if not success:
        raise HTTPException(status_code=500, detail="Gagal memperbarui status konfirmasi.")

    updated = get_violation_by_id(violation_id)
    return {"status": "ok", "item": updated}


@app.post("/api/violations/{violation_id}/sanction")
async def apply_violation_sanction(
    violation_id: int,
    payload: SanctionRequest,
    manager: Dict[str, str] = Depends(require_manager),
):
    """
    Tahap 3 (Atasan / Manajer K3 — Validator Pihak Ketiga):
    Memvalidasi silang bukti CCTV, laporan Operator, dan klarifikasi Pekerja,
    lalu mengesahkan keputusan final, tingkat sanksi, dan poin penalti K3.
    """
    if payload.office_decision not in VALID_OFFICE_DECISIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Keputusan validasi tidak valid. Pilihan: {', '.join(VALID_OFFICE_DECISIONS)}",
        )

    if payload.sanction_level not in VALID_SANCTION_LEVELS:
        raise HTTPException(
            status_code=400,
            detail=f"Tingkat sanksi tidak valid. Pilihan: {', '.join(VALID_SANCTION_LEVELS)}",
        )

    existing = get_violation_by_id(violation_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")

    points = (
        payload.sanction_points
        if payload.sanction_points is not None
        else SANCTION_POINTS_MAP.get(payload.sanction_level, 0)
    )
    if points < 0:
        points = 0

    success = update_violation_sanction(
        violation_id=violation_id,
        office_decision=payload.office_decision,
        sanction_level=payload.sanction_level,
        sanction_points=points,
        office_notes=payload.office_notes.strip(),
        decided_by=manager.get("name", "Manajer K3 (Validator)"),
        worker_name=None,
    )
    if not success:
        raise HTTPException(status_code=500, detail="Gagal menyimpan pengesahan & sanksi Manajer K3.")

    updated = get_violation_by_id(violation_id)
    return {"status": "ok", "item": updated}


@app.get("/api/reports/export-csv")
@app.get("/api/reports/export-excel")
async def export_violations_csv(user: Dict[str, str] = Depends(require_user)):
    """
    Menghasilkan file Microsoft Excel (.xlsx) asli dengan format rapi, 2 sheet
    (Log Pelanggaran APD & Rekap Poin Pekerja), header berformat, border, dan auto-width.
    Khusus Operator CCTV & Manajer K3 demi menjaga kerahasiaan data disipliner pekerja.
    """
    if user.get("role") == "staff":
        raise HTTPException(
            status_code=403,
            detail="Akses ditolak. Ekspor rekap penuh seluruh pekerja hanya tersedia untuk Operator K3 & Manajer K3.",
        )

    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    records = get_all_violations_for_export()
    summary_rows = get_worker_compliance_summary(REGISTERED_STAFF_NAMES)

    wb = Workbook()

    header_fill = PatternFill(start_color="141517", end_color="141517", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    title_font = Font(name="Calibri", size=14, bold=True, color="141517")
    subtitle_font = Font(name="Calibri", size=10, italic=True, color="52525B")
    cell_font = Font(name="Calibri", size=10, color="18181B")
    bold_font = Font(name="Calibri", size=10, bold=True, color="18181B")

    fill_danger = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
    fill_ok = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
    fill_warn = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
    fill_zebra = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")

    thin_side = Side(style="thin", color="D4D4D8")
    cell_border = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)

    # SHEET 1: Log Pelanggaran APD
    ws = wb.active
    ws.title = "Log Pelanggaran APD"

    ws["A1"] = "LAPORAN PEMANTAUAN KEPATUHAN APD & SANKSI K3"
    ws["A1"].font = title_font
    ws["A2"] = f"Diekspor oleh: {user.get('name', '-')} ({user.get('role', '').upper()})  |  Waktu: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  |  Total Insiden: {len(records)}"
    ws["A2"].font = subtitle_font

    headers = [
        "No",
        "ID Insiden",
        "Waktu Kejadian",
        "Sumber Rekaman",
        "Pekerja Terlapor",
        "Jenis Pelanggaran",
        "Akurasi AI (%)",
        "Operator Pelapor",
        "Waktu Laporan Operator",
        "Usulan Sanksi Operator",
        "Catatan Operator",
        "Status Konfirmasi Pekerja",
        "Klarifikasi / Alasan Pekerja",
        "Waktu Konfirmasi",
        "Keputusan Validator (Atasan)",
        "Sanksi Disahkan",
        "Poin Penalti",
        "Catatan Pengesahan Atasan",
        "Disahkan Oleh (Validator)",
        "Waktu Pengesahan",
    ]

    header_row_idx = 4
    ws.row_dimensions[header_row_idx].height = 28
    for col_idx, text in enumerate(headers, start=1):
        cell = ws.cell(row=header_row_idx, column=col_idx, value=text)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = cell_border

    for idx, row in enumerate(records, start=1):
        r_idx = header_row_idx + idx
        accuracy_pct = int(round(float(row["confidence"]) * 100))
        reg_id = f"K3-APD-{str(row['id']).zfill(4)}"
        values = [
            idx,
            reg_id,
            row["created_at"],
            row["source_name"],
            row["worker_name"],
            row["violation_type"],
            f"{accuracy_pct}%",
            row["assigned_by"],
            row["assigned_at"],
            row["proposed_sanction"],
            row["operator_notes"],
            row["confirmation_status"],
            row["clarification"],
            row["confirmed_at"],
            row["office_decision"],
            row["sanction_level"],
            int(row["sanction_points"] or 0),
            row["office_notes"],
            row["decided_by"],
            row["decided_at"],
        ]
        ws.row_dimensions[r_idx].height = 22
        is_zebra = idx % 2 == 0
        for col_idx, val in enumerate(values, start=1):
            c = ws.cell(row=r_idx, column=col_idx, value=val)
            c.font = bold_font if col_idx in (2, 5, 16) else cell_font
            c.border = cell_border
            if col_idx in (1, 2, 7, 17):
                c.alignment = Alignment(horizontal="center", vertical="center")
            else:
                c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)

            if is_zebra:
                c.fill = fill_zebra

            if col_idx == 15:
                if val == "Terbukti Melanggar":
                    c.fill = fill_danger
                elif val in ("Bantahan Diterima", "Dibatalkan (False Positive)"):
                    c.fill = fill_ok
                else:
                    c.fill = fill_warn

    ws.freeze_panes = f"A{header_row_idx + 1}"
    ws.auto_filter.ref = f"A{header_row_idx}:{get_column_letter(len(headers))}{max(header_row_idx, header_row_idx + len(records))}"

    col_widths = [6, 15, 20, 24, 20, 18, 14, 20, 20, 24, 28, 24, 30, 20, 26, 24, 13, 28, 24, 20]
    for col_idx, width in enumerate(col_widths, start=1):
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    # SHEET 2: Rekap Poin & Sanksi Pekerja
    ws2 = wb.create_sheet(title="Rekap Poin Pekerja")
    ws2["A1"] = "REKAPITULASI KEPATUHAN, POIN PENALTI & ESKALASI SANKSI PEKERJA"
    ws2["A1"].font = title_font
    ws2["A2"] = f"Total Pekerja Terdata: {len(summary_rows)}  |  Waktu: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    ws2["A2"].font = subtitle_font

    s_headers = [
        "No",
        "Nama Pekerja",
        "Total Insiden",
        "Menunggu Konfirmasi",
        "Terbukti Melanggar",
        "Dibatalkan / Bebas",
        "Total Poin Penalti",
        "Status Kepatuhan",
        "Rekomendasi Eskalasi",
        "Sanksi Terakhir",
    ]
    ws2.row_dimensions[4].height = 26
    for col_idx, text in enumerate(s_headers, start=1):
        cell = ws2.cell(row=4, column=col_idx, value=text)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = cell_border

    for idx, w in enumerate(summary_rows, start=1):
        r_idx = 4 + idx
        s_vals = [
            idx,
            w["worker_name"],
            w["total_incidents"],
            w["pending_confirmation"],
            w["proven_violations"],
            w["dismissed_count"],
            w["total_points"],
            w["compliance_status"],
            w["recommended_sanction"],
            w["last_sanction_at"] or "-",
        ]
        ws2.row_dimensions[r_idx].height = 22
        for col_idx, val in enumerate(s_vals, start=1):
            c = ws2.cell(row=r_idx, column=col_idx, value=val)
            c.font = bold_font if col_idx in (2, 7) else cell_font
            c.border = cell_border
            c.alignment = Alignment(horizontal="center" if col_idx in (1, 3, 4, 5, 6, 7) else "left", vertical="center")
            if col_idx == 8:
                if w["total_points"] >= 30:
                    c.fill = fill_danger
                elif w["total_points"] > 0:
                    c.fill = fill_warn
                else:
                    c.fill = fill_ok

    ws2.freeze_panes = "A5"
    ws2.auto_filter.ref = f"A4:{get_column_letter(len(s_headers))}{max(4, 4 + len(summary_rows))}"
    s_widths = [6, 22, 14, 20, 18, 18, 18, 22, 28, 20]
    for col_idx, width in enumerate(s_widths, start=1):
        ws2.column_dimensions[get_column_letter(col_idx)].width = width

    stream = io.BytesIO()
    wb.save(stream)
    xlsx_bytes = stream.getvalue()

    filename = f"Laporan_Pelanggaran_APD_K3_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return Response(
        content=xlsx_bytes,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-cache",
        },
    )


@app.post("/api/auth/login")
async def login(payload: LoginRequest):
    """Otentikasi login pengguna dan penerbitan token sesi RBAC."""
    uname = payload.username.strip().lower()
    passwd = payload.password.strip()

    user_data = USERS_DB.get(uname)
    if not user_data or user_data["password"] != passwd:
        raise HTTPException(
            status_code=401,
            detail="Nama pengguna atau kata sandi salah. Gunakan kata sandi: 123",
        )

    user_obj = {
        "username": uname,
        "role": user_data["role"],
        "name": user_data["name"],
    }
    token = secrets.token_urlsafe(24)
    ACTIVE_SESSIONS[token] = user_obj

    return {
        "status": "ok",
        "token": token,
        "user": user_obj,
    }


@app.post("/api/auth/logout")
async def logout(request: Request):
    """Menghapus token sesi pengguna dari server."""
    token = (request.headers.get("X-Auth-Token") or "").strip()
    ACTIVE_SESSIONS.pop(token, None)
    return {"status": "ok"}


@app.get("/api/auth/me")
async def get_current_user(user: Dict[str, str] = Depends(require_user)):
    """Memverifikasi sesi token yang sedang aktif."""
    return {"status": "ok", "user": user}


@app.delete("/api/logs/{violation_id}")
async def delete_single_violation(
    violation_id: int,
    _manager: Dict[str, str] = Depends(require_manager),
):
    """Menghapus 1 catatan pelanggaran tertentu berdasarkan ID beserta foto buktinya (Khusus Manajer K3 / Validator)."""
    success = delete_violation_by_id(violation_id)
    if not success:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")
    return {"status": "ok", "deleted_id": violation_id}


@app.delete("/api/logs")
async def clear_logs(_manager: Dict[str, str] = Depends(require_manager)):
    """Menghapus seluruh catatan riwayat dan file tangkapan layar (Khusus Manajer K3 / Validator)."""
    stream_manager.last_violation_time.clear()
    stream_manager.recorded_types_in_session.clear()
    result = clear_all_violations()
    return result
