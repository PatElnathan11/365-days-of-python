# Day 036 - Duplicate File Finder & Hash Deduplicator CLI

Utilitas berbasis terminal untuk menemukan file duplikat berdasarkan isi file (bukan hanya nama) menggunakan algoritma SHA-256 serta menghitung potensi penghematan ruang disk.

## Fitur

- **Two-Stage Scanning:** Mengelompokkan file berdasarkan ukuran byte terlebih dahulu agar tidak membuang waktu menghitung hash untuk file yang ukurannya unik.
- **Chunked SHA-256 Hashing:** Membaca file per blok (64 KB) sehingga aman dan hemat memori untuk file berukuran besar.
- **Space Waste Analyzer:** Menampilkan total ruang penyimpanan yang bisa dihemat jika file duplikat dihapus.
- **JSON Report & Safe Cleanup:** Menyimpan daftar file duplikat ke `duplicates_report.json` dan menyediakan opsi penghapusan aman (selalu menyisakan 1 file asli).

## Cara Penggunaan

Jalankan script dari terminal:

```bash
python main.py
```
