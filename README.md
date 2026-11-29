# Catatan Penjualan Harian

Aplikasi desktop untuk mencatat penjualan toko kecil: kasir dengan struk, stok, laporan, dan backup. Dibangun dengan **Python**, **CustomTkinter**, dan **pandas**. Data disimpan sebagai file CSV biasa sehingga mudah dibuka di Excel.

## Fitur

- **Kasir** - klik produk untuk masuk ke keranjang, atur jumlah, pilih metode bayar, hitung kembalian otomatis (tombol uang cepat: Pas / 20rb / 50rb / 100rb), lalu cetak/salin/simpan **struk**. Mendukung "Item Bebas" untuk barang di luar katalog.
- **Dashboard interaktif** - kartu omzet dengan animasi angka dan grafik tren mini, perbandingan dengan kemarin/bulan lalu, target harian, metode pembayaran, produk terlaris, dan daftar restok. **Klik batang grafik** untuk melihat transaksi hari itu.
- **Transaksi** - tambah, ubah, duplikat, hapus (banyak baris), pencarian langsung, filter kategori/metode/periode, **rentang tanggal kustom** dengan **kalender**, urut kolom, menu klik kanan.
- **Produk & Stok** - katalog, status stok (Aman / Menipis / Habis), restok, lencana jumlah produk perlu restok di sidebar.
- **Laporan** - ringkasan per periode, omzet per kategori, top produk, **hari tersibuk dalam seminggu**, tren 12 bulan, ekspor Excel multi-sheet.
- **Undo / Redo** (50 langkah), **backup otomatis harian**, pemulihan backup, impor/ekspor CSV & Excel.
- Tema terang/gelap, ukuran antarmuka, palet perintah (`Ctrl+K`), pintasan keyboard, mode terminal (`cli.py`).

## Pasang & Jalankan (satu langkah)

Satu skrip **setup** memasang semua kebutuhan **sekaligus membuat shortcut**. Setelah itu aplikasi dibuka lewat shortcut.

| Platform | Jalankan | Shortcut yang dibuat |
|---|---|---|
| Windows (CMD / PowerShell) | `setup.bat` (di PowerShell: `.\setup.bat`) | Desktop + Start Menu, berikon, tanpa jendela hitam |
| macOS | `chmod +x setup.sh run.sh && ./setup.sh` | `Catatan Penjualan.app` di `~/Applications` dan Desktop |
| Linux | `chmod +x setup.sh run.sh && ./setup.sh` | Menu aplikasi + Desktop |
| Android (Termux) | `chmod +x setup.sh run.sh && ./setup.sh` | Widget Termux:Widget (**mode terminal**) |

Opsi: `setup.bat -NoLaunch` / `./setup.sh --no-launch` (jangan buka aplikasi di akhir), `setup.bat -Remove` / `./setup.sh --remove` (hapus shortcut).

Tanpa shortcut: `run.bat` (Windows), `./run.sh` (macOS/Linux/Termux), atau `python src/main.py`. Tambah `--cli` untuk mode terminal.

**Kebutuhan:** Python 3.10+ (disarankan 3.12) dengan Tkinter. Windows/macOS: Tkinter sudah ada di installer python.org. Linux: `sudo apt install python3-tk` (Debian/Ubuntu) atau `sudo dnf install python3-tkinter` (Fedora). Jika Tkinter/layar tidak ada, program otomatis memakai mode terminal.

> **Android:** Tkinter tidak tersedia di Android, jadi di Termux aplikasi berjalan dalam mode terminal dengan data CSV yang sama.

## Cara Pakai Singkat

1. **Produk & Stok** > `+ Produk` untuk mengisi katalog (stok boleh dikosongkan jika tidak dilacak).
2. **Kasir**: klik produk > atur jumlah > pilih metode bayar > `Bayar`. Struk muncul; transaksi tercatat otomatis (satu baris per barang, kolom Catatan = "Kasir").
3. Pantau **Dashboard** dan **Laporan**. Atur nama toko, alamat/kontak struk, dan target di **Pengaturan**.

## Pintasan Keyboard

| Pintasan | Fungsi |
|---|---|
| `Ctrl+N` | Transaksi baru |
| `Ctrl+B` | Buka Kasir |
| `Ctrl+K` | Palet perintah |
| `Ctrl+F` | Cari transaksi |
| `Ctrl+Z` / `Ctrl+Y` | Urungkan / ulangi |
| `Ctrl+E` | Ekspor transaksi |
| `Ctrl+1` ... `Ctrl+6` | Dashboard, Kasir, Transaksi, Produk & Stok, Laporan, Pengaturan |
| `Enter` (di pencarian Kasir) | Tambah produk pertama ke keranjang |
| `F5` | Muat ulang tampilan |
| `Enter` / `Esc` | Simpan / tutup dialog |
| `Delete` | Hapus baris terpilih |

Pintasan dinonaktifkan sementara saat dialog terbuka.

## Struktur Proyek

```
Python CRUD Upgrade/
├── setup.bat / setup.ps1 / setup.sh   # pasang dependensi + buat shortcut (satu langkah)
├── run.bat / run.ps1 / run.sh         # jalankan tanpa shortcut
├── requirements.txt
├── assets/                            # ikon aplikasi (icon.png, icon.ico)
├── build/                             # skrip pembuat installer (PyInstaller + Inno Setup)
├── .github/workflows/build.yml        # build installer otomatis di GitHub
└── src/
    ├── main.py          # titik masuk: pilih GUI atau terminal otomatis
    ├── gui.py           # antarmuka desktop (CustomTkinter)
    ├── cli.py           # versi terminal
    ├── lib/file.py      # data: CSV, backup, analisis, struk, impor/ekspor
    └── data/            # data.csv, produk.csv, settings.json, backup/
```

