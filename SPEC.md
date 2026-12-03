# Functional Specification: Sistem Pemantauan Kepatuhan APD

## 1. Tujuan Sistem
Aplikasi web lokal untuk mendeteksi kepatuhan pemakaian Alat Pelindung Diri (Helm Proyek dan Rompi Keselamatan) secara otomatis dari rekaman video MP4 maupun kamera webcam lokal, lengkap dengan penyimpanan bukti tangkapan layar, **alur 3-role anti-curang (*Segregation of Duties*: Operator CCTV → Konfirmasi Pekerja → Validasi & Pengesahan Manajer K3), isolasi privasi antar-pekerja, cetak Berita Acara / SP 3 tanda tangan, dan ekspor laporan Microsoft Excel (`.xlsx`) 2-sheet**.

## 2. Alur Kerja Utama (3-Role Segregation of Duties)
1. **Autentikasi 3-Role (`operator`, `staff`, `manager`)**:
   - Validasi token sesi (`X-Auth-Token` / query `?token=` untuk tab cetak & ekspor Excel).
2. **Pemantauan Kamera & Deteksi AI (Khusus `operator`)**:
   - **Pilih Video Sampel Terkurasi**: Memutar 5 video sampel berakurasi tinggi (`70%–77%`) secara auto-loop dengan deduplikasi 1x pencatatan per jenis pelanggaran per pemutaran.
   - **Unggah Video MP4**: Memuat rekaman CCTV proyek (otomatis menghentikan stream lama agar aman dari file lock Windows).
   - **Kamera Lokal (Webcam)**: Membuka kamera indeks `0` secara real-time dengan cooldown 15 detik.
   - **Hentikan Stream**: Melepaskan resource OpenCV dan mereset streak & deduplikasi deteksi.
3. **Alur Tindak Lanjut Pelanggaran 3-Tahap**:
   - **Tahap 01 — Pelaporan & Usulan (`operator`)**: Operator menugaskan tangkapan CCTV ke pekerja terkait (`POST /api/violations/{id}/assign`), mengisi catatan lapangan, dan mengajukan usulan sanksi (draft). Operator tidak dapat mengedit konfirmasi pekerja, tidak dapat mengesahkan SP final, dan tidak dapat menghapus log.
   - **Tahap 02 — Konfirmasi & Klarifikasi (`staff`)**: Privasi ketat — Staff hanya melihat insiden, rekap poin, dan SP miliknya sendiri (`exact_worker` di backend + pembersihan cache DOM saat ganti akun). Hanya pekerja terlapor (`require_staff`) yang dapat memilih `Dikonfirmasi (Mengakui)` atau `Bantahan / Klarifikasi`.
   - **Tahap 03 — Validasi Pihak Ketiga & Pengesahan (`manager`)**: Manajer K3 meninjau silang bukti CCTV, usulan Operator, dan klarifikasi Pekerja, lalu mengesahkan keputusan final (`Terbukti Melanggar` / `Bantahan Diterima` / `Dibatalkan (False Positive)`) beserta tingkat sanksi (`Teguran Lisan` 5 poin, `SP-1` 15 poin, `SP-2` 30 poin, `SP-3 / Skorsing` 50 poin).
   - **Kunci Final**: Setelah disahkan Manajer K3, laporan Operator maupun konfirmasi Staff terkunci permanen (`403 Forbidden`).
4. **Rekap Kepatuhan, Cetak SP, & Ekspor Excel (`.xlsx`)**:
   - **Rekap Pekerja & Sanksi**: Menghitung akumulasi pelanggaran terbukti, total poin penalti, dan rekomendasi eskalasi sanksi (Staff hanya melihat baris pribadinya).
   - **Cetak Berita Acara / SP**: Dokumen HTML siap cetak / simpan PDF dengan stempel **DRAFT** vs **DISAHKAN ATASAN (VALID)** dan **3 kolom tanda tangan terpisah** (*Operator Pelapor*, *Pekerja Terlapor*, *Validator/Manajer K3*).
   - **Ekspor Microsoft Excel (`.xlsx`)**: File `.xlsx` asli (`openpyxl`) 2-sheet (*Log Pelanggaran APD* 20 kolom + *Rekap Poin Pekerja*) khusus Operator & Manajer.

## 3. Logika Deteksi Adaptif & Filter Akurasi
Modul detektor membaca `model.names`, menormalisasi teks, dan memilih mode otomatis:

### Mode A: Model Kelas Pelanggaran Eksplisit (`best.pt`)
- `Helm` positif: confidence ≥ `0.55` (kotak hijau `#16A34A`, dikalibrasi sesuai distribusi aktual `best.pt`).
- `Rompi` positif: confidence ≥ `0.48` (kotak hijau `#16A34A`).
- `Tanpa Helm`: confidence ≥ `0.32` (kotak merah `#DC2626`) + **Person-Head Fallback** untuk close-up webcam.
- `Tanpa Rompi`: confidence ≥ `0.55` (kotak merah `#DC2626`) + **Torso Visibility Guard** (menolak deteksi palsu pada close-up kepala/bahu di webcam).
- **IoU Conflict Resolver (`IoU >= 0.30`)**: Jika kelas positif dan negatif saling tumpang tindih pada objek sama, hanya prediksi dengan confidence tertinggi yang dipertahankan.

### Mode B: Body Estimation (`person` + APD positif)
Memetakan area kepala dan torso dari kotak `person` untuk mengecek keberadaan helm & rompi.

### Mode C: Fallback (`yolov8n.pt`)
Menggambar kotak kuning `Person (Mode Fallback)` tanpa mencatat pelanggaran palsu ke database.

## 4. Aturan Pencatatan Bukti & Anti-False-Positive
1. **Multi-Frame Confirmation**: Pelanggaran hanya dicatat ke SQLite dan disimpan fotonya jika muncul konsisten minimal **3 frame inferensi berturut-turut**.
2. **Per-Video Deduplication & Cooldown 15 Detik**: File video (sampel/upload) maksimal mencatat 1x per jenis pelanggaran per pemutaran; webcam live menggunakan cooldown 15 detik agar tidak menimbulkan spam tangkapan layar.
3. Foto bukti disimpan ke `static/captures/violation_YYYYMMDD_HHMMSS_mmm.jpg`.
4. Hanya **Manajer K3 (`manager`)** yang dapat menghapus insiden satuan maupun mereset seluruh riwayat beserta file fotonya (Operator & Staff diblokir `403`).
