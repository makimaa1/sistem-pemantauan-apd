# STRUKTUR DIREKTORI DAN BERKAS PROYEK

```
sistem-pemantauan-apd/
|-- .gitignore                  # Proteksi data sensitif dan artefak runtime
|-- ARCHITECTURE.md             # Arsitektur dan kontrak REST API
|-- RAB_PROYEK.md               # Rincian Anggaran Biaya proyek sistem APD K3
|-- RAB_Proyek_APD_K3.xlsx      # Berkas spreadsheet RAB dan Gantt Chart
|-- README.md                   # Petunjuk umum repositori
|-- SPEC.md                     # Spesifikasi fungsional
|-- TASKS.md                    # Daftar pekerjaan implementasi awal
|-- UI_SPEC.md                  # Spesifikasi antarmuka
|-- download_model.py           # Pengunduh model dari repositori yang ditentukan
|-- requirements.txt            # Dependensi Python
|-- run.py                      # Peluncur server Uvicorn
|-- app/
|   |-- __init__.py
|   |-- compliance.py           # Penilaian APD per orang, konfirmasi, dan cooldown
|   |-- config.py               # Path, ambang, dan konstanta
|   |-- database.py             # Operasi SQLite
|   |-- detector.py             # Worker video dan inferensi YOLOv8
|   |-- main.py                 # Rute FastAPI dan middleware keamanan
|   |-- model_scan.py           # Pemindaian keamanan berkas model
|-- docs/                       # Dokumentasi teknis
|-- models/
|   |-- .gitkeep
|   |-- best.pt                 # Bobot model APD
|-- static/
|   |-- app.js                  # Logika antarmuka
|   |-- styles.css              # Gaya antarmuka
|   |-- captures/               # Bukti pelanggaran (diabaikan git)
|   |-- uploads/                # Video sampel dan unggahan sementara
|-- templates/
|   |-- index.html              # Halaman dashboard ruang kontrol
|   |-- print_report.html       # Halaman cetak Berita Acara & Surat Peringatan K3
|-- tests/
    |-- README.MD               # Arsitektur dan perintah pengujian
    |-- TEST_LOG.MD             # Log hasil pengujian
    |-- _support.py             # Pelapor asersi dan isolasi data uji
    |-- run_all_tests.py        # Menjalankan seluruh level
    |-- test_import_smoke.py    # Level 1
    |-- test_compliance.py      # Level 2
    |-- test_live_server.py     # Level 3
    |-- test_state.py           # Level 4
    |-- test_security.py        # Level 5
    |-- test_feature_integrity.py # Level 6
```
