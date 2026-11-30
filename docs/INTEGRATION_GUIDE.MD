# PANDUAN INTEGRASI SISTEM (INTEGRATION GUIDE)

Proyek ini tidak memakai webhook port 4000 maupun IPC. RTSP dan ekspor CSV belum tersedia.

## 1. REST API
Kontrak lengkap ada di `ARCHITECTURE.md` bagian 5.

| Metode | Rute | Fungsi |
| :--- | :--- | :--- |
| GET | `/video_feed` | Stream MJPEG |
| POST | `/api/stream/upload` | Unggah video dan mulai stream |
| POST | `/api/stream/sample` | Putar video sampel |
| POST | `/api/stream/webcam` | Mulai webcam |
| POST | `/api/stream/stop` | Hentikan stream |
| GET | `/api/status` | Status dan statistik, termasuk `last_error` |
| GET | `/api/logs?limit=50` | Riwayat (`limit` 1 sampai 500) |
| DELETE | `/api/logs` | Hapus riwayat dan bukti |

## 2. Batasan Akses
- Host selain `127.0.0.1` dan `localhost` mendapat HTTP 400.
- POST dan DELETE dari origin lain mendapat HTTP 403.
- Unggahan melebihi 500 MB mendapat HTTP 413.
