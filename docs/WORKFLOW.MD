# WORKFLOW SISTEM PEMANTAUAN APD

## 1. Siklus Hidup Stream
```
[Pilih Sumber] --> [Buka dan Validasi Sumber] --gagal--> [HTTP 400, stream lama tetap jalan]
                         |
                       sukses
                         v
              [Hentikan Stream Lama] --> [Mulai Worker Baru]
                         |
                         v
   [Baca Frame] --> [Resize 960px] --> [YOLOv8 tiap 2 frame]
                         |
                         v
   [Kaitkan APD ke Orang] --> [Status ok / missing / unknown]
                         |
                         v
   [Lacak Orang] --> [Konfirmasi 5 dari 8 inferensi]
                         |
          +--------------+---------------+
          |              |               |
       [Hijau]        [Kuning]        [Merah]
    APD Lengkap   Belum Terverifikasi  Pelanggaran
                                         |
                                [Lewat cooldown 60 detik?]
                                         | ya
                                [Simpan Bukti + SQLite]
```

## 2. Status Stream
- SIAGA ke AKTIF: sumber valid dan worker berjalan.
- AKTIF ke SIAGA: tombol Hentikan, kamera terputus lebih dari 3 detik, atau 30 kegagalan frame berturut-turut.
- Jika berhenti karena gangguan, `last_error` terisi dan pesan tampil di dashboard.

## 3. Checkpoint
- Model: `best.pt` dipindai lalu dimuat. Jika gagal, sistem mencoba `yolov8n.pt`. Jika gagal juga, server tetap menyala tanpa inferensi.
- Video file: berulang otomatis, dan pelacakan orang diulang pada awal setiap putaran.
- Pencatatan: kegagalan menyimpan bukti atau menulis database dicatat ke log tanpa menghentikan stream.

## 4. Siklus Berita Acara, Penugasan, & Keputusan Sanksi Kantor
```
[Pelanggaran Tercatat ("Pekerja Lapangan")]
                 |
                 v
[Tahap 1 - Admin Assign Pekerja] ---> [Muncul di Panel "Menunggu Konfirmasi Anda" Staff]
                 |
                 v
[Tahap 2 - Hak Jawab Staff / Admin] -> (Mengakui / Bantahan / Dibatalkan Admin)
                 |
                 v
[Tahap 3 - Keputusan Final Kantor (Admin)]
        +--------+--------+
        |                 |
[Terbukti Melanggar]  [Bebas Sanksi]
        |
        v
[Tetapkan Sanksi + Update Poin & Eskalasi di Profil Pekerja] ---> [Cetak Berita Acara / SP (PDF)]
```
