"""Catatan Penjualan Harian - aplikasi desktop modern (customtkinter).

Dibuka lewat:  python main.py   (atau langsung  python gui.py)
"""
import os
import platform
import subprocess
import sys
import tkinter as tk
from datetime import datetime, timedelta
from tkinter import filedialog, messagebox, ttk
from tkinter import font as tkfont

import calendar

import customtkinter as ctk
import pandas as pd

import lib.file as fl

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = fl.default_data_file(BASE)
def asset(name):
    """Path file di folder assets (mode biasa maupun hasil PyInstaller)."""
    root = getattr(sys, '_MEIPASS', None) or os.path.dirname(BASE)
    return os.path.join(root, 'assets', name)


APP_NAME = 'Catatan Penjualan'
VERSION = '3.1'

PAGE_ORDER = ['Dashboard', 'Kasir', 'Transaksi', 'Produk & Stok', 'Laporan', 'Pengaturan']

# ---------------------------------------------------------------- palet
BG = ('#F4F6FA', '#0A0F1F')
SIDEBAR = ('#FFFFFF', '#0F1530')
CARD = ('#FFFFFF', '#141B38')
INSET = ('#F1F4F9', '#1B2447')
BORDER = ('#E3E8F0', '#252E55')
TEXT = ('#0F172A', '#EEF2FF')
MUTED = ('#64748B', '#8A96BD')
ACCENT = ('#4F46E5', '#7F86FF')
ACCENT_H = ('#4338CA', '#6970F5')
ACCENT_SOFT = ('#E8E9FF', '#222B5C')
ON_ACCENT = ('#FFFFFF', '#0A0F1F')
GREEN = ('#059669', '#34D399')
RED = ('#DC2626', '#F87171')
RED_SOFT = ('#FEE2E2', '#3B1D2A')
AMBER = ('#D97706', '#FBBF24')
SERIES = ['#6366F1', '#10B981', '#F59E0B', '#EC4899', '#06B6D4', '#8B5CF6', '#F97316', '#84CC16']

DAYS = ['Senin', 'Selasa', 'Rabu', 'Kamis', 'Jumat', 'Sabtu', 'Minggu']
MONTHS = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus',
          'September', 'Oktober', 'November', 'Desember']


def c(pair):
    """Pilih warna sesuai mode tema aktif (untuk widget tk/ttk/canvas)."""
    if isinstance(pair, str):
        return pair
    return pair[1] if ctk.get_appearance_mode() == 'Dark' else pair[0]


def long_date(d=None):
    d = d or datetime.now()
    return f'{DAYS[d.weekday()]}, {d.day} {MONTHS[d.month - 1]} {d.year}'


def parse_date(text):
    for fmt in ('%Y-%m-%d', '%d/%m/%Y', '%d-%m-%Y'):
        try:
            return datetime.strptime(text.strip(), fmt).strftime(fl.DATE_FMT)
        except ValueError:
            continue
    return None


parse_int = fl.parse_int          # '15.000' / 'Rp 15.000' ok; desimal ('1,5') ditolak


def pick_family():
    fams = set(tkfont.families())
    for name in ('Segoe UI Variable Text', 'Segoe UI', 'SF Pro Text', 'Inter',
                 'Helvetica Neue', 'Noto Sans', 'DejaVu Sans', 'Arial'):
        if name in fams:
            return name
    return 'TkDefaultFont'


def greeting():
    h = datetime.now().hour
    return ('Selamat pagi' if h < 11 else 'Selamat siang' if h < 15
            else 'Selamat sore' if h < 18 else 'Selamat malam')


def pct_delta(now, before):
    if before == 0:
        return None if now == 0 else 100.0
    return (now - before) / before * 100


# ------------------------------------------------------- widget helper
def card(master, **kw):
    return ctk.CTkFrame(master, corner_radius=14, fg_color=CARD, border_width=1,
                        border_color=BORDER, **kw)


class UI:
    """Pabrik widget ber-gaya (font diisi setelah root dibuat)."""
    family = 'Arial'

    @classmethod
    def font(cls, size=13, bold=False):
        return ctk.CTkFont(family=cls.family, size=size, weight='bold' if bold else 'normal')

    @classmethod
    def label(cls, master, text='', size=13, bold=False, color=TEXT, **kw):
        return ctk.CTkLabel(master, text=text, font=cls.font(size, bold), text_color=color,
                            **kw)

    @classmethod
    def button(cls, master, text, command, kind='primary', width=0, height=38):
        styles = {
            'primary': dict(fg_color=ACCENT, hover_color=ACCENT_H, text_color=ON_ACCENT),
            'soft': dict(fg_color=ACCENT_SOFT, hover_color=INSET, text_color=ACCENT),
            'ghost': dict(fg_color='transparent', hover_color=INSET, text_color=TEXT,
                          border_width=1, border_color=BORDER),
            'danger': dict(fg_color='transparent', hover_color=RED_SOFT, text_color=RED,
                           border_width=1, border_color=RED),
        }[kind]
        return ctk.CTkButton(master, text=text, command=command, corner_radius=10,
                             height=height, width=width, font=cls.font(13, True), **styles)

    @classmethod
    def entry(cls, master, placeholder='', textvariable=None, width=0, height=38):
        return ctk.CTkEntry(master, placeholder_text=placeholder, textvariable=textvariable,
                            width=width, height=height, corner_radius=10, font=cls.font(13),
                            fg_color=INSET, border_color=BORDER, border_width=1,
                            text_color=TEXT, placeholder_text_color=MUTED)

    @classmethod
    def search(cls, master, placeholder, callback, width=0):
        """Kotak cari: tanpa textvariable agar placeholder tetap tampil; callback tiap ketikan."""
        e = cls.entry(master, placeholder, None, width)
        e.bind('<KeyRelease>', lambda ev: callback())
        return e

    @classmethod
    def combo(cls, master, values, command=None, width=0, height=38, variable=None):
        return ctk.CTkComboBox(master, values=values, command=command, width=width,
                               height=height, corner_radius=10, font=cls.font(13),
                               dropdown_font=cls.font(13), fg_color=INSET, border_color=BORDER,
                               button_color=BORDER, button_hover_color=ACCENT,
                               text_color=TEXT, border_width=1, variable=variable)

    @classmethod
    def option(cls, master, values, command=None, width=150, height=38):
        return ctk.CTkOptionMenu(master, values=values, command=command, width=width,
                                 height=height, corner_radius=10, font=cls.font(13),
                                 dropdown_font=cls.font(13), fg_color=INSET,
                                 button_color=INSET, button_hover_color=BORDER,
                                 text_color=TEXT, dropdown_fg_color=CARD,
                                 dropdown_text_color=TEXT, dropdown_hover_color=INSET)

    @classmethod
    def segmented(cls, master, values, command=None, height=36):
        return ctk.CTkSegmentedButton(master, values=values, command=command, height=height,
                                      corner_radius=10, font=cls.font(12, True),
                                      fg_color=INSET, selected_color=ACCENT,
                                      selected_hover_color=ACCENT_H, unselected_color=INSET,
                                      unselected_hover_color=BORDER, text_color=TEXT)


# --------------------------------------------------------------- tabel
class DataTable(ctk.CTkFrame):
    """Treeview ber-gaya dengan pengurutan kolom, strip baris, dan scrollbar."""

    def __init__(self, master, app, columns, **kw):
        super().__init__(master, corner_radius=14, fg_color=CARD, border_width=1,
                         border_color=BORDER, **kw)
        self.app = app
        self.columns = columns          # [(key, judul, lebar, anchor, stretch)]
        self.rows = []                  # [(iid, tampilan, nilai_urut, tag)]
        self.sort_key, self.sort_asc = None, True
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)
        keys = [k for k, *_ in columns]
        self.tree = ttk.Treeview(self, columns=keys, show='headings', style='App.Treeview',
                                 selectmode='extended')
        for i, (key, title, width, anchor, stretch) in enumerate(columns):
            self.tree.heading(key, text=title, anchor=anchor,
                              command=lambda k=key: self.sort_by(k))
            self.tree.column(key, width=int(width * app.sc), minwidth=int(28 * app.sc),
                             anchor=anchor, stretch=stretch)
        sb = ctk.CTkScrollbar(self, command=self.tree.yview, corner_radius=8,
                              fg_color='transparent', button_color=BORDER,
                              button_hover_color=MUTED)
        self.tree.configure(yscrollcommand=sb.set)
        self.tree.grid(row=0, column=0, sticky='nsew', padx=(6, 0), pady=6)
        sb.grid(row=0, column=1, sticky='ns', padx=(0, 4), pady=8)
        self.tree.bind('<Configure>', self.fit)
        self.restyle()

    def fit(self, _e=None):
        """Skala lebar kolom mengikuti lebar tabel: tidak ada kolom yang terpotong di layar sempit,
        dan sisa ruang dibagi ke kolom 'stretch' di layar lebar."""
        avail = self.tree.winfo_width() - 4
        if avail < 120:
            return
        sc = self.app.sc
        base = [w * sc for _k, _t, w, _a, _s in self.columns]
        total = sum(base)
        if total > avail:
            f = avail / total
            widths = [max(int(28 * sc), int(b * f)) for b in base]
        else:
            widths = [int(b) for b in base]
            grow = [i for i, col in enumerate(self.columns) if col[4]]
            for i in grow:
                widths[i] += int((avail - total) / len(grow))
        for (key, *_), w in zip(self.columns, widths):
            self.tree.column(key, width=w)

    def restyle(self):
        t = self.tree
        t.tag_configure('odd', background=c(CARD))
        t.tag_configure('even', background=c(INSET))
        t.tag_configure('good', foreground=c(GREEN))
        t.tag_configure('warn', foreground=c(AMBER))
        t.tag_configure('bad', foreground=c(RED))

    def set_rows(self, rows, default_sort=None):
        """rows: [(iid, nilai_tampilan, nilai_urut, tag_status)]"""
        self.rows = rows
        if default_sort and self.sort_key is None:
            self.sort_key, self.sort_asc = default_sort
        self.render()

    def sort_by(self, key):
        if self.sort_key == key:
            self.sort_asc = not self.sort_asc
        else:
            self.sort_key, self.sort_asc = key, True
        self.render()

    def render(self):
        keys = [k for k, *_ in self.columns]
        rows = self.rows
        if self.sort_key in keys:
            i = keys.index(self.sort_key)
            rows = sorted(rows, key=lambda r: (r[2][i] is None, r[2][i]),
                          reverse=not self.sort_asc)
        sel = set(self.tree.selection())
        self.tree.delete(*self.tree.get_children())
        for n, (iid, vals, _sv, tag) in enumerate(rows):
            tags = ('odd' if n % 2 == 0 else 'even',) + ((tag,) if tag else ())
            self.tree.insert('', 'end', iid=str(iid), values=vals, tags=tags)
        keep = [i for i in sel if self.tree.exists(i)]
        if keep:
            self.tree.selection_set(keep)
        for key, title, *_ in self.columns:
            arrow = (' ▲' if self.sort_asc else ' ▼') if key == self.sort_key else ''
            self.tree.heading(key, text=title + arrow)

    def selected(self):
        return [int(i) for i in self.tree.selection()]


# --------------------------------------------------------------- grafik
class Chart(tk.Canvas):
    def __init__(self, master, app, height=240):
        super().__init__(master, highlightthickness=0, bd=0, height=int(height * app.sc))
        self.app = app
        app.charts.append(self)
        self.bind('<Configure>', lambda e: self.redraw())
        self.restyle()

    def restyle(self):
        self.configure(bg=c(CARD))
        self.redraw()

    def f(self, size, bold=False):
        return (UI.family, max(7, round(size * self.app.fs)), 'bold' if bold else 'normal')

    def size(self):
        return self.winfo_width(), self.winfo_height()

    def redraw(self):
        pass

    def empty(self, text='Belum ada data'):
        w, h = self.size()
        self.create_text(w / 2, h / 2, text=text, fill=c(MUTED), font=self.f(11))


class BarChart(Chart):
    """Batang vertikal dengan garis bantu, label, dan tooltip saat hover."""

    def __init__(self, master, app, height=240):
        self.data, self.highlight, self.fmt = [], -1, fl.rupiah
        self.bars = []
        self.on_click = None            # callback(key) bila batang punya data ke-3 (key)
        super().__init__(master, app, height)
        self.bind('<Motion>', self.on_move)
        self.bind('<Leave>', self.on_leave)
        self.bind('<Button-1>', self.on_press)

    def set_data(self, data, highlight=-1):
        self.data, self.highlight = data, highlight
        self.redraw()

    def redraw(self):
        self.delete('all')
        self.bars = []
        w, h = self.size()
        if w < 80 or h < 80:
            return
        if not self.data or max(it[1] for it in self.data) <= 0:
            return self.empty()
        S = self.app.sc
        left, right, top, bottom = 48 * S, 12 * S, 14 * S, 28 * S
        cw, ch = w - left - right, h - top - bottom
        vmax = max(it[1] for it in self.data)
        for i in range(5):
            y = top + ch - ch * i / 4
            self.create_line(left, y, w - right, y, fill=c(BORDER))
            self.create_text(left - 8 * S, y, text=fl.short_rupiah(vmax * i / 4), anchor='e',
                             fill=c(MUTED), font=self.f(8))
        n = len(self.data)
        slot = cw / n
        bw = max(min(slot * 0.62, 38 * S), 3)
        step = 1 if n <= 8 else (2 if n <= 16 else 5)
        for i, item in enumerate(self.data):
            label, val = item[0], item[1]
            key = item[2] if len(item) > 2 else None
            x = left + slot * i + slot / 2
            bh = ch * val / vmax
            color = c(GREEN) if i == self.highlight else SERIES[0]
            if val > 0:
                self.create_rectangle(x - bw / 2, top + ch - bh, x + bw / 2, top + ch,
                                      fill=color, width=0)
            self.bars.append((x - slot / 2, x + slot / 2, label, val, top + ch - bh, x, key))
            if i % step == 0 or i == n - 1:
                self.create_text(x, h - 12 * S, text=label, fill=c(MUTED), font=self.f(8))

    def on_leave(self, _e):
        self.delete('tip')
        self.configure(cursor='')

    def on_press(self, e):
        if not self.on_click:
            return
        for x0, x1, _l, _v, _y, _x, key in self.bars:
            if x0 <= e.x < x1 and key is not None:
                return self.on_click(key)

    def on_move(self, e):
        self.delete('tip')
        self.configure(cursor='')
        for x0, x1, label, val, ytop, xc, key in self.bars:
            if x0 <= e.x < x1:
                S = self.app.sc
                text = f'{label}\n{self.fmt(val)}'
                if self.on_click and key is not None:
                    self.configure(cursor='hand2')
                    text += '\nKlik: lihat transaksi'
                t = self.create_text(0, 0, text=text, font=self.f(9, True), fill=c(ON_ACCENT),
                                     tags='tip', justify='left')
                bx = self.bbox(t)
                pw, ph = bx[2] - bx[0] + 16 * S, bx[3] - bx[1] + 10 * S
                px = min(max(xc - pw / 2, 4), self.winfo_width() - pw - 4)
                py = max(ytop - ph - 8 * S, 2)
                self.create_rectangle(px, py, px + pw, py + ph, fill=c(ACCENT), width=0, tags='tip')
                self.coords(t, px + 8 * S, py + 5 * S)
                self.itemconfigure(t, anchor='nw')
                self.tag_raise(t)
                return


