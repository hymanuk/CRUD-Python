#!/usr/bin/env bash
# Bangun aplikasi mandiri untuk macOS (.app + .dmg) atau Linux (tar.gz).
set -e
cd "$(dirname "$0")/.."
PY=$(command -v python3 || command -v python)
"$PY" -m venv .buildenv
.buildenv/bin/python -m pip install --upgrade pip
.buildenv/bin/python -m pip install -r requirements.txt pyinstaller
.buildenv/bin/python -m PyInstaller --noconfirm --clean --windowed \
  --name CatatanPenjualan --paths src --collect-all customtkinter \
  --add-data "assets:assets" \
  --hidden-import openpyxl --hidden-import tabulate src/main.py
if [ "$(uname)" = "Darwin" ]; then
    hdiutil create -volname "Catatan Penjualan" -srcfolder dist/CatatanPenjualan.app \
        -ov -format UDZO dist/CatatanPenjualan.dmg
    echo "Selesai: dist/CatatanPenjualan.dmg"
else
    tar -C dist -czf dist/CatatanPenjualan-linux.tar.gz CatatanPenjualan
    echo "Selesai: dist/CatatanPenjualan-linux.tar.gz"
fi
