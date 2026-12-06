"""Huffman dengan kode kanonik.

    format: [8 byte panjang asli][256 byte panjang kode tiap simbol][bit data]
"""
import heapq
import struct
from collections import Counter


def _noop(_p):
    pass


def _panjang_kode(freq):
    simbol = [s for s in range(256) if freq[s]]
    panjang = [0] * 256
    if not simbol:
        return panjang
    if len(simbol) == 1:
        panjang[simbol[0]] = 1
        return panjang
    heap = [(freq[s], s, s) for s in simbol]          # (frekuensi, pemutus seri, simpul)
    heapq.heapify(heap)
    urut = 256
    while len(heap) > 1:
        f1, _, a = heapq.heappop(heap)
        f2, _, b = heapq.heappop(heap)
        heapq.heappush(heap, (f1 + f2, urut, (a, b)))
        urut += 1
    tumpukan = [(heap[0][2], 0)]
    while tumpukan:
        simpul, d = tumpukan.pop()
        if isinstance(simpul, tuple):
            tumpukan.append((simpul[0], d + 1))
            tumpukan.append((simpul[1], d + 1))
        else:
            panjang[simpul] = d
    return panjang


def _kode_kanonik(panjang):
    kode = {}
    nilai = 0
    sebelumnya = 0
    for l, s in sorted((l, s) for s, l in enumerate(panjang) if l):
        nilai <<= (l - sebelumnya)
        sebelumnya = l
        kode[s] = format(nilai, "0%db" % l)
        nilai += 1
    return kode


def huffman_compress(data, progress=_noop):
    n = len(data)
    freq = [0] * 256
    for b, jumlah in Counter(data).items():
        freq[b] = jumlah
    panjang = _panjang_kode(freq)
    kode = _kode_kanonik(panjang)
    tabel = [kode.get(i, "") for i in range(256)]
    out = bytearray(struct.pack(">Q", n))
    out.extend(bytes(panjang))
    sisa = ""
    BLOK = 1 << 16
    for mulai in range(0, n, BLOK):
        bits = sisa + "".join(map(tabel.__getitem__, data[mulai:mulai + BLOK]))
        potong = len(bits) // 8 * 8
        if potong:
            out.extend(int(bits[:potong], 2).to_bytes(potong // 8, "big"))
        sisa = bits[potong:]
        progress(min(1.0, (mulai + BLOK) / n))
    if sisa:
        sisa += "0" * (8 - len(sisa))
        out.append(int(sisa, 2))
    progress(1.0)
    return bytes(out)


def huffman_decompress(data, progress=_noop):
    n = struct.unpack(">Q", data[:8])[0]
    if n == 0:
        return b""
    panjang = list(data[8:264])
    muatan = data[264:]
    dekode = {k: s for s, k in _kode_kanonik(panjang).items()}
    BITS = [format(i, "08b") for i in range(256)]
    get = dekode.get
    out = bytearray()
    cur = ""
    BLOK = 1 << 15
    total = len(muatan)
    for mulai in range(0, total, BLOK):
        for ch in "".join(map(BITS.__getitem__, muatan[mulai:mulai + BLOK])):
            cur += ch
            s = get(cur)
            if s is not None:
                out.append(s)
                cur = ""
        progress(min(1.0, (mulai + BLOK) / total))
        if len(out) >= n:
            break
    del out[n:]
    progress(1.0)
    return bytes(out)
