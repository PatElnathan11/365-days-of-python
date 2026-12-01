import json
import shutil
from pathlib import Path
from datetime import datetime

LOG_FILE = "organizer_log.json"

CATEGORY_RULES = {
    "Images": {".jpg", ".jpeg", ".png", ".gif", ".webp", ".svg", ".bmp", ".ico"},
    "Documents": {".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx", ".txt", ".md", ".csv"},
    "Archives": {".zip", ".rar", ".7z", ".tar", ".gz"},
    "Code": {".py", ".js", ".ts", ".html", ".css", ".json", ".sql", ".c", ".cpp", ".java", ".sh"},
    "Audio": {".mp3", ".wav", ".flac", ".aac", ".ogg", ".m4a"},
    "Videos": {".mp4", ".mkv", ".avi", ".mov", ".webm"},
}

IGNORED_FILES = {"main.py", "README.md", LOG_FILE}


def get_category(extension: str) -> str:
    """Menentukan nama folder kategori berdasarkan ekstensi file."""
    ext = extension.lower()
    for category, extensions in CATEGORY_RULES.items():
        if ext in extensions:
            return category
    return "Others"


def resolve_unique_destination(dest_path: Path) -> Path:
    """Menghasilkan path tujuan unik jika file dengan nama sama sudah ada."""
    if not dest_path.exists():
        return dest_path

    stem = dest_path.stem
    suffix = dest_path.suffix
    parent = dest_path.parent
    counter = 1

    while True:
        candidate = parent / f"{stem} ({counter}){suffix}"
        if not candidate.exists():
            return candidate
        counter += 1


def load_logs() -> list:
    """Membaca riwayat sesi pemindahan file dari JSON."""
    log_path = Path(LOG_FILE)
    if not log_path.exists():
        return []
    try:
        return json.loads(log_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def save_logs(logs: list):
    """Menyimpan riwayat sesi pemindahan file ke JSON."""
    Path(LOG_FILE).write_text(json.dumps(logs, indent=4), encoding="utf-8")


def organize_directory(target_dir_str: str):
    """Memindai, menampilkan preview, dan memindahkan file berdasarkan kategori."""
    target_dir = Path(target_dir_str).resolve()
    if not target_dir.exists() or not target_dir.is_dir():
        print(f" Error: Folder '{target_dir_str}' tidak ditemukan!\n")
        return

    files = [
        f for f in target_dir.iterdir()
        if f.is_file() and f.name not in IGNORED_FILES and not f.name.startswith(".")
    ]

    if not files:
        print("\n Tidak ada file yang perlu dirapikan di folder tersebut.\n")
        return

    files.sort(key=lambda x: x.name.lower())
    move_plan = []

    print(f"\n PREVIEW RENCANA PERAPIHAN ({target_dir}):")
    print("-" * 72)
    for file_path in files:
        category = get_category(file_path.suffix)
        dest_folder = target_dir / category
        dest_file = resolve_unique_destination(dest_folder / file_path.name)
        move_plan.append((file_path, dest_file, category))
        print(f" 📄 {file_path.name:<32} ➔  {category}/{dest_file.name}")
    print("-" * 72)

    confirm = input(f"\n❓ Pindahkan {len(move_plan)} file ke folder kategori masing-masing? (y/N): ").strip().lower()
    if confirm != "y":
        print("ℹ️ Operasi dibatalkan. Tidak ada file yang dipindahkan.\n")
        return

    moved_records = []
    for src_path, dst_path, category in move_plan:
        try:
            dst_path.parent.mkdir(parents=True, exist_ok=True)
            final_dst = resolve_unique_destination(dst_path)
            shutil.move(str(src_path), str(final_dst))
            moved_records.append({
                "source": str(src_path),
                "destination": str(final_dst),
                "category": category
            })
        except Exception as e:
            print(f" Gagal memindahkan {src_path.name}: {e}")

    if moved_records:
        logs = load_logs()
        logs.append({
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "target_dir": str(target_dir),
            "moved_count": len(moved_records),
            "operations": moved_records
        })
        save_logs(logs)
        print(f"\n Berhasil merapikan {len(moved_records)} file! Riwayat disimpan ke {LOG_FILE}.\n")


def undo_last_session():
    """Mengembalikan file pada sesi perapihan terakhir ke lokasi semula."""
    logs = load_logs()
    if not logs:
        print("\n Tidak ada riwayat perapihan yang dapat di-undo.\n")
        return

    last_session = logs[-1]
    print("\n============================================================")
    print("  UNDO SESI TERAKHIR ")
    print("============================================================")
    print(f" Waktu Sesi  : {last_session['timestamp']}")
    print(f" Folder      : {last_session['target_dir']}")
    print(f" Jumlah File : {last_session['moved_count']} file")
    print("============================================================")

    confirm = input("Kembalikan semua file dari sesi ini ke posisi semula? (y/N): ").strip().lower()
    if confirm != "y":
        print("ℹ️ Rollback dibatalkan.\n")
        return

    restored_count = 0
    created_dirs = set()

    for op in reversed(last_session["operations"]):
        src_orig = Path(op["source"])
        dst_curr = Path(op["destination"])
        if dst_curr.exists():
            try:
                created_dirs.add(dst_curr.parent)
                shutil.move(str(dst_curr), str(src_orig))
                restored_count += 1
            except Exception as e:
                print(f" Gagal mengembalikan {dst_curr.name}: {e}")

    # Hapus folder kategori jika sudah kosong setelah rollback
    for folder in created_dirs:
        if folder.exists() and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()

    logs.pop()
    save_logs(logs)
    print(f"\n Berhasil mengembalikan {restored_count} file ke lokasi semula!\n")


def main():
    while True:
        print("=================================================")
        print("   SMART DIRECTORY ORGANIZER CLI  ")
        print("=================================================")
        print(" [1] Rapikan Folder Berdasarkan Kategori File")
        print(" [2] Undo / Kembalikan Sesi Perapihan Terakhir")
        print(" [3] Keluar")

        choice = input("\nPilih menu (1-3): ").strip()

        if choice == "1":
            target = input("Masukkan path folder target (Enter untuk folder saat ini): ").strip() or "."
            organize_directory(target)
        elif choice == "2":
            undo_last_session()
        elif choice == "3":
            print("Berhasil keluar")
            break
        else:
            print(" Pilihan tidak valid!\n")


if __name__ == "__main__":
    main()