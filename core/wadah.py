"""Wadah arsip ARSIPLY: format berkas (.rle / .huff / .kres), pengemasan file/folder, dan operasi.

Susunan berkas arsip:
    "KRES" | versi(1) | id algoritma(1) | jenis(0: file, 1: folder) | panjang nama(2)
    | nama asli (utf-8) | ukuran data mentah(8) | CRC32 data mentah(4) | muatan terkompresi

Aturan pemakaian:
  * satu FILE   -> satu arsip
  * satu FOLDER -> satu arsip berisi seluruh file & subfolder di dalamnya (seperti WinRAR/7-Zip)
  * BANYAK file/folder dipilih -> tiap item menjadi arsip sendiri-sendiri (kompres_banyak)
"""
import os
import struct
import time
import zlib

from .algoritma import BY_ID, DAFTAR

MAGIC = b"KRES"
VERSI = 1
FILE, FOLDER = 0, 1
_HEAD = struct.Struct(">4sBBBH")
_TAIL = struct.Struct(">QI")
_ENTRI = struct.Struct(">BHQ")       # blok folder: jenis(1) | panjang nama(2) | ukuran(8)


class ArsipError(Exception):
    pass


def _tak_ada(_p):
    pass


def _crc32(data):
    return zlib.crc32(data) & 0xFFFFFFFF


def _rasio(asli, hasil):
    """Rasio kompresi (%) = (1 - hasil / asli) x 100."""
    return (1 - hasil / asli) * 100 if asli else 0.0


# ------------------------------------------------------------------ bantu path
def daftar_sumber(sumber):
    """Terima satu path atau banyak path -> list path absolut tanpa duplikat."""
    if isinstance(sumber, (str, os.PathLike)):
        sumber = [sumber]
    hasil = []
    for p in sumber:
        p = os.path.abspath(os.fspath(p))
        if p not in hasil:
            hasil.append(p)
    if not hasil:
        raise ArsipError("Tidak ada file atau folder yang dipilih.")
    return hasil


def nama_item(path):
    return os.path.basename(path.rstrip("/\\")) or "folder"


def ukuran_sumber(sumber):
    """(total byte, jumlah file) dari satu atau banyak file/folder."""
    total = jumlah = 0
    for path in daftar_sumber(sumber):
        if os.path.isfile(path):
            semua = [path]
        else:
            semua = [os.path.join(akar, f) for akar, _, fs in os.walk(path) for f in fs]
        for f in semua:
            try:
                total += os.path.getsize(f)
                jumlah += 1
            except OSError:
                pass
    return total, jumlah


def _nama_bebas(nama, dipakai):
    """Beri akhiran (2), (3), ... bila `nama` sudah ada di himpunan `dipakai`."""
    if nama not in dipakai:
        return nama
    akar, ext = os.path.splitext(nama)
    k = 2
    while f"{akar} ({k}){ext}" in dipakai:
        k += 1
    return f"{akar} ({k}){ext}"


def unik(path):
    """Pilih nama yang belum dipakai: 'x (dipulihkan).ext', 'x (dipulihkan 2).ext', ..."""
    if not os.path.exists(path):
        return path
    akar, ext = os.path.splitext(path)
    k = 1
    while True:
        calon = f"{akar} (dipulihkan{'' if k == 1 else ' ' + str(k)}){ext}"
        if not os.path.exists(calon):
            return calon
        k += 1


def _bagian_aman(rel):
    bagian = [b for b in rel.replace("\\", "/").split("/") if b not in ("", ".")]
    if not bagian or any(b == ".." or ":" in b for b in bagian):
        raise ArsipError(f"Jalur tidak aman di dalam arsip: {rel!r}")
    return bagian


# ------------------------------------------------------------------ pengemasan
def _kemas(path, progress=_tak_ada):
    """(jenis, nama, data mentah) untuk SATU file atau folder."""
    path = os.path.abspath(os.fspath(path))
    if os.path.isfile(path):
        with open(path, "rb") as f:
            return FILE, nama_item(path), f.read()

    entri = []
    for akar, dirs, files in os.walk(path):
        dirs.sort()
        rel = os.path.relpath(akar, path).replace(os.sep, "/")
        rel = "" if rel == "." else rel
        if rel and not dirs and not files:
            entri.append((1, rel, b""))                      # folder kosong
        for f in sorted(files):
            with open(os.path.join(akar, f), "rb") as fh:
                entri.append((0, f"{rel}/{f}" if rel else f, fh.read()))
    out = bytearray(struct.pack(">I", len(entri)))
    for k, (jenis, rel, isi) in enumerate(entri):
        rb = rel.encode("utf-8")
        out += _ENTRI.pack(jenis, len(rb), len(isi)) + rb + isi
        progress((k + 1) / len(entri))
    return FOLDER, nama_item(path), bytes(out)


