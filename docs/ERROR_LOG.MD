# LOG KESALAHAN RUNTIME DAN CRASH (ERROR LOG)

| ID Error | Timestamp | Komponen | Tipe Exception | Pesan Kesalahan | Status Mitigasi |
| :--- | :--- | :--- | :--- | :--- | :--- |
| ERR-000 | 2026-11-02 23:16 | Git Client | None | Initial repository clone operation clean | RESOLVED / CLEAN |

| ERR-001 | 2026-11-03 | `app/detector.py` | Exception di worker | Kegagalan mencatat pelanggaran mematikan thread, status tetap AKTIF | RESOLVED: isolasi error dan `last_error` |
| ERR-002 | 2026-11-03 | `app/detector.py` | Kamera terputus | Gambar beku berstatus AKTIF tanpa pesan | RESOLVED: batas 3 detik lalu SIAGA |
| ERR-003 | 2026-11-03 | `app/detector.py` | Race condition thread | Worker lama hidup kembali setelah timeout `join` | RESOLVED: stop event dan capture per worker |
| ERR-004 | 2026-11-03 | `app/detector.py` | Exception saat startup | Server gagal menyala jika `best.pt` hilang dan laptop offline | RESOLVED: server tetap menyala tanpa model |