## Format Data

**`data.csv`** - `Tanggal, Nama, Kategori, Harga, Volume, Total, Metode, Catatan` (tanggal `YYYY-MM-DD`; metode: Tunai, QRIS, Transfer, Debit).
**`produk.csv`** - `Nama, Kategori, Harga, Stok`. `Stok` = total stok masuk; kosongkan jika tidak dilacak. Sisa = stok masuk - total terjual.
**Impor**: file CSV/Excel minimal berkolom `Nama`, `Harga`, `Volume` (alias `Barang`, `Qty`, `Jumlah` dikenali). Harga seperti `Rp 10.000` dibersihkan otomatis; tanggal `27/11/2026` dibaca hari/bulan/tahun.

Lokasi data bisa diganti dengan variabel lingkungan `PENJUALAN_DATA` (mis. `D:\toko\data.csv`).

## Membuat Installer (.exe / .dmg / .tar.gz)

Untuk dibagikan ke orang yang tidak punya Python. Installer dibangun di OS tujuannya:

| Hasil | Cara |
|---|---|
| `dist\CatatanPenjualan-Setup.exe` (Windows) | Pasang [Inno Setup 6](https://jrsoftware.org/isinfo.php), jalankan `build\build_windows.bat` |
| `dist/CatatanPenjualan.dmg` (macOS) | `bash build/build_unix.sh` |
| `dist/CatatanPenjualan-linux.tar.gz` (Linux) | `bash build/build_unix.sh` |
| Ketiganya | Unggah ke GitHub > tab **Actions** > *Build installer* > *Run workflow* |

Versi installer menyimpan data di folder pengguna (Windows `%APPDATA%\CatatanPenjualan`, macOS `~/Library/Application Support/CatatanPenjualan`, Linux `~/.local/share/CatatanPenjualan`) sehingga aman saat update/uninstall. Installer Windows otomatis membuat shortcut Desktop dan Start Menu.

## Changelog

**v3.1 - perbaikan bug**
- **Data aman:** penyimpanan atomik (file lama tidak rusak bila crash/mati listrik); jika CSV sedang dibuka di Excel, muncul pesan "GAGAL menyimpan" (sebelumnya error diam-diam dan data hanya di memori); file CSV rusak dikarantina menjadi `*.rusak-<waktu>` dan aplikasi tetap terbuka.
- **Produk bernama `NA`, `Null`, `None`** (atau `007`) tidak lagi hilang/berubah saat dibaca dari CSV.
- **Angka desimal** (`1,5`, `0.5`) kini ditolak dengan pesan jelas; sebelumnya `1,5` diam-diam terbaca 15. Format `15.000` / `Rp 15.000` tetap diterima.
- **Stok & statistik** tidak lagi terpecah oleh huruf besar/kecil (`kopi susu` = `Kopi Susu`); nama otomatis disamakan dengan katalog.
- **Ganti hari otomatis:** aplikasi yang dibiarkan terbuka lewat tengah malam kini memperbarui "hari ini", tanggal kasir, dan backup harian.
- **Layar kecil / skala 125-150%:** dialog tidak lagi melebihi layar (isi bisa di-scroll, tombol Simpan selalu terlihat), jendela awal dibatasi ukuran layar, kolom tabel menyesuaikan lebar, dashboard bisa di-scroll, tombol **Bayar** di Kasir selalu terlihat, filter Transaksi tidak terpotong.
- **Impor:** tanggal ISO tidak lagi memicu peringatan; baris dengan harga/jumlah tidak valid dilewati dan dihitung di pesan; teks berawalan `=` diamankan agar tidak jadi rumus Excel saat ekspor.
- **Undo/Redo:** "Redo" tidak lagi menyisakan riwayat usang setelah memulihkan backup.
- **Kecepatan:** hanya halaman yang tampil yang disegarkan setelah perubahan data.
- **Versi terminal:** konfirmasi sebelum ubah/hapus (semua baris bernama sama terpengaruh), nama tak peka huruf besar/kecil, validasi angka yang sama dengan GUI.
- Pintasan `Cmd` di macOS; notifikasi error tampil lebih lama; baris produk "Aman" tidak lagi hijau semua.

**v3.0 - fitur & tampilan**
- Baru: halaman **Kasir** (keranjang, kembalian, struk salin/simpan/cetak, item bebas), **kalender**, **rentang tanggal kustom**, grafik dashboard **bisa diklik**, sparkline + animasi angka, lencana sidebar, grafik **hari tersibuk**, alamat & catatan kaki struk, ikon aplikasi, dan setup satu langkah `setup.*`.

**v2.x - perbaikan awal**
- Halaman Laporan error di pandas baru; restok produk tak-dilacak langsung "Habis"; restart skala gagal di Windows saat path ber-spasi; harga terisi ulang menimpa ketikan; `KeyError` dari toast; pintasan aktif saat dialog terbuka; `install.bat` salah ketik; `cli.py` hilang; CSV lama tanpa `Total`; mode installer menyimpan data di folder pengguna.
