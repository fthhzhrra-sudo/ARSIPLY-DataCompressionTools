"""RLE (Run-Length Encoding) gaya PackBits.

Semua fungsi bekerja pada `bytes` dan menerima callback `progress(0.0..1.0)`.

    byte kontrol c:  0..127   -> salin (c+1) byte literal berikutnya
                     128..255 -> ulangi 1 byte berikutnya sebanyak (c-126) kali
"""


def _noop(_p):
    pass


def rle_compress(data, progress=_noop):
    n = len(data)
    out = bytearray()
    lit = bytearray()

    def flush():
        for j in range(0, len(lit), 128):
            blok = lit[j:j + 128]
            out.append(len(blok) - 1)
            out.extend(blok)
        lit.clear()

    i = 0
    langkah = max(1, n // 100)
    batas = langkah
    while i < n:
        b = data[i]
        j = i + 1
        while j < n and data[j] == b and j - i < 129:
            j += 1
        if j - i >= 3:
            flush()
            out.append(128 + (j - i) - 2)
            out.append(b)
        else:
            lit.extend(data[i:j])
        i = j
        if i >= batas:
            progress(i / n)
            batas += langkah
    flush()
    progress(1.0)
    return bytes(out)


def rle_decompress(data, progress=_noop):
    out = bytearray()
    n = len(data)
    i = 0
    langkah = max(1, n // 100)
    batas = langkah
    while i < n:
        c = data[i]
        i += 1
        if c < 128:
            out.extend(data[i:i + c + 1])
            i += c + 1
        else:
            out.extend(bytes((data[i],)) * (c - 126))
            i += 1
        if i >= batas:
            progress(i / n)
            batas += langkah
    progress(1.0)
    return bytes(out)
