@echo off
rem Bangun CatatanPenjualan.exe (+ installer Setup.exe bila Inno Setup terpasang)
cd /d "%~dp0.."
set PY=python
where python >nul 2>nul || set PY=py

%PY% -m venv .buildenv || goto :err
".buildenv\Scripts\python.exe" -m pip install --upgrade pip || goto :err
".buildenv\Scripts\python.exe" -m pip install -r requirements.txt pyinstaller || goto :err

".buildenv\Scripts\python.exe" -m PyInstaller --noconfirm --clean --windowed ^
  --name CatatanPenjualan --paths src --collect-all customtkinter ^
  --icon assets\icon.ico --add-data "assets;assets" ^
  --hidden-import openpyxl --hidden-import tabulate src\main.py || goto :err

set ISCC=
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" set ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" set ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe
if defined ISCC (
    "%ISCC%" build\installer.iss || goto :err
    echo.
    echo Selesai: dist\CatatanPenjualan-Setup.exe
) else (
    echo.
    echo Aplikasi siap di dist\CatatanPenjualan\  ^(folder bisa langsung dipakai/di-zip^).
    echo Untuk membuat Setup.exe, pasang Inno Setup 6 ^(https://jrsoftware.org/isinfo.php^) lalu jalankan ulang.
)
pause
exit /b 0
:err
echo Build gagal.
pause
exit /b 1
