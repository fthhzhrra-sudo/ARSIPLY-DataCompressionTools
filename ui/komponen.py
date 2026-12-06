"""Komponen visual ARSIPLY (semuanya digambar di Canvas tkinter).

Kanvas (persegi membulat), Tombol, Chip (pilihan algoritma), Bar (progress), Ubin (statistik),
Grafik (batang perbandingan) dan Hasil (layar sukses + tombol Download).
"""
import math
import tkinter as tk

from . import tema as T
from .tema import W, WARNA_ALGO


class Kanvas(tk.Canvas):
    def rrect(self, x1, y1, x2, y2, r=18, **kw):
        r = min(r, (x2 - x1) / 2, (y2 - y1) / 2)
        p = [x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
             x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1]
        return self.create_polygon(p, smooth=True, **kw)


class Tombol:
    def __init__(s, app, x, y, w, h, teks, warna, hover, cmd, fg=T.PUTIH, garis=None):
        c = s.c = app.c
        s.app = app
        s.cmd, s.warna, s.hover, s.fg, s.garis = cmd, warna, hover, fg, garis
        s.tag = f"tb{id(s)}"
        s.tm = s.tag + "m"
        c.rrect(x + 1, y + 6, x + w + 1, y + h + 6, h / 2, fill=T.BAYANGAN, outline="", tags=s.tag)
        s.body = c.rrect(x, y, x + w, y + h, h / 2, fill=warna, outline=garis or warna,
                         width=2, tags=(s.tag, s.tm))
        s.txt = c.create_text(x + w / 2, y + h / 2, text=teks, fill=fg,
                              font=(T.FONT, 11, "bold"), tags=(s.tag, s.tm))
        s.h = s.target = s.dy = 0.0
        s.press = False
        s.aktif = True
        c.tag_bind(s.tag, "<Enter>", s._masuk)
        c.tag_bind(s.tag, "<Leave>", s._keluar)
        c.tag_bind(s.tag, "<ButtonPress-1>", lambda e: setattr(s, "press", s.aktif))
        c.tag_bind(s.tag, "<ButtonRelease-1>", s._lepas)
        app.widgets.append(s)

    def set_aktif(s, ya):
        s.aktif = ya
        if not ya:
            s.target = 0

    def hapus(s):
        s.c.delete(s.tag)
        if s in s.app.widgets:
            s.app.widgets.remove(s)
        s.c.config(cursor="")

    def _masuk(s, _e):
        if s.aktif:
            s.target = 1
            s.c.config(cursor="hand2")

    def _keluar(s, _e):
        s.target = 0
        s.press = False
        s.c.config(cursor="")

    def _lepas(s, _e):
        if s.press and s.aktif:
            s.press = False
            s.cmd()

    def update(s):
        s.h += (s.target - s.h) * 0.3
        if abs(s.target - s.h) < 0.01:
            s.h = s.target
        if s.aktif:
            fill = T.lerp(s.warna, s.hover, s.h)
            line, fg = s.garis or fill, s.fg
        else:
            fill = line = "#eadcf0"
            fg = "#bfa9d1"
        s.c.itemconfig(s.body, fill=fill, outline=line)
        s.c.itemconfig(s.txt, fill=fg)
        dy = -3 * s.h + (2 if s.press else 0)
        s.c.move(s.tm, 0, dy - s.dy)
        s.dy = dy


