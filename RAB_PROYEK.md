# RENCANA ANGGARAN BIAYA (RAB)
## PROYEK PENGEMBANGAN SISTEM PEMANTAUAN KEPATUHAN APD K3 BERBASIS COMPUTER VISION
**Mata Kuliah**: Manajemen Proyek Informatika  
**Program Studi**: Teknik Informatika - Universitas Pamulang  
**Estimasi Durasi Proyek**: 3 Bulan (12 Minggu)  

---

### TABEL RINCIAN ANGGARAN BIAYA

| No | Uraian Kegiatan / Item Pengeluaran | Volume | Satuan | Harga Satuan (Rp) | Total Biaya (Rp) | Keterangan |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| **A** | **BIAYA TENAGA KERJA (SUMBER DAYA MANUSIA)** | | | | | |
| 1 | Project Manager (PM) | 3 | Orang/Bulan | 3.500.000 | 10.500.000 | Perencanaan WBS, pengawasan timeline, dan koordinasi stakeholder |
| 2 | Computer Vision / AI Engineer | 2 | Orang/Bulan | 4.000.000 | 8.000.000 | Integrasi model YOLOv8, evaluasi dataset APD, dan thresholding |
| 3 | Fullstack Web Developer | 2.5 | Orang/Bulan | 3.500.000 | 8.750.000 | Pembangunan backend FastAPI, SQLite WAL, dan frontend dashboard |
| 4 | QA & Testing Specialist | 1 | Orang/Bulan | 2.500.000 | 2.500.000 | Pengujian fungsional sistem, stres test video, dan akurasi log |
| | **Subtotal Biaya SDM** | | | | **29.750.000** | |
| | | | | | | |
| **B** | **BIAYA PERANGKAT KERAS & INFRASTRUKTUR (HARDWARE)** | | | | | |
| 1 | Mini PC / Edge Computing Unit (Intel Core i5, RAM 16GB, SSD 512GB) | 1 | Unit | 5.500.000 | 5.500.000 | Server pemrosesan inferensi lokal onsite di area proyek |
| 2 | IP Camera Outdoor CCTV Full HD 1080p PoE | 1 | Unit | 850.000 | 850.000 | Kamera pengawas utama area kerja konstruksi |
| 3 | Switch Hub PoE 4-Port + Kabel UTP Cat6 (50m) & Konektor | 1 | Paket | 650.000 | 650.000 | Infrastruktur transmisi video RTSP lokal tanpa lag |
| 4 | USB HD Webcam (1080p, 30 FPS) | 1 | Unit | 350.000 | 350.000 | Perangkat pengujian interaktif stasiun kontrol indoor |
| 5 | Tripod Mounting & Bracket Kamera Outdoor | 1 | Set | 250.000 | 250.000 | Dudukan kamera di area pengawasan proyek |
| | **Subtotal Biaya Perangkat Keras** | | | | **7.600.000** | |
| | | | | | | |
| **C** | **BIAYA PERANGKAT LUNAK & LAYANAN CLOUD (SOFTWARE)** | | | | | |
| 1 | Sewa Cloud VPS Server (untuk sinkronisasi log & backup data) | 3 | Bulan | 200.000 | 600.000 | Server cloud untuk pemantauan jarak jauh |
| 2 | Domain & Sertifikat SSL Publik | 1 | Tahun | 250.000 | 250.000 | Akses dashboard manajemen terpusat |
| 3 | Cloud Storage Backup (Dataset Video & Bukti Pelanggaran) | 3 | Bulan | 150.000 | 450.000 | Penyimpanan arsip foto pelanggaran K3 |
| | **Subtotal Biaya Software & Cloud** | | | | **1.300.000** | |
| | | | | | | |
| **D** | **BIAYA OPERASIONAL & UJI COBA LAPANGAN (OPERATIONAL)** | | | | | |
| 1 | Biaya Survei & Uji Coba Lapangan (Konstruksi/Workshop) | 3 | Kunjungan | 300.000 | 900.000 | Transportasi dan akomodasi pengambilan sampel video lapangan |
| 2 | Konsumsi Rapat Koordinasi Tim Proyek | 6 | Pertemuan | 150.000 | 900.000 | Rapat sprint planning dan evaluasi milestone proyek |
| 3 | Kuota Internet & Komunikasi Onsite | 3 | Bulan | 150.000 | 450.000 | Konektivitas pengujian sistem di lapangan |
| 4 | ATK, Penyusunan Laporan Akhir & Penjilidan Hardcover | 3 | Eksemplar | 150.000 | 450.000 | Dokumentasi resmi laporan proyek untuk dosen dan arsip |
| | **Subtotal Biaya Operasional** | | | | **2.700.000** | |

---

### REKAPITULASI TOTAL ANGGARAN BIAYA

| No | Kategori Komponen | Total Biaya (Rp) | Persentase |
| :---: | :--- | :---: | :---: |
| 1 | Biaya Tenaga Kerja (SDM) | 29.750.000 | 71,9% |
| 2 | Biaya Perangkat Keras & Infrastruktur | 7.600.000 | 18,4% |
| 3 | Biaya Perangkat Lunak & Cloud | 1.300.000 | 3,1% |
| 4 | Biaya Operasional & Uji Coba | 2.700.000 | 6,5% |
| | **Subtotal Anggaran Riil** | **41.350.000** | **100,0%** |
| | **Biaya Tak Terduga / Contingency (5%)** | **2.067.500** | - |
| | **TOTAL KESELURUHAN RENCANA ANGGARAN BIAYA** | **Rp 43.417.500** | - |
*(Terbilang: Empat Puluh Tiga Juta Empat Ratus Tujuh Belas Ribu Lima Ratus Rupiah)*

---

### PANDUAN INPUT KE MICROSOFT PROJECT (RESOURCE SHEET)

Jika dosen Anda meminta agar data biaya ini dimasukkan ke file **Microsoft Project (`.mpp`)**, ikuti langkah mudah berikut:

1. Buka MS Project &rarr; Klik menu **View** &rarr; Pilih **Resource Sheet**.
2. Masukkan data sumber daya sesuai tabel di bawah ini:

| Resource Name | Type | Initials | Max Units | Std. Rate | Cost/Use | Accrue At |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Project Manager | Work | PM | 100% | Rp 3.500.000 / mo | Rp 0 | Prorated |
| AI Engineer | Work | AI | 100% | Rp 4.000.000 / mo | Rp 0 | Prorated |
| Web Developer | Work | DEV | 100% | Rp 3.500.000 / mo | Rp 0 | Prorated |
| QA Specialist | Work | QA | 100% | Rp 2.500.000 / mo | Rp 0 | Prorated |
| Mini PC Server | Material | HW1 | - | - | Rp 5.500.000 | Start |
| IP Camera CCTV | Material | HW2 | - | - | Rp 850.000 | Start |
| Switch PoE & Kabel | Material | HW3 | - | - | Rp 650.000 | Start |
| Biaya Operasional & Uji Coba | Cost | OPS | - | - | Rp 2.700.000 | End |

3. Kembali ke **Gantt Chart**:
   - Di setiap aktivitas/tugas, masukkan *Resource* yang bertanggung jawab pada kolom **Resource Names**.
   - Tambahkan kolom **Cost** (*klik kanan header tabel &rarr; Insert Column &rarr; pilih Cost*). Total biaya proyek akan otomatis terkalkulasi secara matematis.
