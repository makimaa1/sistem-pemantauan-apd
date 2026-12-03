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
   - **Command Palette (`Ctrl + K`)** untuk navigasi cepat, ekspor Excel (`.xlsx`), dan pergantian akun langsung dari keyboard.
2. **Deteksi Adaptif Multi-Mode (YOLOv8) & Filter Anti-False-Positive**:
   - **Kalibrasi Ambang Batas Aktual `best.pt`**: `Helm` positif ≥ `55%`, `Rompi` positif ≥ `48%`, `Tanpa Helm` ≥ `32%` (+ *Person-Head Fallback* untuk close-up webcam), `Tanpa Rompi` ≥ `55%`.
   - **Torso Visibility Guard**: menolak deteksi *Tanpa Rompi* palsu pada close-up kepala/bahu di webcam.
   - **IoU Conflict Resolver (`IoU >= 0.30`)**: mencegah kotak positif & negatif muncul tumpang tindih pada objek yang sama.
   - **Multi-Frame Confirmation (3 frame berturut-turut)** + **Per-Video Deduplication** (maksimal 1x pencatatan per jenis pelanggaran per pemutaran video) + **Cooldown 15 detik** untuk webcam live agar tidak menimbulkan spam log.
   - **Fallback Otomatis**: jika `models/best.pt` tidak ada, otomatis beralih ke `yolov8n.pt` tanpa crash.
3. **Autentikasi 3-Role Anti-Curang (*Segregation of Duties*) & Privasi Ketat (`X-Auth-Token`)**:
   - **Operator CCTV (`operator`, alias `admin`)**: kontrol kamera/CCTV, identifikasi nama pekerja, catatan lapangan, dan pengajuan **Usulan Sanksi (Draft)**. Tidak dapat memalsukan konfirmasi pekerja, tidak dapat mengesahkan SP final, dan tidak dapat menghapus log bukti.
   - **Pekerja Lapangan (`staff`)**: privasi ketat — hanya melihat insiden, poin penalti, dan surat SP miliknya sendiri (tidak dapat melihat data rekan sejawat), mengisi konfirmasi/klarifikasi, serta otomatis terkunci setelah disahkan Manajer K3.
   - **Manajer K3 / Validator Pihak Ketiga (`manager`)**: memvalidasi silang bukti CCTV + usulan Operator + klarifikasi Pekerja, mengesahkan keputusan & sanksi final, mengekspor laporan Excel, serta mengelola penghapusan log.
4. **Alur Resmi 3-Tahap: Operator → Pekerja → Manajer K3 (Validator)**:
   - **Tahap 01 (Operator CCTV)**: menugaskan tangkapan CCTV ke nama pekerja, menambah catatan lapangan, dan mengajukan usulan sanksi tanpa memalsukan konfirmasi.
   - **Tahap 02 (Konfirmasi Pekerja)**: hanya pekerja terlapor yang dapat memilih *Mengakui* atau *Bantahan / Klarifikasi* beserta keterangan lapangan.
   - **Tahap 03 (Validasi & Pengesahan Atasan)**: Manajer K3 menetapkan putusan final (*Terbukti Melanggar* / *Bantahan Diterima* / *Dibatalkan — False Positive*) dan sanksi otomatis berbobot poin:
     - `Teguran Lisan` (`5 poin`)
     - `Surat Peringatan 1 / SP-1` (`15 poin`)
     - `Surat Peringatan 2 / SP-2` (`30 poin`)
     - `SP-3 / Skorsing` (`50 poin`)
   - Setelah disahkan final oleh Manajer K3, laporan Operator & konfirmasi Staff otomatis terkunci di UI dan backend (`403`).
5. **Rekap Kepatuhan Pekerja, Cetak Berita Acara / SP & Ekspor Microsoft Excel (`.xlsx`)**:
   - Halaman **Rekap Pekerja & Sanksi** menghitung total insiden, pelanggaran terbukti, akumulasi poin penalti, dan rekomendasi eskalasi sanksi otomatis (untuk Staff hanya menampilkan rekap pribadinya).
   - Tombol **Cetak Berita Acara / SP** membuka dokumen formal siap cetak / simpan PDF lengkap dengan stempel **DRAFT** vs **DISAHKAN ATASAN (VALID)**, foto bukti, laporan Operator, klarifikasi pekerja, putusan Validator, dan **3 kolom tanda tangan terpisah** (*Operator Pelapor*, *Pekerja Terlapor*, *Atasan/Manajer Validator*).
   - **Ekspor Microsoft Excel (`.xlsx`)** asli 2-sheet (*Log Pelanggaran APD* 20 kolom + *Rekap Poin Pekerja*) berformat rapi dengan header, border, auto-width, dan pewarnaan status (khusus Operator & Manajer).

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

