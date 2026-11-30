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

# Database pengguna statis untuk demonstrasi role (Kata sandi: 123)
USERS_DB: Dict[str, Dict[str, str]] = {
    "admin": {"password": "123", "role": "admin", "name": "Administrator K3"},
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
    """Memvalidasi token sesi dari header X-Auth-Token."""
    token = (request.headers.get("X-Auth-Token") or "").strip()
    user = ACTIVE_SESSIONS.get(token)
    if not user:
        raise HTTPException(
            status_code=401,
            detail="Sesi tidak valid atau telah berakhir. Silakan masuk kembali.",
        )
    return user


def require_admin(user: Dict[str, str] = Depends(require_user)) -> Dict[str, str]:
    """Memastikan pengguna yang mengakses endpoint memiliki role Admin (Pengawas K3)."""
    if user.get("role") != "admin":
        raise HTTPException(
            status_code=403,
            detail="Akses ditolak. Fitur ini hanya tersedia untuk Admin / Pengawas K3.",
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
async def print_violation_report(request: Request, violation_id: int):
    """Menghasilkan halaman Berita Acara & Surat Sanksi K3 siap cetak (Print / Save PDF)."""
    item = get_violation_by_id(violation_id)
    if not item:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")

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
    _admin: Dict[str, str] = Depends(require_admin),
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
    _admin: Dict[str, str] = Depends(require_admin),
):
    """Memulai streaming menggunakan video sampel dari folder static/uploads (Khusus Admin)."""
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
async def start_webcam(_admin: Dict[str, str] = Depends(require_admin)):
    """Membuka kamera lokal indeks 0 (Khusus Admin)."""
    success = stream_manager.start_stream(0, "Webcam Lokal")
    if not success:
        raise HTTPException(
            status_code=400,
            detail="Kamera lokal tidak terdeteksi atau sedang dipakai aplikasi lain.",
        )
    return {"status": "ok", "source": "Webcam Lokal", "active": True}


@app.post("/api/stream/stop")
async def stop_stream(_admin: Dict[str, str] = Depends(require_admin)):
    """Menghentikan streaming aktif dan melepaskan resource (Khusus Admin)."""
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
):
    """Mengembalikan riwayat pelanggaran terbaru dengan filter."""
    items = get_recent_violations(
        limit=limit,
        worker_name=worker_name,
        status=status,
        office_decision=office_decision,
    )
    return {"items": items}


@app.get("/api/workers/summary")
async def get_workers_summary():
    """Mengembalikan rekap kepatuhan, total poin penalti, dan rekomendasi sanksi per pekerja."""
    items = get_worker_compliance_summary(REGISTERED_STAFF_NAMES)
    return {"items": items, "sanction_points_map": SANCTION_POINTS_MAP}


