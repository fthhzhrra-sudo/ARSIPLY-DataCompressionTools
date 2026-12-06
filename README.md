# ✿ ARSIPLY — Aplikasi Kompresi Berkas (Python)

By: Fatihah Zahrani

Aplikasi mini ala WinRAR / 7-Zip dengan **algoritma kompresi buatan sendiri**
(tanpa zlib/gzip/zipfile untuk kompresinya). Bekerja pada file asli di Windows
(juga Linux/macOS) dengan tampilan GUI soft pink & ungu.

## Fitur
- Kompres 1 file → 1 arsip `.rle` / `.huff` / `.kres`
- Pilih **banyak file sekaligus** → tiap file jadi arsip sendiri-sendiri
- Dekompres kembali jadi file asli 100% (diverifikasi dengan CRC32)
- Pilih algoritma: **RLE**, **Huffman**, **LZ77**
- Perbandingan: Ukuran Asli, Ukuran Hasil, Rasio Kompresi (%), Waktu Kompresi
- Tombol **Bandingkan Semua**: jalankan ketiga algoritma sekaligus + grafik batang, lengkap dengan penanda **★ terhemat** dan **✧ tercepat**
- Kompres **folder** (seluruh isi & subfolder, termasuk folder kosong) → **1 arsip**, seperti WinRAR / 7-Zip
- Layar sukses **"Berhasil dikompres / didekompres!"** + tombol **Download** yang
  membuka dialog simpan di laptop; setelah tersimpan ada tombol **Buka Lokasi**
- Mode **GUI** dengan animasi (judul bergelombang, partikel melayang, progress
  bar berkilau, angka menghitung naik, konfeti saat selesai)

## Cara menjalankan
Butuh **Python 3.8+** (tkinter sudah termasuk di installer Python Windows).
(di Linux bila muncul *No module named tkinter*: `sudo apt install python3-tk`).

    python main.py          (atau klik dua kali jalankan.bat)

## Cara pakai
**Mengompres**
1. Klik **Pilih File** (boleh banyak file sekaligus: Ctrl/Shift + klik) atau **Pilih Folder**.
   Satu folder → satu arsip. Banyak file → tiap file jadi arsip sendiri; saat **Download**
   cukup pilih satu folder tujuan dan semua arsipnya tersimpan di sana.
   Pilihan baru selalu menggantikan pilihan sebelumnya.
2. Pilih algoritma (RLE / Huffman / LZ77).
3. Klik **Kompres** → muncul layar *Berhasil dikompres!* → klik **Download**,
   pilih lokasi di laptop → tersimpan (klik **Buka Lokasi** bila ingin melihatnya).

**Mengembalikan (dekompres)**
1. Klik **Pilih Arsip** lalu pilih berkas `.rle` / `.huff` / `.kres` hasil ARSIPLY (boleh banyak sekaligus).
   Arsip itu berupa *file*, jadi tidak muncul di dialog **Pilih Folder** — selalu pakai **Pilih Arsip**
   (atau **Pilih File**) untuk mendekompres, termasuk arsip hasil kompres sebuah folder.
2. Klik **Dekompres** → layar *Berhasil didekompres!* → **Download** → pilih folder tujuan.

File yang dipilih tetap ada di kotak sumber setelah proses selesai (jadi bisa langsung
Kompres / Bandingkan lagi); nama file yang diproses juga tertulis di judul kartu **Hasil**.

Mau ganti file? Klik tanda **✕** di ujung kotak file untuk melepas pilihan, lalu pilih yang baru.

Layar sukses bisa ditutup dengan **Tutup**; hasil tetap bisa diunduh lewat tautan
**⇩ Download hasil** di atas progress bar. Tombol **Bandingkan Semua** menguji ketiga
algoritma sekaligus (tanpa menyimpan berkas).

## Struktur
    main.py                titik masuk
    jalankan.bat           peluncur Windows
    core/
      algoritma/           satu algoritma = satu berkas
        rle.py               RLE (PackBits)
        huffman.py           Huffman kanonik
        lz77.py              LZ77 / LZSS
        __init__.py          daftar algoritma (DAFTAR, BY_ID)
      wadah.py             format arsip, kemas file/folder, CRC32, kompres/dekompres
    ui/
      aplikasi.py          jendela utama & alur kerja GUI
      komponen.py          Tombol, Chip, Bar, Ubin, Grafik, layar sukses (Canvas)
      tema.py              palet warna, konstanta tampilan, helper format
    tests/
      test_algoritma.py    uji bolak-balik tiap algoritma
      test_wadah.py        uji arsip file/folder/banyak item
    (jalankan tes: python -m unittest discover -s tests)

Menambah algoritma baru: buat berkas baru di `core/algoritma/` berisi fungsi kompres & dekompres,
lalu daftarkan di `core/algoritma/__init__.py`. Pilihan di GUI otomatis menyesuaikan.

## Format arsip
`KRES | versi | id algoritma | jenis (file/folder) | panjang nama | nama asli |
ukuran mentah(8) | CRC32(4) | muatan terkompresi`

## Catatan
- Algoritma ditulis Python murni demi belajar, jadi file ratusan MB akan lama
  dan memakai RAM sebesar isi data. Cocok untuk file/folder ukuran kecil–sedang.
- Rasio Kompresi = (1 − ukuran hasil / ukuran asli) × 100%. Nilai negatif berarti
  data sudah padat (mis. JPG/ZIP) sehingga hasil malah membesar.
- Jadikan .exe: `pip install pyinstaller` lalu `pyinstaller --noconsole --onefile main.py`
