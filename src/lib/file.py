"""Lapisan data Aplikasi Catatan Penjualan Harian.

- Transaksi  : data/data.csv    (Tanggal, Nama, Kategori, Harga, Volume, Total, Metode, Catatan)
- Produk     : data/produk.csv  (Nama, Kategori, Harga, Stok)
- Pengaturan : data/settings.json

Fungsi lama (create / read / update / delete) tetap tersedia agar kompatibel
dengan versi terminal (cli.py).
"""
import json
import os
import re
import shutil
import sys
from datetime import datetime, timedelta

import pandas as pd
from tabulate import tabulate

COLUMNS = ['Tanggal', 'Nama', 'Kategori', 'Harga', 'Volume', 'Total', 'Metode', 'Catatan']
PRODUCT_COLUMNS = ['Nama', 'Kategori', 'Harga', 'Stok']
DATE_FMT = '%Y-%m-%d'
MAX_BACKUP = 15
METODE = ['Tunai', 'QRIS', 'Transfer', 'Debit']
DEFAULT_CATEGORIES = ['Umum', 'Makanan', 'Minuman', 'Snack', 'Lainnya']

DEFAULT_SETTINGS = {
    'theme': 'System',        # System / Light / Dark
    'scale': 100,             # 80 - 150 (%)
    'store_name': 'Toko Saya',
    'daily_target': 500000,
    'low_stock': 5,
    'address': '',
    'receipt_note': 'Terima kasih atas kunjungan Anda!',
}


APP_ID = 'CatatanPenjualan'


def parse_int(text):
    """'15.000' / 'Rp 15.000' / '15000' -> 15000. Desimal ('1,5', '2.50') ditolak (ValueError)."""
    t = str(text).strip().lower().replace('rp', '').replace(' ', '')
    if re.fullmatch(r'\d+', t):
        return int(t)
    if re.fullmatch(r'\d+\.0{1,2}', t):                 # '10000.0' hasil ekspor Excel
        return int(t.split('.')[0])
    if re.fullmatch(r'\d{1,3}([.,]\d{3})+', t):
        return int(re.sub(r'[.,]', '', t))
    raise ValueError('bukan bilangan bulat')


def _read_csv(path, **kw):
    """Baca CSV tanpa mengubah teks: 'NA'/'null' tetap nama produk."""
    return pd.read_csv(path, keep_default_na=False, na_values=[''], dtype=str, **kw)


def _write_csv(df, path):
    """Tulis lewat file sementara lalu ganti (atomik): file lama tak rusak bila gagal/crash."""
    tmp = path + '.tmp'
    try:
        df.to_csv(tmp, index=False, encoding='utf-8')
        os.replace(tmp, path)
    except OSError:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def canon_name(products, name):
    """Samakan huruf besar/kecil dengan nama di katalog ('kopi susu' -> 'Kopi Susu')."""
    name = ' '.join(str(name).split())
    if products is not None and not products.empty:
        hit = products.loc[products['Nama'].str.lower() == name.lower(), 'Nama']
        if not hit.empty:
            return hit.iloc[0]
    return name



def default_data_file(base):
    """Lokasi data.csv.

    - PENJUALAN_DATA (variabel lingkungan) selalu diutamakan.
    - Mode installer (PyInstaller): folder data pengguna (bisa ditulis, aman saat
      update/uninstall) - %APPDATA%, ~/Library/Application Support, ~/.local/share.
    - Mode biasa (python main.py): <proyek>/src/data/data.csv (portabel).
    """
    env = os.environ.get('PENJUALAN_DATA')
    if env:
        return env
    if getattr(sys, 'frozen', False):
        if sys.platform.startswith('win'):
            root = os.environ.get('APPDATA') or os.path.expanduser('~')
        elif sys.platform == 'darwin':
            root = os.path.expanduser('~/Library/Application Support')
        else:
            root = os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share')
        return os.path.join(root, APP_ID, 'data.csv')
    return os.path.join(base, 'data', 'data.csv')


# ----------------------------------------------------------------- helper
def rupiah(value):
    """Format angka menjadi 'Rp 1.234.567'."""
    try:
        v = int(round(float(value)))
    except (TypeError, ValueError):
        return 'Rp 0'
    sign = '-' if v < 0 else ''
    return f"{sign}Rp {abs(v):,}".replace(',', '.')