@app.post("/api/violations/{violation_id}/assign")
async def assign_worker_to_violation(
    violation_id: int,
    payload: AssignWorkerRequest,
    _admin: Dict[str, str] = Depends(require_admin),
):
    """Menugaskan nama pekerja ke insiden hasil tangkapan CCTV tanpa memalsukan konfirmasi (Khusus Admin)."""
    target_name = payload.worker_name.strip()
    if not target_name:
        raise HTTPException(status_code=400, detail="Nama pekerja tidak boleh kosong.")

    existing = get_violation_by_id(violation_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")

    success = assign_violation_worker(violation_id, target_name)
    if not success:
        raise HTTPException(status_code=500, detail="Gagal menugaskan pekerja.")

    updated = get_violation_by_id(violation_id)
    return {"status": "ok", "item": updated}


@app.post("/api/violations/{violation_id}/confirm")
async def confirm_violation(
    violation_id: int,
    payload: ConfirmationRequest,
    user: Dict[str, str] = Depends(require_user),
):
    """
    Menyimpan tanggapan/konfirmasi dari pihak terlanggar (staff)
    atau penyesuaian oleh pengawas K3 (admin) dengan validasi RBAC ketat.
    """
    if payload.status not in VALID_CONFIRMATION_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=f"Status tidak valid. Pilihan: {', '.join(VALID_CONFIRMATION_STATUSES)}",
        )

    existing = get_violation_by_id(violation_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")

    role = user.get("role")
    user_name = user.get("name", "")
    existing_worker = (existing.get("worker_name") or "").strip()
    existing_decision = (existing.get("office_decision") or "Menunggu Review").strip()

    if role == "staff":
        # Tidak boleh mengubah konfirmasi jika kantor sudah mengeluarkan putusan final
        if existing_decision != "Menunggu Review":
            raise HTTPException(
                status_code=403,
                detail="Berita acara ini sudah diputus final oleh Pihak Kantor sehingga konfirmasi tidak dapat diubah lagi.",
            )

        # Staff hanya boleh mengakui atau menyampaikan bantahan/klarifikasi
        staff_allowed = ["Dikonfirmasi (Mengakui)", "Bantahan / Klarifikasi"]
        if payload.status not in staff_allowed:
            raise HTTPException(
                status_code=403,
                detail="Staff hanya dapat memilih status Mengakui atau Bantahan / Klarifikasi.",
            )

        # Staff hanya boleh mengonfirmasi insiden miliknya atau yang belum di-assign
        unassigned_names = {"", "Pekerja Lapangan", "Staff Lapangan"}
        if existing_worker not in unassigned_names and existing_worker.lower() != user_name.lower():
            raise HTTPException(
                status_code=403,
                detail=f"Insiden ini ditujukan untuk {existing_worker}. Anda hanya dapat mengonfirmasi insiden atas nama Anda sendiri.",
            )

        # Kunci nama pekerja ke akun staff yang sedang login agar tidak bisa memalsukan nama
        target_worker = user_name
    else:
        target_worker = payload.worker_name.strip() if payload.worker_name else None

    success = update_violation_confirmation(
        violation_id=violation_id,
        status=payload.status,
        clarification=payload.clarification.strip(),
        worker_name=target_worker,
    )
    if not success:
        raise HTTPException(status_code=500, detail="Gagal memperbarui status konfirmasi.")

    updated = get_violation_by_id(violation_id)
    return {"status": "ok", "item": updated}


@app.post("/api/violations/{violation_id}/sanction")
async def apply_violation_sanction(
    violation_id: int,
    payload: SanctionRequest,
    admin: Dict[str, str] = Depends(require_admin),
):
    """
    Menetapkan keputusan final pihak kantor/pemberi kerja beserta tingkat sanksi
    dan poin penalti K3 (Khusus Admin / Pengawas K3).
    """
    if payload.office_decision not in VALID_OFFICE_DECISIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Keputusan kantor tidak valid. Pilihan: {', '.join(VALID_OFFICE_DECISIONS)}",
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
        decided_by=admin.get("name", "Administrator K3"),
        worker_name=payload.worker_name.strip() if payload.worker_name else None,
    )
    if not success:
        raise HTTPException(status_code=500, detail="Gagal menyimpan keputusan & sanksi kantor.")

    updated = get_violation_by_id(violation_id)
    return {"status": "ok", "item": updated}


@app.get("/api/reports/export-csv")
async def export_violations_csv():
    """
    Menghasilkan file CSV biner dengan UTF-8 BOM agar langsung kompatibel
    dan rapi saat dibuka di Microsoft Excel, lengkap dengan kolom Sanksi Kantor.
    """
    records = get_all_violations_for_export()
    output = io.StringIO()
    writer = csv.writer(output, delimiter=",", quoting=csv.QUOTE_MINIMAL)

    writer.writerow([
        "No",
        "ID Insiden",
        "Waktu Kejadian",
        "Sumber Rekaman",
        "Pihak Terlanggar (Pekerja)",
        "Jenis Pelanggaran",
        "Akurasi Deteksi (%)",
        "Status Konfirmasi Pekerja",
        "Klarifikasi / Alasan Pekerja",
        "Waktu Konfirmasi",
        "Keputusan Kantor",
        "Sanksi Ditetapkan",
        "Poin Penalti",
        "Catatan Keputusan Kantor",
        "Ditetapkan Oleh",
        "Waktu Putusan",
    ])

    for idx, row in enumerate(records, start=1):
        accuracy_pct = f"{int(round(float(row['confidence']) * 100))}%"
        writer.writerow([
            idx,
            row["id"],
            row["created_at"],
            row["source_name"],
            row["worker_name"],
            row["violation_type"],
            accuracy_pct,
            row["confirmation_status"],
            row["clarification"],
            row["confirmed_at"],
            row["office_decision"],
            row["sanction_level"],
            row["sanction_points"],
            row["office_notes"],
            row["decided_by"],
            row["decided_at"],
        ])

    csv_data = output.getvalue()
    bom_csv_bytes = b"\xef\xbb\xbf" + csv_data.encode("utf-8")

    filename = f"Laporan_Pelanggaran_APD_K3_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        content=bom_csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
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
    _admin: Dict[str, str] = Depends(require_admin),
):
    """Menghapus 1 catatan pelanggaran tertentu berdasarkan ID beserta foto buktinya (Khusus Admin)."""
    success = delete_violation_by_id(violation_id)
    if not success:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")
    return {"status": "ok", "deleted_id": violation_id}


@app.delete("/api/logs")
async def clear_logs(_admin: Dict[str, str] = Depends(require_admin)):
    """Menghapus seluruh catatan riwayat dan file tangkapan layar (Khusus Admin)."""
    stream_manager.last_violation_time.clear()
    result = clear_all_violations()
    return result