class Chip:
    """Kartu pilihan algoritma."""

    def __init__(s, app, x, y, w, h, algo):
        c = s.c = app.c
        s.app, s.algo, s.warna = app, algo, WARNA_ALGO[algo.id]
        s.tag, s.tm = f"chip{algo.id}", f"chip{algo.id}m"
        c.rrect(x + 2, y + 6, x + w + 2, y + h + 6, 22, fill=T.BAYANGAN, outline="", tags=s.tag)
        s.body = c.rrect(x, y, x + w, y + h, 22, fill=T.PUTIH, outline=T.GARIS_KARTU,
                         width=2, tags=(s.tag, s.tm))
        cx = x + w / 2
        tg = (s.tag, s.tm)
        s.t1 = c.create_text(cx, y + 27, text=algo.nama, font=(T.FONT, 14, "bold"),
                             fill=T.UNGU_TUA, tags=tg)
        s.t2 = c.create_text(cx, y + 48, text="." + algo.ekstensi, font=(T.FONT, 10),
                             fill=T.MUTED, tags=tg)
        s.t3 = c.create_text(cx, y + 79, text=algo.deskripsi, font=(T.FONT, 9),
                             fill=T.MUTED, justify="center", tags=tg)
        s.cek = c.create_text(x + w - 16, y + 17, text="✓", font=(T.FONT, 12, "bold"),
                              fill=T.PUTIH, tags=tg)
        s.sel = s.hov = s.dy = 0.0
        s.hover = False
        c.tag_bind(s.tag, "<Enter>", s._masuk)
        c.tag_bind(s.tag, "<Leave>", s._keluar)
        c.tag_bind(s.tag, "<Button-1>", lambda e: setattr(app, "algo", algo.id))
        app.widgets.append(s)

    def _masuk(s, _e):
        s.hover = True
        s.c.config(cursor="hand2")

    def _keluar(s, _e):
        s.hover = False
        s.c.config(cursor="")

    def update(s):
        tsel = 1.0 if s.app.algo == s.algo.id else 0.0
        s.sel += (tsel - s.sel) * 0.25
        s.hov += ((1.0 if s.hover else 0.0) - s.hov) * 0.3
        fill = T.lerp(T.lerp(T.PUTIH, "#fff1f9", s.hov), s.warna, s.sel)
        s.c.itemconfig(s.body, fill=fill, outline=T.lerp(T.GARIS_KARTU, s.warna, max(s.sel, s.hov * .6)))
        s.c.itemconfig(s.t1, fill=T.lerp(T.UNGU_TUA, T.PUTIH, s.sel))
        s.c.itemconfig(s.t2, fill=T.lerp(T.MUTED, T.PUTIH, s.sel))
        s.c.itemconfig(s.t3, fill=T.lerp(T.MUTED, T.PUTIH, s.sel))
        s.c.itemconfig(s.cek, state="normal" if s.sel > .5 else "hidden")
        dy = -5 * s.sel - 2 * s.hov
        s.c.move(s.tm, 0, dy - s.dy)
        s.dy = dy


class Bar:
    def __init__(s, app, x, y, w, h=16):
        c = s.c = app.c
        s.x0, s.x1, s.y, s.h = x + h / 2, x + w - h / 2, y, h
        c.create_line(s.x0, y, s.x1, y, width=h, capstyle="round", fill=T.TRACK)
        s.isi = c.create_line(s.x0, y, s.x0 + 1, y, width=h, capstyle="round",
                              fill=T.PINK, state="hidden")
        s.kilau = c.create_text(s.x0, y - 1, text="✦", font=(T.FONT, 14), fill=T.PUTIH,
                                state="hidden")
        s.pct = c.create_text(x + w + 22, y, text="0%", anchor="w",
                              font=(T.FONT, 12, "bold"), fill=T.UNGU_TUA)
        s.val = s.target = 0.0
        s.app = app
        app.widgets.append(s)

    def reset(s):
        s.val = s.target = 0.0

    def update(s):
        s.val += (s.target - s.val) * 0.15
        if abs(s.target - s.val) < 0.002:
            s.val = s.target
        if s.val < 0.004:
            s.c.itemconfig(s.isi, state="hidden")
            s.c.itemconfig(s.kilau, state="hidden")
        else:
            xe = s.x0 + 1 + (s.x1 - s.x0 - 1) * s.val
            s.c.coords(s.isi, s.x0, s.y, xe, s.y)
            warna = T.lerp(T.PINK, T.UNGU, (math.sin(s.app.t * 2.5) + 1) / 2)
            s.c.itemconfig(s.isi, fill=warna, state="normal")
            s.c.coords(s.kilau, xe, s.y - 1 + math.sin(s.app.t * 9) * 1.5)
            s.c.itemconfig(s.kilau, state="normal", font=(T.FONT, 12 + int(abs(math.sin(s.app.t * 6)) * 5)))
        s.c.itemconfig(s.pct, text=f"{s.val * 100:.0f}%")


