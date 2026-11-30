# CHANGELOG

## [1.5.0] - 2026-11-30
### Changed (Rollback edit lokal & sinkronisasi `origin/main` commit `0949fc6` + `e0f4492`)
- Membatalkan perubahan lokal sementara dan menyinkronkan repositori dengan pembaruan terbaru dari `makimaa1/sistem-pemantauan-apd` (`2037d55..e0f4492`).
- Menggunakan implementasi resmi alur sanksi kantor (`POST /api/violations/{id}/sanction`), penugasan pekerja (`POST /api/violations/{id}/assign`), rekap pekerja & sanksi (`GET /api/workers/summary`), cetak Berita Acara / SP (`GET /api/violations/{id}/print` via `templates/print_report.html`), RBAC token `X-Auth-Token`, dan kalibrasi deteksi `app/detector.py`.

## [1.4.0] - 2026-11-30
### Added
- **Keputusan Final Kantor & Sanksi (`app/database.py`, `app/main.py`, `templates/index.html`, `static/app.js`):** Kolom dan endpoint `POST /api/violations/{id}/decide` untuk penetapan status putusan kantor (`Menunggu Review Kantor`, `Terbukti Melanggar`, `Bantahan Diterima / Bebas Sanksi`), jenis sanksi (Teguran Lisan, SP-1, SP-2, SP-3/Skorsing, Pemotongan Poin K3), catatan keputusan, pemberi putusan, dan waktu putusan.
- **Profil Kepatuhan & Akumulasi Poin Pekerja:** Endpoint `GET /api/workers/profiles` dan panel tabel Profil Kepatuhan Pekerja dengan perhitungan poin penalti (Helm 10, Rompi 10, Keduanya 20) serta rekomendasi eskalasi otomatis (1x Teguran, 2x SP-1, 3x SP-2, >=4x SP-3).
- **Penugasan (Assign) Pekerja & Notifikasi Staff:** Endpoint `POST /api/violations/{id}/assign` untuk Admin, panel notifikasi `"MENUNGGU KONFIRMASI ANDA"` pada dashboard Staff, dan isolasi hak jawab agar Staff hanya mengonfirmasi insiden miliknya atau yang belum di-assign.
- **Cetak Berita Acara / Surat Peringatan (Print / Save PDF):** Tombol `"Cetak Berita Acara / SP"` beserta dokumen cetak A4 resmi (`#printDocumentArea` dan `@media print` di `static/styles.css`) dengan kop surat, foto bukti, klarifikasi, putusan sanksi, dan 3 kolom tanda tangan.
- **Keamanan Sesi HMAC & RBAC Backend:** Cookie `HttpOnly` `apd_session` bertanda tangan HMAC-SHA256, `GET /api/auth/me`, `POST /api/auth/logout`, serta proteksi endpoint admin (`require_admin`).
- **Pengujian E2E K3:** `tests/test_k3_workflow.py` dengan 47 asersi terisolasi.

### Fixed
- Mengatasi seluruh temuan audit `BUG-016` s/d `BUG-021` (DOM badge modal tanpa `outerHTML`, RBAC backend, upload aman non-destruktif, proteksi Host/Origin CSRF, sanitasi CSV Formula Injection, validasi `limit`, penutupan koneksi SQLite, dan endpoint I/O sinkron).

## [1.3.0] - 2026-11-30
### Added (dari sinkronisasi `origin/main` commit `2037d55`)
- Sistem login multi-role (`admin` dan `staff`) di `app/main.py` (`POST /api/auth/login`) dan overlay login pada `templates/index.html` serta `static/app.js`.
- Fitur Berita Acara Konfirmasi Pelanggaran APD (`POST /api/violations/{id}/confirm`), migrasi kolom konfirmasi di `app/database.py`, dan modal forensik pada antarmuka.
- Fitur hapus satuan (`DELETE /api/logs/{id}`) dan ekspor laporan CSV kompatibel Excel (`GET /api/reports/export-csv`).
- Penambahan 2 video sampel baru pada `static/uploads/` (`Mining Safety Series Part #1...mp4` dan `_Construction Site Safety Rules...mp4`).