class HBarChart(Chart):
    def __init__(self, master, app, height=240, fmt=fl.rupiah):
        self.data, self.fmt = [], fmt
        super().__init__(master, app, height)

    def set_data(self, data):
        self.data = data
        self.redraw()

    def redraw(self):
        self.delete('all')
        w, h = self.size()
        if w < 80 or h < 40:
            return
        if not self.data:
            return self.empty()
        S = self.app.sc
        n = len(self.data)
        row_h = min(h / max(n, 1), 44 * S)
        label_w = 112 * S
        val_w = 92 * S
        vmax = max(v for _, v in self.data) or 1
        for i, (name, val) in enumerate(self.data):
            y = i * row_h + row_h / 2
            shown = name if len(name) <= 15 else name[:14] + '…'
            self.create_text(4 * S, y, text=shown, anchor='w', fill=c(TEXT), font=self.f(10))
            bw = max((w - label_w - val_w) * val / vmax, 3 * S)
            bar_h = min(14 * S, row_h * 0.45)
            self.create_rectangle(label_w, y - bar_h / 2, label_w + (w - label_w - val_w),
                                  y + bar_h / 2, fill=c(INSET), width=0)
            self.create_rectangle(label_w, y - bar_h / 2, label_w + bw, y + bar_h / 2,
                                  fill=SERIES[i % len(SERIES)], width=0)
            self.create_text(w - 4 * S, y, text=self.fmt(val), anchor='e', fill=c(MUTED),
                             font=self.f(9))


class DonutChart(Chart):
    def __init__(self, master, app, height=240):
        self.data = []
        super().__init__(master, app, height)

    def set_data(self, data):
        self.data = data
        self.redraw()

    def redraw(self):
        self.delete('all')
        w, h = self.size()
        if w < 120 or h < 80:
            return
        total = sum(v for _, v in self.data)
        if total <= 0:
            return self.empty()
        S = self.app.sc
        d = min(h - 16 * S, w * 0.45)
        x0, y0 = 10 * S, (h - d) / 2
        thick = d * 0.2
        start = 90.0
        for i, (name, val) in enumerate(self.data):
            ext = -360.0 * val / total
            if len(self.data) == 1:
                ext = -359.99
            self.create_arc(x0 + thick / 2, y0 + thick / 2, x0 + d - thick / 2, y0 + d - thick / 2,
                            start=start, extent=ext, style='arc', width=thick,
                            outline=SERIES[i % len(SERIES)])
            start += ext
        self.create_text(x0 + d / 2, y0 + d / 2 - 8 * S, text='Total', fill=c(MUTED),
                         font=self.f(9))
        self.create_text(x0 + d / 2, y0 + d / 2 + 10 * S, text=fl.short_rupiah(total),
                         fill=c(TEXT), font=self.f(15, True))
        lx = x0 + d + 22 * S
        row_h = min(30 * S, (h - 10) / max(len(self.data), 1))
        ly = (h - row_h * len(self.data)) / 2
        for i, (name, val) in enumerate(self.data):
            y = ly + i * row_h + row_h / 2
            self.create_rectangle(lx, y - 5 * S, lx + 10 * S, y + 5 * S,
                                  fill=SERIES[i % len(SERIES)], width=0)
            self.create_text(lx + 18 * S, y, text=name, anchor='w', fill=c(TEXT), font=self.f(10))
            self.create_text(w - 6 * S, y, text=f'{val / total * 100:.0f}%', anchor='e',
                             fill=c(MUTED), font=self.f(10, True))


# ---------------------------------------------------------------- modal
class Modal(ctk.CTkToplevel):
    def __init__(self, app, title, width, height, parent=None):
        super().__init__(app)
        self.app = app
        self.parent = parent                 # dialog induk (mis. form yang membuka kalender)
        self.title(title)
        self.configure(fg_color=BG)
        self.resizable(False, False)
        # jangan lebih besar dari layar (laptop kecil / skala 125-150%)
        sc = getattr(app, 'sc', 1) or 1
        self.req_h = height
        width = min(width, int(app.winfo_screenwidth() / sc * 0.96))
        height = min(height, int(app.winfo_screenheight() / sc * 0.90))
        self.w, self.h = width, height
        self.geometry(f'{width}x{height}')
        self.transient(app)
        self.bind('<Escape>', lambda e: self.destroy())
        self.after(30, self._center)
        self.after(120, self._grab)

    def body(self, **pack):
        """Wadah isi dialog; otomatis bisa di-scroll bila dialog harus dipendekkan."""
        if self.h < self.req_h:
            f = ctk.CTkScrollableFrame(self, fg_color='transparent')
        else:
            f = ctk.CTkFrame(self, fg_color='transparent')
        f.pack(fill='both', expand=True, **pack)
        self._body_outer = getattr(f, '_parent_frame', f)   # yang benar-benar di-pack
        return f

    def _center(self):
        try:
            self.update_idletasks()
            w, h = self.winfo_width(), self.winfo_height()
            x = self.app.winfo_x() + (self.app.winfo_width() - w) // 2
            y = self.app.winfo_y() + (self.app.winfo_height() - h) // 2
            self.geometry(f'+{max(x, 0)}+{max(y, 0)}')
        except tk.TclError:
            pass

    def _grab(self):
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
        except tk.TclError:
            pass

    def destroy(self):
        parent = self.parent
        super().destroy()
        if parent is not None:
            try:
                parent.grab_set()
                parent.focus_force()
            except tk.TclError:
                pass


class ConfirmDialog(Modal):
    def __init__(self, app, title, message, ok_text='Ya', danger=False):
        super().__init__(app, title, 420, 210)
        self.result = False
        UI.label(self, title, 17, True).pack(anchor='w', padx=24, pady=(22, 6))
        UI.label(self, message, 13, False, MUTED, wraplength=370, justify='left').pack(
            anchor='w', padx=24)
        row = ctk.CTkFrame(self, fg_color='transparent')
        row.pack(side='bottom', fill='x', padx=24, pady=20)
        UI.button(row, 'Batal', self.destroy, 'ghost', 110).pack(side='right', padx=(8, 0))
        UI.button(row, ok_text, self.ok, 'danger' if danger else 'primary', 110).pack(side='right')
        self.bind('<Return>', lambda e: self.ok())

    def ok(self):
        self.result = True
        self.destroy()


class PromptDialog(Modal):
    def __init__(self, app, title, label, initial='', ok_text='Simpan'):
        super().__init__(app, title, 400, 220)
        self.result = None
        UI.label(self, title, 17, True).pack(anchor='w', padx=24, pady=(22, 2))
        UI.label(self, label, 12, False, MUTED).pack(anchor='w', padx=24)
        self.var = tk.StringVar(value=initial)
        self.e = UI.entry(self, textvariable=self.var)
        self.e.pack(fill='x', padx=24, pady=12)
        row = ctk.CTkFrame(self, fg_color='transparent')
        row.pack(side='bottom', fill='x', padx=24, pady=18)
        UI.button(row, 'Batal', self.destroy, 'ghost', 110).pack(side='right', padx=(8, 0))
        UI.button(row, ok_text, self.ok, 'primary', 110).pack(side='right')
        self.bind('<Return>', lambda e: self.ok())
        self.after(200, self.e.focus_set)

    def ok(self):
        self.result = self.var.get()
        self.destroy()


class Field:
    """Satu baris form: label + widget."""

    @staticmethod
    def make(parent, text):
        UI.label(parent, text, 12, True, MUTED).pack(anchor='w', pady=(10, 3))


class TxDialog(Modal):
    """Tambah / edit transaksi."""

    def __init__(self, app, index=None, prefill=None):
        editing = index is not None
        super().__init__(app, 'Edit Transaksi' if editing else 'Transaksi Baru', 480, 740)
        self.index = index
        base = prefill or {}
        if editing:
            base = app.tx.loc[index].to_dict()
        pad = self.body(padx=26, pady=(20, 0))
        UI.label(pad, 'Edit Transaksi' if editing else 'Transaksi Baru', 20, True).pack(anchor='w')
        UI.label(pad, 'Isi detail penjualan. Total dihitung otomatis.', 12, False, MUTED).pack(
            anchor='w')

        self.v_date = tk.StringVar(value=base.get('Tanggal', fl.today()))
        self.v_name = tk.StringVar(value=base.get('Nama', ''))
        self.v_cat = tk.StringVar(value=base.get('Kategori', 'Umum'))
        self.v_price = tk.StringVar(value=str(base.get('Harga', '')) if base.get('Harga') else '')
        self.v_vol = tk.StringVar(value=str(base.get('Volume', 1)))
        self.v_note = tk.StringVar(value=base.get('Catatan', ''))
        self.v_total = tk.StringVar(value='Rp 0')
        self.v_stock = tk.StringVar(value='')

        Field.make(pad, 'Tanggal')
        r, self.e_date = date_row(pad, self.v_date, app, self)
        r.pack(fill='x')

        Field.make(pad, 'Nama Barang')
        names = sorted(app.prod['Nama'].tolist())
        self.c_name = UI.combo(pad, names, command=lambda n: self.on_pick(n, force=True),
                               variable=self.v_name)
        self.c_name.pack(fill='x')
        self.c_name.bind('<FocusOut>', lambda e: self.on_pick(self.v_name.get()), add='+')
        UI.label(pad, '', 11, False, MUTED, textvariable=self.v_stock, anchor='w').pack(
            anchor='w', pady=(4, 0))

        Field.make(pad, 'Kategori')
        self.c_cat = UI.combo(pad, app.categories(), variable=self.v_cat)
        self.c_cat.pack(fill='x')

        row = ctk.CTkFrame(pad, fg_color='transparent')
        row.pack(fill='x')
        row.grid_columnconfigure((0, 1), weight=1, uniform='f')
        left = ctk.CTkFrame(row, fg_color='transparent')
        left.grid(row=0, column=0, sticky='ew', padx=(0, 8))
        Field.make(left, 'Harga Satuan (Rp)')
        self.e_price = UI.entry(left, textvariable=self.v_price)
        self.e_price.pack(fill='x')
        right = ctk.CTkFrame(row, fg_color='transparent')
        right.grid(row=0, column=1, sticky='ew', padx=(8, 0))
        Field.make(right, 'Jumlah')
        st = ctk.CTkFrame(right, fg_color='transparent')
        st.pack(fill='x')
        UI.button(st, '−', lambda: self.step(-1), 'ghost', 40).pack(side='left')
        self.e_vol = UI.entry(st, textvariable=self.v_vol)
        self.e_vol.pack(side='left', fill='x', expand=True, padx=6)
        self.e_vol.configure(justify='center')
        UI.button(st, '+', lambda: self.step(1), 'ghost', 40).pack(side='left')

        Field.make(pad, 'Metode Pembayaran')
        self.seg = UI.segmented(pad, fl.METODE)
        self.seg.pack(fill='x')
        self.seg.set(base.get('Metode', 'Tunai') if base.get('Metode') in fl.METODE else 'Tunai')

        Field.make(pad, 'Catatan (opsional)')
        UI.entry(pad, textvariable=self.v_note, placeholder='mis. pelanggan langganan').pack(fill='x')

        tot = ctk.CTkFrame(pad, corner_radius=12, fg_color=ACCENT_SOFT)
        tot.pack(fill='x', pady=(18, 0))
        UI.label(tot, 'TOTAL', 11, True, ACCENT).pack(side='left', padx=16, pady=14)
        UI.label(tot, '', 22, True, ACCENT, textvariable=self.v_total).pack(side='right',
                                                                               padx=16)

        foot = ctk.CTkFrame(self, fg_color='transparent')
        foot.pack(side='bottom', fill='x', padx=26, pady=18, before=self._body_outer)
        UI.button(foot, 'Batal', self.destroy, 'ghost', 90).pack(side='right', padx=(8, 0))
        UI.button(foot, 'Simpan', lambda: self.save(False), 'primary', 100).pack(side='right')
        if not editing:
            UI.button(foot, 'Simpan & Tambah Lagi', lambda: self.save(True), 'soft', 170).pack(
                side='right', padx=8)
        for v in (self.v_price, self.v_vol):
            v.trace_add('write', lambda *_: self.update_total())
        self.bind('<Return>', lambda e: self.save(False))
        self.update_total()
        self.on_pick(self.v_name.get(), fill_price=False)
        self.after(220, lambda: (self.c_name if not editing else self.e_price).focus_set())

    def step(self, d):
        try:
            v = parse_int(self.v_vol.get())
        except ValueError:
            v = 0
        self.v_vol.set(str(max(1, v + d)))

    def update_total(self):
        try:
            t = parse_int(self.v_price.get()) * parse_int(self.v_vol.get())
        except ValueError:
            t = 0
        self.v_total.set(fl.rupiah(t))

    def on_pick(self, name, fill_price=True, force=False):
        name = (name or '').strip()
        prod = self.app.prod
        hit = prod[prod['Nama'].str.lower() == name.lower()]
        if hit.empty:
            self.v_stock.set('')
            return
        row = hit.iloc[0]
        if fill_price and (not self.v_price.get().strip() or (force and self.index is None)):
            self.v_price.set(str(int(row['Harga'])))
            self.v_cat.set(row['Kategori'])
        st = self.app.stock_of(row['Nama'])
        if st is None:
            self.v_stock.set('Stok tidak dilacak')
        else:
            self.v_stock.set(f'Sisa stok: {int(st)}')

    def save(self, again=False):
        app = self.app
        date = parse_date(self.v_date.get())
        name = fl.canon_name(app.prod, self.v_name.get())
        if not date:
            return app.toast('Tanggal tidak valid (gunakan YYYY-MM-DD)', 'error')
        if not name:
            return app.toast('Nama barang wajib diisi', 'error')
        try:
            price, vol = parse_int(self.v_price.get()), parse_int(self.v_vol.get())
        except ValueError:
            return app.toast('Harga dan jumlah harus bilangan bulat, mis. 15000 atau 15.000', 'error')
        if price <= 0 or vol <= 0:
            return app.toast('Harga dan jumlah harus lebih dari 0', 'error')

        st = app.stock_of(name)
        if st is not None:
            if self.index is not None and app.tx.loc[self.index, 'Nama'].lower() == name.lower():
                st += int(app.tx.loc[self.index, 'Volume'])
            if vol > st:
                dlg = ConfirmDialog(app, 'Stok tidak cukup',
                                    f'Sisa stok "{name}" hanya {int(st)}. Tetap simpan?', 'Tetap Simpan')
                self.wait_window(dlg)
                if not dlg.result:
                    return
        rec = {'Tanggal': date, 'Nama': name, 'Kategori': self.v_cat.get().strip() or 'Umum',
               'Harga': price, 'Volume': vol, 'Total': price * vol,
               'Metode': self.seg.get(), 'Catatan': self.v_note.get().strip()}
        tx = app.tx.copy()
        if self.index is None:
            tx = pd.concat([tx, pd.DataFrame([rec])], ignore_index=True)
            label = f'Transaksi "{name}" ditambahkan'
        else:
            for k, v in rec.items():
                tx.loc[self.index, k] = v
            label = f'Transaksi "{name}" diperbarui'
        prod = app.prod
        if not (prod['Nama'].str.lower() == name.lower()).any():      # auto-daftar ke katalog
            prod = pd.concat([prod, pd.DataFrame([{'Nama': name, 'Kategori': rec['Kategori'],
                                                   'Harga': price, 'Stok': float('nan')}])],
                             ignore_index=True)
        app.commit(label, tx=tx, prod=prod)
        if again:
            self.v_name.set('')
            self.v_price.set('')
            self.v_vol.set('1')
            self.v_note.set('')
            self.v_stock.set('')
            self.c_name.configure(values=sorted(app.prod['Nama'].tolist()))
            self.c_name.focus_set()
        else:
            self.destroy()