def _buka_folder(mentah, tujuan, progress):
    """Tulis isi blok folder ke `tujuan`. Mengembalikan total byte file yang ditulis."""
    akar = os.path.abspath(tujuan)
    (jumlah,) = struct.unpack_from(">I", mentah, 0)
    pos, total = 4, 0
    for k in range(jumlah):
        j, ln, ukuran = _ENTRI.unpack_from(mentah, pos)
        pos += _ENTRI.size
        rel = mentah[pos:pos + ln].decode("utf-8")
        pos += ln
        isi = mentah[pos:pos + ukuran]
        pos += ukuran
        lokasi = os.path.abspath(os.path.join(akar, *_bagian_aman(rel)))
        if os.path.commonpath([akar, lokasi]) != akar:
            raise ArsipError("Jalur tidak aman di dalam arsip.")
        if j == 1:
            os.makedirs(lokasi, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(lokasi), exist_ok=True)
            with open(lokasi, "wb") as f:
                f.write(isi)
            total += len(isi)
        progress(0.88 + 0.12 * (k + 1) / jumlah)
    return total


# ------------------------------------------------------------------ format arsip
def _bangun(algo_id, jenis, nama, mentah, progress):
    muatan = BY_ID[algo_id].kompres(mentah, progress)
    nb = nama.encode("utf-8")[:60000]
    kepala = _HEAD.pack(MAGIC, VERSI, algo_id, jenis, len(nb)) + nb
    return kepala + _TAIL.pack(len(mentah), _crc32(mentah)) + muatan


def _parse(data):
    """(id algoritma, jenis, nama, ukuran mentah, crc, offset muatan)."""
    if len(data) < _HEAD.size:
        raise ArsipError("Berkas terlalu kecil, bukan arsip ARSIPLY.")
    magic, _versi, aid, jenis, ln = _HEAD.unpack_from(data, 0)
    if magic != MAGIC or aid not in BY_ID or jenis not in (FILE, FOLDER):
        raise ArsipError("Bukan berkas arsip ARSIPLY yang valid.")
    akhir = _HEAD.size + ln
    if len(data) < akhir + _TAIL.size:
        raise ArsipError("Header arsip rusak.")
    nama = data[_HEAD.size:akhir].decode("utf-8", "replace")
    mentah, crc = _TAIL.unpack_from(data, akhir)
    return aid, jenis, nama, mentah, crc, akhir + _TAIL.size


def baca_info(path):
    """Info singkat arsip (hanya header), atau None bila bukan arsip ARSIPLY."""
    try:
        with open(path, "rb") as f:
            kepala = f.read(_HEAD.size + 65535 + _TAIL.size)
        aid, jenis, nama, mentah, _, _ = _parse(kepala)
    except (OSError, ArsipError, struct.error):
        return None
    return dict(algo=BY_ID[aid].nama, jenis=jenis, nama=nama, mentah=mentah,
                ukuran_arsip=os.path.getsize(path))


# ------------------------------------------------------------------ operasi
def kompres(sumber, tujuan, algo_id, progress=_tak_ada):
    """Kompres SATU file atau folder menjadi satu berkas arsip `tujuan`."""
    t0 = time.perf_counter()
    asli, _ = ukuran_sumber(sumber)
    jenis, nama, mentah = _kemas(sumber, lambda p: progress(p * 0.1))
    data = _bangun(algo_id, jenis, nama, mentah, lambda p: progress(0.1 + p * 0.9))
    waktu = time.perf_counter() - t0
    with open(tujuan, "wb") as f:
        f.write(data)
    return dict(asli=asli, hasil=len(data), rasio=_rasio(asli, len(data)),
                waktu=waktu, algo=BY_ID[algo_id].nama, tujuan=tujuan)