class Ubin:
    """Kartu statistik dengan angka yang menghitung naik."""

    def __init__(s, app, x, y, w, h, warna, label):
        c = s.c = app.c
        c.rrect(x, y, x + w, y + h, 22, fill=warna, outline="")
        s.lbl = c.create_text(x + 18, y + 20, text=label, anchor="w", font=(T.FONT, 9, "bold"),
                              fill=T.MUTED)
        s.nilai = c.create_text(x + 18, y + 55, text="—", anchor="w", font=(T.FONT, 19, "bold"),
                                fill=T.UNGU_TUA)
        s.sub = c.create_text(x + 18, y + 84, text="", anchor="w", font=(T.FONT, 9),
                              fill=T.PINK_TUA)
        s.cur = s.tgt = 0.0
        s.fmt = None
        app.widgets.append(s)

    def set(s, label, target, fmt, sub=""):
        s.c.itemconfig(s.lbl, text=label)
        s.c.itemconfig(s.sub, text=sub)
        s.tgt, s.fmt, s.cur = float(target), fmt, 0.0

    def update(s):
        if s.fmt is None:
            return
        s.cur += (s.tgt - s.cur) * 0.14
        if abs(s.tgt - s.cur) <= max(0.0005, abs(s.tgt) * 0.001):
            s.cur = s.tgt
        s.c.itemconfig(s.nilai, text=s.fmt(s.cur))


class Grafik:
    X0, BW, TINGGI = 170, 560, 36

    def __init__(s, app, x, y):
        s.c, s.x, s.y = app.c, x, y
        s.kosong = s.c.create_text(490, y + 62, justify="center", font=(T.FONT, 11),
                                   fill=T.MUTED,
                                   text="✿  Belum ada hasil  ✿\nPilih sumber lalu tekan Kompres atau Bandingkan Semua")
        s.baris = []
        app.widgets.append(s)

    def set_rows(s, rows):
        c = s.c
        c.delete("grafik")
        c.itemconfigure(s.kosong, state="hidden")
        mx = max(r[1] for r in rows) or 1
        s.baris = []
        for i, row in enumerate(rows):
            label, nilai, warna, teks = row[:4]
            lencana = row[4] if len(row) > 4 else ""
            cy = s.y + i * s.TINGGI + s.TINGGI / 2
            c.create_text(s.x, cy - (6 if lencana else 0), text=label, anchor="w",
                          font=(T.FONT, 10, "bold"), fill=T.UNGU_TUA, tags="grafik")
            if lencana:
                c.create_text(s.x, cy + 9, text=lencana, anchor="w", font=(T.FONT, 8, "bold"),
                              fill=T.PINK_TUA, tags="grafik")
            c.create_line(s.X0 + 7, cy, s.X0 + s.BW - 7, cy, width=14, capstyle="round",
                          fill=T.TRACK, tags="grafik")
            bar = c.create_line(s.X0 + 7, cy, s.X0 + 8, cy, width=14, capstyle="round",
                                fill=warna, tags="grafik")
            c.create_text(s.X0 + s.BW + 14, cy, text=teks, anchor="w", font=(T.FONT, 10),
                          fill=T.MUTED, tags="grafik")
            s.baris.append([bar, cy, nilai / mx, 0.0])

    def update(s):
        for r in s.baris:
            r[3] += (r[2] - r[3]) * 0.12
            s.c.coords(r[0], s.X0 + 7, r[1], s.X0 + 7 + max(1.0, (s.BW - 14) * r[3]), r[1])