class ProductDialog(Modal):
    def __init__(self, app, index=None):
        super().__init__(app, 'Produk', 460, 520)
        self.index = index
        base = app.prod.loc[index].to_dict() if index is not None else {}
        pad = self.body(padx=26, pady=(20, 0))
        UI.label(pad, 'Edit Produk' if index is not None else 'Produk Baru', 20, True).pack(anchor='w')
        UI.label(pad, 'Katalog produk mempercepat input transaksi dan melacak stok.', 12,
                 False, MUTED).pack(anchor='w')
        self.v_name = tk.StringVar(value=base.get('Nama', ''))
        self.v_cat = tk.StringVar(value=base.get('Kategori', 'Umum'))
        self.v_price = tk.StringVar(value=str(int(base['Harga'])) if base.get('Harga') else '')
        stok = base.get('Stok')
        self.v_stock = tk.StringVar(value='' if stok is None or pd.isna(stok) else str(int(stok)))
        Field.make(pad, 'Nama Produk')
        self.e_name = UI.entry(pad, textvariable=self.v_name)
        self.e_name.pack(fill='x')
        Field.make(pad, 'Kategori')
        UI.combo(pad, app.categories(), variable=self.v_cat).pack(fill='x')
        Field.make(pad, 'Harga Satuan (Rp)')
        UI.entry(pad, textvariable=self.v_price).pack(fill='x')
        Field.make(pad, 'Total Stok Masuk (kosongkan jika tidak dilacak)')
        UI.entry(pad, textvariable=self.v_stock, placeholder='mis. 100').pack(fill='x')
        foot = ctk.CTkFrame(self, fg_color='transparent')
        foot.pack(side='bottom', fill='x', padx=26, pady=18, before=self._body_outer)
        UI.button(foot, 'Batal', self.destroy, 'ghost', 90).pack(side='right', padx=(8, 0))
        UI.button(foot, 'Simpan', self.save, 'primary', 100).pack(side='right')
        self.bind('<Return>', lambda e: self.save())
        self.after(220, self.e_name.focus_set)

    def save(self):
        app = self.app
        name = self.v_name.get().strip()
        if not name:
            return app.toast('Nama produk wajib diisi', 'error')
        try:
            price = parse_int(self.v_price.get())
        except ValueError:
            return app.toast('Harga harus bilangan bulat, mis. 15000 atau 15.000', 'error')
        stock = float('nan')
        if self.v_stock.get().strip():
            try:
                stock = float(parse_int(self.v_stock.get()))
            except ValueError:
                return app.toast('Stok harus bilangan bulat (tanpa desimal)', 'error')
        prod = app.prod.copy()
        dup = prod['Nama'].str.lower() == name.lower()
        if self.index is not None:
            dup = dup & (prod.index != self.index)
        if dup.any():
            return app.toast('Produk dengan nama itu sudah ada', 'error')
        rec = {'Nama': name, 'Kategori': self.v_cat.get().strip() or 'Umum', 'Harga': price,
               'Stok': stock}
        tx = app.tx
        if self.index is None:
            prod = pd.concat([prod, pd.DataFrame([rec])], ignore_index=True)
            label = f'Produk "{name}" ditambahkan'
        else:
            old = prod.loc[self.index, 'Nama']
            for k, v in rec.items():
                prod.loc[self.index, k] = v
            label = f'Produk "{name}" diperbarui'
            if old != name:                   # ikut ganti nama pada transaksi lama
                tx = tx.copy()
                tx.loc[tx['Nama'] == old, 'Nama'] = name
        app.commit(label, tx=tx, prod=prod)
        self.destroy()


class PaletteDialog(Modal):
    """Command palette (Ctrl+K) - cari & jalankan perintah."""

    def __init__(self, app):
        super().__init__(app, 'Perintah', 560, 440)
        self.cmds = app.commands()
        self.shown = list(self.cmds)
        UI.label(self, 'Ketik perintah…', 12, True, MUTED).pack(anchor='w', padx=22, pady=(18, 4))
        self.var = tk.StringVar()
        self.e = UI.entry(self, textvariable=self.var, placeholder='mis. tambah, laporan, tema, ekspor')
        self.e.pack(fill='x', padx=22)
        self.lb = tk.Listbox(self, activestyle='none', bd=0, highlightthickness=0,
                             font=(UI.family, max(9, round(11 * app.fs))),
                             bg=c(CARD), fg=c(TEXT), selectbackground=c(ACCENT_SOFT),
                             selectforeground=c(ACCENT), relief='flat')
        self.lb.pack(fill='both', expand=True, padx=22, pady=14)
        self.var.trace_add('write', lambda *_: self.filter())
        self.e.bind('<Down>', lambda e: self.move(1))
        self.e.bind('<Up>', lambda e: self.move(-1))
        self.bind('<Return>', lambda e: self.run())
        self.lb.bind('<Double-1>', lambda e: self.run())
        self.filter()
        self.after(200, self.e.focus_set)

    def filter(self):
        q = self.var.get().lower().strip()
        self.shown = [x for x in self.cmds if q in x[0].lower()]
        self.lb.delete(0, 'end')
        for name, hint, _ in self.shown:
            self.lb.insert('end', f'   {name}' + (f'      [{hint}]' if hint else ''))
        if self.shown:
            self.lb.selection_set(0)

    def move(self, d):
        if not self.shown:
            return
        cur = self.lb.curselection()
        i = (cur[0] if cur else -1) + d
        i = max(0, min(len(self.shown) - 1, i))
        self.lb.selection_clear(0, 'end')
        self.lb.selection_set(i)
        self.lb.see(i)

    def run(self):
        cur = self.lb.curselection()
        if not cur:
            return
        fn = self.shown[cur[0]][2]
        self.destroy()
        self.app.after(60, fn)


class Spark(Chart):
    """Garis tren mini (sparkline) di dalam kartu KPI."""

    def __init__(self, master, app, height=30):
        self.series, self.color = [], ACCENT
        super().__init__(master, app, height)

    def set_series(self, series, color=ACCENT):
        self.series, self.color = list(series), color
        self.redraw()

    def redraw(self):
        self.delete('all')
        w, h = self.size()
        if w < 40 or len(self.series) < 2:
            return
        S = self.app.sc
        lo, hi = min(self.series), max(self.series)
        span = (hi - lo) or 1
        pad = 4 * S
        n = len(self.series)
        pts = []
        for i, v in enumerate(self.series):
            x = pad + (w - 2 * pad) * i / (n - 1)
            y = h - pad - (h - 2 * pad) * ((v - lo) / span if hi != lo else 0.0)
            pts += [x, y]
        self.create_line(*pts, fill=c(self.color), width=max(2, int(2 * S)), smooth=True,
                         capstyle='round', joinstyle='round')
        self.create_oval(pts[-2] - 3 * S, pts[-1] - 3 * S, pts[-2] + 3 * S, pts[-1] + 3 * S,
                         fill=c(self.color), width=0)


class CalendarDialog(Modal):
    """Pemilih tanggal bergaya kalender."""

    def __init__(self, app, initial, on_pick, parent=None):
        super().__init__(app, 'Pilih Tanggal', 360, 440, parent=parent)
        self.on_pick = on_pick
        try:
            self.sel = datetime.strptime(initial, fl.DATE_FMT)
        except (TypeError, ValueError):
            self.sel = datetime.now()
        self.year, self.month = self.sel.year, self.sel.month
        head = ctk.CTkFrame(self, fg_color='transparent')
        head.pack(fill='x', padx=22, pady=(20, 8))
        UI.button(head, '<', lambda: self.shift(-1), 'ghost', 40).pack(side='left')
        self.title_lbl = UI.label(head, '', 16, True)
        self.title_lbl.pack(side='left', expand=True)
        UI.button(head, '>', lambda: self.shift(1), 'ghost', 40).pack(side='right')
        self.body = ctk.CTkFrame(self, fg_color='transparent')
        self.body.pack(fill='both', expand=True, padx=22)
        foot = ctk.CTkFrame(self, fg_color='transparent')
        foot.pack(fill='x', padx=22, pady=16)
        UI.button(foot, 'Hari ini', lambda: self.pick(datetime.now()), 'soft', 100).pack(side='left')
        UI.button(foot, 'Batal', self.destroy, 'ghost', 90).pack(side='right')
        self.draw()

    def shift(self, d):
        m = self.month + d
        self.year += (m - 1) // 12
        self.month = (m - 1) % 12 + 1
        self.draw()

    def pick(self, dt):
        self.on_pick(dt.strftime(fl.DATE_FMT))
        self.destroy()

    def draw(self):
        for w in self.body.winfo_children():
            w.destroy()
        self.title_lbl.configure(text=f'{MONTHS[self.month - 1]} {self.year}')
        self.body.grid_columnconfigure(tuple(range(7)), weight=1, uniform='cal')
        for i, d in enumerate(fl.WEEKDAYS):
            UI.label(self.body, d, 11, True, MUTED).grid(row=0, column=i, pady=(0, 4))
        today = datetime.now().date()
        for r, week in enumerate(calendar.monthcalendar(self.year, self.month), 1):
            for col, day in enumerate(week):
                if not day:
                    continue
                dt = datetime(self.year, self.month, day)
                is_sel = dt.date() == self.sel.date()
                is_today = dt.date() == today
                b = ctk.CTkButton(
                    self.body, text=str(day), width=40, height=40, corner_radius=10,
                    font=UI.font(13, is_sel or is_today),
                    fg_color=ACCENT if is_sel else 'transparent',
                    hover_color=ACCENT_H if is_sel else ACCENT_SOFT,
                    text_color=ON_ACCENT if is_sel else (ACCENT if is_today else TEXT),
                    border_width=1 if is_today and not is_sel else 0, border_color=ACCENT,
                    command=lambda d=dt: self.pick(d))
                b.grid(row=r, column=col, padx=2, pady=2)


def date_row(parent, var, app, dialog, extra_quick=True):
    """Baris input tanggal: isian + Hari ini / Kemarin / Kalender."""
    r = ctk.CTkFrame(parent, fg_color='transparent')
    e = UI.entry(r, textvariable=var)
    e.pack(side='left', fill='x', expand=True)
    if extra_quick:
        UI.button(r, 'Hari ini', lambda: var.set(fl.today()), 'soft', 76).pack(
            side='left', padx=(8, 0))
        UI.button(r, 'Kemarin', lambda: var.set(
            (datetime.now() - timedelta(days=1)).strftime(fl.DATE_FMT)), 'soft', 76).pack(
            side='left', padx=(6, 0))
    UI.button(r, 'Kalender', lambda: CalendarDialog(
        app, parse_date(var.get()) or fl.today(), var.set, parent=dialog), 'soft', 84).pack(
        side='left', padx=(6, 0))
    return r, e


class RangeDialog(Modal):
    """Pilih rentang tanggal kustom untuk filter transaksi."""

    def __init__(self, app, current, on_apply, on_cancel):
        super().__init__(app, 'Rentang Tanggal', 470, 330)
        self.on_apply, self.on_cancel, self.done = on_apply, on_cancel, False
        a, b = current if current and current[0] else (fl.today(), fl.today())
        self.v_a, self.v_b = tk.StringVar(value=a), tk.StringVar(value=b)
        UI.label(self, 'Rentang Tanggal', 18, True).pack(anchor='w', padx=24, pady=(20, 0))
        for text, var in (('Dari tanggal', self.v_a), ('Sampai tanggal', self.v_b)):
            UI.label(self, text, 12, True, MUTED).pack(anchor='w', padx=24, pady=(12, 3))
            date_row(self, var, app, self, extra_quick=False)[0].pack(fill='x', padx=24)
        foot = ctk.CTkFrame(self, fg_color='transparent')
        foot.pack(side='bottom', fill='x', padx=24, pady=18)
        UI.button(foot, 'Batal', self.destroy, 'ghost', 100).pack(side='right', padx=(8, 0))
        UI.button(foot, 'Terapkan', self.apply, 'primary', 110).pack(side='right')
        self.bind('<Return>', lambda e: self.apply())

    def apply(self):
        a, b = parse_date(self.v_a.get()), parse_date(self.v_b.get())
        if not a or not b:
            return self.app.toast('Tanggal tidak valid (YYYY-MM-DD)', 'error')
        if a > b:
            a, b = b, a
        self.done = True
        self.on_apply(a, b)
        self.destroy()

    def destroy(self):
        if not self.done:
            self.done = True
            self.on_cancel()
        super().destroy()


class FreeItemDialog(Modal):
    """Item di luar katalog (nama + harga) untuk Kasir."""

    def __init__(self, app, on_add):
        super().__init__(app, 'Item Bebas', 400, 330)
        self.on_add = on_add
        self.v_name, self.v_price = tk.StringVar(), tk.StringVar()
        UI.label(self, 'Item Bebas', 18, True).pack(anchor='w', padx=24, pady=(20, 0))
        UI.label(self, 'Nama barang', 12, True, MUTED).pack(anchor='w', padx=24, pady=(12, 3))
        self.e = UI.entry(self, textvariable=self.v_name)
        self.e.pack(fill='x', padx=24)
        UI.label(self, 'Harga satuan (Rp)', 12, True, MUTED).pack(anchor='w', padx=24, pady=(12, 3))
        UI.entry(self, textvariable=self.v_price).pack(fill='x', padx=24)
        foot = ctk.CTkFrame(self, fg_color='transparent')
        foot.pack(side='bottom', fill='x', padx=24, pady=18)
        UI.button(foot, 'Batal', self.destroy, 'ghost', 100).pack(side='right', padx=(8, 0))
        UI.button(foot, 'Tambah', self.ok, 'primary', 110).pack(side='right')
        self.bind('<Return>', lambda e: self.ok())
        self.after(200, self.e.focus_set)

    def ok(self):
        name = self.v_name.get().strip()
        try:
            price = parse_int(self.v_price.get())
        except ValueError:
            price = 0
        if not name or price <= 0:
            return self.app.toast('Isi nama dan harga (lebih dari 0)', 'error')
        self.on_add(name, price)
        self.destroy()


