# Execution Plan & Verification Checklist

Kerjakan proyek secara berurutan per fase. Jangan melompat ke fase berikutnya sebelum verifikasi fase saat ini berhasil tanpa error.

- [x] **Phase 1: Inisialisasi Proyek & Database**
  1. Buat struktur direktori lengkap beserta `requirements.txt`.
  2. Buat `app/config.py` dan `app/database.py` (mode WAL, fungsi `init_db`, `insert_violation`, `get_recent_violations`, `get_violation_stats`, `clear_all_violations`).
  3. **Verifikasi Mandiri**: Pastikan SQLite berjalan tanpa error dan mengembalikan statistik awal.

- [x] **Phase 2: Engine Computer Vision & Background Streamer**
  1. Buat `app/detector.py` berisi `VideoStreamManager` lengkap dengan deteksi adaptif 3 mode (Mode A kelas negatif, Mode B pengecekan area kepala/badan pekerja, Mode C fallback COCO), frame resize maks 960px, `INFERENCE_STRIDE = 2` dengan cache kotak anti-flicker, frame pacing sesuai FPS video, auto-loop MP4, cooldown 5 detik per jenis pelanggaran, serta generator frame kanvas siaga.
  2. **Verifikasi Mandiri**: Pastikan model termuat dan menghasilkan bytes JPEG valid.

- [x] **Phase 3: Backend FastAPI & REST Endpoints**
  1. Buat `app/main.py` sesuai seluruh kontrak endpoint di `ARCHITECTURE.md` dan hubungkan static files (`/static`) serta template Jinja2.
  2. **Verifikasi Mandiri**: Pastikan `GET /`, `GET /api/status`, dan `GET /api/logs` mengembalikan HTTP `200`.

- [x] **Phase 4: Antarmuka Ruang Kontrol Lokal**
  1. Buat `static/styles.css`, `templates/index.html`, dan `static/app.js` tanpa CDN eksternal dan tanpa emoji.
  2. Buat `README.md` berbahasa Indonesia.

- [x] **Phase 5: Sistem Multi-Role Login, Berita Acara Konfirmasi K3, & Ekspor Laporan Excel**
  1. Tambahkan sistem autentikasi 2-role (`admin` dan `staff`) dengan akun demo (`admin`, `agung`, `abid`, `jeremy`, `staff` dengan password `123`).
  2. Tambahkan kolom dan fungsi konfirmasi pelanggaran pihak terlanggar di `app/database.py` dan endpoint `POST /api/violations/{id}/confirm`.
  3. Tambahkan fitur hapus rekaman insiden satuan (`DELETE /api/logs/{id}`) dan hapus keseluruhan (`DELETE /api/logs`).
  4. Tambahkan endpoint ekspor laporan CSV berformat UTF-8 BOM (`GET /api/reports/export-csv`).

- [x] **Phase 6: Alur Sanksi Kantor, RBAC Backend, Kalibrasi Deteksi, & Rombak Total UI/UX**
  1. **Alur Sanksi & Putusan Kantor**: Tambahkan 6 kolom sanksi (`office_decision`, `sanction_level`, `sanction_points`, `office_notes`, `decided_by`, `decided_at`), endpoint `POST /api/violations/{id}/sanction`, `POST /api/violations/{id}/assign`, `GET /api/workers/summary`, dan surat cetak resmi `GET /api/violations/{id}/print` (`templates/print_report.html`).
  2. **Keamanan RBAC Backend**: Terapkan validasi token sesi (`X-Auth-Token`), proteksi endpoint Admin (`401`/`403`), isolasi tampilan Staff (*Insiden Saya* vs *Belum Diidentifikasi*), serta kunci konfirmasi otomatis setelah putusan final kantor.
  3. **Kalibrasi Deteksi APD**: Naikkan threshold Helm (`0.78`), Tanpa Helm (`0.50`), Tanpa Rompi (`0.58`), tambahkan *Torso Visibility Guard*, *IoU Conflict Resolver* (`>= 0.30`), dan *Multi-Frame Confirmation* (3 frame berturut-turut), serta kurasi 5 video sampel akurat (`GET /api/stream/samples`).
  4. **Rombak Total UI/UX**: Terapkan desain *Samsara × Linear Warm-Stone & Matte-Charcoal* dengan 4 view di sidebar (*Monitor & Ringkasan*, *Riwayat Insiden*, *Galeri Bukti*, *Rekap Pekerja & Sanksi*), *Command Palette* (`Ctrl + K`), *Executive Safety Scorecard*, dan modal Berita Acara 2-Tahap.
  5. **Verifikasi Akhir**: Uji E2E RBAC & alur sanksi (`REALISTIC_WORKFLOW_E2E_PASSED`), 107/107 DOM ID cocok, dan `node --check` 0 error.

