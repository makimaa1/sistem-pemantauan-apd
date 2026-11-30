# PRODUCT REQUIREMENTS DOCUMENT (PRD)

## 1. Ringkasan Eksekutif
Sistem Pemantauan Alat Pelindung Diri (APD) adalah aplikasi web lokal berbasis Computer Vision untuk mengidentifikasi kepatuhan pekerja terhadap helm pelindung dan rompi keselamatan di area konstruksi.

## 2. Sasaran Produk
1. Memantau kepatuhan APD dari video yang diunggah atau webcam lokal.
2. Mencatat pelanggaran terkonfirmasi beserta tangkapan layar sebagai bukti.
3. Menyimpan riwayat pelanggaran ke SQLite.
4. Menyediakan dashboard pemantauan, riwayat, dan pratinjau bukti.

## 3. Ruang Lingkup dan Batasan
- Lebar frame maksimal 960 piksel.
- Ambang confidence: APD 0.45, pelanggaran 0.45, orang 0.50.
- Pelanggaran dicatat setelah muncul 5 dari 8 inferensi pada orang yang sama.
- Cooldown 60 detik per orang dan per komponen APD.
- Sumber masukan: webcam indeks 0 dan unggahan MP4, AVI, atau MOV maksimal 500 MB.
- Aplikasi mendukung autentikasi 2-role (`admin` dan `staff`) secara lokal melalui sesi cookie HMAC.
- Mendukung filter riwayat (konfirmasi, putusan kantor, pekerja), ekspor laporan CSV kompatibel Excel, cetak Berita Acara / SP (PDF), serta rekap poin dan sanksi per pekerja.
- Di luar lingkup saat ini: RTSP kamera IP eksternal dan pengenalan wajah otomatis (*face recognition*).

## 4. Batasan Akurasi Model
Model `best.pt` tidak memiliki kelas topi atau baju biasa dan dapat keliru. Hasil sistem adalah alat bantu pengawasan, sehingga pelanggaran perlu diverifikasi petugas melalui foto bukti.

## 5. Kriteria Keberhasilan
- Tidak terjadi kegagalan fatal saat stream terputus atau model tidak tersedia.
- Video sampel patuh penuh (`sample_ppe_walkway.mp4`) tidak menghasilkan catatan pelanggaran.
- Seluruh pengujian `tests/run_all_tests.py` lulus.
