#!/usr/bin/env bash
# Setup satu langkah: pasang dependensi + buat shortcut.
# Linux (menu aplikasi + Desktop), macOS (Catatan Penjualan.app), Android/Termux (Termux:Widget).
# Opsi: --no-launch (jangan buka aplikasi)   --remove (hapus shortcut)
set -e
cd "$(dirname "$0")"
ROOT="$(pwd)"
NAME="Catatan Penjualan"
NOLAUNCH=0; REMOVE=0
for a in "$@"; do
    case "$a" in --no-launch) NOLAUNCH=1;; --remove) REMOVE=1;; esac
done
IS_TERMUX=0; { [ -n "$TERMUX_VERSION" ] || [ -d /data/data/com.termux ]; } && IS_TERMUX=1
IS_MAC=0; [ "$(uname)" = "Darwin" ] && IS_MAC=1

desktop_dir() { xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop"; }

# ---------------------------------------------------------------- hapus
if [ "$REMOVE" = 1 ]; then
    rm -f ~/.local/share/applications/catatan-penjualan.desktop "$(desktop_dir)/catatan-penjualan.desktop" \
          ~/.shortcuts/Catatan-Penjualan "$HOME/Desktop/$NAME.app" 2>/dev/null || true
    rm -rf "$HOME/Applications/$NAME.app" 2>/dev/null || true
    echo "Shortcut dihapus."; exit 0
fi

# ------------------------------------------------------------ 1. paket
echo "[1/3] Menyiapkan lingkungan Python..."
if [ "$IS_TERMUX" = 1 ]; then
    pkg update -y >/dev/null
    pkg install -y python python-pandas >/dev/null
    pip install -q tabulate openpyxl
else
    PY=$(command -v python3 || command -v python || true)
    if [ -z "$PY" ]; then
        echo "Python belum terpasang."
        echo "  macOS : brew install python python-tk"
        echo "  Debian/Ubuntu : sudo apt install python3 python3-venv python3-tk"
        echo "  Fedora : sudo dnf install python3 python3-tkinter"
        exit 1
    fi
    [ -x .venv/bin/python ] || "$PY" -m venv .venv
    echo "[2/3] Memasang paket..."
    .venv/bin/python -m pip install -q --upgrade pip
    .venv/bin/python -m pip install -q -r requirements.txt
    if ! .venv/bin/python -c "import tkinter" 2>/dev/null; then
        echo "PERINGATAN: Tkinter belum ada - hanya mode terminal yang jalan."
        echo "  Debian/Ubuntu : sudo apt install python3-tk | Fedora : sudo dnf install python3-tkinter | macOS : brew install python-tk"
    fi
fi
chmod +x run.sh

# --------------------------------------------------------- 3. shortcut
echo "[3/3] Membuat shortcut..."
if [ "$IS_TERMUX" = 1 ]; then
    mkdir -p ~/.shortcuts
    printf '#!/data/data/com.termux/files/usr/bin/bash\ncd "%s" && ./run.sh --cli\n' "$ROOT" > ~/.shortcuts/Catatan-Penjualan
    chmod +x ~/.shortcuts/Catatan-Penjualan
    echo "Selesai. Pasang aplikasi Termux:Widget, lalu tambahkan widget 'Catatan-Penjualan' ke layar utama."
    echo "Atau jalankan langsung:  ./run.sh"
    exit 0
elif [ "$IS_MAC" = 1 ]; then
    APP="$HOME/Applications/$NAME.app"
    mkdir -p "$APP/Contents/MacOS"
    printf '#!/bin/bash\ncd "%s" && exec ./run.sh\n' "$ROOT" > "$APP/Contents/MacOS/launcher"
    chmod +x "$APP/Contents/MacOS/launcher"
    cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleName</key><string>$NAME</string>
<key>CFBundleExecutable</key><string>launcher</string>
<key>CFBundleIdentifier</key><string>id.catatan.penjualan</string>
<key>CFBundlePackageType</key><string>APPL</string>
</dict></plist>
PLIST
    ln -sfn "$APP" "$HOME/Desktop/$NAME.app" 2>/dev/null || true
    LAUNCH="open \"$APP\""
    echo "Selesai. '$NAME' ada di ~/Applications dan Desktop (klik kanan > Buka saat pertama kali)."
else
    ENTRY="[Desktop Entry]
Type=Application
Name=$NAME
Comment=Catatan penjualan harian
Exec=\"$ROOT/run.sh\"
Path=$ROOT
Icon=$ROOT/assets/icon.png
Terminal=false
Categories=Office;Finance;"
    mkdir -p ~/.local/share/applications
    printf '%s\n' "$ENTRY" > ~/.local/share/applications/catatan-penjualan.desktop
    D="$(desktop_dir)"
    if [ -d "$D" ]; then
        printf '%s\n' "$ENTRY" > "$D/catatan-penjualan.desktop"
        chmod +x "$D/catatan-penjualan.desktop"
        command -v gio >/dev/null && gio set "$D/catatan-penjualan.desktop" metadata::trusted true 2>/dev/null || true
    fi
    LAUNCH="nohup ./run.sh >/dev/null 2>&1 &"
    echo "Selesai. '$NAME' ada di menu aplikasi dan Desktop."
fi
[ "$NOLAUNCH" = 1 ] || eval "$LAUNCH"
