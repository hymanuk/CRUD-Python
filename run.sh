#!/usr/bin/env bash
# Jalankan aplikasi: Linux, macOS, Android (Termux). Tambah --cli untuk mode terminal.
cd "$(dirname "$0")"
if [ -x .venv/bin/python ]; then PY=.venv/bin/python
else PY=$(command -v python3 || command -v python); fi
[ -z "$PY" ] && { echo "Python tidak ditemukan. Jalankan ./setup.sh dulu."; exit 1; }
exec "$PY" src/main.py "$@"
