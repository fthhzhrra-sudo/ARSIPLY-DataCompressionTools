"""Palet warna soft pink & ungu, konstanta tampilan, serta fungsi bantu."""

FONT = "Segoe UI"

# ukuran jendela & teks
W, H = 980, 800
HINT_AWAL = "Kompres: Pilih File / Folder   •   Dekompres: Pilih Arsip"

# dekorasi animasi
KARAKTER = ["✿", "❀", "♡", "✦", "✧", "❁", "•", "♡"]
WARNA_PARTIKEL = ["#ffb3d9", "#d9b8ff", "#ffffff", "#ff9ccc", "#c7b2ff", "#ffc9e6"]
WARNA_KONFETI = ["#ff8fc7", "#b39bff", "#ff6fb5", "#d9b8ff", "#ffffff", "#f7a6d4"]
WARNA_ALGO = {1: "#ff9ccd", 2: "#b9a2ff", 3: "#ee86d6"}

# palet

UNGU_TUA = "#6b4a9e"
MUTED = "#a184bd"
PINK = "#ff8fc7"
PINK_TUA = "#f26cb2"
UNGU = "#b39bff"
UNGU_TUA2 = "#9677f0"
PUTIH = "#ffffff"
KARTU = "#fffafd"
GARIS_KARTU = "#fbd0e7"
BAYANGAN = "#e8cdf0"
ABU = "#d8c6e6"
TRACK = "#f4e6f4"


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def lerp(a, b, t):
    t = max(0.0, min(1.0, t))
    ra, rb = hex_rgb(a), hex_rgb(b)
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * t) for x, y in zip(ra, rb))


def fmt_bytes(n):
    n = float(n)
    for satuan in ("B", "KB", "MB", "GB"):
        if abs(n) < 1024 or satuan == "GB":
            return f"{n:.0f} {satuan}" if satuan == "B" else f"{n:.2f} {satuan}"
        n /= 1024


def fmt_waktu(s):
    return f"{s * 1000:.0f} ms" if s < 1 else f"{s:.2f} s"


def fmt_persen(v):
    return f"{v:.1f}%"


def potong(teks, n):
    return teks if len(teks) <= n else teks[: n - 1] + "…"


def potong_tengah(teks, n):
    """Potong di tengah supaya ujung nama (ekstensi) tetap terlihat."""
    if len(teks) <= n:
        return teks
    kiri = (n - 1) * 2 // 3
    kanan = n - 1 - kiri
    return teks[:kiri] + "…" + teks[len(teks) - kanan:]