def short_rupiah(value):
    """Ringkas: 1,2jt / 350rb."""
    v = float(value)
    if abs(v) >= 1_000_000:
        s = f'{v / 1_000_000:.1f}'.rstrip('0').rstrip('.').replace('.', ',')
        return s + 'jt'
    if abs(v) >= 1_000:
        return f'{v / 1_000:.0f}rb'
    return str(int(v))


def num(value):
    return f'{int(value):,}'.replace(',', '.')


def today():
    return datetime.now().strftime(DATE_FMT)


def valid_date(text):
    try:
        datetime.strptime(str(text), DATE_FMT)
        return True
    except (TypeError, ValueError):
        return False


def data_dir(file_name):
    return os.path.dirname(file_name) or '.'


def product_path(file_name):
    return os.path.join(data_dir(file_name), 'produk.csv')


def settings_path(file_name):
    return os.path.join(data_dir(file_name), 'settings.json')


# -------------------------------------------------------------- file / skema
def ensure_file(file_name):
    """Pastikan file transaksi & produk ada dan memakai skema terbaru."""
    folder = data_dir(file_name)
    os.makedirs(folder, exist_ok=True)

    if not os.path.exists(file_name) or os.path.getsize(file_name) == 0:
        _write_csv(pd.DataFrame(columns=COLUMNS), file_name)
    else:
        df = _read_csv(file_name)
        if list(df.columns) != COLUMNS:          # migrasi skema lama
            if 'Tanggal' not in df.columns:
                df.insert(0, 'Tanggal', datetime.fromtimestamp(
                    os.path.getmtime(file_name)).strftime(DATE_FMT))
            for col, default in (('Kategori', 'Umum'), ('Metode', 'Tunai'), ('Catatan', '')):
                if col not in df.columns:
                    df[col] = default
            if 'Total' not in df.columns and {'Harga', 'Volume'} <= set(df.columns):
                df['Total'] = (pd.to_numeric(df['Harga'], errors='coerce').fillna(0)
                               * pd.to_numeric(df['Volume'], errors='coerce').fillna(0))
            _write_csv(df.reindex(columns=COLUMNS), file_name)

    pp = product_path(file_name)
    if not os.path.exists(pp) or os.path.getsize(pp) == 0:
        _write_csv(pd.DataFrame(columns=PRODUCT_COLUMNS), pp)


def normalize(df):
    df = df.reindex(columns=COLUMNS).copy()
    df['Tanggal'] = df['Tanggal'].fillna(today()).astype(str)
    for col, default in (('Nama', ''), ('Kategori', 'Umum'), ('Metode', 'Tunai'), ('Catatan', '')):
        df[col] = df[col].fillna(default).astype(str)
    for col in ('Harga', 'Volume', 'Total'):
        df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
    return df.reset_index(drop=True)


def load(file_name):
    ensure_file(file_name)
    return normalize(_read_csv(file_name))


def save(df, file_name):
    _write_csv(normalize(df), file_name)


def load_products(file_name):
    ensure_file(file_name)
    df = _read_csv(product_path(file_name)).reindex(columns=PRODUCT_COLUMNS)
    df['Nama'] = df['Nama'].fillna('').astype(str)
    df['Kategori'] = df['Kategori'].fillna('Umum').astype(str)
    df['Harga'] = pd.to_numeric(df['Harga'], errors='coerce').fillna(0).astype(int)
    df['Stok'] = pd.to_numeric(df['Stok'], errors='coerce')      # NaN = tidak dilacak
    return df.reset_index(drop=True)


def save_products(df, file_name):
    _write_csv(df.reindex(columns=PRODUCT_COLUMNS), product_path(file_name))


def load_settings(file_name):
    s = dict(DEFAULT_SETTINGS)
    try:
        with open(settings_path(file_name), encoding='utf-8') as f:
            s.update(json.load(f))
    except (OSError, ValueError):
        pass
    return s


def save_settings(settings, file_name):
    path = settings_path(file_name)
    try:
        with open(path + '.tmp', 'w', encoding='utf-8') as f:
            json.dump(settings, f, indent=2, ensure_ascii=False)
        os.replace(path + '.tmp', path)
    except OSError:
        pass