class Hasil:
    """Layar sukses: file berhasil dikompres/didekompres + tombol Download."""

    def __init__(s, app, judul, nama, rinci, catatan):
        c = s.c = app.c
        s.app = app
        vt = c.canvasy(0)
        vh = max(c.winfo_height(), 420)
        cw, ch = 540, 340
        x, y = (W - cw) / 2, vt + (vh - ch) / 2
        s.cx, s.cy = W / 2, y + 76
        cx = s.cx
        g = ("ov", "ovk")
        s.rect = c.create_rectangle(0, vt, W, vt + vh, fill="#8f72cc", stipple="gray12",
                                    outline="", tags="ov")
        c.tag_bind(s.rect, "<Button-1>", lambda e: None)
        c.rrect(x + 4, y + 10, x + cw + 4, y + ch + 10, 34, fill="#d9bfe8", outline="", tags=g)
        c.rrect(x, y, x + cw, y + ch, 34, fill=T.KARTU, outline=T.PINK, width=3, tags=g)
        s.cincin = c.create_oval(cx - 46, s.cy - 46, cx + 46, s.cy + 46, outline=T.PINK_TUA,
                                 width=3, tags=g)
        c.create_oval(cx - 38, s.cy - 38, cx + 38, s.cy + 38, fill=T.PINK, outline="", tags=g)
        c.create_text(cx, s.cy - 1, text="✓", fill=T.PUTIH, font=(T.FONT, 34, "bold"), tags=g)
        s.judul = c.create_text(cx, y + 152, text=judul, font=(T.FONT, 20, "bold"),
                                fill=T.UNGU_TUA2, tags=g)
        c.create_text(cx, y + 190, text=T.potong(nama, 46), font=(T.FONT, 12, "bold"),
                      fill=T.UNGU_TUA, tags=g)
        s.rinci = c.create_text(cx, y + 215, text=rinci, font=(T.FONT, 10), fill=T.MUTED, tags=g)
        s.b_unduh = Tombol(app, cx - 165, y + 242, 215, 48, "⇩  Download", T.PINK, T.PINK_TUA, app.unduh)
        s.b_tutup = Tombol(app, cx + 61, y + 242, 104, 48, "Tutup", T.PUTIH, "#f3e9ff",
                           app.tutup_hasil, fg=T.UNGU_TUA2, garis=T.UNGU)
        s.catatan = c.create_text(cx, y + 312, text=catatan, font=(T.FONT, 9), fill=T.MUTED, tags=g)
        for b in (s.b_unduh, s.b_tutup):
            c.addtag_withtag("ovk", b.tag)
        c.move("ovk", 0, -40)
        s.off = -40.0
        app.widgets.append(s)

    def tersimpan(s, path):
        s.c.itemconfig(s.judul, text="Tersimpan di laptopmu!")
        s.c.itemconfig(s.rinci, text=T.potong(path, 62))
        s.c.itemconfig(s.catatan, text="Klik Buka Lokasi kalau mau melihat filenya ♡")
        s.c.itemconfig(s.b_unduh.txt, text="Buka Lokasi")
        s.b_unduh.cmd = s.app.buka_lokasi

    def hapus(s):
        s.c.delete("ov")
        s.b_unduh.hapus()
        s.b_tutup.hapus()
        if s in s.app.widgets:
            s.app.widgets.remove(s)

    def update(s):
        o = s.off * 0.78
        if abs(o) < 0.3:
            o = 0.0
        s.c.move("ovk", 0, o - s.off)
        s.off = o
        r = 46 + 3 * math.sin(s.app.t * 4)
        s.c.coords(s.cincin, s.cx - r, s.cy + o - r, s.cx + r, s.cy + o + r)
