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
| 1 | Project Manager (PM) | 3 | Orang/Bulan | 3.500.000 | 10.500.000 | Koordinasi tim, WBS, perancangan SOP alur sanksi K3 & laporan |
| 2 | Computer Vision / AI Engineer | 2 | Orang/Bulan | 4.000.000 | 8.000.000 | Pipeline YOLOv8, kalibrasi threshold, Torso Guard, IoU Resolver, Multi-Frame & 5 video sampel |
| 3 | Fullstack Web Developer | 3 | Orang/Bulan | 3.500.000 | 10.500.000 | FastAPI RBAC 3-Role, SQLite WAL, UI ruang kontrol, berita acara 3-tahap, cetak SP 3 tanda tangan & ekspor Excel (.xlsx) |
| 4 | QA & Testing Specialist | 1.5 | Orang/Bulan | 2.500.000 | 3.750.000 | Pengujian E2E 3-role (Operator/Staff/Manajer), uji privasi Staff, alur sanksi, cetak SP & stres test |
| | **Subtotal Biaya SDM** | | | | **32.750.000** | |
| | | | | | | |
| **B** | **BIAYA PERANGKAT KERAS & INFRASTRUKTUR (HARDWARE)** | | | | | |
| 1 | Mini PC Server Onsite (Intel i5, RAM 16GB, SSD 512GB) | 1 | Unit | 5.500.000 | 5.500.000 | Komputer inferensi lokal pemrosesan video real-time |
| 2 | IP Camera Outdoor CCTV Full HD 1080p PoE | 1 | Unit | 850.000 | 850.000 | Kamera utama pengawasan area konstruksi |
| 3 | Switch Hub PoE 4-Port + Kabel UTP Cat6 (50m) & Konektor | 1 | Paket | 650.000 | 650.000 | Jaringan transmisi video lokal minim latensi |
| 4 | USB HD Webcam (1080p, 30 FPS) | 1 | Unit | 350.000 | 350.000 | Kamera stasiun kontrol untuk simulasi indoor |
| 5 | Tripod Mounting & Bracket Kamera Outdoor | 1 | Set | 250.000 | 250.000 | Penyangga kokoh kamera pengawas lapangan |
| 6 | Printer Kantor K3 (Cetak Berita Acara & Surat Peringatan) | 1 | Unit | 1.450.000 | 1.450.000 | Pencetakan fisik Berita Acara Pelanggaran & Surat Peringatan (SP-1/SP-2/SP-3) |
| | **Subtotal Biaya Perangkat Keras** | | | | **9.050.000** | |
| | | | | | | |
| **C** | **BIAYA PERANGKAT LUNAK & LAYANAN CLOUD (SOFTWARE)** | | | | | |
| 1 | Sewa Cloud VPS Server (Sinkronisasi & Backup Log) | 3 | Bulan | 200.000 | 600.000 | Server cloud pemantauan jarak jauh |
| 2 | Domain & Sertifikat SSL Publik | 1 | Tahun | 250.000 | 250.000 | Akses aman dashboard manajemen terpusat |
| 3 | Cloud Storage Backup (Dataset Video & Log Bukti) | 3 | Bulan | 150.000 | 450.000 | Penyimpanan arsip foto pelanggaran K3 |
| 4 | Paket Tools Spreadsheet & Arsip PDF Berita Acara | 1 | Paket | 300.000 | 300.000 | Pengolahan ekspor Excel (.xlsx) 2-sheet laporan kepatuhan & arsip digital SP |
| | **Subtotal Biaya Software & Cloud** | | | | **1.600.000** | |
| | | | | | | |
| **D** | **BIAYA OPERASIONAL & PENGUJIAN LAPANGAN** | | | | | |
| 1 | Survei & Uji Coba Lapangan (Konstruksi/Workshop) | 3 | Kunjungan | 300.000 | 900.000 | Transportasi pengambilan sampel video lapangan |
| 2 | Konsumsi Rapat Koordinasi Tim Proyek | 6 | Pertemuan | 150.000 | 900.000 | Rapat sprint planning dan evaluasi milestone |
| 3 | Kuota Internet & Komunikasi Onsite | 3 | Bulan | 150.000 | 450.000 | Konektivitas pengujian sistem di lapangan |
| 4 | ATK, Kertas Kop Surat SP & Penjilidan Laporan Akhir | 3 | Paket | 200.000 | 600.000 | Kertas cetak Berita Acara/SP, dokumentasi resmi laporan proyek & arsip |
| | **Subtotal Biaya Operasional** | | | | **2.850.000** | |

---

### REKAPITULASI TOTAL ANGGARAN BIAYA

| No | Kategori Komponen | Total Biaya (Rp) | Persentase |
| :---: | :--- | :---: | :---: |
| 1 | Biaya Tenaga Kerja (SDM) | 32.750.000 | 70,8% |
| 2 | Biaya Perangkat Keras & Infrastruktur | 9.050.000 | 19,6% |
| 3 | Biaya Perangkat Lunak & Cloud | 1.600.000 | 3,5% |
| 4 | Biaya Operasional & Uji Coba | 2.850.000 | 6,2% |
| | **Subtotal Anggaran Riil** | **46.250.000** | **100,0%** |
| | **Biaya Tak Terduga / Contingency (5%)** | **2.312.500** | - |
| | **TOTAL KESELURUHAN RENCANA ANGGARAN BIAYA** | **Rp 48.562.500** | - |
*(Terbilang: Empat Puluh Delapan Juta Lima Ratus Enam Puluh Dua Ribu Lima Ratus Rupiah)*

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
| Printer Kantor K3 | Material | HW4 | - | - | Rp 1.450.000 | Start |
| Biaya Operasional & Uji Coba | Cost | OPS | - | - | Rp 2.850.000 | End |

3. Kembali ke **Gantt Chart**:
   - Di setiap aktivitas/tugas, masukkan *Resource* yang bertanggung jawab pada kolom **Resource Names**.
   - Tambahkan kolom **Cost** (*klik kanan header tabel &rarr; Insert Column &rarr; pilih Cost*). Total biaya proyek akan otomatis terkalkulasi secara matematis.
