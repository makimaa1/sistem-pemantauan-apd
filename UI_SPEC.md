# UI & Visual Specification (Industrial HSE Control Room)

## 1. Prinsip Anti-AI-Slop (Wajib Dipatuhi)
1. **NOL Ketergantungan Eksternal**: JANGAN gunakan CDN Tailwind, Bootstrap, Google Fonts, atau pustaka ikon eksternal. Tulis seluruh aturan gaya secara rapi di `static/styles.css` agar antarmuka dijamin tampil utuh meskipun komputer tidak terhubung ke internet saat presentasi.
2. **DILARANG Menggunakan Emoji**: Jangan gunakan karakter emoji apa pun di HTML, teks tombol, badge status, maupun pesan pop-up. Gunakan indikator titik warna CSS (status dot) atau teks formal.
3. **DILARANG Efek Dekoratif Berlebihan**: Tidak boleh ada gradasi warna ungu/biru/neon, glassmorphism (`backdrop-filter`), bayangan glow berwarna, atau sudut membulat ekstrem (`border-radius` maksimal `6px`).
4. **Tipografi Fungsional**: Gunakan font sistem yang tajam (`system-ui, -apple-system, "Segoe UI", Roboto, Arial, sans-serif`) dan gunakan `Consolas, "Courier New", monospace` khusus untuk jam kejadian, nilai FPS, persentase akurasi, dan angka metrik agar mudah dipindai mata.

## 2. Palet Warna Eksak (CSS Custom Properties)
- Latar Utama Halaman: `#F1F5F9`
- Permukaan Kartu / Panel: `#FFFFFF`
- Bilah Navigasi Atas: `#0F172A` (teks putih `#F8FAFC`)
- Garis Batas Panel: `1px solid #CBD5E1`
- Teks Utama: `#0F172A` | Teks Sekunder/Label: `#475569`
- Aksen Kepatuhan / Aktif: `#15803D` (latar badge `#DCFCE7`)
- Aksen Pelanggaran / Bahaya: `#B91C1C` (latar badge `#FEE2E2`)
- Aksen Peringatan / Fallback: `#B45309` (latar badge `#FEF3C7`)
- Tombol Primer (Kontrol Utama): `#1E293B` (hover `#334155`)

## 3. Tata Letak Halaman (`templates/index.html`)
Rancang agar pas di layar laptop standar (1366x768 hingga 1920x1080) dengan struktur berikut:

1. **Header Bar (Tinggi 52px)**:
   - Kiri: Nama aplikasi tegas `"SISTEM PEMANTAUAN KEPATUHAN APD"` diikuti subjudul tipis `"Unit Pengawasan K3 Proyek"`.
   - Kanan: Tiga indikator teks berbatas rapi:
     - Status Kamera (titik hijau `AKTIF` atau abu-abu `SIAGA`)
     - Info Model (`Model: best.pt` atau `Model: yolov8n.pt [Fallback]`)
     - Kecepatan Proses (`FPS: 0.0`)

2. **Baris Ringkasan Metrik (4 Kartu Sejajar dengan CSS Grid)**:
   - Kartu 1: **Sumber Input Aktif** (menampilkan nama file MP4, `"Webcam Lokal"`, atau `"Belum Dipilih"`)
   - Kartu 2: **Total Insiden Tercatat** (angka besar tegas)
   - Kartu 3: **Pelanggaran Tanpa Helm** (angka dengan garis tepi kiri merah tipis)
   - Kartu 4: **Pelanggaran Tanpa Rompi** (angka dengan garis tepi kiri kuning/oranye tipis)

3. **Area Kerja Utama (Grid 2 Kolom: Kiri `1.6fr`, Kanan `1fr`)**:
   - **Panel Kiri (Monitor Video & Kontrol Input)**:
     - Bilah kontrol di atas video berisi: tombol pilih & unggah file MP4 (`input type="file"` tersembunyi yang dipicu tombol rapi `"Unggah Rekaman MP4"`), tombol `"Gunakan Webcam"`, dan tombol `"Hentikan"`. Tampilkan pesan error tipis berwarna merah di bawah kontrol jika webcam gagal dibuka.
     - Bingkai penampil video berlatar hitam (`#09090B`) rasio terjaga (`aspect-ratio: 16 / 9`, `object-fit: contain`) yang memuat `<img id="videoStream" src="/video_feed">`.
   - **Panel Kanan (Tabel Riwayat Temuan Pelanggaran)**:
     - Header panel bertuliskan `"Riwayat Pelanggaran Terbaru"` di sebelah kiri dan tombol kecil `"Bersihkan Riwayat"` (dengan dialog `confirm()` sederhana) di sebelah kanan.
     - Tabel dengan area scroll vertikal (`max-height: 440px`, `overflow-y: auto`) berkolom: `Waktu`, `Jenis Pelanggaran` (dengan badge merah/kuning), `Akurasi` (format `87%`), dan tombol aksi `"Bukti"`.
     - Jika belum ada pelanggaran, tampilkan baris kosong yang rapi bertuliskan `"Belum ada catatan pelanggaran."`

4. **Modal Peninjau Bukti Foto**:
   - Ketika tombol `"Bukti"` pada baris tabel diklik, buka jendela modal bersih di tengah layar yang menampilkan foto tangkapan layar ukuran penuh, detail waktu, sumber video, jenis pelanggaran, dan tombol `"Tutup"` (bisa ditutup juga dengan klik area gelap di luar modal atau tombol `Escape`).

## 4. Perilaku Interaktif (`static/app.js`)
- Jalankan polling ringan `setInterval` setiap `1500ms` ke `/api/status` dan `/api/logs?limit=50`.
- Hindari me-render ulang innerHTML tabel jika data `id` terbaru dan jumlah item tidak berubah agar posisi scroll pengguna tidak melompat-lompat dan tombol `"Bukti"` tetap nyaman diklik.
- Saat mengunggah file MP4, ubah teks tombol menjadi `"Memuat Video..."` dan nonaktifkan sementara hingga respons selesai agar tidak diklik ganda.