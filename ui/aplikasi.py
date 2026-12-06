"""Antarmuka grafis ARSIPLY (tkinter, tanpa library tambahan).

Seluruh tampilan digambar di satu Canvas: gradasi pink-ungu, partikel melayang,
judul bergelombang, tombol/kartu membulat, progress bar dan grafik ber-animasi.
Komponen visualnya ada di `ui/komponen.py`.
"""
import math
import os
import queue
import random
import shutil
import subprocess
import sys
import tempfile
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import font as tkfont

from core import wadah
from core.algoritma import DAFTAR, BY_ID
from . import tema as T
from .komponen import Bar, Chip, Grafik, Hasil, Kanvas, Tombol, Ubin
from .tema import (H, HINT_AWAL, KARAKTER, W, WARNA_ALGO, WARNA_KONFETI,
                   WARNA_PARTIKEL)


class Aplikasi:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("ARSIPLY ✿ Aplikasi Kompresi Berkas")
        tinggi = min(H, max(420, self.root.winfo_screenheight() - 110))
        self.root.geometry(f"{W + 17}x{tinggi}+{max(0, (self.root.winfo_screenwidth() - W) // 2)}+0")
        self.root.resizable(False, True)
        self.root.minsize(W + 17, 420)
        bar = tk.Scrollbar(self.root, orient="vertical")
        bar.pack(side="right", fill="y")
        self.c = Kanvas(self.root, width=W, height=tinggi, highlightthickness=0, bd=0,
                        scrollregion=(0, 0, W, H),
                        yscrollcommand=bar.set)
        self.c.pack(side="left", fill="both", expand=True)
        bar.config(command=self.c.yview)
        self.root.bind_all("<MouseWheel>", lambda e: not self.modal and self.c.yview_scroll(int(-e.delta / 120) or (-1 if e.delta > 0 else 1), "units"))
        self.root.bind_all("<Button-4>", lambda e: not self.modal and self.c.yview_scroll(-1, "units"))
        self.root.bind_all("<Button-5>", lambda e: not self.modal and self.c.yview_scroll(1, "units"))
        self.root.bind_all("<Prior>", lambda e: self.c.yview_scroll(-5, "units"))
        self.root.bind_all("<Next>", lambda e: self.c.yview_scroll(5, "units"))

        self.modal = False
        self.t = 0.0
        self.q = queue.Queue()
        self.widgets = []
        self.sumber = []                # file/folder yang dipilih pengguna
        self.info_arsip = None
        self.algo = 3
        self.sibuk = False
        self.progress_target = 0.0
        self.hasil = None
        self.overlay = None
        self.modal = False
        self.tersimpan = None
        self.buka_isi = False
        self.tmp_dirs = []
        self.konf = []

        self._gradien()
        self._ambient()
        self._judul()
        self._susun()
        self._refresh()
        self._tick()
        self.root.protocol("WM_DELETE_WINDOW", self._tutup_app)

    # --------------------------------------------------------- dekorasi
    def _gradien(self):
        img = tk.PhotoImage(width=W, height=H)
        a, b, d = "#ffdcee", "#f1e0ff", "#d9d4ff"
        for y in range(H):
            p = y / (H - 1)
            col = T.lerp(a, b, p / .5) if p < .5 else T.lerp(b, d, (p - .5) / .5)
            img.put(col, to=(0, y, W, y + 1))
        self.c.create_image(0, 0, image=img, anchor="nw")
        self.bg = img

    def _ambient(self):
        c = self.c
        self.gelembung = []
        for _ in range(9):
            r = random.randint(10, 38)
            x, y = random.uniform(0, W), random.uniform(0, H)
            it = c.create_oval(x - r, y - r, x + r, y + r, outline="#fff4fb", width=2)
            self.gelembung.append([it, x, y, r, random.uniform(.15, .45), random.uniform(0, 6.28)])
        self.partikel = []
        for _ in range(36):
            x, y = random.uniform(0, W), random.uniform(0, H)
            ch, col = random.choice(KARAKTER), random.choice(WARNA_PARTIKEL)
            it = c.create_text(x, y, text=ch, fill=col, font=(T.FONT, random.randint(9, 24)))
            self.partikel.append([it, x, y, random.uniform(.25, .9), random.uniform(0, 6.28),
                                  random.uniform(8, 28), ch in "✦✧", col])

    def _judul(self):
        c = self.c
        f = tkfont.Font(family=T.FONT, size=30, weight="bold")
        teks = "ARSIPLY"
        lebar = [f.measure(ch) for ch in teks]
        x = W / 2 - sum(lebar) / 2
        self.huruf = []
        for ch, w in zip(teks, lebar):
            it = c.create_text(x + w / 2, 58, text=ch, font=f, fill=T.PINK)
            self.huruf.append((it, x + w / 2))
            x += w
        sisi = sum(lebar) / 2 + 38
        self.deko = [c.create_text(W / 2 - sisi, 58, text="✿", font=(T.FONT, 26), fill=T.PINK),
                     c.create_text(W / 2 + sisi, 58, text="❀", font=(T.FONT, 26), fill=T.UNGU)]
        c.create_text(W / 2, 111, font=(T.FONT, 10), fill=T.MUTED,
                      text="Kompres & dekompres berkas dengan  RLE  ✦  Huffman  ✦  LZ77  —  algoritma buatan sendiri")

    def _tombol_silang(self, cx, cy):
        """Tombol ✕ di ujung kotak file: melepas pilihan supaya bisa memilih file/folder baru."""
        c = self.c
        self.sil_bg = c.create_oval(cx - 10, cy - 10, cx + 10, cy + 10, fill="#ffe3f1",
                                    outline=T.GARIS_KARTU, width=2, tags="silang")
        self.sil_x = c.create_text(cx, cy - 1, text="✕", font=(T.FONT, 10, "bold"),
                                   fill=T.UNGU_TUA2, tags="silang")

        def masuk(_e):
            c.itemconfig(self.sil_bg, fill=T.PINK, outline=T.PINK_TUA)
            c.itemconfig(self.sil_x, fill=T.PUTIH)
            c.config(cursor="hand2")

        def keluar(_e):
            c.itemconfig(self.sil_bg, fill="#ffe3f1", outline=T.GARIS_KARTU)
            c.itemconfig(self.sil_x, fill=T.UNGU_TUA2)
            c.config(cursor="")

        c.tag_bind("silang", "<Enter>", masuk)
        c.tag_bind("silang", "<Leave>", keluar)
        c.tag_bind("silang", "<ButtonRelease-1>", lambda e: self.lepas_sumber())
        c.itemconfigure("silang", state="hidden")

    def lepas_sumber(self):
        """Klik ✕: kosongkan semua pilihan file/folder (hasil di kartu ③ tetap ada)."""
        if self.sibuk or self.modal:
            return
        self.sumber = []
        self.info_arsip = None
        self.c.itemconfig(self.t_nama, text="Belum ada yang dipilih")
        self.c.itemconfig(self.t_rinci, text=HINT_AWAL)
        self.status("Pilihan dilepas ♡  Pilih file atau folder baru ya")
        self._refresh()

    def _kartu(self, x, y, w, h, judul):
        c = self.c
        c.rrect(x + 3, y + 8, x + w + 3, y + h + 8, 28, fill=T.BAYANGAN, outline="")
        c.rrect(x, y, x + w, y + h, 28, fill=T.KARTU, outline=T.GARIS_KARTU, width=2)
        c.create_text(x + 24, y + 24, text=judul, anchor="w", font=(T.FONT, 12, "bold"),
                      fill=T.UNGU_TUA2)

    def _susun(self):
        c = self.c
        # kartu 1: sumber
        self._kartu(30, 125, 450, 165, "①  Pilih Sumber")
        Tombol(self, 48, 168, 130, 36, "Pilih File", T.PINK, T.PINK_TUA, self.pilih_file)
        Tombol(self, 190, 168, 130, 36, "Pilih Folder", T.UNGU, T.UNGU_TUA2, self.pilih_folder)
        Tombol(self, 332, 168, 130, 36, "Pilih Arsip", T.PUTIH, "#f3e9ff", self.pilih_arsip,
               fg=T.UNGU_TUA2, garis=T.UNGU)
        c.rrect(48, 226, 462, 276, 18, fill="#fff0f8", outline="#fbd0e7", width=2)
        self.t_nama = c.create_text(66, 241, anchor="w", text="Belum ada yang dipilih",
                                    font=(T.FONT, 11, "bold"), fill=T.UNGU_TUA)
        self.t_rinci = c.create_text(66, 262, anchor="w", font=(T.FONT, 9), fill=T.MUTED,
                                     text=HINT_AWAL)
        self._tombol_silang(446, 251)
        # kartu 2: algoritma
        self._kartu(500, 125, 450, 165, "②  Pilih Algoritma")
        for i, a in enumerate(DAFTAR):
            Chip(self, 518 + i * 142, 172, 132, 106, a)
        # aksi
        self.b_kompres = Tombol(self, 170, 312, 200, 46, "✦  Kompres", T.PINK, T.PINK_TUA, self.aksi_kompres)
        self.b_dekompres = Tombol(self, 390, 312, 200, 46, "✧  Dekompres", T.UNGU, T.UNGU_TUA2, self.aksi_dekompres)
        self.b_banding = Tombol(self, 610, 312, 200, 46, "❀  Bandingkan Semua", T.PUTIH, "#f3e9ff",
                                self.aksi_bandingkan, fg=T.UNGU_TUA2, garis=T.UNGU)
        # status + progress
        self.t_status = c.create_text(60, 380, anchor="w", font=(T.FONT, 11), fill=T.UNGU_TUA,
                                      text="Siap! ✿  Pilih satu atau banyak file/folder dulu ya")
        self.tautan = c.create_text(920, 380, anchor="e", font=(T.FONT, 10, "underline"),
                                    fill=T.UNGU_TUA2, text="⇩ Download hasil", state="hidden")
        c.tag_bind(self.tautan, "<Button-1>", self._klik_tautan)
        c.tag_bind(self.tautan, "<Enter>", lambda e: c.config(cursor="hand2"))
        c.tag_bind(self.tautan, "<Leave>", lambda e: c.config(cursor=""))
        self.bar = Bar(self, 60, 408, 800)
        # hasil
        self._kartu(30, 436, 920, 322, "③  Hasil & Perbandingan")
        self.t_file = c.create_text(296, 460, anchor="w", font=(T.FONT, 10, "bold"),
                                    fill=T.MUTED, text="")
        self.t_verdik = c.create_text(926, 460, anchor="e", font=(T.FONT, 10, "bold"),
                                      fill=T.PINK_TUA, text="")
        warna = ["#ffeaf5", "#f3ebff", "#ffe8f3", "#efe9ff"]
        labels = ["Ukuran Asli", "Ukuran Hasil", "Rasio Kompresi", "Waktu Kompresi"]
        self.ubin = [Ubin(self, 50 + i * 225, 474, 205, 104, warna[i], labels[i]) for i in range(4)]
        self.grafik = Grafik(self, 50, 596)
        c.create_text(W / 2, H - 20, text="© 2026 ARSIPLY   •   By: Fatihah Zahrani",
                      font=(T.FONT, 9), fill=T.MUTED)
    # --------------------------------------------------------- animasi
    def _tick(self):
        self.t += 0.033
        t = self.t
        self._poll()
        if self.sibuk:
            self.bar.target = self.progress_target
        for p in self.partikel:
            p[2] -= p[3]
            if p[2] < -30:
                p[1], p[2] = random.uniform(0, W), H + 30
            self.c.coords(p[0], p[1] + math.sin(t * .8 + p[4]) * p[5], p[2])
            if p[6]:
                self.c.itemconfig(p[0], fill=T.lerp(p[7], "#ffffff", (math.sin(t * 2.2 + p[4]) + 1) / 2))
        for g in self.gelembung:
            g[2] -= g[4]
            if g[2] < -60:
                g[1], g[2] = random.uniform(0, W), H + 60
            x = g[1] + math.sin(t * .5 + g[5]) * 14
            self.c.coords(g[0], x - g[3], g[2] - g[3], x + g[3], g[2] + g[3])
        for i, (it, x) in enumerate(self.huruf):
            self.c.coords(it, x, 58 + math.sin(t * 3 - i * .45) * 5)
            self.c.itemconfig(it, fill=T.lerp(T.PINK, T.UNGU_TUA2, (math.sin(t * 1.5 - i * .4) + 1) / 2))
        self.c.coords(self.deko[0], self.c.coords(self.deko[0])[0], 58 + math.sin(t * 2) * 6)
        self.c.coords(self.deko[1], self.c.coords(self.deko[1])[0], 58 - math.sin(t * 2) * 6)
        for w in list(self.widgets):
            w.update()
        for k in self.konf[:]:
            k[4] += 0.32
            k[2] += k[3]
            k[1] += k[4]
            k[5] -= 1
            self.c.coords(k[0], k[2], k[1])
            if k[5] <= 0 or k[1] > H + 20:
                self.c.delete(k[0])
                self.konf.remove(k)
        self.root.after(33, self._tick)

    def konfeti(self, x=W / 2, y=335, n=38):
        for _ in range(n):
            it = self.c.create_text(x, y, text=random.choice("✿❀♡✦✧❁"),
                                    fill=random.choice(WARNA_KONFETI),
                                    font=(T.FONT, random.randint(12, 24)))
            self.konf.append([it, y, x, random.uniform(-6, 6), random.uniform(-9, -3),
                              random.randint(40, 90)])

    # --------------------------------------------------------- status & tombol
    def status(self, teks):
        self.c.itemconfig(self.t_status, text=teks)

    def _refresh(self):
        ada = bool(self.sumber) and not self.sibuk
        self.c.itemconfigure("silang", state="normal" if ada else "hidden")
        if not ada:
            self.c.config(cursor="")
        self.b_kompres.set_aktif(ada)
        self.b_banding.set_aktif(ada)
        self.b_dekompres.set_aktif(bool(self.info_arsip) and not self.sibuk)

    # --------------------------------------------------------- pilih sumber
    def pilih_file(self):
        """Pilih satu atau BANYAK file sekaligus (Ctrl/Shift + klik). Tiap file jadi arsip sendiri."""
        if self.sibuk:
            return
        hasil = filedialog.askopenfilenames(
            title="Pilih satu atau banyak file (atau arsip untuk didekompres)",
            filetypes=[("Semua berkas", "*.*"), ("Arsip ARSIPLY", "*.kres *.huff *.rle")])
        if isinstance(hasil, str):                       # beberapa versi Tk mengembalikan string
            hasil = self.root.tk.splitlist(hasil)
        if hasil:
            self._set_sumber(hasil)

    def pilih_arsip(self):
        """Pilih arsip .kres / .huff / .rle (satu atau banyak) untuk DIDEKOMPRES."""
        if self.sibuk:
            return
        hasil = filedialog.askopenfilenames(
            title="Pilih arsip .kres / .huff / .rle untuk didekompres",
            filetypes=[("Arsip ARSIPLY", "*.kres *.huff *.rle"), ("Semua berkas", "*.*")])
        if isinstance(hasil, str):
            hasil = self.root.tk.splitlist(hasil)
        if not hasil:
            return
        self._set_sumber(hasil)
        if not self.info_arsip:
            self.status("Hmm, itu bukan arsip ARSIPLY ✧  Pilih berkas .kres / .huff / .rle hasil kompres")

    def pilih_folder(self):
        """Pilih satu folder: seluruh isinya (termasuk subfolder) dikompres jadi SATU arsip."""
        if self.sibuk:
            return
        p = filedialog.askdirectory(title="Pilih folder")
        if p:
            self._set_sumber([p])

    def _set_sumber(self, daftar):
        """Ganti pilihan lama dengan pilihan baru (tidak menumpuk)."""
        self.sumber = []
        for p in daftar:
            p = os.path.normpath(p)
            if p not in self.sumber:
                self.sumber.append(p)
        # mode dekompres hanya bila SEMUA yang dipilih adalah arsip ARSIPLY yang valid
        infos = [wadah.baca_info(p) if os.path.isfile(p) else None for p in self.sumber]
        self.info_arsip = infos if all(infos) else None
        self._tampilkan_sumber()
        n = len(self.sumber)
        if n > 1:
            self.status(f"{n} item dipilih ♡  Tiap item akan jadi arsip sendiri-sendiri" if not self.info_arsip
                        else f"{n} arsip dipilih ♡  Tiap arsip akan dipulihkan sendiri-sendiri")
        else:
            self.status("Sumber dipilih ♡  Tentukan algoritma lalu tekan tombol aksi")
        self._refresh()

    def _tampilkan_sumber(self):
        daftar = self.sumber
        n_file = sum(os.path.isfile(p) for p in daftar)
        n_folder = len(daftar) - n_file
        if self.info_arsip and len(daftar) == 1:
            i = self.info_arsip[0]
            rinci = (f"Arsip {i['algo']}  •  berisi “{T.potong(i['nama'], 24)}”  •  "
                     f"asli {T.fmt_bytes(i['mentah'])}")
        elif self.info_arsip:
            asli = sum(i["mentah"] for i in self.info_arsip)
            rinci = f"{len(daftar)} arsip  •  asli {T.fmt_bytes(asli)}  •  siap didekompres ✧"
        else:
            total, jml = wadah.ukuran_sumber(daftar)
            if len(daftar) == 1 and n_file:
                rinci = f"File  •  {T.fmt_bytes(total)}  •  siap dikompres ✿"
            elif len(daftar) == 1:
                rinci = f"Folder  •  {jml} file  •  {T.fmt_bytes(total)}  •  jadi 1 arsip ✿"
            else:
                bagian = ([f"{n_file} file"] if n_file else []) + ([f"{n_folder} folder"] if n_folder else [])
                rinci = f"{' + '.join(bagian)}  •  {jml} berkas  •  {T.fmt_bytes(total)}"
        nama = ", ".join(os.path.basename(p.rstrip("\\/")) or p for p in daftar[:2])
        if len(daftar) > 2:
            nama += f", +{len(daftar) - 2} lainnya"
        self.c.itemconfig(self.t_nama, text=T.potong_tengah(nama, 40))
        self.c.itemconfig(self.t_rinci, text=T.potong(rinci, 60))

    # --------------------------------------------------------- aksi
    def aksi_kompres(self):
        if not self.sumber or self.sibuk:
            return
        a = BY_ID[self.algo]
        sumber = list(self.sumber)
        folder = self._tmp_baru()
        banyak = len(sumber) > 1
        self._mulai(f"Mengompres {len(sumber)} item satu per satu dengan {a.nama} ✧ …" if banyak
                    else f"Mengompres dengan {a.nama} ✧ mohon tunggu…",
                    lambda cb: wadah.kompres_banyak(sumber, folder, a.id, cb), "kompres")

    def aksi_dekompres(self):
        if self.sibuk or not self.info_arsip:
            return
        arsip = list(self.sumber)
        d = os.path.join(self._tmp_baru(), "pulih")
        self._mulai("Mengembalikan berkas ke bentuk asli ✧ …",
                    lambda cb: wadah.dekompres_banyak(arsip, d, cb), "dekompres")

    def aksi_bandingkan(self):
        if not self.sumber or self.sibuk:
            return
        sumber = list(self.sumber)
        self._mulai("Membandingkan RLE, Huffman & LZ77 ✧ …",
                    lambda cb: wadah.bandingkan(sumber, cb), "banding")

    def _set_prog(self, p):
        self.progress_target = min(1.0, max(0.0, p))

    def _mulai(self, pesan, fungsi, jenis):
        nama = (wadah.nama_item(self.sumber[0]) if len(self.sumber) == 1
                else f"{len(self.sumber)} item") if self.sumber else ""
        self.c.itemconfig(self.t_file, text=f"✿  {T.potong(nama, 34)}" if nama else "")
        self.sibuk = True
        self.progress_target = 0.0
        self.bar.reset()
        self.status(pesan)
        self.c.itemconfig(self.tautan, state="hidden")
        self.tutup_hasil()
        self.hasil = None
        self.tersimpan = None
        self.c.itemconfig(self.t_verdik, text="")
        self._refresh()

        def kerja():
            try:
                hasil = fungsi(self._set_prog)
            except Exception as e:                      # noqa: BLE001
                self.q.put(("galat", jenis, e))
            else:
                self.q.put(("ok", jenis, hasil))

        threading.Thread(target=kerja, daemon=True).start()

    def _poll(self):
        try:
            while True:
                kind, jenis, data = self.q.get_nowait()
                self.sibuk = False
                self._refresh()
                if kind == "galat":
                    self.bar.target = 0.0
                    self.status("Oops, ada masalah ✧ coba lagi ya")
                    messagebox.showerror("Terjadi kesalahan", str(data))
                else:
                    self.bar.target = 1.0
                    self._tampilkan(jenis, data)
        except queue.Empty:
            pass

    def _tampilkan(self, jenis, h):
        U, G = self.ubin, self.grafik
        if jenis == "banding":
            terbaik = min(h["baris"], key=lambda b: b["hasil"])
            tercepat = min(h["baris"], key=lambda b: b["waktu"])
            asli = h["asli"]
            hemat = terbaik["rasio"] > 0
            U[0].set("Ukuran Asli", asli, T.fmt_bytes)
            U[1].set(f"Ukuran Terkecil ({terbaik['algo']})", terbaik["hasil"], T.fmt_bytes,
                     "★ paling hemat ruang" if hemat else "tidak ada yang menghemat")
            U[2].set(f"Rasio Terbaik ({terbaik['algo']})", terbaik["rasio"], T.fmt_persen,
                     self._ket_rasio(terbaik["rasio"]))
            U[3].set(f"Waktu ({terbaik['algo']})", terbaik["waktu"], T.fmt_waktu,
                     f"✧ tercepat: {tercepat['algo']} ({T.fmt_waktu(tercepat['waktu'])})")
            if hemat:
                verdik = f"★ Terbaik: {terbaik['algo']}   •   ✧ Tercepat: {tercepat['algo']}"
            else:
                verdik = "Data sudah padat — semua algoritma tidak menghemat ruang"
            self.c.itemconfig(self.t_verdik, text=verdik)
            rows = [("Ukuran asli", asli, T.ABU, T.fmt_bytes(asli))]
            for b in h["baris"]:
                warna = self._warna_algo(b["algo"])
                menang_hemat = hemat and b is terbaik
                menang_cepat = b is tercepat
                ringkas = menang_hemat and menang_cepat      # dua penanda: pakai kata pendek
                lencana = []
                if menang_hemat:
                    lencana.append("★ hemat" if ringkas else "★ terhemat")
                if menang_cepat:
                    lencana.append("✧ cepat" if ringkas else "✧ tercepat")
                rows.append((b["algo"], b["hasil"], warna,
                             f"{T.fmt_bytes(b['hasil'])}  •  {b['rasio']:.1f}%  •  {T.fmt_waktu(b['waktu'])}",
                             "  ".join(lencana)))
            G.set_rows(rows)
            if hemat:
                self.status(f"Perbandingan selesai ♡  Terbaik: {terbaik['algo']} ({terbaik['rasio']:.1f}% hemat)  •  Tercepat: {tercepat['algo']}")
            else:
                self.status("Perbandingan selesai ♡  Data sudah padat, tidak ada algoritma yang menghemat ruang")
        else:
            dekomp = jenis == "dekompres"
            self.c.itemconfig(self.t_verdik, text="")
            U[0].set("Ukuran Asli (pulih)" if dekomp else "Ukuran Asli", h["asli"], T.fmt_bytes)
            U[1].set("Ukuran Arsip" if dekomp else "Ukuran Hasil", h["hasil"], T.fmt_bytes, f"algoritma {h['algo']}")
            U[2].set("Rasio Kompresi", h["rasio"], T.fmt_persen, self._ket_rasio(h["rasio"]))
            U[3].set("Waktu Dekompresi" if dekomp else "Waktu Kompresi", h["waktu"], T.fmt_waktu)
            G.set_rows([("Ukuran asli", h["asli"], T.ABU, T.fmt_bytes(h["asli"])),
                        (f"Arsip {h['algo']}" if dekomp else f"Hasil {h['algo']}", h["hasil"],
                         self._warna_algo(h["algo"]),
                         f"{T.fmt_bytes(h['hasil'])}  •  {h['rasio']:.1f}%")])
            self.hasil = dict(jenis=jenis, info=h)
            self.c.itemconfig(self.tautan, text="⇩ Download hasil", state="normal")
            self.status("Selesai! ♡  Klik Download untuk menyimpan hasilnya ke laptop")
            self.tampil_hasil()
            return
        self.konfeti()

    @staticmethod
    def _warna_algo(nama):
        for a in DAFTAR:
            if a.nama == nama:
                return WARNA_ALGO[a.id]
        return T.UNGU                                   # mis. "Campuran"

    @staticmethod
    def _ket_rasio(r):
        return "hemat ruang ✧" if r >= 0 else "membesar (data sudah padat)"

    def _tmp_baru(self):
        self._bersih_tmp()
        d = tempfile.mkdtemp(prefix="arsiply_")
        self.tmp_dirs.append(d)
        return d

    def _bersih_tmp(self):
        for d in self.tmp_dirs:
            shutil.rmtree(d, ignore_errors=True)
        self.tmp_dirs = []

    def _tutup_app(self):
        self._bersih_tmp()
        self.root.destroy()

    # --------------------------------------------------------- layar sukses & download
    def tampil_hasil(self):
        if not self.hasil or self.overlay:
            return
        h = self.hasil["info"]
        dekomp = self.hasil["jenis"] == "dekompres"
        jumlah = h.get("jumlah", 1)
        if dekomp:
            judul = "Berhasil didekompres!"
            rinci = (f"{T.fmt_bytes(h['hasil'])}  →  {T.fmt_bytes(h['asli'])}"
                     f"   •   pulih 100% (CRC cocok)")
        else:
            judul = "Berhasil dikompres!"
            rinci = (f"{T.fmt_bytes(h['asli'])}  →  {T.fmt_bytes(h['hasil'])}"
                     f"   •   {'hemat' if h['rasio'] >= 0 else 'selisih'} {abs(h['rasio']):.1f}%")
        self.modal = True
        if h.get("isi_folder"):
            nama = f"{jumlah} arsip dipulihkan" if dekomp else f"{jumlah} arsip terpisah (1 per item)"
            catatan = "Klik Download lalu pilih folder tujuan — semuanya disimpan di sana"
        else:
            nama = os.path.basename(h["tujuan"])
            catatan = "Klik Download untuk memilih lokasi penyimpanan di laptopmu"
        self.overlay = Hasil(self, judul, nama, rinci, catatan)
        if self.tersimpan:
            self.overlay.tersimpan(self.tersimpan)
        self.konfeti(W / 2, self.c.canvasy(0) + max(self.c.winfo_height(), 420) / 2 - 40)

    def tutup_hasil(self):
        if self.overlay:
            self.overlay.hapus()
            self.overlay = None
        self.modal = False

    def _klik_tautan(self, _e=None):
        if self.tersimpan:
            self.buka_lokasi()
        else:
            self.tampil_hasil()

    def unduh(self):
        if not self.hasil:
            return
        h = self.hasil["info"]
        src = h["tujuan"]
        isi_folder = h.get("isi_folder", False)
        nama = os.path.basename(src)
        try:
            if self.hasil["jenis"] == "kompres" and not isi_folder:
                ext = os.path.splitext(nama)[1]
                dest = filedialog.asksaveasfilename(
                    parent=self.root, title="Simpan arsip ke laptop", initialfile=nama,
                    defaultextension=ext, filetypes=[("Arsip ARSIPLY", "*" + ext)])
                if not dest:
                    return
                shutil.copy2(src, dest)
                self.buka_isi = False
            else:
                d = filedialog.askdirectory(parent=self.root, title="Pilih folder penyimpanan di laptop")
                if not d:
                    return
                # banyak arsip: salin seluruh isi folder hasil (struktur dipertahankan); satu: salin langsung
                asal = [os.path.join(src, x) for x in sorted(os.listdir(src))] if isi_folder else [src]
                for item in asal:
                    tujuan = wadah.unik(os.path.join(d, os.path.basename(item)))
                    if os.path.isdir(item):
                        shutil.copytree(item, tujuan)
                    else:
                        shutil.copy2(item, tujuan)
                dest = d if isi_folder else tujuan
                self.buka_isi = isi_folder
        except OSError as e:
            messagebox.showerror("Gagal menyimpan", str(e), parent=self.root)
            return
        self.tersimpan = os.path.normpath(dest)
        if self.overlay:
            self.overlay.tersimpan(self.tersimpan)
        self.c.itemconfig(self.tautan, text="Buka lokasi ↗", state="normal")
        self.status(f"Tersimpan! ♡  {T.potong(self.tersimpan, 80)}")
        self.konfeti(W / 2, self.c.canvasy(0) + max(self.c.winfo_height(), 420) / 2 - 40, 26)

    def buka_lokasi(self, _e=None):
        p = self.tersimpan
        if not p or not os.path.exists(p):
            return
        try:
            if self.buka_isi:                            # banyak arsip: buka foldernya langsung
                if sys.platform.startswith("win"):
                    subprocess.Popen(["explorer", p])
                elif sys.platform == "darwin":
                    subprocess.Popen(["open", p])
                else:
                    subprocess.Popen(["xdg-open", p])
            elif sys.platform.startswith("win"):
                subprocess.Popen(["explorer", "/select,", p])
            elif sys.platform == "darwin":
                subprocess.Popen(["open", "-R", p])
            else:
                subprocess.Popen(["xdg-open", os.path.dirname(p)])
        except Exception:                                # noqa: BLE001
            pass


def jalankan():
    Aplikasi().root.mainloop()
