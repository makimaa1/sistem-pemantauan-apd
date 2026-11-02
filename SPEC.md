# Functional Specification: Sistem Pemantauan Kepatuhan APD

## 1. Tujuan Sistem
Aplikasi web lokal untuk mendeteksi kepatuhan pemakaian Alat Pelindung Diri (Helm Proyek dan Rompi Keselamatan) secara otomatis dari rekaman video MP4 maupun kamera webcam lokal, lengkap dengan penyimpanan bukti tangkapan layar dan pencatatan waktu pelanggaran.

## 2. Alur Kerja Utama
1. Aplikasi berjalan secara lokal dan langsung menampilkan antarmuka ruang kontrol tanpa halaman login.
2. Pengguna dapat memilih salah satu sumber input:
   - **Unggah Video MP4**: Untuk simulasi rekaman CCTV area proyek. Video MP4 yang diunggah harus berputar berulang otomatis (auto-loop) saat mencapai akhir durasi agar pemantauan tidak terputus.
   - **Kamera Lokal (Webcam)**: Membuka kamera perangkat (indeks 0) secara langsung.
   - **Hentikan Stream**: Memutus pembacaan kamera/video dan melepaskan resource OpenCV secara bersih.
3. Sistem memproses stream video menggunakan model YOLOv8 (`models/best.pt`). Jika file `models/best.pt` belum tersedia di folder, sistem wajib otomatis beralih menggunakan `yolov8n.pt` (mode fallback) tanpa mengalami crash, serta menampilkan status model yang sedang aktif di layar.

## 3. Logika Deteksi Adaptif (Wajib Diimplementasikan)
Karena penamaan kelas pada berbagai model YOLOv8 APD dapat berbeda, modul detektor wajib membaca `model.names` saat inisialisasi, menormalisasi teks (huruf kecil, ganti `-` dan `_` menjadi spasi), lalu memilih mode secara otomatis:

### Mode A: Model Memiliki Kelas Pelanggaran Eksplisit
Aktif jika `model.names` mengandung kata kunci negatif seperti `no hardhat`, `no helmet`, `without helmet`, `no safety vest`, `no vest`, atau `without vest`.
- Deteksi dengan confidence minimal `0.45` pada kelas positif (`hardhat`, `helmet`, `safety vest`, `vest`) digambar dengan kotak hijau (`#16A34A`).
- Deteksi dengan confidence minimal `0.45` pada kelas negatif digambar dengan kotak merah (`#DC2626`) dan langsung dihitung sebagai pelanggaran (`Tanpa Helm` atau `Tanpa Rompi`).

### Mode B: Model Hanya Memiliki Kelas Positif (`person` + `helmet`/`vest`)
Aktif jika `model.names` memiliki kelas `person` beserta kelas helm/rompi, tetapi TIDAK memiliki kelas negatif eksplisit.
- Ambil setiap kotak `person` dengan confidence minimal `0.50` dengan koordinat `(px1, py1, px2, py2)`, lebar `pw = px2 - px1`, tinggi `ph = py2 - py1`.
- Cek keberadaan helm: periksa apakah ada titik tengah `(cx, cy)` dari objek helm yang berada di area kepala pekerja, yaitu rentang horizontal `px1 - 0.1*pw` sampai `px2 + 0.1*pw` dan rentang vertikal `py1 - 0.15*ph` sampai `py1 + 0.35*ph`.
- Cek keberadaan rompi: periksa apakah ada titik tengah `(cx, cy)` dari objek rompi yang berada di area badan pekerja, yaitu rentang horizontal `px1` sampai `px2` dan rentang vertikal `py1 + 0.20*ph` sampai `py1 + 0.75*ph`.
- Jika kelas helm tersedia di model namun tidak ditemukan pada pekerja tersebut, tandai `Tanpa Helm`. Jika kelas rompi tersedia di model namun tidak ditemukan, tandai `Tanpa Rompi`. Jika keduanya tidak ditemukan, tandai `Tanpa Helm & Rompi`. Gambar kotak pekerja pelanggar dengan warna merah (`#DC2626`), atau hijau (`#16A34A`) jika lengkap.

### Mode C: Mode Fallback (`yolov8n.pt` Standar)
Aktif jika `model.names` sama sekali tidak memiliki kelas helm maupun rompi (hanya model COCO standar).
- Gambar kotak `person` dengan warna kuning peringatan (`#D97706`) berlabel `Person (Mode Fallback)`.
- Jangan mencatat pelanggaran palsu ke database, dan kirim status `"mode": "FALLBACK_DEMO"` ke antarmuka agar pengguna tahu sistem siap menerima file `models/best.pt`.

## 4. Aturan Pencatatan Bukti & Cooldown
1. Saat pelanggaran terdeteksi pada sebuah frame, simpan gambar frame yang sudah teranotasi kotak deteksi ke `static/captures/` dengan format nama `violation_YYYYMMDD_HHMMSS_mmm.jpg`.
2. Terapkan **cooldown terpisah per jenis pelanggaran selama 5.0 detik** agar orang yang sama di depan kamera tidak memicu puluhan tangkapan layar dalam satu detik.
3. Simpan entri pelanggaran ke SQLite dan tampilkan pada tabel riwayat di antarmuka secara otomatis.
4. Sediakan fitur **Bersihkan Riwayat** yang menghapus seluruh isi tabel log di database sekaligus menghapus file gambar tangkapan layar di `static/captures/` agar sistem mudah direset sebelum demonstrasi.