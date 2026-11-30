# Day 031 - Static Site Generator (SSG) & Blog Builder CLI

Mesin pembuat situs blog statis berbasis terminal yang mengompilasi file artikel Markdown ber-frontmatter menjadi situs HTML lengkap siap deploy.

## Fitur

- **Frontmatter Metadata Parser:** Mengekstrak judul, tanggal publikasi, ringkasan, dan daftar tag dari blok `---` di awal file `.md`.
- **Markdown to HTML Compiler:** Mengonversi heading, daftar berurut/tidak berurut, blok kode, inline code, dan format teks menjadi HTML.
- **Auto Index & Tag Pages:** Membuat halaman beranda (`index.html`) yang diurutkan berdasarkan tanggal terbaru beserta halaman arsip per tag.
- **Self-Contained Styling:** Menyertakan tema CSS responsif bawaan tanpa ketergantungan aset eksternal.

## Cara Penggunaan

Jalankan script dari terminal:

```bash
python main.py
```