# ------------------------------------------------------------------ backup
def backup(file_name):
    """Salin data & produk ke data/backup/ (maks MAX_BACKUP terakhir)."""
    if not os.path.exists(file_name):
        return None
    folder = os.path.join(data_dir(file_name), 'backup')
    os.makedirs(folder, exist_ok=True)
    stamp = datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    target = os.path.join(folder, f'data_{stamp}.csv')
    shutil.copy2(file_name, target)
    if os.path.exists(product_path(file_name)):
        shutil.copy2(product_path(file_name), os.path.join(folder, f'produk_{stamp}.csv'))
    for prefix in ('data_', 'produk_'):
        olds = sorted(f for f in os.listdir(folder) if f.startswith(prefix))
        for old in olds[:-MAX_BACKUP]:
            os.remove(os.path.join(folder, old))
    return target


def list_backups(file_name):
    folder = os.path.join(data_dir(file_name), 'backup')
    if not os.path.isdir(folder):
        return []
    return sorted((f for f in os.listdir(folder) if f.startswith('data_')), reverse=True)


def restore_backup(file_name, backup_file):
    """Pulihkan dari data/backup/<backup_file> (+ produk pasangannya)."""
    folder = os.path.join(data_dir(file_name), 'backup')
    src = os.path.join(folder, backup_file)
    if not os.path.exists(src):
        return False
    shutil.copy2(src, file_name)
    prod = os.path.join(folder, backup_file.replace('data_', 'produk_', 1))
    if os.path.exists(prod):
        shutil.copy2(prod, product_path(file_name))
    return True


def backup_label(name):
    """'data_20261127_121700_123456.csv' -> '27 Nov 2026  12:17'."""
    try:
        d = datetime.strptime(name[5:20], '%Y%m%d_%H%M%S')
        return d.strftime('%d %b %Y  %H:%M')
    except ValueError:
        return name


# ---------------------------------------------- CRUD gaya lama (kompatibel)
def create(name, price, volume, file_name, date=None, kategori='Umum',
           metode='Tunai', catatan=''):
    df = load(file_name)
    row = pd.DataFrame([{
        'Tanggal': date or today(), 'Nama': name, 'Kategori': kategori,
        'Harga': price, 'Volume': volume, 'Total': price * volume,
        'Metode': metode, 'Catatan': catatan,
    }], columns=COLUMNS)
    save(pd.concat([df, row], ignore_index=True), file_name)


def read(file_name, keyword=None):
    df = load(file_name)
    if keyword:
        df = df[df['Nama'].str.contains(keyword, case=False, na=False, regex=False)]
    if df.empty:
        print('(Belum ada data)')
        return
    view = df.copy()
    view.index = range(1, len(view) + 1)
    for col in ('Harga', 'Total'):
        view[col] = view[col].map(rupiah)
    print(tabulate(view, headers='keys', tablefmt='grid'))


def count_by_name(file_name, name):
    """Jumlah baris bernama `name` (tanpa membedakan huruf besar/kecil)."""
    df = load(file_name)
    return int((df['Nama'].str.lower() == str(name).strip().lower()).sum())


def update(name, price, volume, file_name, name_update, date=None):
    df = load(file_name)
    mask = df['Nama'].str.lower() == str(name_update).strip().lower()
    if not mask.any():
        return 0
    backup(file_name)
    df.loc[mask, 'Nama'] = name
    df.loc[mask, 'Harga'] = price
    df.loc[mask, 'Volume'] = volume
    df.loc[mask, 'Total'] = price * volume
    if date:
        df.loc[mask, 'Tanggal'] = date
    save(df, file_name)
    return int(mask.sum())


def delete(file_name, name_delete):
    df = load(file_name)
    mask = df['Nama'].str.lower() == str(name_delete).strip().lower()
    if not mask.any():
        return 0
    backup(file_name)
    save(df[~mask], file_name)
    return int(mask.sum())


# ---------------------------------------------------------------- analisis
def date_range(preset):
    """Preset -> (tgl_awal, tgl_akhir) string, '' berarti tanpa batas."""
    now = datetime.now()
    t = now.strftime(DATE_FMT)
    if preset == 'Hari ini':
        return t, t
    if preset == '7 hari':
        return (now - timedelta(days=6)).strftime(DATE_FMT), t
    if preset == '30 hari':
        return (now - timedelta(days=29)).strftime(DATE_FMT), t
    if preset == 'Bulan ini':
        return now.replace(day=1).strftime(DATE_FMT), t
    if preset == 'Bulan lalu':
        first = now.replace(day=1)
        last_prev = first - timedelta(days=1)
        return last_prev.replace(day=1).strftime(DATE_FMT), last_prev.strftime(DATE_FMT)
    if preset == 'Tahun ini':
        return now.replace(month=1, day=1).strftime(DATE_FMT), t
    return '', ''


