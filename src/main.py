"""Catatan Penjualan Harian - satu pintu masuk untuk semua platform.

    python main.py          # GUI desktop (Windows / macOS / Linux)
    python main.py --cli    # mode terminal (semua platform, termasuk Android/Termux)

Jika Tkinter tidak tersedia (mis. Android/Termux atau server tanpa layar),
program otomatis memakai mode terminal.
"""
import os
import subprocess
import sys

GUI_PACKAGES = {'customtkinter': 'customtkinter', 'pandas': 'pandas',
                'tabulate': 'tabulate', 'openpyxl': 'openpyxl'}
CLI_PACKAGES = {'pandas': 'pandas', 'tabulate': 'tabulate', 'openpyxl': 'openpyxl'}


def is_android():
    return 'TERMUX_VERSION' in os.environ or 'ANDROID_ROOT' in os.environ \
        or hasattr(sys, 'getandroidapilevel')


def gui_available():
    """True bila Tkinter bisa dipakai dan ada layar."""
    if is_android():
        return False
    try:
        import tkinter  # noqa: F401
    except ImportError:
        return False
    if sys.platform.startswith('linux') and not (os.environ.get('DISPLAY')
                                                 or os.environ.get('WAYLAND_DISPLAY')):
        return False
    return True


def ensure_packages(required):
    """Pasang otomatis paket yang belum ada (hanya sekali)."""
    if getattr(sys, 'frozen', False):         # hasil installer: semua paket sudah di dalam
        return
    missing = []
    for module, package in required.items():
        try:
            __import__(module)
        except ImportError:
            missing.append(package)
    if missing:
        print('Memasang paket yang dibutuhkan:', ', '.join(missing))
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install', *missing])
        except (subprocess.CalledProcessError, OSError) as exc:
            sys.exit(f'Gagal memasang paket ({exc}).\n'
                     'Jalankan manual:  pip install -r requirements.txt\n'
                     'Di Termux (Android) pandas lebih mudah lewat:  pkg install python-pandas')


def main():
    want_cli = '--cli' in sys.argv[1:]
    if not want_cli and not gui_available():
        print('GUI tidak tersedia di perangkat ini (Tkinter/layar tidak ditemukan) '
              '- memakai mode terminal.\n')
        want_cli = True
    if want_cli:
        ensure_packages(CLI_PACKAGES)
        import cli
        cli.main()
    else:
        ensure_packages(GUI_PACKAGES)
        import gui
        gui.main()


if __name__ == '__main__':
    main()
