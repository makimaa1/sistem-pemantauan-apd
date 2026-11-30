# UI & Visual Specification (Samsara × Linear Warm-Stone Studio)

## 1. Prinsip Desain (Anti-AI-Slop & Offline-First)
1. **NOL Ketergantungan Eksternal**: Tanpa CDN Tailwind, Bootstrap, Google Fonts, atau pustaka ikon eksternal. Seluruh gaya ditulis murni di `static/styles.css` agar 100% utuh saat presentasi offline.
2. **DILARANG Emoji & Efek Murahan**: Tidak ada emoji di antarmuka, tidak ada gradasi ungu/neon, tidak ada orb blur dekoratif, dan tidak ada kartu generik bertumpuk.
3. **Tipografi Fungsional**: Font sistem modern (`"Segoe UI Variable", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`) dengan ukuran dasar lega (`14px`) dan monospace (`"Cascadia Code", "JetBrains Mono", Consolas, monospace`) dengan `tabular-nums` untuk waktu, FPS, akurasi, dan poin.

## 2. Palet Warna (Warm-Stone & Matte-Charcoal)
- **Sidebar Navigasi**: Matte Charcoal `#141517` (permukaan `#1D1F23`, teks `#F3F4F6`)
- **Latar Utama Halaman**: Warm Stone Alabaster `#F4F3EF`
- **Permukaan Kartu / Panel**: Pure White `#FFFFFF` dengan garis tepi hangat `1px solid #E5E3DC`
- **Teks Utama**: `#18181B` | **Teks Sekunder**: `#52525B` | **Muted**: `#71717A`
- **Aksen Primer Tunggal**: Deep Signal Teal `#0F766E` (hover `#115E59`, tint `#F0FDFA`)
- **Aksen Semantik Terkendali**:
  - Patuh / Aktif: Emerald `#047857` (`#ECFDF5`)
  - Pelanggaran / Sanksi: Crimson `#C81E1E` (`#FEF2F2`)
  - Peringatan / Menunggu: Ochre `#B45309` (`#FFFBEB`)

## 3. Arsitektur Tata Letak Multi-View (`templates/index.html`)
App Shell 2 kolom (**Sidebar Matte Charcoal `256px`** + **Main Workspace Warm-Stone responsif**) dengan 4 halaman instan:

1. **Monitor & Ringkasan**:
   - Callout personal otomatis khusus Staff (menampilkan status kepatuhan, antrean konfirmasi, & poin penalti).
   - Grid atas proporsional (`1.35fr 1fr`): kiri **Kamera Pemantau** (`max-height: 350px`) + dropdown 5 video sampel akurat + kontrol input; kanan **Executive Safety Scorecard** (Hero Verification Ring + daftar breakdown metrik + ratio bar Helm vs Rompi).
   - Bawah full-width: Tabel **Insiden Terbaru** lengkap dengan thumbnail bukti, status konfirmasi, dan badge sanksi kantor.
2. **Riwayat Insiden**:
   - Filter pill 1-klik, pencarian real-time, toggle khusus Staff (*Insiden Saya* vs *Belum Diidentifikasi*), ekspor CSV, dan hapus semua (khusus Admin).
3. **Galeri Bukti**:
   - Grid kartu foto tangkapan layar CCTV ala Verkada; klik kartu untuk langsung membuka modal berita acara.
4. **Rekap Pekerja & Sanksi**:
   - Tabel akumulasi insiden, pelanggaran terbukti, poin penalti, rekomendasi eskalasi sanksi, dan status kepatuhan per pekerja.

## 4. Interaktivitas & Modal 2-Tahap (`static/app.js`)
- **Command Palette (`Ctrl + K`)**: Navigasi cepat antar halaman, ekspor CSV, dan logout.
- **Modal Berita Acara 2-Tahap**:
  - Kiri: foto bukti, evaluasi komponen Helm & Rompi, dan metadata kejadian.
  - Kanan: Panel **Identifikasi Pekerja** (khusus Admin), **Tahap 01 (Konfirmasi Pekerja)**, **Tahap 02 (Keputusan & Sanksi Kantor — interaktif untuk Admin, read-only untuk Staff)**, serta tombol **Cetak Berita Acara / SP** (`templates/print_report.html`).
- Polling `1500ms` dengan signature diffing lengkap (ID, nama pekerja, status konfirmasi, keputusan kantor, sanksi, poin) agar pembaruan tampil real-time tanpa mereset scroll.
