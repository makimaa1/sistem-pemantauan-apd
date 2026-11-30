# PANDUAN PEMELIHARAAN SISTEM (MAINTENANCE GUIDE)

## 1. Pembersihan Tangkapan Layar
Gunakan tombol Bersihkan Riwayat, atau arsipkan isi `static/captures/` setiap 30 hari. Jangan menghapus `.gitkeep`.

## 2. Basis Data SQLite
- Lokasi: `apd_monitor.db` pada root proyek.
- Cadangkan sebelum mengubah skema, lalu jalankan `VACUUM;` secara berkala.

## 3. Unggahan
Berkas `upload_*` di `static/uploads/` dikelola otomatis dan dibersihkan saat server menyala. Jangan menamai berkas lain dengan pola tersebut.

## 4. Pembaruan Model
1. Evaluasi model baru pada foto topi, baju terang, dan APD asli sebelum dipakai.
2. Pastikan lolos `scan_model_file` dari `app/model_scan.py`.
3. Jalankan `python tests/run_all_tests.py`.
4. Jika model baru memuat kelas lain, perbarui allowlist hanya setelah memeriksa isinya.

## 5. Pengujian Berkala
Jalankan `python tests/run_all_tests.py` setelah setiap perubahan, lalu catat hasilnya pada `tests/TEST_LOG.MD`.