def filter_df(df, keyword='', date_from='', date_to='', kategori='', metode=''):
    if keyword:
        k = keyword.lower()
        mask = (df['Nama'].str.lower().str.contains(k, regex=False, na=False)
                | df['Catatan'].str.lower().str.contains(k, regex=False, na=False)
                | df['Kategori'].str.lower().str.contains(k, regex=False, na=False))
        df = df[mask]
    if date_from:
        df = df[df['Tanggal'] >= date_from]
    if date_to:
        df = df[df['Tanggal'] <= date_to]
    if kategori:
        df = df[df['Kategori'] == kategori]
    if metode:
        df = df[df['Metode'] == metode]
    return df


def summary(df):
    if df.empty:
        return {'omzet': 0, 'transaksi': 0, 'volume': 0, 'rata_rata': 0,
                'omzet_hari_ini': 0, 'terlaris': '-', 'tertinggi': '-'}
    per_item = df.groupby('Nama')['Volume'].sum()
    mx = df.loc[df['Total'].idxmax()]
    return {
        'omzet': int(df['Total'].sum()),
        'transaksi': int(len(df)),
        'volume': int(df['Volume'].sum()),
        'rata_rata': int(df['Total'].mean()),
        'omzet_hari_ini': int(df.loc[df['Tanggal'] == today(), 'Total'].sum()),
        'terlaris': per_item.idxmax(),
        'tertinggi': f"{mx['Nama']} ({rupiah(mx['Total'])})",
    }


def day_total(df, day):
    return int(df.loc[df['Tanggal'] == day, 'Total'].sum())


def top_items(df, n=5, by='Total'):
    if df.empty:
        return pd.Series(dtype=int)
    return df.groupby('Nama')[by].sum().sort_values(ascending=False).head(n)


def category_totals(df):
    if df.empty:
        return pd.Series(dtype=int)
    return df.groupby('Kategori')['Total'].sum().sort_values(ascending=False)


def method_totals(df):
    if df.empty:
        return pd.Series(dtype=int)
    return df.groupby('Metode')['Total'].sum().sort_values(ascending=False)


def daily_totals(df, days=7):
    end = pd.Timestamp(datetime.now().date())
    rng = pd.date_range(end=end, periods=days)
    if df.empty:
        return pd.Series(0, index=rng.strftime(DATE_FMT))
    s = df.groupby('Tanggal')['Total'].sum()
    s.index = pd.to_datetime(s.index, errors='coerce')
    s = s[s.index.notna()].reindex(rng, fill_value=0)
    s.index = s.index.strftime(DATE_FMT)
    return s.astype(int)


WEEKDAYS = ['Sen', 'Sel', 'Rab', 'Kam', 'Jum', 'Sab', 'Min']
WEEKDAYS_FULL = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']


def daily_series(df, days=14, what='total'):
    """Daftar angka per hari (lama -> baru) untuk sparkline. what: total/count/volume."""
    rng = pd.date_range(end=pd.Timestamp(datetime.now().date()), periods=days)
    if df.empty:
        return [0] * days
    t = df.assign(_d=pd.to_datetime(df['Tanggal'], errors='coerce')).dropna(subset=['_d'])
    if what == 'count':
        s = t.groupby('_d').size()
    elif what == 'volume':
        s = t.groupby('_d')['Volume'].sum()
    else:
        s = t.groupby('_d')['Total'].sum()
    return [int(v) for v in s.reindex(rng, fill_value=0)]


def weekday_totals(df):
    """[(Sen, omzet), ... (Min, omzet)] - omzet per hari dalam seminggu."""
    out = [0] * 7
    if not df.empty:
        w = pd.to_datetime(df['Tanggal'], errors='coerce').dt.weekday
        g = df.assign(_w=w).dropna(subset=['_w']).groupby('_w')['Total'].sum()
        for k, v in g.items():
            out[int(k)] = int(v)
    return list(zip(WEEKDAYS, out))


