# Day 034 - Cron Expression Parser & Next Run Scheduler CLI

Utilitas berbasis terminal untuk memvalidasi ekspresi Cron standar (5 field), menerjemahkan maknanya, dan mensimulasikan waktu eksekusi berikutnya.

## Fitur

- **5-Field Cron Parser:** Mendukung wildcard (`*`), daftar nilai (`,`), rentang (`-`), dan interval langkah (`/`).
- **Next Run Simulator:** Menghitung 5 hingga 10 jadwal eksekusi berikutnya secara presisi mulai dari waktu saat ini.
- **Human-Readable Breakdown:** Menampilkan rincian nilai valid untuk setiap komponen waktu (Menit, Jam, Tanggal, Bulan, Hari).
- **Preset & JSON Export:** Menyediakan contoh ekspresi cron populer dan opsi menyimpan jadwal ke `cron_schedule.json`.

## Cara Penggunaan

Jalankan script dari terminal:

```bash
python main.py
```
