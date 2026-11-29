"""Catatan Penjualan - versi terminal (CRUD sederhana).

    python cli.py

Memakai file data yang sama dengan aplikasi desktop (data/data.csv).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import lib.file as fl  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = fl.default_data_file(BASE)

MENU = """
=== Catatan Penjualan ===
1. Tambah transaksi
2. Lihat / cari transaksi
3. Ubah transaksi (berdasarkan nama)
4. Hapus transaksi (berdasarkan nama)
0. Keluar
"""


def ask_int(prompt):
    while True:
        try:
            value = fl.parse_int(input(prompt))
            if value > 0:
                return value
        except ValueError:
            pass
        print('  Masukkan bilangan bulat lebih dari 0 (mis. 15000 atau 15.000).')


def confirm(prompt):
    return input(prompt + ' [y/N]: ').strip().lower() in ('y', 'ya')


def ask_date(prompt):
    while True:
        text = input(prompt + ' [YYYY-MM-DD, kosong = hari ini]: ').strip()
        if not text:
            return fl.today()
        if fl.valid_date(text):
            return text
        print('  Format tanggal salah.')


def main():
    try:                                   # konsol Windows lama: hindari error encoding
        sys.stdout.reconfigure(errors='replace')
    except (AttributeError, ValueError):
        pass
    fl.ensure_file(DATA_FILE)
    while True:
        print(MENU)
        try:
            choice = input('Pilih menu: ').strip()
        except EOFError:
            break
        if choice == '1':
            name = input('Nama barang : ').strip()
            if not name:
                print('  Nama wajib diisi.')
                continue
            fl.create(name, ask_int('Harga       : '), ask_int('Jumlah      : '), DATA_FILE,
                      date=ask_date('Tanggal'))
            print('  Tersimpan.')
        elif choice == '2':
            fl.read(DATA_FILE, input('Kata kunci (kosong = semua): ').strip() or None)
        elif choice == '3':
            old = input('Nama barang yang diubah: ').strip()
            count = fl.count_by_name(DATA_FILE, old)
            if not count:
                print('  Nama tidak ditemukan.')
                continue
            if not confirm(f'  {count} baris bernama "{old}" akan diubah semua. Lanjut?'):
                continue
            name = input('Nama baru   : ').strip() or old
            n = fl.update(name, ask_int('Harga baru  : '), ask_int('Jumlah baru : '),
                          DATA_FILE, old, date=ask_date('Tanggal'))
            print(f'  {n} baris diubah.' if n else '  Nama tidak ditemukan.')
        elif choice == '4':
            old = input('Nama barang yang dihapus: ').strip()
            count = fl.count_by_name(DATA_FILE, old)
            if not count:
                print('  Nama tidak ditemukan.')
                continue
            if not confirm(f'  {count} baris bernama "{old}" akan DIHAPUS. Lanjut?'):
                continue
            n = fl.delete(DATA_FILE, old)
            print(f'  {n} baris dihapus.' if n else '  Nama tidak ditemukan.')
        elif choice == '0':
            break
        else:
            print('  Menu tidak dikenal.')


if __name__ == '__main__':
    main()