def kompres_banyak(daftar, folder_tujuan, algo_id, progress=_tak_ada):
    """Kompres tiap file/folder di `daftar` menjadi arsip sendiri-sendiri di `folder_tujuan`.

    Satu item  -> `tujuan` = berkas arsipnya.
    Banyak item -> `tujuan` = folder_tujuan dan `isi_folder` = True (salin isinya).
    """
    t0 = time.perf_counter()
    daftar = daftar_sumber(daftar)
    n = len(daftar)
    os.makedirs(folder_tujuan, exist_ok=True)
    ext = BY_ID[algo_id].ekstensi
    dipakai, berkas = set(), []
    for k, path in enumerate(daftar):
        nama = _nama_bebas(f"{nama_item(path)}.{ext}", dipakai)
        dipakai.add(nama)
        berkas.append(kompres(path, os.path.join(folder_tujuan, nama), algo_id,
                              lambda p, k=k: progress((k + p) / n)))
    asli = sum(b["asli"] for b in berkas)
    hasil = sum(b["hasil"] for b in berkas)
    return dict(asli=asli, hasil=hasil, rasio=_rasio(asli, hasil),
                waktu=time.perf_counter() - t0, algo=BY_ID[algo_id].nama,
                tujuan=berkas[0]["tujuan"] if n == 1 else folder_tujuan,
                isi_folder=n > 1, jumlah=n, berkas=berkas)


def bandingkan(sumber, progress=_tak_ada):
    """Jalankan semua algoritma di memori (tanpa menulis berkas) untuk dibandingkan.

    Bila `sumber` banyak, tiap item dikompres sendiri lalu hasilnya dijumlahkan per algoritma.
    """
    daftar = daftar_sumber(sumber)
    n, m = len(daftar), len(DAFTAR)
    asli, _ = ukuran_sumber(daftar)
    total = {a.id: [0, 0.0] for a in DAFTAR}                 # id -> [byte hasil, detik]
    for i, path in enumerate(daftar):
        jenis, nama, mentah = _kemas(path)
        for k, a in enumerate(DAFTAR):
            t0 = time.perf_counter()
            data = _bangun(a.id, jenis, nama, mentah,
                           lambda p, i=i, k=k: progress((i + (k + p) / m) / n))
            total[a.id][0] += len(data)
            total[a.id][1] += time.perf_counter() - t0
    baris = [dict(algo=a.nama, hasil=total[a.id][0], rasio=_rasio(asli, total[a.id][0]),
                  waktu=total[a.id][1]) for a in DAFTAR]
    return dict(asli=asli, baris=baris, jumlah=n)


def dekompres(arsip, folder_tujuan, progress=_tak_ada):
    """Pulihkan SATU arsip ke `folder_tujuan` (CRC diverifikasi sebelum menulis apa pun)."""
    t0 = time.perf_counter()
    with open(arsip, "rb") as f:
        data = f.read()
    aid, jenis, nama, n_mentah, crc, off = _parse(data)
    progress(0.05)
    mentah = BY_ID[aid].dekompres(data[off:], lambda p: progress(0.05 + p * 0.8))
    if len(mentah) != n_mentah or _crc32(mentah) != crc:
        raise ArsipError("Data arsip rusak: ukuran/CRC tidak cocok, hasil tidak ditulis.")
    progress(0.88)

    os.makedirs(folder_tujuan, exist_ok=True)
    tujuan = unik(os.path.join(folder_tujuan, _bagian_aman(nama)[-1]))
    if jenis == FILE:
        with open(tujuan, "wb") as f:
            f.write(mentah)
        total = len(mentah)
    else:
        os.makedirs(tujuan)
        total = _buka_folder(mentah, tujuan, progress)
    progress(1.0)
    return dict(asli=total, hasil=len(data), rasio=_rasio(total, len(data)),
                waktu=time.perf_counter() - t0, algo=BY_ID[aid].nama, tujuan=tujuan)


def dekompres_banyak(daftar_arsip, folder_tujuan, progress=_tak_ada):
    """Pulihkan tiap arsip di `daftar_arsip` sendiri-sendiri ke `folder_tujuan`."""
    t0 = time.perf_counter()
    daftar = daftar_sumber(daftar_arsip)
    n = len(daftar)
    item = [dekompres(a, folder_tujuan, lambda p, k=k: progress((k + p) / n))
            for k, a in enumerate(daftar)]
    asli = sum(h["asli"] for h in item)
    ukuran_arsip = sum(h["hasil"] for h in item)
    algo = {h["algo"] for h in item}
    return dict(asli=asli, hasil=ukuran_arsip, rasio=_rasio(asli, ukuran_arsip),
                waktu=time.perf_counter() - t0,
                algo=algo.pop() if len(algo) == 1 else "Campuran",
                tujuan=item[0]["tujuan"] if n == 1 else folder_tujuan,
                isi_folder=n > 1, jumlah=n, berkas=item)
