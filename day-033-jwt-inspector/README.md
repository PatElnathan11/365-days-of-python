# Day 033 - JWT (JSON Web Token) Decoder & Security Inspector CLI

Utilitas berbasis terminal untuk mendekode struktur JWT (Header, Payload, Signature), memeriksa status kedaluwarsa klaim waktu, dan memverifikasi tanda tangan HMAC tanpa library pihak ketiga.

## Fitur

- **Base64URL Decoder:** Memisahkan dan mendekode bagian Header dan Payload JWT menjadi JSON terformat.
- **Claim & Expiry Auditor:** Mengonversi klaim waktu standar (`iat`, `nbf`, `exp`) ke format tanggal terbaca dan mengecek apakah token masih aktif atau sudah _expired_.
- **HMAC Signature Verifier:** Memvalidasi keaslian token algoritma `HS256`, `HS384`, dan `HS512` menggunakan _secret key_.
- **Sample JWT Generator:** Membuat token JWT bertanda tangan langsung dari CLI untuk keperluan pengujian.

## Cara Penggunaan

Jalankan script dari terminal:

```bash
python main.py
```
