# Technical Architecture & Engineering Rules

## 1. Tech Stack & Dependencies
Gunakan Python 3.10+. Isi `requirements.txt` wajib mencakup paket berikut secara lengkap:
```text
fastapi>=0.110.0
uvicorn[standard]>=0.29.0
python-multipart>=0.0.9
jinja2>=3.1.3
opencv-python>=4.9.0
ultralytics>=8.2.0
numpy>=1.26.0
```
*(Catatan penting: `python-multipart` wajib ada agar fitur upload MP4 di FastAPI tidak gagal saat startup).*

## 2. Struktur Direktori
```text
apd-monitor/
├── app/
│   ├── __init__.py
│   ├── config.py          # Konstanta sistem, path absolut berbasis pathlib, parameter deteksi
│   ├── database.py        # Operasi SQLite thread-safe dengan mode WAL
│   ├── detector.py        # Background thread video worker, inferensi YOLOv8, frame buffer
│   └── main.py            # Aplikasi FastAPI, route halaman utama, stream MJPEG, REST API
├── models/
│   └── .gitkeep           # Lokasi penempatan file best.pt oleh pengguna
├── static/
│   ├── captures/          # Penyimpanan gambar bukti pelanggaran (.jpg)
│   ├── uploads/           # Penyimpanan video MP4 yang diunggah (.mp4)
│   ├── styles.css         # Stylesheet lokal murni (tanpa CDN eksternal)
│   └── app.js             # Logika kontrol antarmuka, polling data, modal preview bukti
├── templates/
│   └── index.html         # Template HTML utama
└── requirements.txt
```
Pastikan folder `models/`, `static/captures/`, dan `static/uploads/` otomatis dibuat saat aplikasi menyala (`Path.mkdir(parents=True, exist_ok=True)`).

## 3. Arsitektur Non-Blocking Video Engine (`app/detector.py`)
DILARANG menjalankan `cap.read()` dan `model.predict()` secara langsung di dalam route async FastAPI karena akan memblokir HTTP event loop. Wajib gunakan class `VideoStreamManager` berbasis background thread:

1. **Thread Lifecycle**:
   - Gunakan `threading.Thread(daemon=True)` untuk loop pemrosesan video dan `threading.Event()` untuk sinyal berhenti (`stop_event`).
   - Saat berganti sumber video (misal dari MP4 ke Webcam atau sebaliknya), panggil `stop()` terlebih dahulu, tunggu thread lama berhenti dengan `.join(timeout=2.0)`, lepaskan `cap.release()`, baru mulai thread baru.
2. **Optimasi Performa & Anti-Flicker**:
   - Kecilkan ukuran frame yang terlalu besar sebelum diproses: jika lebar frame melebihi `960` piksel, ubah ukurannya secara proporsional ke lebar `960` piksel.
   - Terapkan `INFERENCE_STRIDE = 2` (jalankan `model.predict(..., imgsz=640, verbose=False)` setiap 2 frame sekali).
   - **PENTING**: Simpan hasil deteksi terakhir di memori (`cached_detections`) dan tetap gambarkan kotak deteksi tersebut pada frame sela yang tidak melewati inferensi agar kotak bounding box tampil mulus tanpa berkedip (anti-flicker).
3. **Frame Pacing & Auto-Loop**:
   - Untuk sumber file video MP4, baca FPS asli video (`cap.get(cv2.CAP_PROP_FPS)`, gunakan default `25.0` jika nilai tidak valid). Atur jeda tidur di akhir tiap iterasi loop agar kecepatan putar video sesuai waktu nyata (tidak fast-forward).
   - Jika `cap.read()` mengembalikan `False` pada sumber file MP4, reset posisi frame ke awal (`cap.set(cv2.CAP_PROP_POS_FRAMES, 0)`) agar video berputar terus-menerus.
4. **Thread-Safe JPEG Buffer**:
   - Encode tiap frame hasil anotasi ke format JPEG (`quality=80`) dan simpan bytes-nya ke atribut `self.latest_frame` yang dilindungi `threading.Lock()`.
   - Endpoint `/video_feed` membaca `latest_frame` dengan jeda `asyncio.sleep(0.03)` menggunakan `StreamingResponse` bertipe `multipart/x-mixed-replace; boundary=frame`. Jika stream belum aktif, kirimkan frame kanvas gelap statis bertuliskan `"TIDAK ADA SINYAL VIDEO AKTIF"` yang digenerate dengan OpenCV/NumPy agar elemen `<img>` di browser tidak menampilkan ikon gambar rusak.

