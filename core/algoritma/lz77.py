"""LZ77 (varian LZSS) dengan jendela geser 64 KB.

    format: [8 byte panjang asli] lalu grup: 1 byte flag + maksimal 8 item
    flag bit=0 -> literal (1 byte)
    flag bit=1 -> match (offset 2 byte + (panjang-3) 1 byte)
"""
import struct


def _noop(_p):
    pass


JENDELA = 65535
MIN_MATCH = 3
MAX_MATCH = 258
RANTAI = 24          # jumlah kandidat posisi yang dicoba per langkah


def lz77_compress(data, progress=_noop):
    n = len(data)
    out = bytearray(struct.pack(">Q", n))
    kamus = {}
    grup = bytearray()
    flag = 0
    jumlah = 0
    i = 0
    langkah = max(1, n // 100)
    batas = langkah

    while i < n:
        terbaik = 0
        off_terbaik = 0
        if i + MIN_MATCH <= n:
            kunci = (data[i] << 16) | (data[i + 1] << 8) | data[i + 2]
            kandidat = kamus.get(kunci)
            if kandidat:
                batas_len = min(MAX_MATCH, n - i)
                dicoba = 0
                for p in reversed(kandidat):
                    dicoba += 1
                    if dicoba > RANTAI or i - p > JENDELA:
                        break
                    if terbaik and data[p + terbaik] != data[i + terbaik]:
                        continue
                    l = 3
                    while l < batas_len and data[p + l] == data[i + l]:
                        l += 1
                    if l > terbaik:
                        terbaik, off_terbaik = l, i - p
                        if l >= batas_len:
                            break

        if terbaik >= MIN_MATCH:
            flag |= 1 << jumlah
            grup.append(off_terbaik >> 8)
            grup.append(off_terbaik & 255)
            grup.append(terbaik - MIN_MATCH)
            maju = terbaik
        else:
            grup.append(data[i])
            maju = 1

        for k in range(i, i + maju):                     # daftarkan posisi ke kamus
            if k + 3 <= n:
                kk = (data[k] << 16) | (data[k + 1] << 8) | data[k + 2]
                daftar = kamus.get(kk)
                if daftar is None:
                    kamus[kk] = [k]
                else:
                    daftar.append(k)
                    if len(daftar) > RANTAI * 2:
                        del daftar[:-RANTAI]
        i += maju

        jumlah += 1
        if jumlah == 8:
            out.append(flag)
            out.extend(grup)
            grup.clear()
            flag = 0
            jumlah = 0
        if i >= batas:
            progress(min(1.0, i / n))
            batas += langkah

    if jumlah:
        out.append(flag)
        out.extend(grup)
    progress(1.0)
    return bytes(out)


def lz77_decompress(data, progress=_noop):
    n = struct.unpack(">Q", data[:8])[0]
    total = len(data)
    i = 8
    out = bytearray()
    langkah = max(1, total // 100)
    batas = langkah
    while i < total:
        flag = data[i]
        i += 1
        for k in range(8):
            if i >= total:
                break
            if (flag >> k) & 1:
                off = (data[i] << 8) | data[i + 1]
                pj = data[i + 2] + MIN_MATCH
                i += 3
                s = len(out) - off
                if off >= pj:
                    out.extend(out[s:s + pj])
                else:                                     # salinan tumpang-tindih
                    for j in range(pj):
                        out.append(out[s + j])
            else:
                out.append(data[i])
                i += 1
        if i >= batas:
            progress(min(1.0, i / total))
            batas += langkah
    progress(1.0)
    return bytes(out[:n])
