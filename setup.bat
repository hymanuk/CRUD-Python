@echo off
rem Setup satu klik: pasang dependensi + buat shortcut Desktop & Start Menu.
rem Bisa dijalankan dari CMD maupun PowerShell (.\setup.bat). Opsi: -NoLaunch, -Remove
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup.ps1" %*
if errorlevel 1 (
    echo.
    echo Setup gagal. Lihat pesan di atas.
    pause
    exit /b 1
)
