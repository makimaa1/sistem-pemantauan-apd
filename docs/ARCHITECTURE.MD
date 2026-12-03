# SYSTEM ARCHITECTURE

## 1. Arsitektur Komponen
```
+-----------------------------------------------------------+
|              Browser (Dashboard, MJPEG, REST)             |
+-----------------------------+-----------------------------+
                              | HTTP (hanya host lokal)
+-----------------------------v-----------------------------+
|  FastAPI (app/main.py): TrustedHost, SameOrigin, rute     |
+--------------+------------------------------+-------------+
               |                              |
+--------------v---------------+  +-----------v-------------+
| VideoStreamManager           |  | SQLite (app/database.py)|
| (app/detector.py)            |  | Bukti: static/captures  |
| - Worker thread per stream   |  | Unggahan: static/uploads|
| - Inferensi YOLOv8           |  +-------------------------+
+--------------+---------------+
               |
+--------------v---------------+  +-------------------------+
| Logika kepatuhan             |  | Pemindai model          |
| (app/compliance.py)          |  | (app/model_scan.py)     |
+------------------------------+  +-------------------------+
```

## 2. Alur Data
1. OpenCV membaca frame dari file atau webcam pada worker thread.
2. Frame diperkecil hingga lebar maksimal 960 piksel.
3. YOLOv8 berjalan setiap 2 frame.
4. `evaluate_frame` mengaitkan APD ke kotak `Person` dan menetapkan status `ok`, `missing`, atau `unknown`.
5. `ComplianceTracker` melacak orang dengan IoU, mengonfirmasi pelanggaran (5 dari 8 inferensi), dan menerapkan cooldown per orang.
6. Pelanggaran terkonfirmasi disimpan sebagai gambar dan baris SQLite.
7. Frame beranotasi dikirim ke browser melalui MJPEG.

## 3. Keputusan Arsitektur
- Model dengan kelas `NO-*` (Mode A): orang tanpa bukti APD berstatus `unknown` dan tidak dicatat, karena aturan sebaliknya menghasilkan 3 pelanggaran palsu pada video patuh penuh.
- Filter warna tidak digunakan: pengukuran menunjukkan kaus terang memiliki warna hi-vis lebih tinggi daripada rompi asli, dan topi pet tumpang tindih dengan helm. Sampelnya kecil (2 kotak kaus dan 9 kotak topi pet), sehingga keputusan ini dapat ditinjau ulang dengan data lebih banyak.
- Setiap worker memiliki `VideoCapture`, tracker, dan stop event sendiri, sehingga worker lama yang lambat tidak mengganggu stream baru.
- Endpoint yang memblokir memakai `def` agar berjalan di threadpool dan tidak menghentikan stream MJPEG.

## 4. Autentikasi Sesi, RBAC, & Endpoint K3 Lanjutan
- `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`: otentikasi berbasis cookie `apd_session` bertanda tangan HMAC-SHA256 (`HttpOnly`, `SameSite=Lax`) serta dukungan header token.
- `POST /api/violations/{id}/assign` (`admin`): menugaskan insiden ke pekerja tertentu.
- `POST /api/violations/{id}/confirm` (`staff` / `admin`): menyimpan hak jawab pekerja dengan isolasi kepemilikan ketat untuk peran `staff`.
- `POST /api/violations/{id}/decide` (`admin`): menetapkan keputusan final kantor dan jenis sanksi resmi.
- `GET /api/workers/profiles` (`staff` / `admin`): rekap poin penalti, akumulasi pelanggaran terbukti, sanksi terakhir, dan rekomendasi eskalasi.
- `GET /api/reports/export-csv` (`staff` / `admin`): menghasilkan laporan 16 kolom UTF-8 BOM yang disanitasi dari Formula Injection.
