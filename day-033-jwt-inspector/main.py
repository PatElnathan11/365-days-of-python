import hmac
import json
import time
import base64
import hashlib
from datetime import datetime, timezone

HASH_ALGORITHMS = {
    "HS256": hashlib.sha256,
    "HS384": hashlib.sha384,
    "HS512": hashlib.sha512,
}


def b64url_encode(data: bytes) -> str:
    """Melakukan encoding bytes ke format Base64URL tanpa padding '='."""
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def b64url_decode(encoded_str: str) -> bytes:
    """Melakukan decoding string Base64URL dengan menambahkan padding otomatis."""
    padding = "=" * (-len(encoded_str) % 4)
    return base64.urlsafe_b64decode(encoded_str + padding)


def format_timestamp(ts_val) -> str:
    """Mengonversi Unix timestamp menjadi string tanggal UTC yang mudah dibaca."""
    try:
        dt = datetime.fromtimestamp(float(ts_val), tz=timezone.utc)
        return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
    except (ValueError, TypeError, OSError):
        return str(ts_val)


def create_sample_jwt(subject: str, role: str, valid_minutes: int, secret: str, alg: str = "HS256") -> str:
    """Membuat token JWT baru yang ditandatangani dengan algoritma HMAC."""
    now = int(time.time())
    header = {"alg": alg, "typ": "JWT"}
    payload = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": now + (valid_minutes * 60),
    }

    header_b64 = b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    payload_b64 = b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header_b64}.{payload_b64}".encode("ascii")

    hash_func = HASH_ALGORITHMS[alg]
    signature = hmac.new(secret.encode("utf-8"), signing_input, hash_func).digest()
    signature_b64 = b64url_encode(signature)

    return f"{header_b64}.{payload_b64}.{signature_b64}"


def inspect_jwt(token: str, secret: str = ""):
    """Mendekode, mengaudit klaim waktu, dan memverifikasi signature JWT."""
    parts = token.strip().split(".")
    if len(parts) != 3:
        print("❌ Error: Format JWT tidak valid! Token harus terdiri dari 3 bagian (header.payload.signature).\n")
        return

    header_b64, payload_b64, signature_b64 = parts

    try:
        header = json.loads(b64url_decode(header_b64).decode("utf-8"))
        payload = json.loads(b64url_decode(payload_b64).decode("utf-8"))
    except Exception as e:
        print(f"❌ Error: Gagal mendekode Base64URL/JSON pada token ({e}).\n")
        return

    alg = header.get("alg", "UNKNOWN")

    print("\n=====================================================================")
    print(" 🪪 HASIL INSPEKSI JSON WEB TOKEN (Day 033) ")
    print("=====================================================================")

    print("\n📌 HEADER:")
    print(json.dumps(header, indent=4, ensure_ascii=False))

    print("\n📦 PAYLOAD:")
    print(json.dumps(payload, indent=4, ensure_ascii=False))

    print("\n⏱️  AUDIT KLAIM WAKTU:")
    now = time.time()
    has_time_claim = False

    if "iat" in payload:
        has_time_claim = True
        print(f"   - Issued At (iat)  : {format_timestamp(payload['iat'])}")

    if "nbf" in payload:
        has_time_claim = True
        nbf_ok = now >= float(payload["nbf"])
        status_nbf = "Aktif" if nbf_ok else "Belum Berlaku"
        print(f"   - Not Before (nbf) : {format_timestamp(payload['nbf'])} ({status_nbf})")

    if "exp" in payload:
        has_time_claim = True
        exp_ts = float(payload["exp"])
        diff_seconds = int(exp_ts - now)
        if diff_seconds > 0:
            mins, secs = divmod(diff_seconds, 60)
            hours, mins = divmod(mins, 60)
            print(f"   - Expiration (exp) : {format_timestamp(exp_ts)} 🟢 AKTIF (sisa {hours}j {mins}m {secs}d)")
        else:
            expired_ago = abs(diff_seconds)
            print(f"   - Expiration (exp) : {format_timestamp(exp_ts)} 🔴 EXPIRED ({expired_ago} detik yang lalu)")

    if not has_time_claim:
        print("   - Tidak ditemukan klaim waktu standar (iat, nbf, exp).")

    print("\n🔐 VERIFIKASI SIGNATURE:")
    if alg == "none":
        print("   ⚠️ PERINGATAN KEAMANAN: Token menggunakan algoritma 'none' (tanpa tanda tangan)!")
    elif not secret:
        print(f"   ℹ️ Algoritma '{alg}' terdeteksi. Masukkan secret key jika ingin memverifikasi keaslian.")
    elif alg not in HASH_ALGORITHMS:
        print(f"   ⚠️ Algoritma '{alg}' belum didukung untuk verifikasi HMAC lokal (mendukung HS256/HS384/HS512).")
    else:
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(secret.encode("utf-8"), signing_input, HASH_ALGORITHMS[alg]).digest()
        expected_b64 = b64url_encode(expected_sig)

        if hmac.compare_digest(signature_b64, expected_b64):
            print(f"   ✅ SIGNATURE VALID! Token terverifikasi asli dengan algoritma {alg}.")
        else:
            print("   ❌ SIGNATURE TIDAK VALID! Secret key salah atau isi token telah dimodifikasi.")

    print("=====================================================================\n")


def main():
    last_generated_token = ""

    while True:
        print("=================================================")
        print(" 🔑 JWT DECODER & SECURITY INSPECTOR (Day 033) ")
        print("=================================================")
        print(" [1] Generate Sample JWT Token")
        print(" [2] Decode & Inspeksi JWT Token")
        print(" [3] Keluar")

        choice = input("\nPilih menu (1-3): ").strip()

        if choice == "1":
            sub = input("Subject / User ID (default: user_101): ").strip() or "user_101"
            role = input("Role pengguna (default: admin): ").strip() or "admin"
            try:
                mins_str = input("Masa berlaku dalam menit (default: 30): ").strip()
                valid_mins = int(mins_str) if mins_str else 30
            except ValueError:
                print("⚠️ Input menit harus berupa angka!\n")
                continue

            secret = input("Secret key untuk signing (default: my-super-secret-key): ").strip() or "my-super-secret-key"
            last_generated_token = create_sample_jwt(sub, role, valid_mins, secret)

            print("\n✅ Token JWT berhasil dibuat:")
            print("-" * 69)
            print(last_generated_token)
            print("-" * 69 + "\n")

        elif choice == "2":
            prompt_msg = "Paste token JWT"
            if last_generated_token:
                prompt_msg += " (Enter untuk gunakan token yang baru dibuat)"
            token_input = input(f"{prompt_msg}: ").strip() or last_generated_token

            if not token_input:
                print("⚠️ Token tidak boleh kosong!\n")
                continue

            secret_input = input("Masukkan secret key untuk verifikasi signature (Enter untuk lewati): ").strip()
            inspect_jwt(token_input, secret_input)

        elif choice == "3":
            print("👋 Sampai jumpa di Day 034!")
            break
        else:
            print("⚠️ Pilihan tidak valid!\n")


if __name__ == "__main__":
    main()