def receipt_text(settings, items, date, metode, paid, no, width=34):
    """Struk belanja (teks polos). items: [{'Nama','Harga','Volume'}]."""
    line = '-' * width
    total = sum(i['Harga'] * i['Volume'] for i in items)
    out = [str(settings.get('store_name', '')).center(width).rstrip()]
    if str(settings.get('address', '')).strip():
        out.append(str(settings['address']).strip().center(width).rstrip())
    out += [line, f'No     : {no}', f'Tanggal: {date}', f'Metode : {metode}', line]
    for it in items:
        out.append(str(it['Nama'])[:width])
        left = f"  {it['Volume']} x {num(it['Harga'])}"
        right = num(it['Harga'] * it['Volume'])
        out.append(left + right.rjust(width - len(left)))
    out.append(line)
    rows = [('TOTAL', rupiah(total))]
    if metode == 'Tunai':
        rows += [('Tunai', rupiah(paid)), ('Kembali', rupiah(max(paid - total, 0)))]
    for k, v in rows:
        out.append(k + v.rjust(width - len(k)))
    out.append(line)
    if str(settings.get('receipt_note', '')).strip():
        out.append(str(settings['receipt_note']).strip().center(width).rstrip())
    return '\n'.join(out)


def monthly_table(df, months=12):
    """DataFrame per bulan: Bulan, Transaksi, Barang, Omzet, Tumbuh (%)."""
    end = pd.Period(datetime.now(), 'M')
    periods = pd.period_range(end=end, periods=months, freq='M')
    if df.empty:
        out = pd.DataFrame({'Bulan': periods.astype(str), 'Transaksi': 0, 'Barang': 0, 'Omzet': 0})
    else:
        t = df.copy()
        t['Bulan'] = t['Tanggal'].str[:7]
        g = t.groupby('Bulan').agg(Transaksi=('Total', 'size'), Barang=('Volume', 'sum'),
                                   Omzet=('Total', 'sum'))
        g = g.reindex(periods.astype(str), fill_value=0)
        out = g.reset_index().rename(columns={'index': 'Bulan'})
    prev = out['Omzet'].shift(1).astype(float)
    prev = prev.where(prev != 0)                      # 0 / kosong -> NaN (tidak ada pembanding)
    out['Tumbuh'] = (out['Omzet'] - prev) / prev * 100
    return out


def stock_table(tx, products, low=5):
    """Tabel stok: Stok masuk, Terjual, Sisa, Status (dihitung dari transaksi)."""
    p = products.copy()
    if tx.empty:
        sold = pd.Series(dtype=int)
    else:
        sold = tx.assign(_k=tx['Nama'].str.lower()).groupby('_k')['Volume'].sum()
    p['Terjual'] = p['Nama'].str.lower().map(sold).fillna(0).astype(int)
    p['Sisa'] = p['Stok'] - p['Terjual']

    def status(row):
        if pd.isna(row['Stok']):
            return 'Tidak dilacak'
        if row['Sisa'] <= 0:
            return 'Habis'
        if row['Sisa'] <= low:
            return 'Menipis'
        return 'Aman'
    p['Status'] = p.apply(status, axis=1) if not p.empty else pd.Series(dtype=str)
    return p


# ------------------------------------------------------- impor / ekspor
def _safe_int(value):
    try:
        return parse_int(value)
    except ValueError:
        return 0


def _parse_dates(col):
    """ISO (YYYY-MM-DD) dibaca apa adanya; sisanya (dd/mm/yyyy) hari-dulu."""
    if pd.api.types.is_datetime64_any_dtype(col):
        return col.dt.strftime(DATE_FMT)
    col = col.astype(str).str.strip()
    out = pd.to_datetime(col, format=DATE_FMT, errors='coerce')
    rest = out.isna()
    if rest.any():
        out[rest] = pd.to_datetime(col[rest], errors='coerce', dayfirst=True, format='mixed')
    return out.dt.strftime(DATE_FMT)


def _excel_safe(df):
    """Teks berawalan '=' dianggap rumus oleh Excel - netralkan dengan apostrof."""
    df = df.copy()
    for col in df.columns:
        if df[col].dtype == object or str(df[col].dtype) in ('str', 'string'):
            df[col] = df[col].map(lambda v: "'" + v if isinstance(v, str) and v.startswith('=') else v)
    return df