### Known Issues
- Ditemukan temuan BUG-016 hingga BUG-021 pada hasil audit commit `2037d55` (tercatat di `docs/BUG_LOG.MD`).
- Rangkaian uji lokal `tests/run_all_tests.py` mencatat 34/46 lulus karena modul *untracked* lokal (`app/compliance.py`, `tests/`) belum sinkron dengan pembaruan `origin/main`.

## [1.2.0] - 2026-11-16
### Added
- Dokumen RAB Proyek K3 APD (`RAB_PROYEK.md`) dan jadwal Gantt chart format Excel (`RAB_Proyek_APD_K3.xlsx`).
- Sampel video resmi proyek baru: `sample_patroli_apd.mp4`, `sample_proyek_resmi.mp4`, dan video 1080p `sample_konstruksi.mp4`.

### Changed
- Pembaruan model deteksi APD ke `AmirT/ppe-detection-yolov8` (`models/best.pt`) untuk mengeliminasi false positive topi kain.
- Penerapan asymmetric threshold helm 0.65 (`CONF_THRESHOLD_HELMET_POSITIVE`) pada `app/config.py` dan penyesuaian evaluasi pada `app/detector.py`.
- Penyesuaian layout grid antarmuka pengguna, perbaikan overflow tabel riwayat pelanggaran, dan styling batas excel pada `static/styles.css`.
- Sinkronisasi branch lokal dengan remote `origin/main` commit `e71221d`.

## [1.1.0] - 2026-11-03
### Added
- `app/compliance.py`: penilaian APD per orang, pelacakan IoU, konfirmasi 5 dari 8 inferensi, dan cooldown per orang.
- `app/model_scan.py`: pemindaian keamanan berkas model sebelum dimuat.
- Kunci `last_error` pada `/api/status`, label kuning `APD Belum Terverifikasi`, dan batas unggahan 500 MB.
- Pengujian level 2 sampai 6 dan `tests/run_all_tests.py`.

### Changed
- Ambang mengikuti SPEC: pelanggaran 0.45 dan orang 0.50.
- Cooldown dari 5 detik per jenis menjadi 60 detik per orang dan per komponen.
- Unggahan memakai nama buatan server dan dihapus saat diganti atau stream berhenti.
- Kolom Akurasi berganti nama menjadi Keyakinan.
- `download_model.py` hanya memakai daftar repositori tetap dan tidak menimpa model tanpa `--force`.

### Fixed
- Temuan audit pada `docs/BUG_LOG.MD` dan `docs/ERROR_LOG.MD`, kecuali BUG-015 (terbuka) dan BUG-001 (sebagian).

### Known Issues
- BUG-015: akurasi model untuk topi dan baju memerlukan pelatihan ulang.
- BUG-001: pekerja tanpa bukti APD, termasuk sebagian pekerja bertopi, tampil kuning dan tidak dicatat sebagai pelanggaran.
- Webcam asli, tampilan browser, Ctrl+C pada `run.py`, instalasi dari nol tanpa paket global, dan unduhan nyata `download_model.py` belum diuji.
- Tabel anggota tim pada README masih berisi placeholder.

## [1.0.0] - 2026-11-02
### Added
- Clone repositori `https://github.com/makimaa1/sistem-pemantauan-apd.git` ke direktori lokal `C:\Users\Lenovo\sistem-pemantauan-apd`.
- Verifikasi keberadaan modul aplikasi FastAPI (`app/main.py`, `app/detector.py`, `app/database.py`, `app/config.py`).
- Verifikasi skrip peluncur server Uvicorn (`run.py`) dan pengunduh bobot model (`download_model.py`).
- Pembuatan paket dokumentasi standar komprehensif pada folder `docs/` sesuai aturan universal development standards.
- Pengujian kompilasi sintaks Python statis (smoke test level 1) pada seluruh berkas kode.
