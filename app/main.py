"""
Aplikasi Utama FastAPI untuk Sistem Pemantauan Kepatuhan APD.
Menyediakan route MJPEG streaming, REST API kontrol, dan antarmuka web.
"""

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
import shutil

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.config import STATIC_DIR, TEMPLATES_DIR, UPLOADS_DIR
from app.database import clear_all_violations, get_recent_violations, init_db
from app.detector import VideoStreamManager

# Inisialisasi Single Instance Video Stream Manager & Shutdown Signal
stream_manager = VideoStreamManager()
server_shutdown_event = asyncio.Event()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup: Inisialisasi Database SQLite WAL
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
async def get_logs(limit: int = 50):
    """Mengembalikan riwayat pelanggaran terbaru."""
    items = get_recent_violations(limit=limit)
    return {"items": items}


@app.delete("/api/logs")
async def clear_logs():
    """Menghapus seluruh catatan riwayat dan file tangkapan layar."""
    stream_manager.last_violation_time.clear()
    result = clear_all_violations()
    return result
