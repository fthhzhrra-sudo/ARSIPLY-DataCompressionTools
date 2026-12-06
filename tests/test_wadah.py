"""Uji arsip: 1 file = 1 arsip, 1 folder = 1 arsip, banyak item = tiap item arsip sendiri."""
import os
import random
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from core import wadah                                  # noqa: E402
from core.algoritma import DAFTAR                       # noqa: E402


def tulis(path, isi):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(isi)


def baca(path):
    with open(path, "rb") as f:
        return f.read()


def acak(n, seed=1):
    return bytes(random.Random(seed).randrange(256) for _ in range(n))


class TesFileDanFolder(unittest.TestCase):
    def test_folder_jadi_satu_arsip_dan_pulih(self):
        with tempfile.TemporaryDirectory() as tmp:
            sumber = os.path.join(tmp, "data")
            os.makedirs(os.path.join(sumber, "sub", "kosong"))
            tulis(os.path.join(sumber, "a.txt"), b"abc" * 1000)
            tulis(os.path.join(sumber, "sub", "b.bin"), acak(3000))
            tulis(os.path.join(sumber, "kosong.txt"), b"")              # file kosong
            tulis(os.path.join(sumber, "nama unik é ü.txt"), b"unicode")
            for a in DAFTAR:
                arsip = os.path.join(tmp, "x." + a.ekstensi)
                info = wadah.kompres(sumber, arsip, a.id)
                self.assertEqual(wadah.baca_info(arsip)["algo"], a.nama)
                hasil = wadah.dekompres(arsip, os.path.join(tmp, "out_" + a.ekstensi))
                for rel in ("a.txt", os.path.join("sub", "b.bin"), "kosong.txt", "nama unik é ü.txt"):
                    self.assertEqual(baca(os.path.join(sumber, rel)),
                                     baca(os.path.join(hasil["tujuan"], rel)))
                self.assertTrue(os.path.isdir(os.path.join(hasil["tujuan"], "sub", "kosong")))
                self.assertEqual(info["asli"], hasil["asli"])

    def test_file_rusak_ditolak(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "f.txt")
            tulis(p, b"hello hello hello hello")
            arsip = os.path.join(tmp, "f.kres")
            wadah.kompres(p, arsip, 3)
            b = bytearray(baca(arsip))
            off = wadah._parse(bytes(b))[5]
            b[off + 9] ^= 0x55                      # rusak sebuah byte literal
            tulis(arsip, bytes(b))
            with self.assertRaises(Exception):
                wadah.dekompres(arsip, os.path.join(tmp, "o"))

    def test_bukan_arsip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "biasa.txt")
            tulis(p, b"bukan arsip")
            self.assertIsNone(wadah.baca_info(p))


class TesBanyakItem(unittest.TestCase):
    def siapkan(self, tmp):
        f1 = os.path.join(tmp, "satu", "laporan.txt")
        f2 = os.path.join(tmp, "dua", "laporan.txt")          # nama sama, folder asal beda
        d1 = os.path.join(tmp, "folderku")
        tulis(f1, b"isi satu " * 200)
        tulis(f2, b"isi dua " * 300)
        tulis(os.path.join(d1, "a.txt"), b"A" * 500)
        tulis(os.path.join(d1, "x", "b.bin"), acak(900, 3))
        return f1, f2, d1

    def test_tiap_item_arsip_sendiri(self):
        with tempfile.TemporaryDirectory() as tmp:
            f1, f2, d1 = self.siapkan(tmp)
            for a in DAFTAR:
                e = a.ekstensi
                keluar = os.path.join(tmp, "arsip_" + e)
                h = wadah.kompres_banyak([f1, f2, d1], keluar, a.id)
                self.assertEqual((h["jumlah"], h["isi_folder"]), (3, True))
                self.assertEqual(sorted(os.listdir(keluar)), sorted(
                    [f"laporan.txt.{e}", f"laporan.txt (2).{e}", f"folderku.{e}"]))
                self.assertEqual(h["hasil"], sum(b["hasil"] for b in h["berkas"]))

    def test_dekompres_banyak(self):
        with tempfile.TemporaryDirectory() as tmp:
            f1, f2, d1 = self.siapkan(tmp)
            keluar = os.path.join(tmp, "arsip")
            wadah.kompres_banyak([f1, f2, d1], keluar, 3)
            arsips = [os.path.join(keluar, x) for x in sorted(os.listdir(keluar))]
            pulih = os.path.join(tmp, "pulih")
            h = wadah.dekompres_banyak(arsips, pulih)
            self.assertEqual(h["jumlah"], 3)
            self.assertEqual(sorted(os.listdir(pulih)),
                             ["folderku", "laporan (dipulihkan).txt", "laporan.txt"])
            self.assertEqual(baca(os.path.join(pulih, "folderku", "x", "b.bin")), acak(900, 3))

    def test_satu_item_tujuan_adalah_berkasnya(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = os.path.join(tmp, "solo.txt")
            tulis(f, b"solo" * 100)
            h = wadah.kompres_banyak([f], os.path.join(tmp, "k"), 1)
            self.assertFalse(h["isi_folder"])
            self.assertEqual(os.path.basename(h["tujuan"]), "solo.txt.rle")

    def test_bandingkan_sama_dengan_total_arsip_terpisah(self):
        with tempfile.TemporaryDirectory() as tmp:
            f1, f2, d1 = self.siapkan(tmp)
            h = wadah.bandingkan([f1, f2, d1])
            self.assertEqual(h["jumlah"], 3)
            for baris, a in zip(h["baris"], DAFTAR):
                total = wadah.kompres_banyak([f1, f2, d1], os.path.join(tmp, "k" + a.ekstensi), a.id)
                self.assertEqual(baris["hasil"], total["hasil"])

    def test_sumber_kosong_ditolak(self):
        with self.assertRaises(wadah.ArsipError):
            wadah.ukuran_sumber([])


if __name__ == "__main__":
    unittest.main()
