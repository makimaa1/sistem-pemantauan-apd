# SPESIFIKASI FITUR SISTEM

## 1. Pemantauan Real-Time
- Streaming MJPEG di browser tanpa plugin.
- Sumber input: webcam indeks 0, video sampel, dan unggahan MP4, AVI, atau MOV.
- Video file berulang otomatis.

## 2. Deteksi Kepatuhan APD
- Mode A (model dengan kelas `NO-*`): bukti pelanggaran berasal dari kelas `NO-Hardhat` dan `NO-Safety Vest`.
- Mode B (model hanya kelas positif): ketiadaan APD pada area kepala atau badan dianggap pelanggaran.
- Mode C (model COCO): hanya menandai orang tanpa mencatat pelanggaran.
- Warna kotak: hijau `APD Lengkap`, merah pelanggaran terkonfirmasi, kuning `APD Belum Terverifikasi` atau APD tanpa pemakai.

## 3. Pencatatan Pelanggaran
- Konfirmasi 5 dari 8 inferensi agar deteksi sesaat tidak tercatat.
- Cooldown 60 detik per orang dan per komponen, dengan pelacakan IoU antar-frame.
- Keterbatasan: orang yang tertutup atau hilang lebih dari 2 detik dianggap orang baru, dan setiap putaran video dicatat ulang.

## 4. Riwayat
- Tabel 50 pelanggaran terbaru dan pratinjau foto bukti.
- Bersihkan Riwayat menghapus database, foto bukti, dan cooldown.

## 5. Keamanan dan Ketahanan
- Unggahan disimpan dengan nama buatan server, dibatasi 500 MB, dan dihapus saat diganti atau stream berhenti.
- Nama berkas dibersihkan di server dan di-escape di browser untuk mencegah XSS.
- Host selain lokal dan permintaan pengubah state dari origin lain ditolak.
- Berkas model dipindai sebelum dimuat. Pemindaian mengurangi risiko, tetapi bukan jaminan mutlak.
- Autentikasi sesi HMAC-SHA256 (`HttpOnly` cookie / token) memisahkan hak akses `admin` dan `staff` secara ketat di backend.

## 6. Alur Tindak Lanjut K3, Sanksi, Profil Poin, dan Cetak SP
- **Penugasan Pekerja (`POST /api/violations/{id}/assign`):** Admin dapat menugaskan insiden dari tangkapan `Pekerja Lapangan` ke nama pekerja terdaftar (`Sofyan Agung`, `Abid`, `Jeremy`, `Staff Lapangan`).
- **Notifikasi & Isolasi Hak Jawab Staff:** Ketika login sebagai `staff`, panel *"MENUNGGU KONFIRMASI ANDA"* otomatis menampilkan insiden atas namanya. Staff hanya dapat mengonfirmasi insiden miliknya atau yang belum di-assign.
- **Keputusan Final Kantor & Sanksi (`POST /api/violations/{id}/decide`):** Admin menetapkan keputusan (`Menunggu Review Kantor`, `Terbukti Melanggar`, `Bantahan Diterima / Bebas Sanksi`), jenis sanksi (`Teguran Lisan`, `SP-1`, `SP-2`, `SP-3 / Skorsing`, `Pemotongan Poin K3`), beserta catatan, pemberi putusan, dan waktu putusan.
- **Profil Kepatuhan & Poin Pekerja (`GET /api/workers/profiles`):** Menghitung otomatis akumulasi pelanggaran terbukti, total poin penalti (Helm 10, Rompi 10, Keduanya 20), sanksi terakhir, dan rekomendasi eskalasi (1x Teguran, 2x SP-1, 3x SP-2, >=4x SP-3).
- **Cetak Berita Acara / SP & Ekspor CSV:** Tombol `"Cetak Berita Acara / SP"` menghasilkan dokumen resmi A4 siap cetak/simpan PDF lengkap dengan foto bukti, klarifikasi, putusan sanksi, dan 3 kolom tanda tangan; ekspor CSV terlindung dari Formula Injection.
