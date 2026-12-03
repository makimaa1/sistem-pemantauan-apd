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
- **Filter Akurasi**: *Torso Visibility Guard* (`_is_valid_torso_box`), *Person-Head Fallback* (webcam close-up), *IoU Conflict Resolver* (`_compute_iou >= 0.30`), *Multi-Frame Confirmation* (`MIN_CONSECUTIVE_VIOLATION_FRAMES = 3`), *Per-Video Deduplication* (1x per jenis pelanggaran per pemutaran video), dan cooldown `15.0` detik untuk webcam live.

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
      decided_at TEXT DEFAULT '',
      assigned_by TEXT DEFAULT '',
      assigned_at TEXT DEFAULT '',
      proposed_sanction TEXT DEFAULT 'Belum Diusulkan',
      operator_notes TEXT DEFAULT ''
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
- `POST /api/stream/upload` *(Operator)* : Unggah MP4/AVI/MOV (stop stream lama terlebih dahulu sebelum menulis file).
- `POST /api/stream/sample?filename=...` *(Operator)* : Putar video sampel pilihan.
- `POST /api/stream/webcam` *(Operator)* : Mulai stream webcam indeks `0`.
- `POST /api/stream/stop` *(Operator)* : Hentikan stream aktif.
- `GET /api/status` : Status kamera, model, mode deteksi, FPS, dan statistik pelanggaran + sanksi.

### Insiden, Konfirmasi, Sanksi, & Laporan
- `GET /api/logs?limit=100&worker_name=&status=&office_decision=` *(Auth)* : Daftar insiden terbaru (isolasi `exact_worker` otomatis untuk Staff).
- `POST /api/violations/{id}/assign` *(Operator)* : Identifikasi pekerja, catatan lapangan, dan usulan sanksi (draft) tanpa memalsukan konfirmasi; terkunci jika Staff sudah konfirmasi atau Manajer sudah memutus final.
- `POST /api/violations/{id}/confirm` *(Staff Only)* : Simpan konfirmasi pekerja (hanya `Mengakui`/`Klarifikasi`, hanya insiden miliknya/belum di-assign, dan terkunci jika Manajer sudah memutus final).
- `POST /api/violations/{id}/sanction` *(Manager / Validator Only)* : Validasi silang & pengesahan keputusan final (`Terbukti Melanggar` / `Bantahan Diterima` / `Dibatalkan (False Positive)`), tingkat sanksi, poin penalti, catatan, dan nama validator.
- `GET /api/workers/summary` *(Auth)* : Rekap kepatuhan & poin penalti (Staff hanya melihat baris pribadinya).
- `GET /api/violations/{id}/print?token=...` *(Auth)* : Render `templates/print_report.html` siap cetak / PDF berstempel DRAFT/VALID & 3 kolom tanda tangan (Staff diblokir `403` jika membuka milik rekan kerja).
- `GET /api/reports/export-csv` & `GET /api/reports/export-excel` *(Operator & Manager)* : Unduh Microsoft Excel asli (`.xlsx`) 2-sheet (*Log Pelanggaran APD* 20 kolom + *Rekap Poin Pekerja*).
- `DELETE /api/logs/{id}` *(Manager Only)* : Hapus 1 insiden beserta foto buktinya.
- `DELETE /api/logs` *(Manager Only)* : Bersihkan seluruh log dan foto tangkapan layar serta reset deduplikasi video.
