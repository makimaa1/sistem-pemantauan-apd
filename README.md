# Sistem Pemantauan Kepatuhan APD (Alat Pelindung Diri) Berbasis Computer Vision

Aplikasi web ruang kontrol K3 (*Health, Safety, and Environment* - HSE) real-time untuk mendeteksi kepatuhan pemakaian **Helm Proyek (*Hardhat*)** dan **Rompi Keselamatan (*Safety Vest*)** secara otomatis dari rekaman CCTV proyek konstruksi maupun kamera webcam lokal.

Proyek ini dikembangkan untuk memenuhi tugas mata kuliah **Manajemen Proyek Informatika**, Program Studi Teknik Informatika, **Universitas Pamulang**.

---

## Daftar Isi
- [Fitur Utama](#-fitur-utama)
- [Koleksi Video Sampel Pengujian](#-koleksi-video-sampel-pengujian)
- [Arsitektur & Teknologi](#-arsitektur--teknologi)
- [Struktur Direktori](#-struktur-direktori)
- [Panduan Instalasi & Menjalankan](#-panduan-instalasi--menjalankan)
- [Panduan Penggunaan Antarmuka](#-panduan-penggunaan-antarmuka)
- [Skenario Demonstrasi di Kelas](#-skenario-demonstrasi-di-kelas)
- [Troubleshooting & Solusi](#-troubleshooting--solusi)
- [Anggota Tim Pengembang](#-anggota-tim-pengembang)

---

## 🌟 Fitur Utama

1. **Dashboard Ruang Kontrol Industrial K3**:
   - Antarmuka lokal murni (bebas ketergantungan CDN eksternal & bebas emoji) sehingga dijamin 100% tampil normal meskipun komputer tidak terkoneksi ke internet saat presentasi.
   - Indikator status kamera, info model aktif, dan nilai FPS waktu nyata.
2. **Deteksi Adaptif Multi-Mode (YOLOv8)**:
   - **Mode A (Direct Classes)**: Mendeteksi langsung kelas pelanggaran eksplisit seperti `NO-Hardhat` & `NO-Safety Vest` (kotak merah) dan kelas kepatuhan `Hardhat` & `Safety Vest` (kotak hijau).
   - **Mode B (Body Estimation)**: Memetakan area kepala dan torso pekerja (`person`) untuk memverifikasi kelengkapan APD.
   - **Mode C (Fallback Demo)**: Otomatis aktif saat beralih ke model standar `yolov8n.pt` tanpa menimbulkan crash jika bobot APD belum tersedia.
   - **Ambang Batas Bertingkat (*Asymmetric Confidence Thresholding*)**:
     - Kepatuhan Helm & Rompi dipatok pada $\ge 45\%$ agar topi pet biasa atau pakaian kasual tidak keliru dianggap APD patuh.
     - Pelanggaran Tanpa Helm & Rompi diatur pada $\ge 35\%$ agar sangat peka mendeteksi ketiadaan APD di CCTV maupun webcam.
3. **Koleksi Video Simulasi CCTV Siap Pakai & Auto-Loop**:
   - Dilengkapi 3 variasi rekaman video siap uji di dalam folder `static/uploads/`.
   - Tombol **"Putar Video Sampel"** untuk memulai demo instan hanya dengan 1 kali klik.
   - Tombol **"Unggah Rekaman MP4"** untuk memuat video simulasi mana pun yang Anda inginkan (auto-loop terus-menerus tanpa putus).
4. **Dukungan Kamera Langsung (Webcam)**:
   - Mendeteksi ketiadaan helm dan rompi pada orang yang berdiri di depan kamera laptop/webcam secara real-time.
5. **Pencatatan Bukti Tangkapan Layar & Cooldown Cerdas**:
   - Menyimpan otomatis gambar frame beranotasi kotak pelanggaran ke folder `static/captures/` dengan format resmi `violation_YYYYMMDD_HHMMSS_mmm.jpg`.
   - Menggunakan cooldown 5.0 detik per jenis pelanggaran agar tidak memicu puluhan foto duplikat dalam satu detik.
6. **Basis Data SQLite Thread-Safe (WAL Mode)**:
   - Pencatatan log menggunakan Write-Ahead Logging yang aman dari benturan antar thread.
   - Fitur **"Bersihkan Riwayat"** untuk mereset seluruh database log, folder tangkapan layar, dan timer cooldown sebelum sesi demo baru.
7. **Keamanan Ekstra & Shutdown Cepat (0.2 Detik)**:
   - Dilengkapi filter otomatis penolak file audio/rusak sehingga server tidak akan macet jika pengguna salah mengunggah file.
   - Generator streaming MJPEG mendukung pemutusan instan, tidak ada lagi kendala terminal macet saat menekan `Ctrl + C`.

---

## 📹 Koleksi Video Sampel Pengujian

Di dalam folder [`static/uploads/`](file:///c:/Users/NCNRC/Documents/unpam/semester%207/manajemen%20proyek%20informatika/project%20kelompok/static/uploads/), sudah tersedia **3 video siap pakai** untuk demonstrasi:

| Nama File Video | Durasi & Spesifikasi | Karakteristik Skenario |
| :--- | :---: | :--- |
| **`sample_konstruksi.mp4`** *(Bawaan Tombol Sampel)* | 27 detik (25 FPS, 720p) | **Skenario Kombinasi**: Rekaman CCTV area ekskavator proyek. Memuat pekerja patuh (kotak hijau) serta pekerja pelanggar tanpa rompi & tanpa helm (kotak merah). |
| **`sample_inspeksi_lapangan.mp4`** | 114 detik (30 FPS, 360p) | **Skenario Durasi Panjang**: Rekaman inspeksi proyek konstruksi nyata berdurasi hampir 2 menit dengan banyak pekerja, alat berat, dan kerucut pengaman (*safety cone*). |
| **`sample_ppe_walkway.mp4`** | 13 detik (30 FPS, 720p) | **Skenario Kepatuhan Penuh (100% APD)**: Seluruh pekerja di area industri memakai Helm dan Rompi lengkap (semua kotak hijau ber-akurasi 85%–92%, tanpa pelanggaran). |

> **Cara Memilih Video**:
> Anda bisa mengeklik tombol **"Unggah Rekaman MP4"** di web, lalu masuk ke folder `static/uploads/` dan pilih salah satu dari video di atas!

---

## 🛠 Arsitektur & Teknologi

| Komponen | Teknologi | Keterangan |
| :--- | :--- | :--- |
| **Bahasa Pemrograman** | Python 3.10+ | Bahasa utama backend dan pengolahan citra |
| **Computer Vision** | Ultralytics YOLOv8 & OpenCV | Deteksi objek APD dan streaming MJPEG |
| **Web Framework** | FastAPI & Uvicorn | REST API performa tinggi dan routing asinkron |
| **Model Repository** | Hugging Face Hub | Pengunduhan otomatis bobot model publik |
| **Database** | SQLite3 (Mode WAL) | Penyimpanan log pelanggaran terstruktur |
| **Frontend** | HTML5, CSS3 murni, Vanilla JavaScript | Desain kontrol industrial tanpa Tailwind/Bootstrap/CDN |

---

## 📁 Struktur Direktori

```text
apd-monitor/
├── app/
│   ├── __init__.py
│   ├── config.py              # Konfigurasi path, ambang batas, dan kata kunci kelas
│   ├── database.py            # Operasi SQLite WAL (thread-safe)
│   ├── detector.py            # Background video engine & inferensi YOLOv8
│   └── main.py                # FastAPI routes, MJPEG stream, dan REST API
├── models/
│   ├── .gitkeep
│   └── best.pt                # Bobot model YOLOv8 APD aktif (~5.96 MB)
├── static/
│   ├── captures/              # Folder penyimpanan bukti tangkapan layar (.jpg)
│   ├── uploads/               # Folder koleksi video simulasi (.mp4)
│   │   ├── sample_konstruksi.mp4
│   │   ├── sample_inspeksi_lapangan.mp4
│   │   └── sample_ppe_walkway.mp4
│   ├── styles.css             # CSS lokal murni (Industrial HSE theme)
│   └── app.js                 # Polling status, update DOM tabel, dan modal bukti
├── templates/
│   └── index.html             # Tampilan dashboard ruang kontrol utama
├── download_model.py          # Script helper pengunduh model APD dari Hugging Face
├── run.py                     # Script peluncur server dengan shutdown instan (Ctrl+C aman)
├── requirements.txt           # Daftar pustaka dependensi Python
├── .gitignore                 # Filter file virtual environment dan database
└── README.md                  # Dokumentasi proyek
```

---

## 🚀 Panduan Instalasi & Menjalankan

Ikuti langkah-langkah di bawah ini jika Anda baru saja meng-clone repositori ini:

### 1. Clone Repositori
```bash
git clone <URL_REPOSITORY_ANDA>
cd "project kelompok"
```

### 2. Buat dan Aktifkan Virtual Environment
- **Di Windows PowerShell**:
  ```powershell
  python -m venv .venv
  .\.venv\Scripts\Activate.ps1
  ```
  *(Jika muncul peringatan script execution policy, jalankan PowerShell as Administrator: `Set-ExecutionPolicy RemoteSigned -Scope CurrentUser`)*

- **Di Windows Command Prompt (CMD)**:
  ```cmd
  python -m venv .venv
  .\.venv\Scripts\activate.bat
  ```

- **Di Linux / macOS**:
  ```bash
  python3 -m venv .venv
  source .venv/bin/activate
  ```

### 3. Pasang Pustaka Dependensi
```bash
pip install -r requirements.txt
```

### 4. Siapkan Bobot Model APD (`models/best.pt`)
Jalankan skrip helper otomatis untuk mengunduh bobot model dari Hugging Face:
```bash
python download_model.py
```
> **Catatan**: Script akan otomatis mengunduh model YOLOv8 APD varian nano (~5.97 MB) terbaik yang memiliki kelas Helm dan Rompi lengkap (`AmirT/ppe-detection-yolov8`). Model ini terbukti presisi membedakan topi kain kasual vs helm proyek asli. Jika perangkat Anda offline, sistem memiliki mekanisme fallback otomatis menggunakan `yolov8n.pt`.

### 5. Jalankan Server Aplikasi
Jalankan server menggunakan skrip peluncur yang sudah dioptimasi:
```bash
python run.py
```
*(Atau melalui perintah Uvicorn langsung: `uvicorn app.main:app --reload --host 127.0.0.1 --port 8000 --timeout-graceful-shutdown 1`)*

Buka peramban (browser) dan akses alamat:
👉 **[http://127.0.0.1:8000](http://127.0.0.1:8000)**

---

## 🖥 Panduan Penggunaan Antarmuka

| Tombol / Fitur | Aksi & Kegunaan |
| :--- | :--- |
| **Putar Video Sampel** | Memutar langsung video rekaman proyek bawaan (`sample_konstruksi.mp4`) untuk simulasi CCTV instan. |
| **Unggah Rekaman MP4** | Membuka dialog pemilih file untuk memuat rekaman video MP4 dari folder `static/uploads/` atau dari komputer Anda. |
| **Gunakan Webcam** | Mengaktifkan kamera laptop/perangkat untuk mendeteksi orang di depan laptop secara langsung. |
| **Hentikan** | Memutus pembacaan video/kamera dan mengembalikan status sistem ke mode `SIAGA`. |
| **Tombol "Bukti" (di Tabel)** | Membuka jendela pop-up modal yang menampilkan foto bukti pelanggaran ukuran penuh beserta waktu dan nilai akurasinya. |
| **Bersihkan Riwayat** | Menghapus seluruh log di database SQLite dan membersihkan file foto tangkapan layar untuk memulai sesi baru dari angka nol. |

---

## 🎯 Skenario Demonstrasi di Kelas

Berikut urutan langkah yang disarankan saat mempresentasikan proyek ini di hadapan dosen dan teman sekelas:

1. **Pembukaan**: Tunjukkan antarmuka awal yang bersih. Jelaskan peran sistem sebagai ruang kontrol pengawas K3 proyek konstruksi.
2. **Skenario Pelanggaran K3 (Video 1 - Area Proyek)**:
   - Klik tombol **"Putar Video Sampel"**.
   - Sorot bahwa pekerja yang patuh helm dan rompi diberi **kotak hijau**, sedangkan pelanggar diberi **kotak merah**.
   - Tunjukkan angka metrik **"Total Insiden"**, **"Pelanggaran Tanpa Helm"**, dan **"Pelanggaran Tanpa Rompi"** yang bertambah otomatis.
   - Klik salah satu tombol **"Bukti"** di baris tabel sebelah kanan untuk memperlihatkan foto tangkapan layar.
3. **Skenario Kepatuhan Penuh (Video 2 - Area Industri)**:
   - Klik tombol **"Unggah Rekaman MP4"**, pilih `sample_ppe_walkway.mp4` di folder `static/uploads/`.
   - Tunjukkan bahwa seluruh pekerja tertib ditandai dengan kotak hijau (akurasi > 85%) dan tidak ada pelanggaran palsu yang tercatat.
4. **Skenario Pengawasan Langsung (Webcam)**:
   - Klik tombol **"Gunakan Webcam"**.
   - Berdirilah di depan laptop (jarak ~50 cm - 1 meter agar dada/baju terlihat). Tunjukkan bahwa tanpa helm dan tanpa rompi, sistem langsung menandai diri Anda dengan kotak merah pelanggaran secara *real-time*.
5. **Fitur Reset**:
   - Klik **"Bersihkan Riwayat"** untuk menunjukkan kemudahan pengaturan ulang sistem sebelum siklus pemantauan berikutnya dimulai.

---

## ❓ Troubleshooting & Solusi

- **Terminal stuck / hang saat tekan Ctrl+C**:
  - Jalankan server menggunakan perintah `python run.py`. Skrip ini sudah dilengkapi batas waktu toleransi shutdown 1 detik sehingga terminal langsung kembali ke prompt perintah.
- **Port 8000 sudah terpakai (*Address already in use*)**:
  - Tutup jendela terminal lama yang masih berjalan, atau matikan proses python di PowerShell:
    ```powershell
    Get-Process python | Stop-Process -Force
    ```
- **Kamera webcam tidak muncul**:
  - Pastikan aplikasi lain (seperti Zoom, Google Meet, atau Camera Windows) tidak sedang memakai webcam.
  - Klik tombol "Gunakan Webcam" kembali.
- **Salah unggah file bukan video (misal: file audio atau file rusak)**:
  - Sistem otomatis menolaknya secara instan dan menampilkan peringatan di layar tanpa menyebabkan server *crash*.

---

## 👥 Anggota Tim Pengembang

**Program Studi Teknik Informatika - Universitas Pamulang**  
Mata Kuliah: **Manajemen Proyek Informatika** (Semester 7)

| No | Nama Mahasiswa | NIM | Peran / Kontribusi |
| :-: | :--- | :---: | :--- |
| 1 | [Nama Mahasiswa 1] | [NIM 1] | *Project Manager & Backend Architect* |
| 2 | [Nama Mahasiswa 2] | [NIM 2] | *Computer Vision & Model Engineer* |
| 3 | [Nama Mahasiswa 3] | [NIM 3] | *Frontend & UI/UX Developer* |
| 4 | [Nama Mahasiswa 4] | [NIM 4] | *Database & Quality Assurance / Testing* |

---

*Dikembangkan dengan dedikasi untuk keselamatan kerja dan penerapan kecerdasan buatan di industri konstruksi Indonesia.*
