"""
Aplikasi Utama FastAPI untuk Sistem Pemantauan Kepatuhan APD.
Menyediakan route MJPEG streaming, REST API kontrol, sistem konfirmasi pelanggaran,
ekspor laporan CSV kompatibel Excel, dan antarmuka web.
"""

import asyncio
from contextlib import asynccontextmanager
import csv
from datetime import datetime
import io
from pathlib import Path
import shutil
from typing import Optional

from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.config import STATIC_DIR, TEMPLATES_DIR, UPLOADS_DIR
from app.database import (
    clear_all_violations,
    delete_violation_by_id,
    get_all_violations_for_export,
    get_recent_violations,
    get_violation_by_id,
    init_db,
    update_violation_confirmation,
)
from app.detector import VideoStreamManager

# Inisialisasi Single Instance Video Stream Manager & Shutdown Signal
stream_manager = VideoStreamManager()
server_shutdown_event = asyncio.Event()


# Database pengguna statis untuk demonstrasi role (Kata sandi: 123)
USERS_DB = {
    "admin": {"password": "123", "role": "admin", "name": "Administrator K3"},
    "staff": {"password": "123", "role": "staff", "name": "Staff Lapangan"},
    "agung": {"password": "123", "role": "staff", "name": "Sofyan Agung"},
    "abid": {"password": "123", "role": "staff", "name": "Abid"},
    "jeremy": {"password": "123", "role": "staff", "name": "Jeremy"},
}


class LoginRequest(BaseModel):
    username: str
    password: str


class ConfirmationRequest(BaseModel):
    status: str
    clarification: str = ""
    worker_name: Optional[str] = None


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
        media_type="multipart/x-mixed-replace; boundary=frame"
    )


