# Execution Plan & Verification Checklist

Kerjakan proyek secara berurutan per fase. Jangan melompat ke fase berikutnya sebelum verifikasi fase saat ini berhasil tanpa error.

- [x] **Phase 1: Inisialisasi Proyek & Database**
  1. Buat struktur direktori lengkap beserta `requirements.txt`.
  2. Buat `app/config.py` dan `app/database.py` (mode WAL, fungsi `init_db`, `insert_violation`, `get_recent_violations`, `get_violation_stats`, `clear_all_violations`).
  3. **Verifikasi Mandiri**: Instal dependensi bila belum ada, lalu jalankan skrip uji singkat via terminal (`python -c "from app.database import init_db, get_violation_stats; init_db(); print(get_violation_stats())"`) untuk memastikan SQLite berjalan tanpa error.

- [x] **Phase 2: Engine Computer Vision & Background Streamer**
  1. Buat `app/detector.py` berisi `VideoStreamManager` lengkap dengan deteksi adaptif 3 mode (Mode A kelas negatif, Mode B pengecekan area kepala/badan pekerja, Mode C fallback COCO), frame resize maks 960px, `INFERENCE_STRIDE = 2` dengan cache kotak anti-flicker, frame pacing sesuai FPS video, auto-loop MP4, cooldown 5 detik per jenis pelanggaran, serta generator frame kanvas siaga.
  2. **Verifikasi Mandiri**: Jalankan tes impor dan pembuatan frame siaga via terminal (`python -c "from app.detector import VideoStreamManager; m = VideoStreamManager(); print(len(m.get_jpeg_frame()), m.get_status())"`) untuk memastikan model termuat dan menghasilkan bytes JPEG valid.

- [x] **Phase 3: Backend FastAPI & REST Endpoints**
  1. Buat `app/main.py` sesuai seluruh kontrak endpoint di `ARCHITECTURE.md` dan hubungkan static files (`/static`) serta template Jinja2.
  2. **Verifikasi Mandiri**: Uji menggunakan `fastapi.testclient.TestClient` atau jalankan server singkat untuk memastikan `GET /`, `GET /api/status`, dan `GET /api/logs` semuanya mengembalikan kode HTTP `200`.

- [x] **Phase 4: Antarmuka Ruang Kontrol Lokal**
  1. Buat `static/styles.css`, `templates/index.html`, dan `static/app.js` sesuai aturan ketat di `UI_SPEC.md` (nol CDN, nol emoji, tata letak responsif layar laptop, optimasi update DOM tabel agar tidak mereset scroll, serta modal preview bukti foto).
  2. Buat `README.md` ringkas berbahasa Indonesia yang menjelaskan cara menjalankan server (`uvicorn app.main:app --reload`) dan cara menaruh file `models/best.pt`.
  3. **Verifikasi Akhir**: Jalankan server Uvicorn, pastikan tidak ada syntax error maupun runtime warning, lalu tandai seluruh checklist selesai.

- [x] **Phase 5: Sistem Multi-Role Login, Berita Acara Konfirmasi K3, & Ekspor Laporan Excel**
  1. Tambahkan sistem autentikasi 2-role (`admin` dan `staff`) dengan akun demo (`admin`, `agung`, `abid`, `jeremy`, `staff` dengan password `123`).
  2. Tambahkan kolom dan fungsi konfirmasi pelanggaran pihak terlanggar di `app/database.py` dan endpoint `POST /api/violations/{id}/confirm`.
  3. Tambahkan fitur hapus rekaman insiden satuan (`DELETE /api/logs/{id}`) dan hapus keseluruhan (`DELETE /api/logs`) khusus role Admin.
  4. Tambahkan endpoint ekspor laporan CSV berformat UTF-8 BOM (`GET /api/reports/export-csv`) yang langsung kompatibel dengan Microsoft Excel.
  5. Perbarui antarmuka dengan format Berita Acara Forensik K3 resmi, HUD CCTV, dan evaluasi kepatuhan komponen helm & rompi.
  6. Dokumentasikan daftar akun dan panduan demonstrasi lengkap di `README.md`.

