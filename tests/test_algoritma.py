"""Uji bolak-balik (kompres -> dekompres) untuk tiap algoritma."""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from core.algoritma import DAFTAR                       # noqa: E402


def contoh():
    acak = random.Random(7)
    yield b""
    yield b"A"
    yield b"A" * 400
    yield bytes(range(256)) * 3
    yield bytes(acak.randrange(256) for _ in range(5000))
    yield b"halo dunia, kompresi itu menyenangkan! " * 400
    yield bytes(acak.choice(b"aaaabbc") for _ in range(20000))
    yield b"\x00" * 1000 + b"\xff" * 300 + b"xyz" * 100


class TesAlgoritma(unittest.TestCase):
    def test_bolak_balik(self):
        for algo in DAFTAR:
            for data in contoh():
                with self.subTest(algo=algo.nama, n=len(data)):
                    self.assertEqual(algo.dekompres(algo.kompres(data)), data)

    def test_registri(self):
        self.assertEqual([a.nama for a in DAFTAR], ["RLE", "Huffman", "LZ77"])
        self.assertEqual(len({a.ekstensi for a in DAFTAR}), len(DAFTAR))

    def test_data_berulang_mengecil(self):
        data = b"a" * 5000
        for algo in DAFTAR:
            with self.subTest(algo=algo.nama):
                self.assertLess(len(algo.kompres(data)), len(data))


if __name__ == "__main__":
    unittest.main()
