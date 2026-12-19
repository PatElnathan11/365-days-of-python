import os
import json
import hashlib
from pathlib import Path
from collections import defaultdict

CHUNK_SIZE = 65536  # 64 KB per blok pembacaan
IGNORED_DIRS = {".git", "__pycache__", ".venv", "venv", "node_modules"}
REPORT_FILE = "duplicates_report.json"


def format_size(num_bytes: int) -> str:
    """Mengonversi ukuran byte menjadi format yang mudah dibaca."""
    if num_bytes < 1024:
        return f"{num_bytes} B"
    if num_bytes < 1024 ** 2:
        return f"{num_bytes / 1024:.2f} KB"
    if num_bytes < 1024 ** 3:
        return f"{num_bytes / (1024 ** 2):.2f} MB"
    return f"{num_bytes / (1024 ** 3):.2f} GB"


def compute_sha256(file_path: Path) -> str | None:
    """Menghitung hash SHA-256 dari sebuah file per chunk."""
    hasher = hashlib.sha256()
    try:
        with open(file_path, "rb") as f:
            while chunk := f.read(CHUNK_SIZE):
                hasher.update(chunk)
        return hasher.hexdigest()
    except OSError:
        return None


def scan_duplicates(target_dir_str: str) -> tuple[dict, int]:
    """Memindai direktori dan mengembalikan grup file duplikat beserta total byte terbuang."""
    root_path = Path(target_dir_str).resolve()
    if not root_path.exists() or not root_path.is_dir():
        print(f" Error: Folder '{target_dir_str}' tidak ditemukan!\n")
        return {}, 0

    # Tahap 1: Kelompokkan file berdasarkan ukuran byte
    size_groups = defaultdict(list)
    total_files = 0

    for current_root, dirs, files in os.walk(root_path):
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS]
        for filename in files:
            file_path = Path(current_root) / filename
            try:
                size = file_path.stat().st_size
                if size == 0:
                    continue  # Abaikan file kosong (0 byte)
                size_groups[size].append(file_path)
                total_files += 1
            except OSError:
                continue

    # Tahap 2: Hitung SHA-256 hanya untuk file yang memiliki ukuran sama
    hash_groups = defaultdict(list)
    for size, paths in size_groups.items():
        if len(paths) < 2:
            continue
        for path in paths:
            file_hash = compute_sha256(path)
            if file_hash:
                hash_groups[file_hash].append({
                    "path": str(path),
                    "name": path.name,
                    "size": size
                })

    # Ambil hanya hash yang memiliki lebih dari 1 file
    duplicates = {h: items for h, items in hash_groups.items() if len(items) > 1}
    wasted_bytes = sum(items[0]["size"] * (len(items) - 1) for items in duplicates.values())

    print(f"\n Pemindaian selesai: {total_files} file non-kosong diperiksa.")
    return duplicates, wasted_bytes


def display_duplicates(duplicates: dict, wasted_bytes: int):
    """Menampilkan hasil deteksi file duplikat secara terstruktur."""
    if not duplicates:
        print(" Bersih! Tidak ditemukan file duplikat di folder tersebut.\n")
        return

    print("\n=====================================================================")
    print("  LAPORAN FILE DUPLIKAT (Day 036) ")
    print("=====================================================================")
    print(f" Grup Duplikat     : {len(duplicates)} grup")
    print(f" Potensi Hemat Disk: {format_size(wasted_bytes)}")
    print("---------------------------------------------------------------------")

    for idx, (file_hash, items) in enumerate(duplicates.items(), 1):
        print(f"\n[Grup #{idx}] SHA-256: {file_hash[:16]}... | Ukuran: {format_size(items[0]['size'])}")
        for item_idx, info in enumerate(items):
            tag = "(Asli / Simpan)" if item_idx == 0 else "(Duplikat)"
            print(f"   {tag:<16} {info['path']}")

    print("\n=====================================================================\n")


def export_report(duplicates: dict, wasted_bytes: int):
    """Menyimpan daftar duplikat ke file JSON."""
    payload = {
        "duplicate_groups": len(duplicates),
        "wasted_bytes": wasted_bytes,
        "wasted_readable": format_size(wasted_bytes),
        "groups": duplicates
    }
    Path(REPORT_FILE).write_text(json.dumps(payload, indent=4), encoding="utf-8")
    print(f" Laporan duplikat disimpan ke: {REPORT_FILE}\n")


def delete_duplicates_safely(duplicates: dict):
    """Menghapus semua file duplikat sambil selalu menyisakan file pertama di tiap grup."""
    if not duplicates:
        print("\n Tidak ada file duplikat untuk dihapus.\n")
        return

    total_to_delete = sum(len(items) - 1 for items in duplicates.values())
    print(f"\n  Tindakan ini akan menghapus {total_to_delete} file duplikat (1 file asli per grup akan disimpan).")
    confirm = input("Ketik 'HAPUS' untuk mengonfirmasi: ").strip()

    if confirm != "HAPUS":
        print(" Penghapusan dibatalkan.\n")
        return

    deleted_count = 0
    freed_bytes = 0

    for items in duplicates.values():
        for dup in items[1:]:
            try:
                Path(dup["path"]).unlink()
                deleted_count += 1
                freed_bytes += dup["size"]
            except OSError as e:
                print(f" Gagal menghapus {dup['path']}: {e}")

    print(f"\n🎉 Selesai! {deleted_count} file dihapus, ruang disk dihemat sebesar {format_size(freed_bytes)}.\n")


def main():
    duplicates = {}
    wasted_bytes = 0

    while True:
        print("=================================================")
        print("  DUPLICATE FILE FINDER CLI (Day 036) ")
        print("=================================================")
        print(" [1] Pindai Folder untuk Cari File Duplikat")
        print(" [2] Export Laporan Terakhir ke JSON")
        print(" [3] Hapus File Duplikat (Aman - Simpan 1 Asli)")
        print(" [4] Keluar")

        choice = input("\nPilih menu (1-4): ").strip()

        if choice == "1":
            target = input("Masukkan path folder target (Enter untuk folder saat ini): ").strip() or "."
            duplicates, wasted_bytes = scan_duplicates(target)
            display_duplicates(duplicates, wasted_bytes)
        elif choice == "2":
            if not duplicates:
                print("\n Lakukan pemindaian terlebih dahulu (Menu 1).\n")
            else:
                export_report(duplicates, wasted_bytes)
        elif choice == "3":
            delete_duplicates_safely(duplicates)
            duplicates = {}
            wasted_bytes = 0
        elif choice == "4":
            print("Berhasil keluar")
            break
        else:
            print("Pilihan tidak valid!\n")


if __name__ == "__main__":
    main()