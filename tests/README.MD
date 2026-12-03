# ARSITEKTUR DAN PETUNJUK PENGUJIAN (TEST SUITE)

## 1. Lingkup Pengujian
Pengujian memakai folder sementara, sehingga database, foto bukti, dan video asli tidak berubah. Webcam asli tidak dinyalakan: kondisi kamera diuji dengan kamera tiruan.

## 2. Cara Menjalankan Pengujian
Jalankan dari direktori root proyek:
```bash
pip install httpx
python tests/run_all_tests.py
```

## 3. Tingkatan Pengujian
1. Level 1, `test_import_smoke.py`: keberadaan berkas, sintaks, dan impor dinamis.
2. Level 2, `test_compliance.py`: logika kepatuhan, konfirmasi, dan cooldown.
3. Level 3, `test_live_server.py`: Uvicorn nyata, model nyata, MJPEG, dan unggah.
4. Level 4, `test_state.py`: transisi status, kamera terputus, dan fallback model.
5. Level 5, `test_security.py`: unggahan, XSS, CSRF, parameter, dan pemindaian model.
6. Level 6, `test_feature_integrity.py`: kontrak API, antarmuka, dan video sampel.

## 4. Batasan
Pengujian tidak membuktikan akurasi model terhadap topi dan baju biasa. Lihat `docs/TROUBLESHOOTING.MD` bagian 1.