### Cara Tercepat di Windows (1-Klik — Direkomendasikan)
1. Pastikan **Python 3.10 / 3.11 / 3.12** sudah terpasang di laptop.
2. **Klik 2x file `JALANKAN_SISTEM.bat`** di folder utama proyek.
3. Skrip otomatis menyiapkan `.venv`, memasang `requirements.txt` (hanya sekali di awal), menyalakan server lokal, dan langsung membuka browser ke **[http://127.0.0.1:8000](http://127.0.0.1:8000)**.

### Cara Manual (Terminal / PowerShell)
#### 1. Aktifkan Virtual Environment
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
| **`operator`** | **Operator** | Operator CCTV K3 | Kontrol kamera/CCTV, identifikasi pekerja, kirim catatan & usulan sanksi (draft), cetak SP, ekspor Excel `.xlsx` *(alias: `admin`)*. |
| **`manager`** | **Validator** | Manajer K3 (Validator) | Validasi silang bukti, sahkan keputusan & sanksi final (Teguran/SP-1/SP-2/SP-3/Batal), hapus log, cetak SP, ekspor Excel `.xlsx`. |
| **`agung`** | **Staff** | Sofyan Agung | Privasi pribadi: hanya melihat insiden, poin, & SP miliknya sendiri; mengisi konfirmasi/klarifikasi; cetak berita acara miliknya. |
| **`abid`** | **Staff** | Abid | Privasi pribadi: hanya melihat insiden, poin, & SP miliknya sendiri; mengisi konfirmasi/klarifikasi; cetak berita acara miliknya. |
| **`jeremy`** | **Staff** | Jeremy | Privasi pribadi: hanya melihat insiden, poin, & SP miliknya sendiri; mengisi konfirmasi/klarifikasi; cetak berita acara miliknya. |
| **`staff`** | **Staff** | Staff Lapangan | Akses pekerja umum untuk meninjau & mengonfirmasi insiden. |

---

## Panduan Penggunaan Antarmuka

| Menu / Fitur | Kegunaan |
| :--- | :--- |
| **Monitor & Ringkasan** | Layar CCTV real-time, pemilihan 5 video sampel akurat, upload MP4, webcam (khusus Operator), kartu progres verifikasi, dan tabel insiden terbaru. |
| **Riwayat Insiden** | Pencarian real-time, filter pill status, toggle *Insiden Saya* vs *Belum Diidentifikasi* (khusus Staff), ekspor Excel `.xlsx` (Operator/Manajer), dan hapus log (khusus Manajer). |
| **Galeri Bukti** | Tampilan grid foto bukti tangkapan layar CCTV; klik kartu mana saja untuk membuka berita acara. |
| **Rekap Pekerja & Sanksi** | Tabel akumulasi insiden, pelanggaran terbukti, poin penalti, dan rekomendasi eskalasi sanksi (Staff hanya melihat baris pribadinya). |
| **Pintasan Cepat (`Ctrl + K`)** | Command Palette untuk pindah halaman, ekspor Excel, atau logout cepat dari keyboard. |
| **Cetak Berita Acara / SP** | Membuka dokumen resmi siap cetak / simpan PDF berstempel DRAFT/VALID dengan foto bukti, usulan Operator, klarifikasi pekerja, putusan Validator, dan 3 kolom tanda tangan. |

---

## Skenario Demonstrasi di Kelas

1. **Login sebagai `operator`** (sandi `123`) → pilih preset **`Rekomendasi: Simulasi Pelanggaran Helm & Rompi`** lalu klik **Putar**.
2. Saat CCTV menangkap pelanggaran (*Belum Diidentifikasi*), klik **Tinjau** → di **Tahap 01 (Operator CCTV)** pilih **`Sofyan Agung`**, pilih **Usulan Sanksi** **`SP-1`**, tulis catatan lapangan, lalu klik **Kirim Laporan & Usulan**. *(Tunjukkan bahwa Operator tidak bisa mengedit konfirmasi Staff maupun mengesahkan SP final).*
3. **Keluar** lalu login sebagai **`agung`** → tunjukkan bahwa hanya insiden atas nama Sofyan Agung yang muncul (*Jeremy*/*Abid* tidak bisa melihat insiden maupun rekap poin Agung). Klik **Tinjau**, isi status **Dikonfirmasi (Mengakui)** atau **Bantahan / Klarifikasi** + alasan, lalu klik **Simpan Konfirmasi**.
4. **Keluar** lalu login sebagai **`manager`** *(Validator Pihak Ketiga)* → buka insiden tersebut, tinjau silang foto CCTV + usulan Operator + klarifikasi Agung, lalu di **Tahap 03 (Validator / Atasan)** pilih **`Terbukti Melanggar`** dan **`SP-1 (15 poin)`** + catatan pengesahan → klik **Sahkan Keputusan & Sanksi**.
5. Klik **Cetak Berita Acara / SP** untuk menunjukkan stempel **DISAHKAN ATASAN (VALID)** & **3 kolom tanda tangan terpisah**, buka **Rekap Pekerja & Sanksi**, dan klik **Ekspor Excel** untuk mengunduh file `.xlsx` 2-sheet.
6. Login lagi sebagai **`agung`** → tunjukkan kartu ringkasan poin penalti K3 miliknya dan bahwa form konfirmasi sudah otomatis terkunci final setelah disahkan Manajer K3.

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
