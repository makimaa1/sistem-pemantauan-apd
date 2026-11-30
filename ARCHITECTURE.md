# Technical Architecture & Engineering Rules

## 1. Tech Stack & Dependencies
Python 3.10+ dengan paket inti pada `requirements.txt`:
```text
fastapi>=0.110.0
uvicorn[standard]>=0.29.0
python-multipart>=0.0.9
jinja2>=3.1.3
opencv-python>=4.9.0
ultralytics>=8.2.0
numpy>=1.26.0
```

## 2. Struktur Direktori
```text
project kelompok/
├── app/
│   ├── __init__.py
│   ├── config.py          # Path absolut, kalibrasi threshold, & parameter deteksi
│   ├── database.py        # SQLite WAL thread-safe, migrasi kolom sanksi, & rekap pekerja
│   ├── detector.py        # Background video worker, Torso Guard, IoU, & streak filter
│   └── main.py            # FastAPI app, RBAC token, MJPEG stream, REST API, CSV & Print SP
├── models/
│   └── best.pt            # Model YOLOv8 APD aktif
├── static/
│   ├── captures/          # Foto bukti pelanggaran (.jpg)
│   ├── uploads/           # Video sampel & unggahan (.mp4)
│   ├── styles.css         # Stylesheet lokal murni (tanpa CDN)
│   └── app.js             # Multi-view SPA, Command Palette, & modal 2-tahap
├── templates/
│   ├── index.html         # Antarmuka ruang kontrol utama
│   └── print_report.html  # Dokumen resmi Berita Acara & SP siap cetak
├── run.py                 # Peluncur Uvicorn dengan shutdown cepat
└── requirements.txt
```

## 3. Non-Blocking Video Engine (`app/detector.py`)
- Menggunakan `VideoStreamManager` berbasis `threading.Thread(daemon=True)` + `threading.Event()` + `threading.Lock()`.
- Resize proporsional maks lebar `960px`, `INFERENCE_STRIDE = 2` dengan cache kotak anti-flicker, frame pacing sesuai FPS video, auto-loop MP4, dan reset `CAP_PROP_POS_FRAMES = 0` saat inisialisasi file.
- **Filter Akurasi**: *Torso Visibility Guard* (`_is_valid_torso_box`), *IoU Conflict Resolver* (`_compute_iou >= 0.30`), *Multi-Frame Confirmation* (`MIN_CONSECUTIVE_VIOLATION_FRAMES = 3`), dan cooldown `5.0` detik per jenis pelanggaran.

## 4. Arsitektur Database (`app/database.py`)
- SQLite lokal `apd_monitor.db` dengan `PRAGMA journal_mode=WAL;` dan koneksi baru per transaksi (`timeout=10.0`).
- Auto-migrasi aman (`ALTER TABLE`) untuk tabel `violation_logs`:
  ```sql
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
      decided_at TEXT DEFAULT ''
  );
  ```
- Kolom `image_url` selalu disimpan dengan forward-slash (`/static/captures/...`).

## 5. Kontrak REST API (`app/main.py`)

### Autentikasi & RBAC (`X-Auth-Token`)
- `POST /api/auth/login` : Login akun demo, mengembalikan `token` sesi & profil `user`.
- `POST /api/auth/logout` : Menghapus token sesi aktif.
- `GET /api/auth/me` : Memvalidasi token sesi aktif (`401` jika tidak valid).

### Streaming & Kamera
- `GET /` : Render `templates/index.html`.
- `GET /video_feed` : Stream MJPEG non-blocking.
- `GET /api/stream/samples` : Daftar 5 video sampel akurat terkurasi di `static/uploads/`.
- `POST /api/stream/upload` *(Admin)* : Unggah MP4/AVI/MOV (stop stream lama terlebih dahulu sebelum menulis file).
- `POST /api/stream/sample?filename=...` *(Admin)* : Putar video sampel pilihan.
- `POST /api/stream/webcam` *(Admin)* : Mulai stream webcam indeks `0`.
- `POST /api/stream/stop` *(Admin)* : Hentikan stream aktif.
- `GET /api/status` : Status kamera, model, mode deteksi, FPS, dan statistik pelanggaran + sanksi.

### Insiden, Konfirmasi, Sanksi, & Laporan
- `GET /api/logs?limit=100&worker_name=&status=&office_decision=` : Daftar insiden terbaru dengan filter.
- `POST /api/violations/{id}/assign` *(Admin)* : Menugaskan nama pekerja ke insiden CCTV tanpa mengubah status konfirmasi.
- `POST /api/violations/{id}/confirm` *(User)* : Simpan konfirmasi pekerja (Staff dibatasi hanya `Mengakui`/`Klarifikasi`, hanya insiden miliknya/belum di-assign, dan terkunci jika kantor sudah memutus final).
- `POST /api/violations/{id}/sanction` *(Admin)* : Tetapkan keputusan kantor (`Terbukti Melanggar` / `Bantahan Diterima`), tingkat sanksi, poin penalti, catatan, dan nama pengawas.
- `GET /api/workers/summary` : Rekap kepatuhan, total poin penalti, dan rekomendasi eskalasi sanksi per pekerja.
- `GET /api/violations/{id}/print` : Render `templates/print_report.html` siap cetak / PDF.
- `GET /api/reports/export-csv` : Unduh CSV 16 kolom berformat UTF-8 BOM untuk Excel.
- `DELETE /api/logs/{id}` *(Admin)* : Hapus 1 insiden beserta foto buktinya.
- `DELETE /api/logs` *(Admin)* : Bersihkan seluruh log dan foto tangkapan layar.