@app.post("/api/stream/upload")
async def upload_video(file: UploadFile = File(...)):
    """Menerima file video MP4/AVI/MOV dan langsung memulai stream."""
    raw_name = file.filename or "uploaded_video.mp4"
    filename = Path(raw_name).name  # Mencegah path traversal atau prefix fakepath
    ext = Path(filename).suffix.lower()

    if ext not in [".mp4", ".avi", ".mov"]:
        raise HTTPException(
            status_code=400,
            detail="Format file tidak didukung. Gunakan format MP4, AVI, atau MOV."
        )

    target_path = UPLOADS_DIR / filename
    with open(target_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    success = stream_manager.start_stream(target_path, filename)
    if not success:
        try:
            target_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise HTTPException(
            status_code=400,
            detail="File yang diunggah bukan video yang valid atau tidak memiliki track video (misal: file audio atau file rusak)."
        )

    return {"status": "ok", "source": filename, "active": True}


@app.post("/api/stream/sample")
async def start_sample_video():
    """Memulai streaming langsung menggunakan video sampel proyek konstruksi."""
    sample_path = UPLOADS_DIR / "sample_konstruksi.mp4"
    if not sample_path.exists():
        raise HTTPException(status_code=404, detail="File video sampel belum tersedia.")
    success = stream_manager.start_stream(sample_path, "sample_konstruksi.mp4")
    if not success:
        raise HTTPException(status_code=500, detail="Gagal memulai video sampel.")
    return {"status": "ok", "source": "sample_konstruksi.mp4", "active": True}


@app.post("/api/stream/webcam")
async def start_webcam():
    """Membuka kamera lokal (indeks 0)."""
    success = stream_manager.start_stream(0, "Webcam Lokal")
    if not success:
        raise HTTPException(
            status_code=400,
            detail="Kamera lokal tidak terdeteksi atau sedang dipakai aplikasi lain."
        )
    return {"status": "ok", "source": "Webcam Lokal", "active": True}


@app.post("/api/stream/stop")
async def stop_stream():
    """Menghentikan streaming aktif dan melepaskan resource."""
    stream_manager.stop()
    return {"status": "ok", "active": False}


@app.get("/api/status")
async def get_status():
    """Mengembalikan status operasional dan ringkasan metrik statistik real-time."""
    return stream_manager.get_status()


@app.get("/api/logs")
async def get_logs(
    limit: int = 50,
    worker_name: Optional[str] = None,
    status: Optional[str] = None,
):
    """Mengembalikan riwayat pelanggaran terbaru dengan filter."""
    items = get_recent_violations(limit=limit, worker_name=worker_name, status=status)
    return {"items": items}


@app.post("/api/violations/{violation_id}/confirm")
async def confirm_violation(violation_id: int, payload: ConfirmationRequest):
    """
    Menyimpan tanggapan/konfirmasi dari pihak terlanggar (staff)
    atau penyesuaian oleh pengawas K3.
    """
    valid_statuses = [
        "Menunggu Konfirmasi",
        "Dikonfirmasi (Mengakui)",
        "Bantahan / Klarifikasi",
        "Dibatalkan Admin",
    ]
    if payload.status not in valid_statuses:
        raise HTTPException(
            status_code=400,
            detail=f"Status tidak valid. Pilihan: {', '.join(valid_statuses)}",
        )

    existing = get_violation_by_id(violation_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")

    success = update_violation_confirmation(
        violation_id=violation_id,
        status=payload.status,
        clarification=payload.clarification.strip(),
        worker_name=payload.worker_name.strip() if payload.worker_name else None,
    )
    if not success:
        raise HTTPException(status_code=500, detail="Gagal memperbarui status konfirmasi.")

    updated = get_violation_by_id(violation_id)
    return {"status": "ok", "item": updated}


@app.get("/api/reports/export-csv")
async def export_violations_csv():
    """
    Menghasilkan file CSV biner dengan UTF-8 BOM agar langsung kompatibel
    dan rapi saat dibuka di Microsoft Excel.
    """
    records = get_all_violations_for_export()
    output = io.StringIO()
    # Gunakan delimiter koma standar
    writer = csv.writer(output, delimiter=",", quoting=csv.QUOTE_MINIMAL)

    # Header Kolom Laporan
    writer.writerow([
        "No",
        "ID Insiden",
        "Waktu Kejadian",
        "Sumber Rekaman",
        "Pihak Terlanggar (Pekerja)",
        "Jenis Pelanggaran",
        "Akurasi Deteksi (%)",
        "Status Konfirmasi Pihak Terlanggar",
        "Klarifikasi / Alasan Pekerja",
        "Waktu Konfirmasi",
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
        ])

    csv_data = output.getvalue()
    # Tambahkan UTF-8 BOM (\ufeff) agar Excel membaca karakter Indonesia dengan sempurna
    bom_csv_bytes = b"\xef\xbb\xbf" + csv_data.encode("utf-8")

    filename = f"Laporan_Pelanggaran_APD_K3_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        content=bom_csv_bytes,
        media_type="text/csv",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        },
    )


@app.post("/api/auth/login")
async def login(payload: LoginRequest):
    """Otentikasi login pengguna untuk memisahkan hak akses role."""
    uname = payload.username.strip().lower()
    passwd = payload.password.strip()

    user_data = USERS_DB.get(uname)
    if not user_data or user_data["password"] != passwd:
        raise HTTPException(
            status_code=401,
            detail="Nama pengguna atau kata sandi salah. Gunakan kata sandi: 123",
        )

    return {
        "status": "ok",
        "user": {
            "username": uname,
            "role": user_data["role"],
            "name": user_data["name"],
        },
    }


@app.delete("/api/logs/{violation_id}")
async def delete_single_violation(violation_id: int):
    """Menghapus 1 catatan pelanggaran tertentu berdasarkan ID beserta foto buktinya."""
    success = delete_violation_by_id(violation_id)
    if not success:
        raise HTTPException(status_code=404, detail="Data pelanggaran tidak ditemukan.")
    return {"status": "ok", "deleted_id": violation_id}


@app.delete("/api/logs")
async def clear_logs():
    """Menghapus seluruh catatan riwayat dan file tangkapan layar."""
    stream_manager.last_violation_time.clear()
    result = clear_all_violations()
    return result

