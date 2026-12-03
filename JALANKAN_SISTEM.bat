@echo off
title Sistem Pemantauan Kepatuhan APD K3
chcp 65001 >nul
cd /d "%~dp0"

echo ========================================================================
echo   SISTEM PEMANTAUAN KEPATUHAN APD K3 (YOLOv8 + FastAPI)
echo   Universitas Pamulang - Manajemen Proyek Informatika
echo ========================================================================
echo.

:: 1. Cek ketersediaan Python (python atau py)
set "PY_CMD="
where python >nul 2>&1
if %errorlevel%==0 (
    set "PY_CMD=python"
) else (
    where py >nul 2>&1
    if %errorlevel%==0 (
        set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    echo [PERHATIAN] Python belum terpasang di laptop ini!
    echo.
    echo Silakan install Python 3.11 terlebih dahulu:
    echo   1. Buka https://www.python.org/downloads/
    echo   2. Saat instalasi, WAJIB centang "Add Python to PATH"
    echo   3. Setelah selesai, klik 2x file JALANKAN_SISTEM.bat ini lagi.
    echo.
    pause
    exit /b 1
)

echo [OK] Python terdeteksi (%PY_CMD%).

:: 2. Buat Virtual Environment & install dependensi jika belum ada
if not exist ".venv\Scripts\python.exe" (
    echo.
    echo [INFO] Menyiapkan environment pertama kali (.venv)...
    %PY_CMD% -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Gagal membuat virtual environment Python.
        pause
        exit /b 1
    )

    echo [INFO] Mengunduh & memasang library dari requirements.txt...
    echo        (Hanya sekali di awal, membutuhkan internet sekitar 2-5 menit)
    echo.
    ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
    ".venv\Scripts\python.exe" -m pip install -r requirements.txt
    if errorlevel 1 (
        echo.
        echo [ERROR] Gagal memasang library. Pastikan koneksi internet aktif.
        pause
        exit /b 1
    )
    echo [OK] Seluruh library berhasil terpasang!
) else (
    echo [OK] Environment .venv sudah siap (melewati instalasi).
)

echo.
echo [INFO] Menyalakan server lokal di http://127.0.0.1:8000 ...
echo [INFO] Browser akan terbuka otomatis dalam beberapa detik.
echo [INFO] JANGAN TUTUP jendela ini selama aplikasi digunakan.
echo        Tekan CTRL + C untuk menghentikan server.
echo ========================================================================
echo.

:: 3. Buka browser otomatis setelah jeda singkat agar server siap
start "" cmd /c "timeout /t 4 /nobreak >nul & start http://127.0.0.1:8000"

:: 4. Jalankan server FastAPI
".venv\Scripts\python.exe" run.py
pause