def import_csv(path):
    """Baca CSV/Excel eksternal -> DataFrame transaksi ter-normalisasi."""
    df = (pd.read_excel(path) if path.lower().endswith(('.xlsx', '.xls'))
          else _read_csv(path, encoding='utf-8-sig'))
    lower = {str(c).strip().lower(): c for c in df.columns}
    alias = {'tanggal': 'Tanggal', 'date': 'Tanggal', 'nama': 'Nama', 'barang': 'Nama',
             'nama barang': 'Nama', 'produk': 'Nama', 'kategori': 'Kategori',
             'harga': 'Harga', 'price': 'Harga', 'volume': 'Volume', 'jumlah': 'Volume',
             'qty': 'Volume', 'total': 'Total', 'metode': 'Metode', 'catatan': 'Catatan'}
    ren = {lower[k]: v for k, v in alias.items() if k in lower}
    df = df.rename(columns=ren)
    if 'Nama' not in df.columns or 'Harga' not in df.columns or 'Volume' not in df.columns:
        raise ValueError('File harus punya kolom Nama, Harga, dan Volume.')
    if 'Tanggal' in df.columns:
        df['Tanggal'] = _parse_dates(df['Tanggal'])
    for col in ('Harga', 'Volume'):               # "Rp 10.000" -> 10000; desimal/aneh -> 0 (baris dibuang)
        if not pd.api.types.is_numeric_dtype(df[col]):
            df[col] = df[col].map(_safe_int)
    df = df.reindex(columns=COLUMNS)
    df['Tanggal'] = df['Tanggal'].fillna(today())
    df['Kategori'] = df['Kategori'].fillna('Umum')
    df['Metode'] = df['Metode'].fillna('Tunai')
    df['Catatan'] = df['Catatan'].fillna('')
    df = normalize(df)
    df['Total'] = df['Harga'] * df['Volume']
    ok = (df['Nama'].str.strip() != '') & (df['Volume'] > 0) & (df['Harga'] > 0)
    out = df[ok].reset_index(drop=True)
    out.attrs['dropped'] = int((~ok).sum())          # baris tak valid yang dilewati
    return out


def export(df, path):
    """Ekspor DataFrame ke .xlsx atau .csv (sesuai ekstensi)."""
    if path.lower().endswith('.xlsx'):
        try:
            _excel_safe(df).to_excel(path, index=False)
            return path
        except ImportError:
            path = path[:-5] + '.csv'
    df.to_csv(path, index=False, encoding='utf-8-sig')
    return path


def export_report(path, tx, products, low=5):
    """Laporan Excel multi-sheet: Transaksi, Ringkasan Bulanan, Produk, Stok."""
    with pd.ExcelWriter(path) as xw:
        _excel_safe(tx).to_excel(xw, sheet_name='Transaksi', index=False)
        monthly_table(tx, 12).to_excel(xw, sheet_name='Bulanan', index=False)
        top = top_items(tx, 50).reset_index()
        top.columns = ['Nama', 'Omzet']
        top.to_excel(xw, sheet_name='Produk Teratas', index=False)
        _excel_safe(stock_table(tx, products, low)).to_excel(xw, sheet_name='Stok', index=False)
    return path


def demo_data():
    """Data contoh 45 hari agar aplikasi langsung terlihat hidup."""
    import random
    rnd = random.Random(7)
    catalog = [('Kopi Susu', 'Minuman', 18000), ('Es Teh Manis', 'Minuman', 6000),
               ('Nasi Goreng', 'Makanan', 25000), ('Mie Ayam', 'Makanan', 20000),
               ('Roti Bakar', 'Snack', 15000), ('Kentang Goreng', 'Snack', 14000),
               ('Air Mineral', 'Minuman', 4000), ('Pisang Goreng', 'Snack', 10000)]
    rows = []
    now = datetime.now()
    for back in range(44, -1, -1):
        day = (now - timedelta(days=back)).strftime(DATE_FMT)
        for _ in range(rnd.randint(2, 7)):
            nm, cat, pr = rnd.choice(catalog)
            vol = rnd.randint(1, 4)
            rows.append({'Tanggal': day, 'Nama': nm, 'Kategori': cat, 'Harga': pr,
                         'Volume': vol, 'Total': pr * vol,
                         'Metode': rnd.choice(METODE), 'Catatan': ''})
    tx = pd.DataFrame(rows, columns=COLUMNS)
    prods = pd.DataFrame([{'Nama': n, 'Kategori': c, 'Harga': p,
                           'Stok': rnd.choice([150, 200, 250, float('nan')])}
                          for n, c, p in catalog], columns=PRODUCT_COLUMNS)
    return tx, prods