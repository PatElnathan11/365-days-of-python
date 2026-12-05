# Day 035 - Regex Playground & Pattern Tester CLI

Utilitas berbasis terminal untuk menguji pola Regular Expression (Regex), memeriksa hasil tangkapan grup, dan mensimulasikan penggantian teks.

## Fitur

- **Match & Group Inspector:** Menampilkan seluruh teks yang cocok beserta rentang indeks (`start-end`) dan isi _capture groups_.
- **Regex Flags Support:** Mendukung opsi flag `IGNORECASE` (`i`) dan `MULTILINE` (`m`).
- **Find & Replace Simulator:** Menguji hasil substitusi teks menggunakan `re.sub()` sebelum diterapkan ke dokumen asli.
- **Built-in Pattern Cheat Sheet & Vault:** Menyediakan daftar pola regex umum (Email, IPv4, URL, Nomor HP, Tanggal) serta fitur menyimpan pola kustom ke `saved_patterns.json`.

## Cara Penggunaan

Jalankan script dari terminal:

```bash
python main.py
```
