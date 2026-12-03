# SINTAKS DAN PERINTAH EKSEKUSI SISTEM

## 1. Pemasangan Dependensi
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Jika PyTorch dan Ultralytics sudah terpasang global, pakai `python -m venv --system-site-packages .venv` agar tidak mengunduh ulang. Jika `Activate.ps1` diblokir, jalankan langsung lewat `.\.venv\Scripts\python.exe`, misalnya `.\.venv\Scripts\python.exe run.py`.

## 2. Pengunduhan Bobot Model
`models/best.pt` sudah tersedia di repositori.
```bash
python download_model.py          # Tidak menimpa model yang sudah ada
python download_model.py --force  # Mengganti models/best.pt
```

## 3. Menjalankan Server
```bash
python run.py
```
Dashboard: http://127.0.0.1:8000

## 4. Menjalankan Lewat Uvicorn
```bash
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
Aplikasi hanya menerima host `127.0.0.1` dan `localhost` karena tidak memiliki login. Akses dari perangkat lain ditolak kecuali `ALLOWED_HOSTS` diubah dan autentikasi ditambahkan.

## 5. Menjalankan Pengujian
```bash
pip install httpx
python tests/run_all_tests.py
```
