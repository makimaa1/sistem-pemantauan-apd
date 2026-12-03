# RUNBOOK DAN PENANGANAN KENDALA (TROUBLESHOOTING)

## 1. Topi Terbaca Helm atau Baju Terbaca Rompi
- Gejala: topi atau kaus terang mendapat label `Helm` atau `Rompi`, atau rompi oranye ditandai `Tanpa Rompi`.
- Diagnosis: model tidak memiliki kelas topi atau baju biasa. Menaikkan ambang atau memakai filter warna juga menolak APD asli.
- Resolusi: latih ulang model.
  1. Kumpulkan dataset APD dan tambahkan foto topi, helm sepeda, kaus terang, serta rompi oranye.
  2. Beri label `NO-Hardhat` dan `NO-Safety Vest` pada contoh tersebut sesuai kondisinya.
  3. Latih memakai GPU, misalnya Google Colab: `yolo detect train model=yolov8s.pt data=data.yaml epochs=100 imgsz=640`.
  4. Pakai `runs/detect/train/weights/best.pt` sebagai `models/best.pt`.
  5. Evaluasi per kelas pada foto yang tidak ikut pelatihan, lalu jalankan `python tests/run_all_tests.py`.

## 2. Pekerja Berkotak Kuning
- Gejala: label `APD Belum Terverifikasi`.
- Diagnosis: model tidak menemukan bukti APD maupun pelanggaran, biasanya karena orang jauh, tertutup, atau membungkuk.
- Resolusi: tidak dicatat sebagai pelanggaran. Periksa posisi kamera dan resolusi video.

## 3. Pesan Sumber Video Terputus
- Gejala: pesan gangguan tampil dan status kembali SIAGA.
- Resolusi: periksa kabel kamera dan izin Windows Settings -> Privacy & Security -> Camera, lalu klik Gunakan Webcam lagi.

## 4. Model Tidak Tersedia atau Mode Fallback
- Gejala: header menampilkan `Tidak tersedia` atau `yolov8n.pt [Fallback]`, dan pelanggaran tidak dicatat.
- Diagnosis: `best.pt` hilang, rusak, atau ditolak pemindaian. Lihat log server.
- Resolusi: pulihkan dengan `git checkout -- models/best.pt`, atau jalankan `python download_model.py --force`.

## 5. HTTP 400 atau 403 Saat Mengakses API
- HTTP 400 `Invalid host header`: akses memakai host selain `127.0.0.1` atau `localhost`.
- HTTP 403: permintaan datang dari situs atau port lain.

## 6. Port 8000 Sudah Digunakan
```bash
uvicorn app.main:app --port 8080
```
Jika perlu, tutup jendela terminal server yang lama. Hindari mematikan semua proses Python sekaligus karena aplikasi lain ikut berhenti.