class ReceiptDialog(Modal):
    """Struk setelah pembayaran: salin, simpan, atau cetak."""

    def __init__(self, app, text, no):
        super().__init__(app, 'Struk', 420, 600)
        self.text, self.no = text, no
        UI.label(self, 'Pembayaran Berhasil', 18, True, GREEN).pack(anchor='w', padx=24, pady=(20, 0))
        UI.label(self, 'Transaksi sudah tercatat. Struk di bawah bisa disalin, disimpan, atau dicetak.',
                 12, False, MUTED, wraplength=370, justify='left').pack(anchor='w', padx=24, pady=(2, 10))
        try:
            fam = tkfont.nametofont('TkFixedFont').actual('family')
        except tk.TclError:
            fam = 'Courier'
        box = ctk.CTkTextbox(self, font=ctk.CTkFont(family=fam, size=12), fg_color=INSET,
                             text_color=TEXT, corner_radius=12, wrap='none')
        box.pack(fill='both', expand=True, padx=24)
        box.insert('1.0', text)
        box.configure(state='disabled')
        row = ctk.CTkFrame(self, fg_color='transparent')
        row.pack(side='bottom', fill='x', padx=24, pady=(12, 18), before=box)
        UI.button(row, 'Tutup', self.destroy, 'primary', 90).pack(side='right')
        UI.button(row, 'Cetak', self.print_it, 'ghost', 80).pack(side='right', padx=8)
        UI.button(row, 'Simpan…', self.save, 'ghost', 90).pack(side='right')
        UI.button(row, 'Salin', self.copy, 'soft', 80).pack(side='right', padx=8)
        self.bind('<Return>', lambda e: self.destroy())

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.text)
        self.app.toast('Struk disalin ke clipboard', 'ok')

    def save(self):
        path = filedialog.asksaveasfilename(
            parent=self, title='Simpan struk', defaultextension='.txt',
            initialfile=f'struk_{self.no}', filetypes=[('Teks', '*.txt')])
        if path:
            with open(path, 'w', encoding='utf-8') as f:
                f.write(self.text)
            self.app.toast(f'Struk disimpan: {os.path.basename(path)}', 'ok')

    def print_it(self):
        import tempfile
        try:
            tmp = os.path.join(tempfile.gettempdir(), f'struk_{self.no}.txt')
            with open(tmp, 'w', encoding='utf-8') as f:
                f.write(self.text)
            if platform.system() == 'Windows':
                os.startfile(tmp, 'print')                     # noqa: S606
            else:
                subprocess.Popen(['lp', tmp])
            self.app.toast('Struk dikirim ke printer', 'info')
        except Exception as exc:                               # noqa: BLE001
            self.app.toast(f'Tidak bisa mencetak: {exc}', 'error')


# ------------------------------------------------------------- halaman
class KPI(ctk.CTkFrame):
    """Kartu angka: nilai beranimasi, selisih, dan (opsional) sparkline."""

    def __init__(self, master, title, app=None):
        super().__init__(master, corner_radius=14, fg_color=CARD, border_width=1,
                         border_color=BORDER)
        UI.label(self, title, 12, True, MUTED).pack(anchor='w', padx=18, pady=(16, 0))
        self.value = UI.label(self, '-', 26, True)
        self.value.pack(anchor='w', padx=18, pady=(2, 0))
        self.delta = UI.label(self, '', 12, False, MUTED)
        self.delta.pack(anchor='w', padx=18, pady=(0, 6 if app else 16))
        self.spark = Spark(self, app) if app else None
        if self.spark:
            self.spark.pack(fill='x', padx=14, pady=(0, 12))
        self._num, self._job = None, None

    def set(self, value, delta=None, suffix='', number=None, fmt=None, series=None):
        if number is not None and fmt is not None:
            self.animate(self._num if self._num is not None else 0, number, fmt)
            self._num = number
        else:
            self.value.configure(text=value)
        if self.spark is not None and series is not None:
            up = delta is None or delta >= 0
            self.spark.set_series(series, GREEN if up else RED)
        if delta is None:
            self.delta.configure(text=suffix or '—', text_color=MUTED)
        else:
            up = delta >= 0
            arrow = '▲' if up else '▼'
            self.delta.configure(text=f'{arrow} {abs(delta):.0f}% {suffix}',
                                 text_color=GREEN if up else RED)

    def animate(self, a, b, fmt, step=0, steps=12):
        if self._job:
            try:
                self.after_cancel(self._job)
            except (tk.TclError, ValueError):
                pass
            self._job = None
        if a == b or step >= steps:
            self.value.configure(text=fmt(b))
            return
        t = (step + 1) / steps
        v = a + (b - a) * (1 - (1 - t) ** 3)               # ease-out
        self.value.configure(text=fmt(v))
        self._job = self.after(24, lambda: self.animate(a, b, fmt, step + 1, steps))


class Page(ctk.CTkFrame):
    title = ''
    subtitle = ''

    def __init__(self, master, app):
        super().__init__(master, fg_color='transparent')
        self.app = app

    def refresh(self):
        pass

    def on_show(self):
        pass


class DashboardPage(Page):
    title = 'Dashboard'

    def __init__(self, master, app):
        super().__init__(master, app)
        # isi bisa di-scroll agar tetap utuh di jendela/layar kecil
        body = ctk.CTkScrollableFrame(self, fg_color='transparent')
        body.pack(fill='both', expand=True)
        body.grid_columnconfigure(tuple(range(6)), weight=1, uniform='d')
        body.grid_rowconfigure((2, 3), weight=1, minsize=int(250 * app.sc))

        # banner data kosong
        self.banner = ctk.CTkFrame(body, corner_radius=14, fg_color=ACCENT_SOFT)
        self.banner.grid(row=0, column=0, columnspan=6, sticky='ew', pady=(0, 12))
        UI.label(self.banner, 'Selamat datang! Belum ada data penjualan.', 15, True, ACCENT).pack(
            side='left', padx=18, pady=14)
        UI.button(self.banner, 'Muat Data Contoh', app.load_demo, 'soft', 150).pack(
            side='right', padx=(0, 12))
        UI.button(self.banner, 'Buka Kasir', lambda: app.go('Kasir'), 'primary', 120).pack(
            side='right', padx=8)

        self.kpis = {}
        for i, (key, title) in enumerate([('hari', 'Omzet Hari Ini'), ('bulan', 'Omzet Bulan Ini'),
                                          ('trx', 'Transaksi Hari Ini'), ('qty', 'Terjual Hari Ini')]):
            k = KPI(body, title, app)
            span = 2 if i < 2 else 1
            col = [0, 2, 4, 5][i]
            k.grid(row=1, column=col, columnspan=span, sticky='nsew',
                   padx=(0, 12) if col != 5 else 0, pady=(0, 12))
            self.kpis[key] = k

        # grafik omzet
        self.c_chart = card(body)
        self.c_chart.grid(row=2, column=0, columnspan=4, sticky='nsew', padx=(0, 12), pady=(0, 12))
        head = ctk.CTkFrame(self.c_chart, fg_color='transparent')
        head.pack(fill='x', padx=18, pady=(14, 0))
        UI.label(head, 'Omzet Harian', 15, True).pack(side='left')
        self.range = UI.segmented(head, ['7 hari', '14 hari', '30 hari'], self.draw_chart, 30)
        self.range.set('14 hari')
        self.range.pack(side='right')
        self.chart = BarChart(self.c_chart, app, 250)
        self.chart.on_click = app.show_day
        self.chart.pack(fill='both', expand=True, padx=10, pady=(6, 10))

        # target
        self.c_target = card(body)
        self.c_target.grid(row=2, column=4, columnspan=2, sticky='nsew', pady=(0, 12))
        UI.label(self.c_target, 'Target Hari Ini', 15, True).pack(anchor='w', padx=18, pady=(14, 0))
        self.t_val = UI.label(self.c_target, '0%', 30, True, ACCENT)
        self.t_val.pack(anchor='w', padx=18, pady=(8, 0))
        self.t_sub = UI.label(self.c_target, '', 12, False, MUTED)
        self.t_sub.pack(anchor='w', padx=18)
        self.bar = ctk.CTkProgressBar(self.c_target, height=12, corner_radius=6,
                                      progress_color=ACCENT, fg_color=INSET)
        self.bar.pack(fill='x', padx=18, pady=12)
        self.bar.set(0)
        UI.label(self.c_target, 'Metode Pembayaran (30 hari)', 12, True, MUTED).pack(
            anchor='w', padx=18, pady=(6, 0))
        self.methods = HBarChart(self.c_target, app, 110)
        self.methods.pack(fill='both', expand=True, padx=10, pady=(2, 10))

        # baris bawah
        self.c_top = card(body)
        self.c_top.grid(row=3, column=0, columnspan=2, sticky='nsew', padx=(0, 12))
        UI.label(self.c_top, 'Produk Terlaris (30 hari)', 15, True).pack(anchor='w', padx=18, pady=(14, 0))
        self.top = HBarChart(self.c_top, app, 190)
        self.top.pack(fill='both', expand=True, padx=10, pady=(6, 10))

        self.c_recent = card(body)
        self.c_recent.grid(row=3, column=2, columnspan=2, sticky='nsew', padx=(0, 12))
        UI.label(self.c_recent, 'Transaksi Terbaru', 15, True).pack(anchor='w', padx=18, pady=(14, 6))
        self.recent = ctk.CTkFrame(self.c_recent, fg_color='transparent')
        self.recent.pack(fill='both', expand=True, padx=18, pady=(0, 10))

        self.c_low = card(body)
        self.c_low.grid(row=3, column=4, columnspan=2, sticky='nsew')
        UI.label(self.c_low, 'Perlu Restok', 15, True).pack(anchor='w', padx=18, pady=(14, 6))
        self.low = ctk.CTkFrame(self.c_low, fg_color='transparent')
        self.low.pack(fill='both', expand=True, padx=18, pady=(0, 10))

    def draw_chart(self, *_):
        days = int(self.range.get().split()[0])
        s = fl.daily_totals(self.app.tx, days)
        data = [(d[5:], int(v), d) for d, v in s.items()]
        self.chart.set_data(data, highlight=len(data) - 1)

    @staticmethod
    def _rows(frame, items, empty):
        for w in frame.winfo_children():
            w.destroy()
        if not items:
            UI.label(frame, empty, 12, False, MUTED).pack(pady=20)
            return
        for left_top, left_bottom, right, color in items:
            row = ctk.CTkFrame(frame, fg_color='transparent')
            row.pack(fill='x', pady=3)
            col = ctk.CTkFrame(row, fg_color='transparent')
            col.pack(side='left')
            UI.label(col, left_top, 13, True, anchor='w').pack(anchor='w')
            UI.label(col, left_bottom, 11, False, MUTED, anchor='w').pack(anchor='w')
            UI.label(row, right, 13, True, color).pack(side='right')

    def refresh(self):
        app, tx = self.app, self.app.tx
        if tx.empty:
            self.banner.grid()
        else:
            self.banner.grid_remove()
        now = datetime.now()
        t_s = fl.today()
        y_s = (now - timedelta(days=1)).strftime(fl.DATE_FMT)
        today_df, yest_df = tx[tx['Tanggal'] == t_s], tx[tx['Tanggal'] == y_s]
        self.kpis['hari'].set(fl.rupiah(today_df['Total'].sum()),
                              pct_delta(today_df['Total'].sum(), yest_df['Total'].sum()),
                              'vs kemarin', number=int(today_df['Total'].sum()), fmt=lambda v: fl.rupiah(v),
                              series=fl.daily_series(tx, 14, 'total'))
        m_start = now.replace(day=1)
        prev_end = m_start - timedelta(days=1)
        prev_start = prev_end.replace(day=1)
        same_day = min(prev_start + timedelta(days=now.day - 1), prev_end)
        cur = tx[(tx['Tanggal'] >= m_start.strftime(fl.DATE_FMT)) & (tx['Tanggal'] <= t_s)]
        prv = tx[(tx['Tanggal'] >= prev_start.strftime(fl.DATE_FMT))
                 & (tx['Tanggal'] <= same_day.strftime(fl.DATE_FMT))]
        self.kpis['bulan'].set(fl.rupiah(cur['Total'].sum()),
                               pct_delta(cur['Total'].sum(), prv['Total'].sum()), 'vs bulan lalu',
                               number=int(cur['Total'].sum()), fmt=lambda v: fl.rupiah(v),
                               series=fl.daily_series(tx, 30, 'total'))
        self.kpis['trx'].set(fl.num(len(today_df)), pct_delta(len(today_df), len(yest_df)), 'vs kemarin',
                             number=len(today_df), fmt=lambda v: fl.num(v),
                             series=fl.daily_series(tx, 14, 'count'))
        self.kpis['qty'].set(fl.num(today_df['Volume'].sum()),
                             pct_delta(today_df['Volume'].sum(), yest_df['Volume'].sum()), 'vs kemarin',
                             number=int(today_df['Volume'].sum()), fmt=lambda v: fl.num(v),
                             series=fl.daily_series(tx, 14, 'volume'))

        target = max(int(app.settings['daily_target']), 1)
        got = int(today_df['Total'].sum())
        ratio = got / target
        self.bar.set(min(ratio, 1))
        self.bar.configure(progress_color=GREEN if ratio >= 1 else ACCENT)
        self.t_val.configure(text=f'{ratio * 100:.0f}%', text_color=GREEN if ratio >= 1 else ACCENT)
        self.t_sub.configure(text=f'{fl.rupiah(got)} dari {fl.rupiah(target)}'
                             + ('  — tercapai!' if ratio >= 1 else ''))

        last30 = fl.filter_df(tx, date_from=(now - timedelta(days=29)).strftime(fl.DATE_FMT))
        self.methods.set_data([(k, int(v)) for k, v in fl.method_totals(last30).items()])
        self.top.set_data([(k, int(v)) for k, v in fl.top_items(last30, 5).items()])
        self.draw_chart()

        recent = tx.iloc[::-1].sort_values('Tanggal', ascending=False, kind='stable').head(5)
        self._rows(self.recent, [(r['Nama'], f"{r['Tanggal']}  •  {r['Volume']} × {fl.rupiah(r['Harga'])}",
                                  fl.rupiah(r['Total']), GREEN) for _, r in recent.iterrows()],
                   'Belum ada transaksi')
        st = fl.stock_table(tx, app.prod, int(app.settings['low_stock']))
        st = st[st['Status'].isin(['Habis', 'Menipis'])].sort_values('Sisa').head(5)
        self._rows(self.low, [(r['Nama'], r['Kategori'], 'Habis' if r['Status'] == 'Habis'
                               else f"Sisa {int(r['Sisa'])}", RED if r['Status'] == 'Habis' else AMBER)
                              for _, r in st.iterrows()], 'Semua stok aman ✔')