## 4. Arsitektur Database (`app/database.py`)
1. Gunakan pustaka bawaan `sqlite3` menuju file `apd_monitor.db` di root proyek.
2. Setiap fungsi database wajib membuka koneksi baru dengan `sqlite3.connect(DB_PATH, timeout=10.0)` di dalam blok `with` (jangan berbagi satu objek koneksi lintas thread).
3. Saat inisialisasi tabel, aktifkan `PRAGMA journal_mode=WAL;`.
4. Skema tabel `violation_logs`:
   ```sql
   CREATE TABLE IF NOT EXISTS violation_logs (
       id INTEGER PRIMARY KEY AUTOINCREMENT,
       created_at TEXT NOT NULL,
       violation_type TEXT NOT NULL,
       confidence REAL NOT NULL,
       source_name TEXT NOT NULL,
       image_url TEXT NOT NULL
   );
   ```
5. **Aturan Path Windows**: Meskipun berjalan di Windows, kolom `image_url` WAJIB disimpan sebagai URL path dengan garis miring maju, contoh: `/static/captures/violation_20261102_193012_410.jpg` (gunakan `.as_posix()`, JANGAN pernah menyimpan `\` ke database).

## 5. Kontrak REST API (`app/main.py`)
Pastikan nama endpoint dan key JSON persis seperti di bawah ini agar sinkron 100% dengan `static/app.js`:

- `GET /` : Render `templates/index.html`.
- `GET /video_feed` : Stream MJPEG (`multipart/x-mixed-replace; boundary=frame`).
- `POST /api/stream/upload` : Menerima `UploadFile` (`file`), validasi ekstensi `.mp4`/`.avi`/`.mov`, simpan ke `static/uploads/`, langsung mulai stream dari file tersebut. Return:
  `{"status": "ok", "source": "nama_file.mp4", "active": true}`
- `POST /api/stream/webcam` : Mulai stream dari webcam indeks `0`. Jika webcam gagal dibuka, kembalikan HTTP 400 dengan pesan jelas `{"detail": "Kamera lokal tidak terdeteksi atau sedang dipakai aplikasi lain."}`. Return sukses:
  `{"status": "ok", "source": "Webcam Lokal", "active": true}`
- `POST /api/stream/stop` : Hentikan stream aktif. Return:
  `{"status": "ok", "active": false}`
- `GET /api/status` : Mengembalikan kondisi sistem dan ringkasan angka secara real-time:
  ```json
  {
    "stream_active": true,
    "source_name": "proyek_gedung.mp4",
    "model_name": "best.pt",
    "detection_mode": "DIRECT_CLASSES",
    "fps": 24.5,
    "stats": {
      "total": 12,
      "no_helmet": 7,
      "no_vest": 5
    }
  }
  ```
  *(Catatan perhitungan stats: pelanggaran `"Tanpa Helm & Rompi"` dihitung menambah `total` sebanyak 1, serta menambah penghitung `no_helmet` dan `no_vest` masing-masing 1).*
- `GET /api/logs?limit=50` : Mengembalikan daftar pelanggaran terbaru (urut `id DESC`):
  ```json
  {
    "items": [
      {
        "id": 12,
        "created_at": "2026-11-02 19:45:10",
        "violation_type": "Tanpa Helm",
        "confidence": 0.87,
        "source_name": "proyek_gedung.mp4",
        "image_url": "/static/captures/violation_20261102_194510_120.jpg"
      }
    ]
  }
  ```
- `DELETE /api/logs` : Hapus semua baris di `violation_logs` dan hapus seluruh file `.jpg` di dalam `static/captures/`. Return: `{"status": "cleared"}`.

## 6. Standar Kualitas Kode
- Kode harus modular, bersih, tanpa komentar bertele-tele. Beri komentar singkat hanya pada bagian non-trivial (seperti kalkulasi koordinat area kepala/badan dan sinkronisasi thread).
- Tangani eksepsi dengan rapi (misal kegagalan baca frame rusak atau kamera dicabut paksa tidak boleh mematikan proses utama Uvicorn).