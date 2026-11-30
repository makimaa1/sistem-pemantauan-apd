# Sistem Pemantauan Kepatuhan APD (Alat Pelindung Diri) Berbasis Computer Vision

Aplikasi web ruang kontrol K3 (*Health, Safety, and Environment* - HSE) real-time untuk mendeteksi kepatuhan pemakaian **Helm Proyek (*Hardhat*)** dan **Rompi Keselamatan (*Safety Vest*)** secara otomatis dari rekaman CCTV proyek konstruksi maupun kamera webcam lokal, lengkap dengan **alur konfirmasi pekerja, penetapan sanksi kantor (Teguran / SP-1 / SP-2 / SP-3), rekap poin kepatuhan, dan cetak Berita Acara / Surat Peringatan**.

Proyek ini dikembangkan untuk memenuhi tugas mata kuliah **Manajemen Proyek Informatika**, Program Studi Teknik Informatika, **Universitas Pamulang**.

---

## Daftar Isi
- [Fitur Utama](#fitur-utama)
- [Koleksi Video Sampel Pengujian](#koleksi-video-sampel-pengujian)
- [Arsitektur & Teknologi](#arsitektur--teknologi)
- [Struktur Direktori](#struktur-direktori)
- [Panduan Instalasi & Menjalankan](#panduan-instalasi--menjalankan)
- [Panduan Penggunaan Antarmuka](#panduan-penggunaan-antarmuka)
- [Skenario Demonstrasi di Kelas](#skenario-demonstrasi-di-kelas)
- [Troubleshooting & Solusi](#troubleshooting--solusi)

---

## Fitur Utama

1. **Antarmuka Ruang Kontrol K3 (Samsara × Linear Warm-Stone Studio)**:
   - 100% lokal tanpa CDN eksternal (aman untuk presentasi offline).
   - **4 Halaman Terstruktur di Sidebar**: *Monitor & Ringkasan*, *Riwayat Insiden*, *Galeri Bukti*, dan *Rekap Pekerja & Sanksi*.
   - **Command Palette (`Ctrl + K`)** untuk navigasi cepat, ekspor CSV, dan pergantian akun langsung dari keyboard.
2. **Deteksi Adaptif Multi-Mode (YOLOv8) & Filter Anti-False-Positive**:
   - **Kalibrasi Ambang Batas Bertingkat**: `Helm` positif ≥ `78%` (mencegah topi biasa lolos sebagai helm), `Rompi` positif ≥ `50%`, `Tanpa Helm` ≥ `50%`, `Tanpa Rompi` ≥ `58%`.
   - **Torso Visibility Guard**: menolak deteksi *Tanpa Rompi* palsu pada close-up kepala/bahu di webcam.
   - **IoU Conflict Resolver (`IoU >= 0.30`)**: mencegah kotak positif & negatif muncul tumpang tindih pada objek yang sama.
   - **Multi-Frame Confirmation (3 frame berturut-turut)** + **Cooldown 5.0 detik** per jenis pelanggaran agar tidak mencatat kedipan sesaat atau foto duplikat.
   - **Fallback Otomatis**: jika `models/best.pt` tidak ada, otomatis beralih ke `yolov8n.pt` tanpa crash.
3. **Autentikasi Multi-Role & RBAC Backend (`X-Auth-Token`)**:
   - **Admin (Pengawas K3)**: kontrol penuh kamera/CCTV, penugasan (assign) pekerja pada tangkapan CCTV, penetapan keputusan & sanksi kantor, hapus satuan/semua, ekspor CSV, dan cetak SP.
   - **Staff (Pekerja Lapangan)**: tampilan terisolasi otomatis (**Insiden Saya** + opsi **Belum Diidentifikasi / Klaim**), pengisian hak jawab/klarifikasi pada insiden miliknya, dan melihat putusan sanksi kantor secara *read-only*.
4. **Alur Resmi 2-Tahap: Konfirmasi Pekerja → Sanksi Kantor**:
   - **Identifikasi Pekerja**: Admin menugaskan tangkapan CCTV (`Belum Diidentifikasi`) ke nama pekerja tanpa memalsukan konfirmasi.
   - **Tahap 01 (Konfirmasi Pekerja)**: Staff memilih *Mengakui* atau *Bantahan / Klarifikasi* beserta keterangan lapangan.
   - **Tahap 02 (Keputusan & Sanksi Kantor)**: Admin menetapkan putusan (*Terbukti Melanggar* / *Bantahan Diterima*) dan sanksi otomatis berbobot poin:
     - `Teguran Lisan` (`5 poin`)
     - `Surat Peringatan 1 / SP-1` (`15 poin`)
     - `Surat Peringatan 2 / SP-2` (`30 poin`)
     - `SP-3 / Skorsing` (`50 poin`)
   - Setelah diputus final oleh kantor, form konfirmasi Staff otomatis terkunci di UI dan backend (`403`).
5. **Rekap Kepatuhan Pekerja, Cetak Berita Acara / SP & Ekspor Excel (CSV)**:
   - Halaman **Rekap Pekerja & Sanksi** menghitung total insiden, pelanggaran terbukti, akumulasi poin penalti, dan rekomendasi eskalasi sanksi otomatis.
   - Tombol **Cetak Berita Acara / SP** membuka dokumen formal siap cetak / simpan PDF lengkap dengan foto bukti, klarifikasi pekerja, putusan sanksi, dan kolom tanda tangan.
   - **Ekspor Excel (CSV)** berformat UTF-8 BOM dengan 16 kolom lengkap.

---

## Koleksi Video Sampel Pengujian

Di dalam folder `static/uploads/`, sistem mengkurasi **5 video sampel berakurasi tinggi (`70%–77%`)** yang dapat dipilih langsung dari dropdown kamera:

| Prioritas | Label di Aplikasi | Nama File | Karakteristik |
| :-: | :--- | :--- | :--- |
| 1 | **Rekomendasi: Simulasi Pelanggaran Helm & Rompi** | `sample_konstruksi.mp4` | Kombinasi pekerja patuh (hijau) & pelanggar tanpa helm/rompi (merah), rata-rata akurasi `70.5%`. |
| 2 | **Akurasi 77%: Proyek & Pelanggaran Rompi** | `sample_proyek_resmi.mp4` | Deteksi rompi dan pelanggaran tanpa rompi dengan akurasi tertinggi (`77.1%`). |
| 3 | **Akurasi 76%: Pekerja Patuh APD Lengkap** | `sample_ppe_walkway.mp4` | Skenario kepatuhan penuh 100% APD (`76.0%`, nol false positive). |
| 4 | **Akurasi 75%: K3 Konstruksi Patuh APD** | `_Construction Site Safety Rules...mp4` | Video K3 konstruksi kepatuhan APD lengkap (`74.8%`). |
| 5 | **Akurasi 75%: Patroli Area Patuh APD** | `sample_patroli_apd.mp4` | Patroli area proyek dengan kepatuhan APD lengkap (`74.5%`). |

---

## Arsitektur & Teknologi

| Komponen | Teknologi | Keterangan |
| :--- | :--- | :--- |
| **Bahasa Pemrograman** | Python 3.10+ | Backend, pengolahan citra, dan API |
| **Computer Vision** | Ultralytics YOLOv8 & OpenCV | Deteksi objek APD adaptif & streaming MJPEG |
| **Web Framework** | FastAPI & Uvicorn | REST API asinkron + RBAC token sesi |
| **Database** | SQLite3 (Mode WAL) | Penyimpanan insiden, konfirmasi, & sanksi thread-safe |
| **Frontend** | HTML5, CSS3 murni, Vanilla JS | Antarmuka multi-view lokal tanpa CDN eksternal |

---

## Struktur Direktori

```text
project kelompok/
├── app/
│   ├── __init__.py
│   ├── config.py              # Konfigurasi path, kalibrasi threshold, & parameter deteksi
│   ├── database.py            # SQLite WAL, auto-migrasi kolom sanksi, & rekap pekerja
│   ├── detector.py            # Background video engine, Torso Guard, IoU & streak filter
│   └── main.py                # FastAPI routes, RBAC token, MJPEG stream, CSV, & Print SP
├── models/
│   ├── .gitkeep
│   └── best.pt                # Bobot model YOLOv8 APD aktif
├── static/
│   ├── captures/              # Bukti tangkapan layar pelanggaran (.jpg)
│   ├── uploads/               # Koleksi video simulasi CCTV (.mp4)
│   ├── styles.css             # Design system Samsara × Linear Warm-Stone (offline)
│   └── app.js                 # Multi-view SPA, Command Palette, & modal 2-tahap
├── templates/
│   ├── index.html             # Halaman utama ruang kontrol K3
│   └── print_report.html      # Template resmi Berita Acara & Surat Peringatan (Print/PDF)
├── download_model.py          # Helper pengunduh bobot model best.pt
├── run.py                     # Launcher server dengan shutdown cepat
├── requirements.txt           # Dependensi Python
└── README.md                  # Dokumentasi proyek
```

---

## Panduan Instalasi & Menjalankan

### 1. Clone Repositori & Aktifkan Virtual Environment
```powershell
git clone https://github.com/makimaa1/sistem-pemantauan-apd.git
cd sistem-pemantauan-apd
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. Pasang Dependensi & Siapkan Model
```powershell
pip install -r requirements.txt
python download_model.py
```

### 3. Jalankan Server
```powershell
python run.py
```
Buka browser ke **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.

### 4. Kredensial Akun Login (Multi-Role)
Semua akun demo menggunakan kata sandi **`123`**:

| Username | Role | Nama Profil | Hak Akses Utama |
| :--- | :---: | :--- | :--- |
| **`admin`** | **Admin** | Administrator K3 | Kontrol kamera/CCTV, tugaskan pekerja, putuskan sanksi kantor (Teguran/SP-1/SP-2/SP-3), hapus log, cetak SP, ekspor CSV. |
| **`agung`** | **Staff** | Sofyan Agung | Melihat insiden atas namanya, mengisi konfirmasi/klarifikasi, melihat sanksi kantor, cetak berita acara. |
| **`abid`** | **Staff** | Abid | Melihat insiden atas namanya, mengisi konfirmasi/klarifikasi, melihat sanksi kantor, cetak berita acara. |
| **`jeremy`** | **Staff** | Jeremy | Melihat insiden atas namanya, mengisi konfirmasi/klarifikasi, melihat sanksi kantor, cetak berita acara. |
| **`staff`** | **Staff** | Staff Lapangan | Akses pekerja umum untuk meninjau & mengonfirmasi insiden. |

---

## Panduan Penggunaan Antarmuka

| Menu / Fitur | Kegunaan |
| :--- | :--- |
| **Monitor & Ringkasan** | Layar CCTV real-time, pemilihan 5 video sampel akurat, upload MP4, webcam, kartu progres verifikasi, dan tabel insiden terbaru. |
| **Riwayat Insiden** | Pencarian real-time, filter pill status, toggle *Insiden Saya* vs *Belum Diidentifikasi* (khusus Staff), ekspor CSV, dan hapus semua (khusus Admin). |
| **Galeri Bukti** | Tampilan grid foto bukti tangkapan layar CCTV; klik kartu mana saja untuk membuka berita acara. |
| **Rekap Pekerja & Sanksi** | Tabel akumulasi insiden, pelanggaran terbukti, poin penalti, dan rekomendasi eskalasi sanksi per pekerja. |
| **Pintasan Cepat (`Ctrl + K`)** | Command Palette untuk pindah halaman, ekspor laporan, atau logout cepat dari keyboard. |
| **Cetak Berita Acara / SP** | Membuka dokumen resmi siap cetak / simpan PDF berisi foto bukti, klarifikasi pekerja, sanksi kantor, dan kolom tanda tangan. |

---

## Skenario Demonstrasi di Kelas

1. **Login sebagai `admin`** (sandi `123`) → pilih preset **`Rekomendasi: Simulasi Pelanggaran Helm & Rompi`** lalu klik **Putar**.
2. Saat CCTV menangkap pelanggaran (*Belum Diidentifikasi*), klik **Tinjau** → pada panel **Identifikasi Pekerja**, pilih **`Sofyan Agung`** lalu klik **Tugaskan Pekerja** (status tetap *Menunggu Konfirmasi*).
3. **Keluar** lalu login sebagai **`agung`** → tunjukkan bahwa hanya insiden atas nama Sofyan Agung yang muncul di *Insiden Saya*. Klik **Tinjau**, isi status **Dikonfirmasi (Mengakui)** atau **Bantahan / Klarifikasi** + alasan, lalu klik **Simpan Konfirmasi**.
4. **Keluar** lalu login kembali sebagai **`admin`** → buka insiden tersebut, baca klarifikasi Agung, lalu di **Tahap 02 (Keputusan Kantor)** pilih **`Terbukti Melanggar`** dan **`SP-1 (15 poin)`** + catatan pengawas → klik **Tetapkan Sanksi Kantor**.
5. Klik **Cetak Berita Acara / SP** untuk menunjukkan surat resmi siap cetak/PDF, buka menu **Rekap Pekerja & Sanksi** untuk melihat akumulasi poin Agung, dan klik **Ekspor Excel (CSV)**.
6. Login lagi sebagai **`agung`** → tunjukkan kartu ringkasan poin penalti K3 miliknya dan bahwa form konfirmasi sudah otomatis terkunci final setelah putusan kantor.

---

## Troubleshooting & Solusi

- **Port 8000 sudah terpakai**: matikan proses lama di PowerShell:
  ```powershell
  Get-Process python | Stop-Process -Force
  ```
- **Kamera webcam tidak muncul**: pastikan tidak sedang dipakai aplikasi lain (Zoom/Meet/Camera), lalu klik **Webcam** kembali.
- **Sesi habis setelah server restart**: aplikasi otomatis meminta login ulang karena token sesi disimpan di memori server.

---

*Dikembangkan untuk mata kuliah Manajemen Proyek Informatika — Program Studi Teknik Informatika, Universitas Pamulang.*
