# LOG DEFEK DAN LOGIKA FUNGSIONAL (BUG LOG)

| ID Defek | Tanggal | Modul Terdampak | Deskripsi Gejala | Akar Masalah | Status Resolusi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| BUG-000 | 2026-11-02 | System-Wide | Inisialisasi awal repositori | Tidak ada defek logika aktif saat ini | RESOLVED / CLEAN |

| BUG-001 | 2026-11-03 | `app/detector.py` | Pekerja tanpa deteksi APD lolos, helm di meja dihitung, satu kepala bisa berstatus ganda | Mode A tidak mengaitkan APD ke kelas `Person` | PARTIAL: APD dikaitkan ke orang di `app/compliance.py`, tetapi pekerja tanpa bukti APD hanya tampil kuning dan tidak dicatat |
| BUG-002 | 2026-11-03 | `app/detector.py` | Dua pelanggar tercatat satu, orang diam tercatat berulang | Cooldown per jenis pelanggaran | RESOLVED: cooldown per orang |
| BUG-003 | 2026-11-03 | `app/detector.py` | Deteksi satu frame langsung masuk riwayat | Tidak ada konfirmasi temporal | RESOLVED: 5 dari 8 inferensi |
| BUG-004 | 2026-11-03 | `app/main.py` | Unggahan menimpa dan dapat menghapus video sampel, unggahan rusak mematikan stream aktif | Nama klien dipakai sebagai path, stream dihentikan sebelum validasi | RESOLVED |
| BUG-005 | 2026-11-03 | `app/main.py` | Stream dan API macet saat unggah | Operasi memblokir di endpoint `async` | RESOLVED: endpoint `def` |
| BUG-006 | 2026-11-03 | `app/config.py` | Ambang berbeda dari SPEC | Nilai 0.35 dan 0.45 tidak sinkron | RESOLVED: 0.45 dan 0.50 |
| BUG-007 | 2026-11-03 | `static/app.js` | Nama berkas masuk `innerHTML` tanpa escape (stored XSS) | Tidak ada sanitasi dan escape | RESOLVED |
| BUG-008 | 2026-11-03 | `app/main.py` | Situs lain berpotensi menyalakan webcam atau mengunggah video | Tidak ada pemeriksaan Host dan Origin | RESOLVED |
| BUG-009 | 2026-11-03 | `download_model.py` | Model hasil pencarian publik langsung dimuat dan dapat menimpa `best.pt` | Pencarian dinamis dan `force` diabaikan | RESOLVED |
| BUG-010 | 2026-11-03 | `.gitignore` | Unggahan `.mp4` bisa ikut ter-commit | Pola `.mp4` tidak ada | RESOLVED |
| BUG-011 | 2026-11-03 | `app/database.py` | `limit=-1` mengembalikan semua baris, koneksi tidak ditutup | Tidak ada validasi, `with` hanya commit | RESOLVED |
| BUG-012 | 2026-11-03 | `templates/index.html` | Kolom Akurasi menampilkan confidence | Label keliru | RESOLVED: label Keyakinan |
| BUG-013 | 2026-11-03 | `app/detector.py` | Stop macet 2 detik (regresi saat perbaikan) | Worker menunggu kunci yang dipegang `stop()` | RESOLVED, ditemukan oleh pengujian |
| BUG-014 | 2026-11-03 | `app/detector.py` | Batas kegagalan frame tidak pernah tercapai (regresi saat perbaikan) | Frame sela mereset penghitung | RESOLVED, ditemukan oleh pengujian |
| BUG-015 | 2026-11-03 | `models/best.pt` | Topi terbaca helm, kaus terang terbaca rompi, rompi oranye ditandai Tanpa Rompi | Model tidak memiliki contoh pembeda | OPEN: perlu pelatihan ulang |
| BUG-016 | 2026-11-30 | `static/app.js` | Badge status di header modal & summary tidak berubah saat modal dibuka kedua kali | Penggunaan `.outerHTML = getStatusBadge(...)` menghapus `id` dan memutus referensi DOM | RESOLVED: diganti update `textContent` dan `className` |
| BUG-017 | 2026-11-30 | `app/main.py` | Endpoint sensitif (`DELETE /api/logs`, `upload`, `webcam`, `stop`) bisa diakses tanpa login/role Admin | Autentikasi role hanya di `sessionStorage` frontend tanpa verifikasi token/sesi di backend | RESOLVED: sesi HMAC cookie/token + `require_admin` & isolasi staff |
| BUG-018 | 2026-11-30 | `app/main.py` | Unggahan file bernama `sample_konstruksi.mp4` yang rusak menimpa lalu menghapus video sampel asli; tidak ada batas ukuran file & proteksi CSRF | `upload_video` memakai nama file klien langsung dan tidak memvalidasi `Origin`/`Host`/ukuran | RESOLVED: `upload_<uuid>`, batas 500 MB, `security_guard_middleware` |
| BUG-019 | 2026-11-30 | `app/main.py` | Potensi CSV/Formula Injection saat membuka hasil ekspor di Excel; `limit=-1` pada `/api/logs` diterima | `export_violations_csv` tidak mensanitasi awalan `=`, `+`, `-`, `@`; `limit` tanpa batas min/max | RESOLVED: `sanitize_csv_cell` & `Query(default=50, ge=1, le=500)` |
| BUG-020 | 2026-11-30 | `app/database.py` | Kebocoran koneksi SQLite; kolom kosong hasil ekspor tidak berubah menjadi `-` | `with _get_connection()` tidak memanggil `conn.close()`; `COALESCE(col, '-')` tidak menangkap string kosong `''` | RESOLVED: `@contextmanager` + `finally: conn.close()` & `NULLIF` |
| BUG-021 | 2026-11-30 | `app/main.py`, `templates/index.html` | Operasi sinkron I/O di endpoint `async def`; staf bisa memilih status `Dibatalkan Admin` & ubah nama pekerja lain | Endpoint I/O berat memakai `async def`; modal form tidak membatasi opsi berdasar role | RESOLVED: endpoint `def` sync threadpool, isolasi UI & backend |