- [x] **Phase 7: Penyelarasan RAB & Perbaikan Bug UI Ruang Kontrol**
  1. **Perbaikan Bug UI (`static/app.js`)**: Update langsung kotak ringkasan konfirmasi (`confirmedSummaryBox`) setelah submit Tahap 01, reset filter pencarian/status saat berganti akun (`applyUserPermissions`), dan sinkronisasi label pekerja saat penetapan sanksi Tahap 02 (`node --check` 0 error).
  2. **Penyelarasan RAB (`RAB_PROYEK.md` & `RAB_Proyek_APD_K3.xlsx`)**: Pembaruan rincian anggaran SDM, perangkat keras (Printer Kantor K3), perangkat lunak arsip SP, operasional kertas kop SP, serta pembaruan 10 aktivitas WBS & Gantt Chart agar selaras dengan sistem RBAC, Berita Acara 2-Tahap, Cetak SP, dan kalibrasi deteksi APD terbaru.
  3. **Verifikasi Ulang**: Uji E2E 4 langkah (Admin putar sampel & tugaskan ke Sofyan Agung $\rightarrow$ Agung konfirmasi $\rightarrow$ Admin tetapkan SP-1 15 poin, Cetak SP, & Rekap Pekerja $\rightarrow$ Agung melihat status SP-1 dan form terkunci `403 Forbidden`).

- [x] **Phase 8: Pemisahan Tugas 3-Role (*Segregation of Duties*), Privasi Staff, Deduplikasi Video, & Excel `.xlsx`**
  1. **3-Role Anti-Curang (`operator`, `staff`, `manager`)**: Pisahkan wewenang Operator CCTV (kontrol kamera, identifikasi pekerja, usulan sanksi), Pekerja Lapangan (hanya terlapor yang bisa isi konfirmasi), dan Manajer K3 / Validator Pihak Ketiga (pengesahan final SP, hapus log) dengan 4 kolom migrasi baru (`assigned_by`, `assigned_at`, `proposed_sanction`, `operator_notes`) serta 3 kolom tanda tangan & stempel DRAFT/VALID di `print_report.html`.
  2. **Isolasi Privasi Ketat Antar-Staff**: Kunci `/api/logs` (`exact_worker`), `/api/workers/summary`, `/api/violations/{id}/print`, dan `/api/reports/export-csv` di backend + pembersihan DOM & `lastLogSignature = null` saat ganti akun.
  3. **Perbaikan Deteksi Kepala & Anti-Spam Video**: Kalibrasi threshold aktual `best.pt` (`Helm >= 0.55`, `Tanpa Helm >= 0.32`), tambah *Person-Head Fallback* untuk webcam close-up, deduplikasi 1x per jenis pelanggaran per pemutaran file video, dan cooldown `15 detik` untuk webcam live.
  4. **Upgrade Ekspor Microsoft Excel Asli (`.xlsx`)**: Ganti ekspor CSV menjadi workbook `.xlsx` 2-sheet (*Log Pelanggaran APD* 20 kolom + *Rekap Poin Pekerja*) menggunakan `openpyxl` (`requirements.txt` diperbarui).
  5. **Verifikasi E2E Lengkap**: Lulus `3_ROLE_SOD_E2E_PASSED`, `STAFF_PRIVACY_LOCK_E2E_PASSED`, `VIDEO_DEDUP_PASSED`, dan `EXCEL_AND_ALL_STAFF_PRIVACY_PASSED`.
