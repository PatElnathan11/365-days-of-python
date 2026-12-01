# Day 032 - Smart Directory Organizer & Rollback CLI

Utilitas berbasis terminal untuk merapikan file di dalam direktori ke dalam sub-folder kategori secara otomatis, lengkap dengan fitur preview dan undo.

## Fitur
- **Extension-Based Categorization:** Mengelompokkan file ke kategori `Images`, `Documents`, `Archives`, `Code`, `Audio`, `Videos`, dan `Others`.
- **Dry Run Preview:** Menampilkan rencana pemindahan file terlebih dahulu sebelum benar-benar dieksekusi.
- **Collision Safe:** Menambahkan penomoran otomatis (misal: `file (1).pdf`) jika nama file tujuan sudah ada.
- **Transaction Log & Undo:** Menyimpan catatan setiap perpindahan ke `organizer_log.json` sehingga operasi terakhir dapat dibatalkan (*rollback*).

## Cara Penggunaan
Jalankan script dari terminal:
```bash
python main.py