class KasirPage(Page):
    """Kasir: klik produk -> masuk keranjang -> bayar -> struk. Satu struk = banyak baris transaksi."""
    title = 'Kasir'
    COLS = 3
    MAX_TILES = 60

    def __init__(self, master, app):
        super().__init__(master, app)
        self.cart = {}                       # nama.lower() -> {'Nama','Kategori','Harga','Volume'}
        self.v_paid = tk.StringVar()
        self.v_date = tk.StringVar(value=fl.today())
        self._job = None
        self.grid_columnconfigure(0, weight=3, uniform='k')
        self.grid_columnconfigure(1, weight=2, uniform='k')
        self.grid_rowconfigure(0, weight=1)

        # ---- kiri: katalog produk
        left = ctk.CTkFrame(self, fg_color='transparent')
        left.grid(row=0, column=0, sticky='nsew', padx=(0, 12))
        left.grid_columnconfigure(0, weight=1)
        left.grid_rowconfigure(1, weight=1)
        bar = ctk.CTkFrame(left, fg_color='transparent')
        bar.grid(row=0, column=0, sticky='ew', pady=(0, 10))
        self.search = UI.search(bar, 'Cari produk…  (Enter = tambah yang pertama)', self.schedule)
        self.search.pack(side='left', fill='x', expand=True)
        self.search.bind('<Return>', lambda e: self.add_first())
        self.opt_cat = UI.option(bar, ['Semua kategori'], lambda _: self.draw_products(), 160)
        self.opt_cat.pack(side='left', padx=8)
        UI.button(bar, '+ Item Bebas', self.free_item, 'soft', 120).pack(side='left')
        self.host = ctk.CTkScrollableFrame(left, fg_color=CARD, corner_radius=14, border_width=1,
                                           border_color=BORDER)
        self.host.grid(row=1, column=0, sticky='nsew')
        self.host.grid_columnconfigure(tuple(range(self.COLS)), weight=1, uniform='p')

        # ---- kanan: keranjang
        right = card(self)
        right.grid(row=0, column=1, sticky='nsew')
        head = ctk.CTkFrame(right, fg_color='transparent')
        head.pack(fill='x', padx=18, pady=(14, 4))
        UI.label(head, 'Keranjang', 16, True).pack(side='left')
        self.lbl_count = UI.label(head, '', 12, False, MUTED)
        self.lbl_count.pack(side='left', padx=8)
        UI.button(head, 'Kosongkan', self.clear, 'ghost', 90, 30).pack(side='right')
        self.cart_host = ctk.CTkScrollableFrame(right, fg_color='transparent', height=int(90 * app.sc))
        self.cart_host.pack(fill='both', expand=True, padx=8)

        pay = ctk.CTkFrame(right, fg_color='transparent')
        # dipasang paling dulu di sisi bawah: tombol Bayar selalu terlihat, daftar belanja yang menyusut
        pay.pack(side='bottom', fill='x', padx=18, pady=(4, 14),
                 before=getattr(self.cart_host, '_parent_frame', self.cart_host))
        tot = ctk.CTkFrame(pay, corner_radius=12, fg_color=ACCENT_SOFT)
        tot.pack(fill='x', pady=(0, 8))
        UI.label(tot, 'TOTAL', 11, True, ACCENT).pack(side='left', padx=14, pady=12)
        self.lbl_total = UI.label(tot, 'Rp 0', 24, True, ACCENT)
        self.lbl_total.pack(side='right', padx=14)

        r1 = ctk.CTkFrame(pay, fg_color='transparent')
        r1.pack(fill='x')
        self.seg = UI.segmented(r1, fl.METODE, lambda _: self.update_totals(), 32)
        self.seg.set('Tunai')
        self.seg.pack(fill='x')
        self.date_r, _e = date_row(pay, self.v_date, app, None, extra_quick=False)
        self.date_r.pack(fill='x', pady=(8, 0))

        self.cash = ctk.CTkFrame(pay, fg_color='transparent')
        self.cash.pack(fill='x', pady=(8, 0))
        UI.entry(self.cash, 'Uang diterima (Rp)', self.v_paid).pack(fill='x')
        self.v_paid.trace_add('write', lambda *_: self.update_totals())
        q = ctk.CTkFrame(self.cash, fg_color='transparent')
        q.pack(fill='x', pady=(6, 0))
        for text, amt in (('Pas', 0), ('20rb', 20000), ('50rb', 50000), ('100rb', 100000)):
            UI.button(q, text, lambda a=amt: self.quick_cash(a), 'soft', 60, 30).pack(
                side='left', padx=(0, 6))
        self.lbl_change = UI.label(self.cash, '', 13, True, MUTED, anchor='w')
        self.lbl_change.pack(anchor='w', pady=(6, 0))

        self.btn_pay = UI.button(pay, 'Bayar', self.pay, 'primary', height=48)
        self.btn_pay.pack(fill='x', pady=(10, 0))
        self.draw_cart()

    # ------------------------------------------------ katalog
    def on_show(self):
        self.after(60, self.search.focus_set)

    def schedule(self):
        if self._job:
            self.after_cancel(self._job)
        self._job = self.after(140, self.draw_products)

    def matches(self):
        app = self.app
        st = fl.stock_table(app.tx, app.prod, int(app.settings['low_stock']))
        q = self.search.get().strip().lower()
        if q:
            st = st[st['Nama'].str.lower().str.contains(q, regex=False)
                    | st['Kategori'].str.lower().str.contains(q, regex=False)]
        kat = self.opt_cat.get()
        if not kat.startswith('Semua'):
            st = st[st['Kategori'] == kat]
        return st.sort_values('Nama', key=lambda s: s.str.lower())

    def draw_products(self):
        self._job = None
        cats = ['Semua kategori'] + self.app.categories()
        self.opt_cat.configure(values=cats)
        if self.opt_cat.get() not in cats:
            self.opt_cat.set('Semua kategori')
        for w in self.host.winfo_children():
            w.destroy()
        st = self.matches()
        if st.empty:
            msg = ('Produk tidak ditemukan.\nGunakan "+ Item Bebas" untuk barang di luar katalog.'
                   if self.search.get().strip() or len(self.app.prod)
                   else 'Katalog masih kosong.\nTambah produk di halaman "Produk & Stok",\natau pakai "+ Item Bebas".')
            UI.label(self.host, msg, 13, False, MUTED, justify='center').grid(
                row=0, column=0, columnspan=self.COLS, pady=60)
            return
        for n, (_i, r) in enumerate(st.head(self.MAX_TILES).iterrows()):
            tracked = not pd.isna(r['Stok'])
            sisa = int(r['Sisa']) if tracked else None
            sub = 'Stok bebas' if not tracked else ('Habis' if sisa <= 0 else f'Sisa {sisa}')
            color = RED if (tracked and sisa <= 0) else (AMBER if r['Status'] == 'Menipis' else TEXT)
            b = ctk.CTkButton(
                self.host, text=f"{r['Nama']}\n{fl.rupiah(r['Harga'])}\n{sub}", height=int(92),
                corner_radius=12, font=UI.font(13, True), fg_color=INSET, hover_color=ACCENT_SOFT,
                text_color=color, border_width=1, border_color=BORDER,
                command=lambda p=r.to_dict(): self.add(p['Nama'], p['Kategori'], int(p['Harga'])))
            b.grid(row=n // self.COLS, column=n % self.COLS, padx=5, pady=5, sticky='ew')
        if len(st) > self.MAX_TILES:
            UI.label(self.host, f'Menampilkan {self.MAX_TILES} dari {len(st)} - persempit pencarian.',
                     11, False, MUTED).grid(row=(self.MAX_TILES // self.COLS) + 1, column=0,
                                            columnspan=self.COLS, pady=8)

    def add_first(self):
        st = self.matches()
        if st.empty:
            return self.app.toast('Tidak ada produk yang cocok', 'info')
        r = st.iloc[0]
        self.add(r['Nama'], r['Kategori'], int(r['Harga']))
        self.search.select_range(0, 'end')

    def free_item(self):
        FreeItemDialog(self.app, lambda name, price: self.add(
            fl.canon_name(self.app.prod, name), 'Umum', price))

    # ------------------------------------------------ keranjang
    def add(self, name, kategori, harga, qty=1):
        key = name.lower()
        if key in self.cart:
            self.cart[key]['Volume'] += qty
        else:
            self.cart[key] = {'Nama': name, 'Kategori': kategori, 'Harga': harga, 'Volume': qty}
        self.draw_cart()

    def change(self, key, d):
        it = self.cart.get(key)
        if not it:
            return
        it['Volume'] += d
        if it['Volume'] <= 0:
            del self.cart[key]
        self.draw_cart()

    def remove(self, key):
        self.cart.pop(key, None)
        self.draw_cart()

    def clear(self):
        self.cart.clear()
        self.v_paid.set('')
        self.draw_cart()

    def total(self):
        return sum(i['Harga'] * i['Volume'] for i in self.cart.values())

    def draw_cart(self):
        for w in self.cart_host.winfo_children():
            w.destroy()
        if not self.cart:
            UI.label(self.cart_host, 'Keranjang kosong.\nKlik produk di sebelah kiri.', 13, False,
                     MUTED, justify='center').pack(pady=40)
        for key, it in self.cart.items():
            row = ctk.CTkFrame(self.cart_host, corner_radius=10, fg_color=INSET)
            row.pack(fill='x', pady=3, padx=2)
            row.grid_columnconfigure(0, weight=1)
            info = ctk.CTkFrame(row, fg_color='transparent')
            info.grid(row=0, column=0, sticky='w', padx=(10, 4), pady=6)
            UI.label(info, it['Nama'], 13, True, anchor='w').pack(anchor='w')
            UI.label(info, f"{fl.rupiah(it['Harga'])}  •  {fl.rupiah(it['Harga'] * it['Volume'])}",
                     11, False, MUTED, anchor='w').pack(anchor='w')
            ctl = ctk.CTkFrame(row, fg_color='transparent')
            ctl.grid(row=0, column=1, padx=(0, 6))
            UI.button(ctl, '−', lambda k=key: self.change(k, -1), 'ghost', 30, 30).pack(side='left')
            UI.label(ctl, str(it['Volume']), 13, True).pack(side='left', padx=8)
            UI.button(ctl, '+', lambda k=key: self.change(k, 1), 'ghost', 30, 30).pack(side='left')
            UI.button(ctl, 'x', lambda k=key: self.remove(k), 'danger', 30, 30).pack(
                side='left', padx=(8, 0))
        n = sum(i['Volume'] for i in self.cart.values())
        self.lbl_count.configure(text=f'{n} barang' if n else '')
        self.update_totals()
        self.app.update_nav()

    def quick_cash(self, amount):
        self.v_paid.set(str(self.total() if amount == 0 else amount))

    def update_totals(self):
        total = self.total()
        self.lbl_total.configure(text=fl.rupiah(total))
        cash = self.seg.get() == 'Tunai'
        if cash:
            self.cash.pack(fill='x', pady=(8, 0), before=self.btn_pay)
            txt = self.v_paid.get().strip()
            if not txt:
                self.lbl_change.configure(text='Kosongkan jika uang pas', text_color=MUTED)
            else:
                try:
                    diff = parse_int(txt) - total
                    self.lbl_change.configure(
                        text=f'Kembalian: {fl.rupiah(diff)}' if diff >= 0 else f'Kurang: {fl.rupiah(-diff)}',
                        text_color=GREEN if diff >= 0 else RED)
                except ValueError:
                    self.lbl_change.configure(text='Isi angka bulat, mis. 50000', text_color=AMBER)
        else:
            self.cash.pack_forget()
        self.btn_pay.configure(text=f'Bayar  {fl.rupiah(total)}' if total else 'Bayar')

    # ------------------------------------------------ pembayaran
    def pay(self):
        app = self.app
        if not self.cart:
            return app.toast('Keranjang masih kosong', 'info')
        date = parse_date(self.v_date.get())
        if not date:
            return app.toast('Tanggal tidak valid (YYYY-MM-DD)', 'error')
        total, metode = self.total(), self.seg.get()
        paid = total
        if metode == 'Tunai' and self.v_paid.get().strip():
            try:
                paid = parse_int(self.v_paid.get())
            except ValueError:
                return app.toast('Uang diterima harus bilangan bulat', 'error')
            if paid < total:
                return app.toast(f'Uang kurang {fl.rupiah(total - paid)}', 'error')

        short = []
        for it in self.cart.values():
            st = app.stock_of(it['Nama'])
            if st is not None and it['Volume'] > st:
                short.append(f"{it['Nama']} (sisa {int(st)}, dibeli {it['Volume']})")
        if short:
            dlg = ConfirmDialog(app, 'Stok tidak cukup', 'Stok kurang untuk:\n' + '\n'.join(short)
                                + '\n\nTetap lanjutkan?', 'Tetap Bayar')
            self.wait_window(dlg)
            if not dlg.result:
                return

        items = list(self.cart.values())
        rows = [{'Tanggal': date, 'Nama': i['Nama'], 'Kategori': i['Kategori'],
                 'Harga': i['Harga'], 'Volume': i['Volume'], 'Total': i['Harga'] * i['Volume'],
                 'Metode': metode, 'Catatan': 'Kasir'} for i in items]
        tx = pd.concat([app.tx, pd.DataFrame(rows)], ignore_index=True)
        prod = app.prod
        known = set(prod['Nama'].str.lower())
        new = [i for i in items if i['Nama'].lower() not in known]
        if new:
            prod = pd.concat([prod, pd.DataFrame([{'Nama': i['Nama'], 'Kategori': i['Kategori'],
                                                   'Harga': i['Harga'], 'Stok': float('nan')}
                                                  for i in new])], ignore_index=True)
        no = datetime.now().strftime('TRX-%y%m%d-%H%M%S')
        app.commit(f'Penjualan {len(items)} item - {fl.rupiah(total)}', tx=tx, prod=prod)
        text = fl.receipt_text(app.settings, items, date, metode, paid, no)
        self.cart.clear()
        self.v_paid.set('')
        self.v_date.set(fl.today())
        self.draw_cart()
        ReceiptDialog(app, text, no)

    def refresh(self):
        self.draw_products()


class TransaksiPage(Page):
    title = 'Transaksi'

    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        bar = ctk.CTkFrame(self, fg_color='transparent')
        bar.grid(row=0, column=0, sticky='ew')
        self.search = UI.search(bar, 'Cari nama, kategori, atau catatan…', self.refresh, 240)
        self.search.pack(side='left', fill='x', expand=True)
        self.opt_cat = UI.option(bar, ['Semua kategori'], lambda _: self.refresh(), 160)
        self.opt_cat.pack(side='left', padx=8)
        self.opt_met = UI.option(bar, ['Semua metode'] + fl.METODE, lambda _: self.refresh(), 140)
        self.opt_met.pack(side='left')
        UI.button(bar, 'Reset', self.reset_filters, 'ghost', 70).pack(side='left', padx=(8, 0))

        self.custom, self._prev_period = ('', ''), 'Semua'
        prow = ctk.CTkFrame(self, fg_color='transparent')
        prow.grid(row=1, column=0, sticky='ew', pady=(10, 0))
        UI.label(prow, 'Periode', 12, True, MUTED).pack(side='left', padx=(0, 10))
        self.period = UI.segmented(prow, ['Semua', 'Hari ini', '7 hari', 'Bulan ini', 'Kustom'],
                                   self.on_period)
        self.period.set('Semua')
        self.period.pack(side='left')

        acts = ctk.CTkFrame(self, fg_color='transparent')
        acts.grid(row=2, column=0, sticky='ew', pady=10)
        UI.button(acts, '+ Tambah', app.new_tx, 'primary', 110).pack(side='left')
        UI.button(acts, 'Edit', self.edit, 'ghost', 80).pack(side='left', padx=8)
        UI.button(acts, 'Duplikat', self.duplicate, 'ghost', 96).pack(side='left')
        UI.button(acts, 'Hapus', self.delete, 'danger', 90).pack(side='left', padx=8)
        UI.button(acts, 'Ekspor', app.export_tx, 'ghost', 90).pack(side='right')
        UI.button(acts, 'Impor', app.import_tx, 'ghost', 90).pack(side='right', padx=8)

        cols = [('no', 'No', 52, 'center', False), ('tgl', 'Tanggal', 104, 'w', False),
                ('nama', 'Nama Barang', 240, 'w', True), ('kat', 'Kategori', 110, 'w', False),
                ('harga', 'Harga', 112, 'e', False), ('vol', 'Jumlah', 76, 'e', False),
                ('total', 'Total', 124, 'e', False), ('met', 'Metode', 96, 'w', False),
                ('cat', 'Catatan', 160, 'w', True)]
        self.table = DataTable(self, app, cols)
        self.table.grid(row=3, column=0, sticky='nsew')
        t = self.table.tree
        t.bind('<Double-1>', lambda e: self.edit())
        t.bind('<Delete>', lambda e: self.delete())
        t.bind('<<TreeviewSelect>>', lambda e: self.update_footer())
        t.bind('<Button-3>', self.context)
        t.bind('<Button-2>', self.context)
        self.menu = tk.Menu(self, tearoff=0)
        self.menu.add_command(label='Edit', command=self.edit)
        self.menu.add_command(label='Duplikat', command=self.duplicate)
        self.menu.add_separator()
        self.menu.add_command(label='Hapus', command=self.delete)

        self.footer = UI.label(self, '', 12, False, MUTED, anchor='w')
        self.footer.grid(row=4, column=0, sticky='ew', pady=(8, 0))
        self.view = app.tx

    def context(self, e):
        iid = self.table.tree.identify_row(e.y)
        if iid:
            if iid not in self.table.tree.selection():
                self.table.tree.selection_set(iid)
            self.menu.tk_popup(e.x_root, e.y_root)

    def on_period(self, value):
        if value == 'Kustom':
            RangeDialog(self.app, self.custom, self.set_custom,
                        lambda: self.period.set(self._prev_period))
        else:
            self._prev_period = value
            self.refresh()

    def set_custom(self, a, b):
        self.custom = (a, b)
        self._prev_period = 'Kustom'
        self.period.set('Kustom')
        self.refresh()

    def reset_filters(self):
        self.search.delete(0, 'end')
        self.opt_cat.set('Semua kategori')
        self.opt_met.set('Semua metode')
        self.custom, self._prev_period = ('', ''), 'Semua'
        self.period.set('Semua')
        self.refresh()

    def filtered(self):
        a, b = self.custom if self.period.get() == 'Kustom' else fl.date_range(self.period.get())
        kat = self.opt_cat.get()
        met = self.opt_met.get()
        return fl.filter_df(self.app.tx, self.search.get().strip(), a, b,
                            '' if kat.startswith('Semua') else kat,
                            '' if met.startswith('Semua') else met)

    def refresh(self):
        cats = ['Semua kategori'] + self.app.categories()
        self.opt_cat.configure(values=cats)
        if self.opt_cat.get() not in cats:
            self.opt_cat.set('Semua kategori')
        df = self.filtered()
        self.view = df
        rows = []
        for n, (idx, r) in enumerate(df.iterrows(), 1):
            rows.append((idx, (n, r['Tanggal'], r['Nama'], r['Kategori'], fl.rupiah(r['Harga']),
                               fl.num(r['Volume']), fl.rupiah(r['Total']), r['Metode'], r['Catatan']),
                         (idx, r['Tanggal'], r['Nama'].lower(), r['Kategori'].lower(), r['Harga'],
                          r['Volume'], r['Total'], r['Metode'], r['Catatan'].lower()), None))
        self.table.set_rows(rows, default_sort=('tgl', False))
        self.update_footer()

    def update_footer(self):
        df, sel = self.view, self.table.selected()
        txt = f'{len(df)} dari {len(self.app.tx)} transaksi   •   Subtotal {fl.rupiah(df["Total"].sum())}'
        if self.period.get() == 'Kustom' and self.custom[0]:
            a, b = self.custom
            txt += f'   •   {a}' + (f' s/d {b}' if b != a else '')
        if sel:
            s = self.app.tx.loc[[i for i in sel if i in self.app.tx.index], 'Total'].sum()
            txt += f'   •   {len(sel)} dipilih: {fl.rupiah(s)}'
        self.footer.configure(text=txt)

    def edit(self):
        sel = self.table.selected()
        if not sel:
            return self.app.toast('Pilih satu transaksi dulu', 'info')
        TxDialog(self.app, index=sel[0])

    def duplicate(self):
        sel = self.table.selected()
        if not sel:
            return self.app.toast('Pilih satu transaksi dulu', 'info')
        row = self.app.tx.loc[sel[0]].to_dict()
        row['Tanggal'] = fl.today()
        TxDialog(self.app, prefill=row)

    def delete(self):
        sel = self.table.selected()
        if not sel:
            return self.app.toast('Pilih transaksi yang akan dihapus', 'info')
        dlg = ConfirmDialog(self.app, 'Hapus transaksi?',
                            f'{len(sel)} transaksi akan dihapus. Anda masih bisa mengurungkan (Ctrl+Z).',
                            'Hapus', danger=True)
        self.wait_window(dlg)
        if dlg.result:
            self.app.commit(f'{len(sel)} transaksi dihapus', tx=self.app.tx.drop(index=sel).reset_index(drop=True))


class ProdukPage(Page):
    title = 'Produk & Stok'

    def __init__(self, master, app):
        super().__init__(master, app)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)
        bar = ctk.CTkFrame(self, fg_color='transparent')
        bar.grid(row=0, column=0, sticky='ew')
        self.search = UI.search(bar, 'Cari produk…', self.refresh, 300)
        self.search.pack(side='left')
        self.status = UI.segmented(bar, ['Semua', 'Aman', 'Menipis', 'Habis'], lambda _: self.refresh())
        self.status.set('Semua')
        self.status.pack(side='left', padx=10)
        acts = ctk.CTkFrame(self, fg_color='transparent')
        acts.grid(row=1, column=0, sticky='ew', pady=10)
        UI.button(acts, '+ Produk', app.new_product, 'primary', 110).pack(side='left')
        UI.button(acts, 'Edit', self.edit, 'ghost', 80).pack(side='left', padx=8)
        UI.button(acts, 'Restok', self.restock, 'soft', 96).pack(side='left')
        UI.button(acts, 'Hapus', self.delete, 'danger', 90).pack(side='left', padx=8)
        cols = [('nama', 'Nama Produk', 240, 'w', True), ('kat', 'Kategori', 120, 'w', False),
                ('harga', 'Harga', 120, 'e', False), ('masuk', 'Stok Masuk', 100, 'e', False),
                ('jual', 'Terjual', 90, 'e', False), ('sisa', 'Sisa', 90, 'e', False),
                ('status', 'Status', 120, 'w', False)]
        self.table = DataTable(self, app, cols)
        self.table.grid(row=2, column=0, sticky='nsew')
        self.table.tree.bind('<Double-1>', lambda e: self.edit())
        self.table.tree.bind('<Delete>', lambda e: self.delete())
        self.footer = UI.label(self, '', 12, False, MUTED, anchor='w')
        self.footer.grid(row=3, column=0, sticky='ew', pady=(8, 0))

    def refresh(self):
        app = self.app
        st = fl.stock_table(app.tx, app.prod, int(app.settings['low_stock']))
        q = self.search.get().strip().lower()
        if q:
            st = st[st['Nama'].str.lower().str.contains(q, regex=False)
                    | st['Kategori'].str.lower().str.contains(q, regex=False)]
        if self.status.get() != 'Semua':
            st = st[st['Status'] == self.status.get()]
        rows = []
        for idx, r in st.iterrows():
            tracked = not pd.isna(r['Stok'])
            tag = {'Habis': 'bad', 'Menipis': 'warn'}.get(r['Status'])
            rows.append((idx, (r['Nama'], r['Kategori'], fl.rupiah(r['Harga']),
                               fl.num(r['Stok']) if tracked else '—', fl.num(r['Terjual']),
                               fl.num(r['Sisa']) if tracked else '—', r['Status']),
                         (r['Nama'].lower(), r['Kategori'].lower(), r['Harga'],
                          r['Stok'] if tracked else None, r['Terjual'],
                          r['Sisa'] if tracked else None, r['Status']), tag))
        self.table.set_rows(rows, default_sort=('nama', True))
        tr = st[st['Stok'].notna()]
        value = int((tr['Sisa'].clip(lower=0) * tr['Harga']).sum()) if not tr.empty else 0
        self.footer.configure(text=f'{len(st)} produk   •   Nilai stok tersisa {fl.rupiah(value)}')

    def edit(self):
        sel = self.table.selected()
        if not sel:
            return self.app.toast('Pilih satu produk dulu', 'info')
        ProductDialog(self.app, sel[0])

    def restock(self):
        sel = self.table.selected()
        if not sel:
            return self.app.toast('Pilih produk yang akan direstok', 'info')
        name = self.app.prod.loc[sel[0], 'Nama']
        dlg = PromptDialog(self.app, f'Restok "{name}"', 'Jumlah stok yang ditambahkan', '10', 'Tambah')
        self.wait_window(dlg)
        if dlg.result is None:
            return
        try:
            qty = parse_int(dlg.result)
        except ValueError:
            return self.app.toast('Jumlah harus bilangan bulat (tanpa desimal)', 'error')
        prod = self.app.prod.copy()
        cur = prod.loc[sel[0], 'Stok']
        if pd.isna(cur):
            # produk belum dilacak: mulai dari jumlah yang sudah terjual agar sisa = qty
            sold = self.app.tx.loc[self.app.tx['Nama'].str.lower() == name.lower(), 'Volume'].sum()
            cur = float(sold)
        prod.loc[sel[0], 'Stok'] = cur + qty
        self.app.commit(f'Stok "{name}" bertambah {qty}', prod=prod)

    def delete(self):
        sel = self.table.selected()
        if not sel:
            return self.app.toast('Pilih produk yang akan dihapus', 'info')
        dlg = ConfirmDialog(self.app, 'Hapus produk?',
                            f'{len(sel)} produk dihapus dari katalog. Riwayat transaksi tetap aman.',
                            'Hapus', danger=True)
        self.wait_window(dlg)
        if dlg.result:
            self.app.commit(f'{len(sel)} produk dihapus',
                            prod=self.app.prod.drop(index=sel).reset_index(drop=True))


class LaporanPage(Page):
    title = 'Laporan'

    def __init__(self, master, app):
        super().__init__(master, app)
        self.scroll = ctk.CTkScrollableFrame(self, fg_color='transparent', corner_radius=0)
        self.scroll.pack(fill='both', expand=True)
        body = self.scroll
        body.grid_columnconfigure(tuple(range(4)), weight=1, uniform='l')
        top = ctk.CTkFrame(body, fg_color='transparent')
        top.grid(row=0, column=0, columnspan=4, sticky='ew', pady=(0, 12))
        self.period = UI.segmented(top, ['Bulan ini', 'Bulan lalu', '30 hari', 'Tahun ini', 'Semua'],
                                   lambda _: self.refresh())
        self.period.set('Bulan ini')
        self.period.pack(side='left')
        UI.button(top, 'Ekspor Laporan Excel', app.export_report, 'primary', 190).pack(side='right')

        self.kpis = {}
        for i, (k, t) in enumerate([('omzet', 'Total Omzet'), ('trx', 'Transaksi'),
                                    ('qty', 'Barang Terjual'), ('avg', 'Rata-rata / Transaksi')]):
            kp = KPI(body, t)
            kp.grid(row=1, column=i, sticky='nsew', padx=(0, 12) if i < 3 else 0, pady=(0, 12))
            self.kpis[k] = kp

        self.c_donut = card(body)
        self.c_donut.grid(row=2, column=0, columnspan=2, sticky='nsew', padx=(0, 12), pady=(0, 12))
        UI.label(self.c_donut, 'Omzet per Kategori', 15, True).pack(anchor='w', padx=18, pady=(14, 0))
        self.donut = DonutChart(self.c_donut, app, 240)
        self.donut.pack(fill='both', expand=True, padx=10, pady=8)
        self.c_top = card(body)
        self.c_top.grid(row=2, column=2, columnspan=2, sticky='nsew', pady=(0, 12))
        UI.label(self.c_top, 'Top 8 Produk (omzet)', 15, True).pack(anchor='w', padx=18, pady=(14, 0))
        self.top = HBarChart(self.c_top, app, 240)
        self.top.pack(fill='both', expand=True, padx=10, pady=8)

        self.c_week = card(body)
        self.c_week.grid(row=3, column=0, columnspan=4, sticky='nsew', pady=(0, 12))
        hw = ctk.CTkFrame(self.c_week, fg_color='transparent')
        hw.pack(fill='x', padx=18, pady=(14, 0))
        UI.label(hw, 'Omzet per Hari dalam Seminggu', 15, True).pack(side='left')
        self.lbl_best = UI.label(hw, '', 12, True, ACCENT)
        self.lbl_best.pack(side='right')
        self.wchart = BarChart(self.c_week, app, 170)
        self.wchart.pack(fill='x', padx=10, pady=(6, 10))

        self.c_month = card(body)
        self.c_month.grid(row=4, column=0, columnspan=4, sticky='nsew')
        UI.label(self.c_month, 'Tren 12 Bulan', 15, True).pack(anchor='w', padx=18, pady=(14, 0))
        self.mchart = BarChart(self.c_month, app, 200)
        self.mchart.pack(fill='x', padx=10, pady=(6, 4))
        cols = [('bln', 'Bulan', 140, 'w', True), ('trx', 'Transaksi', 110, 'e', False),
                ('qty', 'Barang', 100, 'e', False), ('omz', 'Omzet', 150, 'e', False),
                ('gr', 'Pertumbuhan', 130, 'e', False)]
        self.mtable = DataTable(self.c_month, app, cols, height=int(330 * app.sc))
        self.mtable.pack(fill='x', padx=12, pady=(4, 14))

    def refresh(self):
        tx = self.app.tx
        a, b = fl.date_range(self.period.get())
        df = fl.filter_df(tx, date_from=a, date_to=b)
        s = fl.summary(df)
        self.kpis['omzet'].set(fl.rupiah(s['omzet']), None, self.period.get())
        self.kpis['trx'].set(fl.num(s['transaksi']), None, self.period.get())
        self.kpis['qty'].set(fl.num(s['volume']), None, self.period.get())
        self.kpis['avg'].set(fl.rupiah(s['rata_rata']), None, self.period.get())
        self.donut.set_data([(k, int(v)) for k, v in fl.category_totals(df).items()][:8])
        self.top.set_data([(k, int(v)) for k, v in fl.top_items(df, 8).items()])
        wk = fl.weekday_totals(df)
        self.wchart.set_data(wk)
        best = max(range(7), key=lambda i: wk[i][1])
        self.lbl_best.configure(text=f'Hari tersibuk: {fl.WEEKDAYS_FULL[best]}' if wk[best][1] > 0 else '')
        m = fl.monthly_table(tx, 12)
        self.mchart.set_data([(r['Bulan'][2:], int(r['Omzet'])) for _, r in m.iterrows()],
                             highlight=len(m) - 1)
        rows = []
        for i, r in m.iloc[::-1].iterrows():
            g = r['Tumbuh']
            gtxt = '—' if pd.isna(g) else f"{'▲' if g >= 0 else '▼'} {abs(g):.0f}%"
            tag = None if pd.isna(g) else ('good' if g >= 0 else 'bad')
            rows.append((i, (r['Bulan'], fl.num(r['Transaksi']), fl.num(r['Barang']),
                             fl.rupiah(r['Omzet']), gtxt),
                         (r['Bulan'], r['Transaksi'], r['Barang'], r['Omzet'],
                          None if pd.isna(g) else g), tag))
        self.mtable.set_rows(rows, default_sort=('bln', False))


class PengaturanPage(Page):
    title = 'Pengaturan'

    def __init__(self, master, app):
        super().__init__(master, app)
        sc = ctk.CTkScrollableFrame(self, fg_color='transparent', corner_radius=0)
        sc.pack(fill='both', expand=True)
        sc.grid_columnconfigure((0, 1), weight=1, uniform='p')
        s = app.settings

        # tampilan
        c1 = card(sc)
        c1.grid(row=0, column=0, sticky='nsew', padx=(0, 12), pady=(0, 12))
        UI.label(c1, 'Tampilan', 15, True).pack(anchor='w', padx=20, pady=(16, 4))
        UI.label(c1, 'Tema', 12, True, MUTED).pack(anchor='w', padx=20, pady=(8, 4))
        self.theme = UI.segmented(c1, ['Sistem', 'Terang', 'Gelap'], self.set_theme)
        self.theme.set({'System': 'Sistem', 'Light': 'Terang', 'Dark': 'Gelap'}[s['theme']])
        self.theme.pack(fill='x', padx=20)
        UI.label(c1, 'Ukuran antarmuka', 12, True, MUTED).pack(anchor='w', padx=20, pady=(16, 4))
        self.scale = UI.segmented(c1, ['90%', '100%', '110%', '125%', '150%'], self.set_scale)
        self.scale.set(f"{s['scale']}%" if f"{s['scale']}%" in ['90%', '100%', '110%', '125%', '150%'] else '100%')
        self.scale.pack(fill='x', padx=20, pady=(0, 20))

        # toko
        c2 = card(sc)
        c2.grid(row=0, column=1, sticky='nsew', pady=(0, 12))
        UI.label(c2, 'Toko & Target', 15, True).pack(anchor='w', padx=20, pady=(16, 4))
        self.v_store = tk.StringVar(value=s['store_name'])
        self.v_target = tk.StringVar(value=str(s['daily_target']))
        self.v_low = tk.StringVar(value=str(s['low_stock']))
        self.v_addr = tk.StringVar(value=s.get('address', ''))
        self.v_note = tk.StringVar(value=s.get('receipt_note', ''))
        for label, var in (('Nama toko', self.v_store), ('Alamat / kontak (di struk)', self.v_addr),
                           ('Catatan kaki struk', self.v_note),
                           ('Target omzet harian (Rp)', self.v_target),
                           ('Batas stok menipis (unit)', self.v_low)):
            UI.label(c2, label, 12, True, MUTED).pack(anchor='w', padx=20, pady=(8, 3))
            UI.entry(c2, textvariable=var).pack(fill='x', padx=20)
        UI.button(c2, 'Simpan Pengaturan', self.save_store, 'primary').pack(anchor='w', padx=20, pady=18)

        # data
        c3 = card(sc)
        c3.grid(row=1, column=0, sticky='nsew', padx=(0, 12), pady=(0, 12))
        UI.label(c3, 'Data & Backup', 15, True).pack(anchor='w', padx=20, pady=(16, 2))
        UI.label(c3, 'Backup otomatis dibuat setiap hari saat aplikasi dibuka.', 12, False, MUTED).pack(
            anchor='w', padx=20, pady=(0, 8))
        for text, cmd, kind in (('Backup Sekarang', app.backup_now, 'soft'),
                                ('Pulihkan dari Backup…', app.restore_dialog, 'ghost'),
                                ('Buka Folder Data', app.open_folder, 'ghost'),
                                ('Muat Data Contoh', app.load_demo, 'ghost'),
                                ('Hapus Semua Data', app.wipe, 'danger')):
            UI.button(c3, text, cmd, kind).pack(fill='x', padx=20, pady=4)
        ctk.CTkLabel(c3, text='', height=8).pack()

        # pintasan
        c4 = card(sc)
        c4.grid(row=1, column=1, sticky='nsew', pady=(0, 12))
        UI.label(c4, 'Pintasan Keyboard', 15, True).pack(anchor='w', padx=20, pady=(16, 8))
        for key, desc in (('Ctrl + N', 'Transaksi baru'), ('Ctrl + B', 'Buka Kasir'), ('Ctrl + K', 'Palet perintah'),
                          ('Ctrl + F', 'Cari transaksi'), ('Ctrl + Z / Y', 'Urungkan / Ulangi'),
                          ('Ctrl + E', 'Ekspor transaksi'), ('Ctrl + 1 … 6', 'Pindah halaman'),
                          ('Enter / Esc', 'Simpan / tutup dialog'), ('Delete', 'Hapus baris terpilih'),
                          ('Klik 2× / Klik kanan', 'Edit / menu baris')):
            r = ctk.CTkFrame(c4, fg_color='transparent')
            r.pack(fill='x', padx=20, pady=3)
            UI.label(r, key, 12, True, ACCENT).pack(side='left')
            UI.label(r, desc, 12, False, MUTED).pack(side='right')
        ctk.CTkLabel(c4, text='', height=10).pack()
        UI.label(sc, f'{APP_NAME} v{VERSION}   •   Data: {DATA_FILE}', 11, False, MUTED).grid(
            row=2, column=0, columnspan=2, sticky='w', pady=(4, 0))

    def set_theme(self, v):
        mode = {'Sistem': 'System', 'Terang': 'Light', 'Gelap': 'Dark'}[v]
        self.app.set_theme(mode)

    def set_scale(self, v):
        self.app.set_scale(int(v.rstrip('%')))

    def save_store(self):
        try:
            target, low = parse_int(self.v_target.get()), parse_int(self.v_low.get())
        except ValueError:
            return self.app.toast('Target dan batas stok harus bilangan bulat', 'error')
        self.app.settings.update(store_name=self.v_store.get().strip() or 'Toko Saya',
                                 daily_target=target, low_stock=low,
                                 address=self.v_addr.get().strip(),
                                 receipt_note=self.v_note.get().strip())
        fl.save_settings(self.app.settings, DATA_FILE)
        self.app.update_store_label()
        self.app.refresh_all()
        self.app.toast('Pengaturan disimpan', 'ok')


# ------------------------------------------------------------ aplikasi
class App(ctk.CTk):
    def __init__(self):
        self.startup_note = None
        try:
            fl.ensure_file(DATA_FILE)
            fl.load(DATA_FILE), fl.load_products(DATA_FILE)
        except Exception as exc:                       # noqa: BLE001  (CSV rusak / tak terbaca)
            self.startup_note = self._quarantine(exc)
        self.settings = fl.load_settings(DATA_FILE)
        ctk.set_appearance_mode(self.settings['theme'])
        ctk.set_default_color_theme('blue')
        ctk.set_widget_scaling(self.settings['scale'] / 100)
        ctk.set_window_scaling(self.settings['scale'] / 100)
        super().__init__()
        UI.family = pick_family()
        self.fs = self.settings['scale'] / 100
        self.sc = self._dim_scale()
        self.charts = []
        self.tables = []
        self.title(APP_NAME)
        self.configure(fg_color=BG)
        self.geometry(self._start_geometry())
        sw, sh = self.winfo_screenwidth() / self.sc, self.winfo_screenheight() / self.sc
        self.minsize(int(min(1100, sw * 0.96)), int(min(660, sh * 0.88)))
        self.after(10, self._center_start)

        self.tx = fl.load(DATA_FILE)
        self.prod = fl.load_products(DATA_FILE)
        self.undo_stack, self.redo_stack = [], []
        self._toast = None
        self._toast_job = None
        self._today = fl.today()
        self.daily_backup()
        self.setup_style()
        self.build()
        self.bind_keys()
        self.set_icon()
        self.update_store_label()
        self.go('Dashboard')
        self.protocol('WM_DELETE_WINDOW', self.on_close)
        self.after(30000, self._tick)
        if self.startup_note:
            self.after(500, lambda: messagebox.showwarning(APP_NAME, self.startup_note, parent=self))

    # ---- util skala / tema
    def set_icon(self):
        try:
            if platform.system() == 'Windows':
                # CustomTkinter memasang ikon bawaannya setelah ~200 ms; timpa sesudahnya
                self.after(300, lambda: self.iconbitmap(asset('icon.ico')))
            else:
                self.iconphoto(True, tk.PhotoImage(file=asset('icon.png')))
        except (tk.TclError, OSError):
            pass

    def _dim_scale(self):
        try:
            return float(ctk.ScalingTracker.get_widget_scaling(self))
        except Exception:                                    # noqa: BLE001
            return self.settings['scale'] / 100

    def _quarantine(self, exc):
        """File data tak terbaca: pindahkan ke *.rusak-<waktu> agar tidak hilang, mulai dari kosong."""
        stamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        moved = []
        for path in (DATA_FILE, fl.product_path(DATA_FILE)):
            if os.path.exists(path):
                try:
                    os.replace(path, f'{path}.rusak-{stamp}')
                    moved.append(os.path.basename(path))
                except OSError:
                    pass
        try:
            fl.ensure_file(DATA_FILE)
        except OSError:
            pass
        return (f'File data tidak bisa dibaca ({exc}).\n\nFile lama disimpan sebagai '
                f'"*.rusak-{stamp}" di folder data. Anda bisa memulihkan lewat '
                'Pengaturan > Pulihkan Backup.')

    def _start_geometry(self):
        geo = self.settings.get('geometry', '1380x840')
        try:
            w, h = (int(v) for v in geo.split('x'))
        except ValueError:
            return '1380x840'
        sc = self._dim_scale() or 1
        w = min(w, int(self.winfo_screenwidth() / sc * 0.96))
        h = min(h, int(self.winfo_screenheight() / sc * 0.90))
        return f'{w}x{h}'

    def _tick(self):
        """Ganti hari saat aplikasi dibiarkan terbuka: segarkan 'hari ini' & tanggal kasir."""
        try:
            now = fl.today()
            if now != self._today:
                kasir = self.pages.get('Kasir')
                if kasir is not None and kasir.v_date.get() == self._today:
                    kasir.v_date.set(now)
                self._today = now
                self.update_store_label()
                self.refresh_all()
                self.daily_backup()
        finally:
            self.after(30000, self._tick)

    def _center_start(self):
        if 'geometry' in self.settings:
            return
        self.update_idletasks()
        w, h = self.winfo_width(), self.winfo_height()
        x = max((self.winfo_screenwidth() - w) // 2, 0)
        y = max((self.winfo_screenheight() - h) // 2 - 20, 0)
        self.geometry(f'+{x}+{y}')

    def setup_style(self):
        st = ttk.Style(self)
        st.theme_use('clam')
        st.configure('App.Treeview', background=c(CARD), fieldbackground=c(CARD),
                     foreground=c(TEXT), bordercolor=c(CARD), borderwidth=0, lightcolor=c(CARD),
                     darkcolor=c(CARD), rowheight=int(38 * self.sc),
                     font=(UI.family, max(8, round(10 * self.fs))))
        st.configure('App.Treeview.Heading', background=c(CARD), foreground=c(MUTED),
                     font=(UI.family, max(8, round(9 * self.fs)), 'bold'), relief='flat',
                     borderwidth=0, padding=(8, int(10 * self.sc)))
        st.map('App.Treeview', background=[('selected', c(ACCENT_SOFT))],
               foreground=[('selected', c(ACCENT))])
        st.map('App.Treeview.Heading', background=[('active', c(INSET))],
               foreground=[('active', c(TEXT))])
        st.layout('App.Treeview', [('Treeview.treearea', {'sticky': 'nswe'})])

    def restyle(self):
        self.setup_style()
        for ch in self.charts:
            try:
                ch.restyle()
            except tk.TclError:
                pass
        for page in self.pages.values():
            for attr in ('table', 'mtable'):
                t = getattr(page, attr, None)
                if t:
                    t.restyle()
                    t.render()

    def set_theme(self, mode):
        self.settings['theme'] = mode
        fl.save_settings(self.settings, DATA_FILE)
        ctk.set_appearance_mode(mode)
        self.after(80, self.restyle)

    def set_scale(self, pct):
        self.settings['scale'] = pct
        fl.save_settings(self.settings, DATA_FILE)
        self.toast('Ukuran antarmuka diubah — membuka ulang aplikasi…', 'info')
        self.after(900, self.restart)

    def restart(self):
        self.on_close(quit_only=True)
        # subprocess (bukan os.execv) agar aman untuk path ber-spasi di Windows
        if getattr(sys, 'frozen', False):          # hasil installer: argv[0] sudah file .exe
            subprocess.Popen([sys.executable] + sys.argv[1:])
        else:
            subprocess.Popen([sys.executable] + sys.argv)
        self.destroy()

    # ---- bangun UI
    def build(self):
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        side = ctk.CTkFrame(self, width=int(236), corner_radius=0, fg_color=SIDEBAR,
                            border_width=0)
        side.grid(row=0, column=0, sticky='nsew')
        side.grid_propagate(False)
        logo = ctk.CTkFrame(side, fg_color='transparent')
        logo.pack(fill='x', padx=20, pady=(26, 22))
        badge = ctk.CTkFrame(logo, width=40, height=40, corner_radius=12, fg_color=ACCENT)
        badge.pack(side='left')
        badge.pack_propagate(False)
        UI.label(badge, 'Rp', 15, True, ON_ACCENT).place(relx=0.5, rely=0.5, anchor='center')
        col = ctk.CTkFrame(logo, fg_color='transparent')
        col.pack(side='left', padx=12)
        UI.label(col, APP_NAME, 15, True, anchor='w').pack(anchor='w')
        self.lbl_store = UI.label(col, self.settings['store_name'], 11, False, MUTED, anchor='w')
        self.lbl_store.pack(anchor='w')

        self.nav = {}
        for i, name in enumerate(PAGE_ORDER, 1):
            b = ctk.CTkButton(side, text=f'   {name}', anchor='w', height=42,
                              corner_radius=10,
                              font=UI.font(14, True), fg_color='transparent', text_color=MUTED,
                              hover_color=INSET, command=lambda n=name: self.go(n))
            b.pack(fill='x', padx=14, pady=2)
            self.nav[name] = b
        spacer = ctk.CTkFrame(side, fg_color='transparent')
        spacer.pack(fill='both', expand=True)
        UI.button(side, 'Perintah   Ctrl+K', self.palette, 'ghost', height=38).pack(
            fill='x', padx=18, pady=(0, 10))
        self.btn_theme = UI.button(side, 'Ganti Tema', self.quick_theme, 'ghost', height=38)
        self.btn_theme.pack(fill='x', padx=18, pady=(0, 22))

        main = ctk.CTkFrame(self, fg_color='transparent')
        main.grid(row=0, column=1, sticky='nsew', padx=(26, 26), pady=(22, 18))
        main.grid_columnconfigure(0, weight=1)
        main.grid_rowconfigure(1, weight=1)

        head = ctk.CTkFrame(main, fg_color='transparent')
        head.grid(row=0, column=0, sticky='ew', pady=(0, 14))
        titles = ctk.CTkFrame(head, fg_color='transparent')
        titles.pack(side='left')
        self.lbl_title = UI.label(titles, 'Dashboard', 26, True, anchor='w')
        self.lbl_title.pack(anchor='w')
        self.lbl_date = UI.label(titles, '', 12, False, MUTED, anchor='w')
        self.lbl_date.pack(anchor='w')
        UI.button(head, '+ Transaksi Baru', self.new_tx, 'primary', 170, 42).pack(side='right')
        UI.button(head, 'Redo', self.redo, 'ghost', 84, 42).pack(side='right', padx=(0, 8))
        UI.button(head, 'Undo', self.undo, 'ghost', 84, 42).pack(side='right', padx=(0, 8))

        holder = ctk.CTkFrame(main, fg_color='transparent')
        holder.grid(row=1, column=0, sticky='nsew')
        holder.grid_columnconfigure(0, weight=1)
        holder.grid_rowconfigure(0, weight=1)
        self.pages = {}
        for name, cls in (('Dashboard', DashboardPage), ('Kasir', KasirPage),
                          ('Transaksi', TransaksiPage), ('Produk & Stok', ProdukPage),
                          ('Laporan', LaporanPage), ('Pengaturan', PengaturanPage)):
            p = cls(holder, self)
            p.grid(row=0, column=0, sticky='nsew')
            self.pages[name] = p
        self.current = None

    def update_store_label(self):
        self.lbl_store.configure(text=self.settings['store_name'])
        self.lbl_date.configure(text=f"{greeting()}, {self.settings['store_name']}  •  {long_date()}")

    def update_nav(self):
        """Lencana angka di sidebar: produk perlu restok & isi keranjang kasir."""
        try:
            low = fl.stock_table(self.tx, self.prod, int(self.settings['low_stock']))
            n_low = int(low['Status'].isin(['Habis', 'Menipis']).sum()) if not low.empty else 0
            kasir = self.pages.get('Kasir')
            n_cart = sum(i['Volume'] for i in kasir.cart.values()) if kasir else 0
            for name, n in (('Produk & Stok', n_low), ('Kasir', n_cart)):
                self.nav[name].configure(
                    text=f'   {name}' + (f'   ({n})' if n else ''))
        except (tk.TclError, KeyError, AttributeError):
            pass

    def show_day(self, day):
        """Dari grafik dashboard: buka Transaksi untuk tanggal tersebut."""
        self.go('Transaksi')
        self.pages['Transaksi'].set_custom(day, day)

    def go(self, name):
        self.current = name
        self.pages[name].tkraise()
        self.lbl_title.configure(text=name)
        for n, b in self.nav.items():
            on = n == name
            b.configure(fg_color=ACCENT_SOFT if on else 'transparent',
                        text_color=ACCENT if on else MUTED)
        self.pages[name].refresh()
        self.pages[name].on_show()

    def quick_theme(self):
        dark = ctk.get_appearance_mode() == 'Dark'
        self.set_theme('Light' if dark else 'Dark')

    # ---- data & riwayat
    def categories(self):
        cats = set(fl.DEFAULT_CATEGORIES)
        cats.update(self.prod['Kategori'].dropna().tolist())
        cats.update(self.tx['Kategori'].dropna().tolist())
        return sorted(x for x in cats if x)

    def stock_of(self, name):
        hit = self.prod[self.prod['Nama'].str.lower() == name.lower()]
        if hit.empty or pd.isna(hit.iloc[0]['Stok']):
            return None
        sold = self.tx.loc[self.tx['Nama'].str.lower() == name.lower(), 'Volume'].sum()
        return float(hit.iloc[0]['Stok'] - sold)

    def commit(self, label, tx=None, prod=None):
        self.undo_stack.append((self.tx.copy(), self.prod.copy(), label))
        self.undo_stack = self.undo_stack[-50:]
        self.redo_stack.clear()
        if tx is not None:
            self.tx = fl.normalize(tx)
        if prod is not None:
            self.prod = prod.reset_index(drop=True)
        ok = self.persist()
        self.refresh_all()
        if ok:
            self.toast(label, 'ok')

    def persist(self):
        """Simpan ke disk. Gagal (mis. CSV sedang dibuka di Excel) -> beri tahu, jangan crash."""
        try:
            fl.save(self.tx, DATA_FILE)
            fl.save_products(self.prod, DATA_FILE)
            self.save_failed = False
            return True
        except OSError as exc:
            self.save_failed = True
            self.toast(f'GAGAL menyimpan: {exc.strerror or exc}. Tutup file data yang terbuka '
                       '(mis. di Excel) lalu coba lagi.', 'error')
            return False

    def undo(self):
        if not self.undo_stack:
            return self.toast('Tidak ada yang bisa diurungkan', 'info')
        self.redo_stack.append((self.tx.copy(), self.prod.copy(), 'redo'))
        self.tx, self.prod, label = self.undo_stack.pop()
        ok = self.persist()
        self.refresh_all()
        if ok:
            self.toast(f'Diurungkan: {label}', 'info')

    def redo(self):
        if not self.redo_stack:
            return self.toast('Tidak ada yang bisa diulangi', 'info')
        self.undo_stack.append((self.tx.copy(), self.prod.copy(), 'undo'))
        self.tx, self.prod, _ = self.redo_stack.pop()
        ok = self.persist()
        self.refresh_all()
        if ok:
            self.toast('Diulangi', 'info')

    def refresh_all(self):
        """Segarkan halaman yang tampil; halaman lain disegarkan saat dibuka (lebih cepat)."""
        page = self.pages.get(self.current)
        if page is not None:
            page.refresh()
        self.update_nav()

    def daily_backup(self):
        stamp = datetime.now().strftime('data_%Y%m%d')
        try:
            if not any(b.startswith(stamp) for b in fl.list_backups(DATA_FILE)) and not self.tx.empty:
                fl.backup(DATA_FILE)
        except OSError:
            pass

    # ---- aksi umum
    def new_tx(self):
        TxDialog(self)

    def new_product(self):
        ProductDialog(self)

    def palette(self):
        PaletteDialog(self)

    def commands(self):
        go = lambda n: (lambda: self.go(n))                     # noqa: E731
        return [('Transaksi baru', 'Ctrl+N', self.new_tx),
                ('Produk baru', '', self.new_product),
                ('Buka Dashboard', 'Ctrl+1', go('Dashboard')),
                ('Buka Kasir', 'Ctrl+2 / Ctrl+B', go('Kasir')),
                ('Buka Transaksi', 'Ctrl+3', go('Transaksi')),
                ('Buka Produk & Stok', 'Ctrl+4', go('Produk & Stok')),
                ('Buka Laporan', 'Ctrl+5', go('Laporan')),
                ('Buka Pengaturan', 'Ctrl+6', go('Pengaturan')),
                ('Cari transaksi', 'Ctrl+F', self.focus_search),
                ('Ekspor transaksi', 'Ctrl+E', self.export_tx),
                ('Impor transaksi dari CSV/Excel', '', self.import_tx),
                ('Ekspor laporan Excel', '', self.export_report),
                ('Urungkan (Undo)', 'Ctrl+Z', self.undo),
                ('Ulangi (Redo)', 'Ctrl+Y', self.redo),
                ('Ganti tema terang/gelap', '', self.quick_theme),
                ('Backup sekarang', '', self.backup_now),
                ('Pulihkan dari backup', '', self.restore_dialog),
                ('Buka folder data', '', self.open_folder),
                ('Muat data contoh', '', self.load_demo)]

    def focus_search(self):
        self.go('Transaksi')
        self.pages['Transaksi'].search.focus_set()

    def bind_keys(self):
        def key(fn):
            # pintasan diabaikan saat dialog terbuka (cegah dialog dobel / undo tak sengaja)
            return lambda e: None if self._modal_open() else fn(e)

        b = self.bind_all
        b('<Control-n>', key(lambda e: self.new_tx()))
        b('<Control-b>', key(lambda e: self.go('Kasir')))
        b('<Control-k>', key(lambda e: self.palette()))
        b('<Control-f>', key(lambda e: self.focus_search()))
        b('<Control-e>', key(lambda e: self.export_tx()))
        b('<Control-z>', key(self._undo_key))
        b('<Control-y>', key(self._redo_key))
        b('<F5>', key(lambda e: self.refresh_all()))
        if platform.system() == 'Darwin':                  # Cmd di macOS, selain Ctrl
            for k, fn in (('n', self.new_tx), ('k', self.palette), ('b', lambda: self.go('Kasir')),
                          ('e', self.export_tx), ('f', self.focus_search)):
                b(f'<Command-{k}>', key(lambda e, fn=fn: fn()))
            b('<Command-z>', key(self._undo_key))
            b('<Command-y>', key(self._redo_key))
        for i, n in enumerate(PAGE_ORDER, 1):
            b(f'<Control-Key-{i}>', key(lambda e, n=n: self.go(n)))

    def _modal_open(self):
        return any(isinstance(w, Modal) for w in self.winfo_children())

    @staticmethod
    def _in_entry(e):
        return isinstance(e.widget, (tk.Entry, ctk.CTkEntry))

    def _undo_key(self, e):
        if not self._in_entry(e):
            self.undo()

    def _redo_key(self, e):
        if not self._in_entry(e):
            self.redo()

    # ---- impor / ekspor / backup
    def export_tx(self):
        df = self.pages['Transaksi'].view if self.current == 'Transaksi' else self.tx   # halaman aktif selalu terbaru
        if df.empty:
            return self.toast('Tidak ada data untuk diekspor', 'info')
        path = filedialog.asksaveasfilename(
            parent=self, title='Ekspor transaksi', defaultextension='.xlsx',
            initialfile=f'penjualan_{fl.today()}',
            filetypes=[('Excel', '*.xlsx'), ('CSV', '*.csv')])
        if path:
            try:
                out = fl.export(df, path)
                self.toast(f'Diekspor: {os.path.basename(out)}', 'ok')
            except Exception as exc:                          # noqa: BLE001
                self.toast(f'Ekspor gagal: {exc}', 'error')

    def export_report(self):
        path = filedialog.asksaveasfilename(
            parent=self, title='Ekspor laporan', defaultextension='.xlsx',
            initialfile=f'laporan_{fl.today()}', filetypes=[('Excel', '*.xlsx')])
        if path:
            try:
                fl.export_report(path, self.tx, self.prod, int(self.settings['low_stock']))
                self.toast(f'Laporan disimpan: {os.path.basename(path)}', 'ok')
            except Exception as exc:                          # noqa: BLE001
                self.toast(f'Gagal: {exc}', 'error')

    def import_tx(self):
        path = filedialog.askopenfilename(parent=self, title='Impor transaksi',
                                          filetypes=[('CSV / Excel', '*.csv *.xlsx *.xls')])
        if not path:
            return
        try:
            new = fl.import_csv(path)
        except Exception as exc:                              # noqa: BLE001
            return self.toast(f'Impor gagal: {exc}', 'error')
        if new.empty:
            return self.toast('Tidak ada baris valid untuk diimpor', 'info')
        prod = self.prod
        known = set(prod['Nama'].str.lower())
        add = new.drop_duplicates('Nama')
        add = add[~add['Nama'].str.lower().isin(known)]
        if not add.empty:
            prod = pd.concat([prod, pd.DataFrame({
                'Nama': add['Nama'], 'Kategori': add['Kategori'], 'Harga': add['Harga'],
                'Stok': float('nan')})], ignore_index=True)
        skipped = new.attrs.get('dropped', 0)
        self.commit(f'{len(new)} transaksi diimpor' + (f' ({skipped} baris dilewati)' if skipped else ''),
                    tx=pd.concat([self.tx, new], ignore_index=True), prod=prod)

    def backup_now(self):
        self.persist()
        path = fl.backup(DATA_FILE)
        self.toast(f'Backup dibuat ({os.path.basename(path)})' if path else 'Backup gagal', 'ok')

    def restore_dialog(self):
        backups = fl.list_backups(DATA_FILE)
        if not backups:
            return self.toast('Belum ada backup', 'info')
        dlg = Modal(self, 'Pulihkan Backup', 440, 460)
        UI.label(dlg, 'Pulihkan dari Backup', 18, True).pack(anchor='w', padx=24, pady=(20, 2))
        UI.label(dlg, 'Pilih waktu backup. Data saat ini akan diganti (bisa di-Undo).', 12,
                 False, MUTED, wraplength=390, justify='left').pack(anchor='w', padx=24)
        box = ctk.CTkScrollableFrame(dlg, fg_color=CARD, corner_radius=12)
        box.pack(fill='both', expand=True, padx=24, pady=14)

        def pick(name):
            dlg.destroy()
            snap = (self.tx.copy(), self.prod.copy(), 'Pulihkan backup')
            if fl.restore_backup(DATA_FILE, name):
                self.undo_stack.append(snap)
                self.redo_stack.clear()
                self.tx, self.prod = fl.load(DATA_FILE), fl.load_products(DATA_FILE)
                self.refresh_all()
                self.toast('Data dipulihkan dari backup', 'ok')
        for name in backups:
            UI.button(box, fl.backup_label(name), lambda n=name: pick(n), 'ghost', height=36).pack(
                fill='x', pady=3, padx=4)

    def open_folder(self):
        folder = os.path.dirname(os.path.abspath(DATA_FILE))
        try:
            if platform.system() == 'Windows':
                os.startfile(folder)                           # noqa: S606
            elif platform.system() == 'Darwin':
                subprocess.Popen(['open', folder])
            else:
                subprocess.Popen(['xdg-open', folder])
        except Exception:                                      # noqa: BLE001
            self.toast(folder, 'info')

    def load_demo(self):
        if not self.tx.empty:
            dlg = ConfirmDialog(self, 'Ganti dengan data contoh?',
                                'Semua data saat ini akan diganti (bisa di-Undo).', 'Ganti')
            self.wait_window(dlg)
            if not dlg.result:
                return
        tx, prod = fl.demo_data()
        self.commit('Data contoh dimuat', tx=tx, prod=prod)

    def wipe(self):
        dlg = ConfirmDialog(self, 'Hapus semua data?',
                            'Semua transaksi dan produk akan dihapus. Backup otomatis dibuat dan Anda masih bisa Undo.',
                            'Hapus Semua', danger=True)
        self.wait_window(dlg)
        if dlg.result:
            fl.backup(DATA_FILE)
            self.commit('Semua data dihapus', tx=pd.DataFrame(columns=fl.COLUMNS),
                        prod=pd.DataFrame(columns=fl.PRODUCT_COLUMNS))

    # ---- toast
    def toast(self, msg, kind='ok'):
        color = {'ok': GREEN, 'error': RED, 'info': ACCENT}.get(kind, ACCENT)
        if self._toast_job:
            self.after_cancel(self._toast_job)
        if self._toast is not None:
            self._toast.destroy()
        host = self
        t = ctk.CTkFrame(host, corner_radius=12, fg_color=CARD, border_width=2, border_color=color)
        UI.label(t, msg, 13, True).pack(padx=18, pady=11)
        t.place(relx=0.5, rely=1.0, anchor='s', y=-22)
        t.lift()
        self._toast = t
        self._toast_job = self.after(6500 if kind == 'error' else 2800, self._hide_toast)

    def _hide_toast(self):
        if self._toast is not None:
            self._toast.destroy()
            self._toast = None

    def on_close(self, quit_only=False):
        try:
            if self.state() == 'normal':
                self.settings['geometry'] = self.geometry().split('+')[0]
            fl.save_settings(self.settings, DATA_FILE)
        except tk.TclError:
            pass
        if not quit_only:
            self.destroy()


def main():
    App().mainloop()


if __name__ == '__main__':
    main()