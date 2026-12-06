"""Daftar algoritma kompresi buatan sendiri: RLE, Huffman (kanonik) dan LZ77 (LZSS).

Satu algoritma = satu berkas di folder ini (rle.py, huffman.py, lz77.py), masing-masing berisi
fungsi `*_compress(data, progress)` dan `*_decompress(data, progress)`.
Untuk menambah algoritma baru: buat berkas baru, lalu daftarkan di `DAFTAR` di bawah.
"""
from collections import namedtuple

from .huffman import huffman_compress, huffman_decompress
from .lz77 import lz77_compress, lz77_decompress
from .rle import rle_compress, rle_decompress

Algo = namedtuple("Algo", "id nama ekstensi kompres dekompres deskripsi")

DAFTAR = [
    Algo(1, "RLE", "rle", rle_compress, rle_decompress,
         "Sederhana & cepat\ncocok data berulang"),
    Algo(2, "Huffman", "huff", huffman_compress, huffman_decompress,
         "Kode bit pendek\nuntuk byte sering"),
    Algo(3, "LZ77", "kres", lz77_compress, lz77_decompress,
         "Cari pola berulang\nrasio terbaik"),
]
BY_ID = {a.id: a for a in DAFTAR}
