# Functional Specification: Sistem Pemantauan Kepatuhan APD

## 1. Tujuan Sistem
Aplikasi web lokal untuk mendeteksi kepatuhan pemakaian Alat Pelindung Diri (Helm Proyek dan Rompi Keselamatan) secara otomatis dari rekaman video MP4 maupun kamera webcam lokal, lengkap dengan penyimpanan bukti tangkapan layar, **alur konfirmasi pekerja, keputusan & pemberian sanksi oleh pihak kantor (Teguran / SP-1 / SP-2 / SP-3 + poin penalti), rekap kepatuhan pekerja, cetak Berita Acara / SP, dan ekspor laporan Excel (CSV)**.

## 2. Alur Kerja Utama (Multi-Role & Realistis)
1. **Autentikasi Multi-Role (`admin` & `staff`)**:
   - Pengguna masuk menggunakan akun **Admin (Pengawas K3)** atau **Staff (Pekerja Lapangan)** dengan validasi token sesi (`X-Auth-Token`).
2. **Pemantauan Kamera & Deteksi AI (Khusus Admin)**:
   - **Pilih Video Sampel Terkurasi**: Memutar 5 video sampel berakurasi tinggi (`70%–77%`) secara auto-loop.
   - **Unggah Video MP4**: Memuat rekaman CCTV proyek (otomatis menghentikan stream lama agar aman dari file lock Windows).
   - **Kamera Lokal (Webcam)**: Membuka kamera indeks `0` secara real-time.
   - **Hentikan Stream**: Melepaskan resource OpenCV dan mereset streak deteksi.
3. **Alur Tindak Lanjut Pelanggaran 2-Tahap**:
   - **Identifikasi Pekerja (Admin)**: Tangkapan CCTV awal berstatus `Belum Diidentifikasi (CCTV)`. Admin dapat menugaskannya ke pekerja tertentu (`POST /api/violations/{id}/assign`) tanpa memalsukan konfirmasi.
   - **Tahap 01 — Konfirmasi Pekerja (Staff)**: Saat Staff login, tampilan otomatis terisolasi ke *Insiden Saya* (dengan opsi terpisah untuk mengklaim insiden *Belum Diidentifikasi*). Staff hanya dapat memilih `Dikonfirmasi (Mengakui)` atau `Bantahan / Klarifikasi` beserta alasan lapangan.
   - **Tahap 02 — Keputusan & Sanksi Kantor (Admin)**: Admin meninjau klarifikasi pekerja lalu menetapkan putusan final (`Terbukti Melanggar` / `Bantahan Diterima`) beserta tingkat sanksi (`Teguran Lisan` 5 poin, `SP-1` 15 poin, `SP-2` 30 poin, `SP-3 / Skorsing` 50 poin) dan catatan pengawas.
   - **Kunci Final**: Setelah kantor menetapkan putusan final, Staff tidak dapat lagi mengubah konfirmasinya (`403 Forbidden`).
4. **Rekap Kepatuhan, Cetak SP, & Ekspor Excel**:
   - **Rekap Pekerja & Sanksi**: Menghitung akumulasi pelanggaran terbukti, total poin penalti, dan rekomendasi eskalasi sanksi otomatis.
   - **Cetak Berita Acara / SP**: Dokumen HTML siap cetak / simpan PDF dengan foto bukti, klarifikasi, putusan sanksi, dan kolom tanda tangan.
   - **Ekspor CSV**: Mengunduh laporan 16 kolom berformat UTF-8 BOM kompatibel Microsoft Excel.

## 3. Logika Deteksi Adaptif & Filter Akurasi
Modul detektor membaca `model.names`, menormalisasi teks, dan memilih mode otomatis:

### Mode A: Model Kelas Pelanggaran Eksplisit (`best.pt`)
- `Helm` positif: confidence ≥ `0.78` (kotak hijau `#16A34A`, ketat agar topi kain tidak lolos sebagai helm).
- `Rompi` positif: confidence ≥ `0.50` (kotak hijau `#16A34A`).
- `Tanpa Helm`: confidence ≥ `0.50` (kotak merah `#DC2626`).
- `Tanpa Rompi`: confidence ≥ `0.58` (kotak merah `#DC2626`) + **Torso Visibility Guard** (menolak deteksi palsu pada close-up kepala/bahu di webcam).
- **IoU Conflict Resolver (`IoU >= 0.30`)**: Jika kelas positif dan negatif saling tumpang tindih pada objek sama, hanya prediksi dengan confidence tertinggi yang dipertahankan.

### Mode B: Body Estimation (`person` + APD positif)
Memetakan area kepala dan torso dari kotak `person` untuk mengecek keberadaan helm & rompi.

### Mode C: Fallback (`yolov8n.pt`)
Menggambar kotak kuning `Person (Mode Fallback)` tanpa mencatat pelanggaran palsu ke database.

## 4. Aturan Pencatatan Bukti & Anti-False-Positive
1. **Multi-Frame Confirmation**: Pelanggaran hanya dicatat ke SQLite dan disimpan fotonya jika muncul konsisten minimal **3 frame inferensi berturut-turut**.
2. **Cooldown 5.0 Detik**: Cooldown terpisah per jenis pelanggaran agar tidak menimbulkan spam tangkapan layar.
3. Foto bukti disimpan ke `static/captures/violation_YYYYMMDD_HHMMSS_mmm.jpg`.
4. Admin dapat menghapus insiden satuan maupun mereset seluruh riwayat beserta file fotonya.
