# LOG AUDIT PENGUJIAN SISTEM (TEST LOG)

| Tanggal Eksekusi | Tingkat Pengujian | Berkas Uji | Hasil Asersi | Rasio Kelulusan | Status Akhir |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-11-02 23:20 | Level 1 (Static & Smoke) | `tests/test_import_smoke.py` | 7 Passed, 0 Failed | 7/7 (100%) | PASSED |
| 2026-11-02 | Level 1-6 | `tests/run_all_tests.py` | 228 Passed, 1 Failed | 228/229 (99.6%) | FAILED: 1 asersi Level 4, nama asersi tidak tersimpan dan belum terjelaskan |
| 2026-11-03 00:03 | Level 1-6 | `tests/run_all_tests.py` | 229 Passed, 0 Failed | 229/229 (100.0%) | PASSED |
| 2026-11-03 00:05 | Level 1-6 | `tests/run_all_tests.py` | 229 Passed, 0 Failed | 229/229 (100.0%) | PASSED |
| 2026-11-03 00:08 | Level 1-6 | `tests/run_all_tests.py` | 229 Passed, 0 Failed | 229/229 (100.0%) | PASSED |
| 2026-11-03 | Level 2 | `tests/test_training_pipeline.py` | 61 Passed, 0 Failed | 61/61 (100.0%) | PASSED |
| 2026-11-03 | Level 3 (Manual) | `python run.py` dengan venv baru: halaman, status, video sampel, stop, hapus riwayat | 8 Passed, 0 Failed | 8/8 (100.0%) | PASSED |
| 2026-11-30 21:38 | Level 2, 3, 4, 5 | `tests/test_k3_workflow.py` (RBAC, Upload, Alur 3 Tahap K3, Poin, Cetak SP, Bug Audit) | 47 Passed, 0 Failed | 47/47 (100.0%) | PASSED |
| 2026-11-30 21:38 | Integrasi DB Nyata | Migrasi `apd_monitor.db` (34 baris) & verifikasi `GET /api/status`, `GET /api/workers/profiles` | 2 Passed, 0 Failed | 2/2 (100.0%) | PASSED |
| 2026-11-30 22:02 | E2E 4 Skenario (`origin/main e0f4492`) | Uji CCTV sampel nyata, Assign Sofyan Agung, Konfirmasi Staff, Sanksi SP-1 (15 poin), Cetak SP, Lock Final | 16 Passed, 0 Failed | 16/16 (100.0%) | PASSED |
