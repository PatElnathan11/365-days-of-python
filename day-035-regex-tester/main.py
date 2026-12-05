import re
import json
from pathlib import Path

SAVED_FILE = "saved_patterns.json"

PRESET_PATTERNS = [
    ("Alamat Email", r"[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}"),
    ("Alamat IPv4", r"\b(?:\d{1,3}\.){3}\d{1,3}\b"),
    ("Nomor HP Indonesia", r"(?:\+62|62|0)8[1-9][0-9]{7,10}"),
    ("Tanggal (YYYY-MM-DD)", r"\b\d{4}-\d{2}-\d{2}\b"),
    ("URL HTTP/HTTPS", r"https?://[^\s]+"),
]


def load_saved_patterns() -> list:
    """Membaca daftar pola regex tersimpan dari file JSON."""
    path = Path(SAVED_FILE)
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def save_pattern(name: str, pattern: str):
    """Menyimpan pola regex kustom ke file JSON."""
    patterns = load_saved_patterns()
    patterns.append({"name": name, "pattern": pattern})
    Path(SAVED_FILE).write_text(json.dumps(patterns, indent=4), encoding="utf-8")
    print(f"💾 Pola '{name}' berhasil disimpan ke {SAVED_FILE}!\n")


def get_target_text() -> str:
    """Meminta pengguna memilih sumber teks (file atau input manual)."""
    print("\nSumber Teks Uji:")
    print(" [1] Baca dari file (default: sample_text.txt)")
    print(" [2] Ketik teks secara manual")
    src_choice = input("Pilih sumber (1/2, default 1): ").strip() or "1"

    if src_choice == "1":
        filepath_str = input("Nama/path file (default: sample_text.txt): ").strip() or "sample_text.txt"
        filepath = Path(filepath_str)
        if not filepath.exists() or not filepath.is_file():
            print(f"❌ Error: File '{filepath_str}' tidak ditemukan!\n")
            return ""
        return filepath.read_text(encoding="utf-8", errors="replace")

    elif src_choice == "2":
        text = input("Masukkan teks yang ingin diuji: ")
        return text

    print("⚠️ Pilihan tidak valid!\n")
    return ""


def parse_flags(flag_input: str) -> int:
    """Mengonversi string flag ('i', 'm') menjadi bitmask flags modul re."""
    flags = 0
    if "i" in flag_input.lower():
        flags |= re.IGNORECASE
    if "m" in flag_input.lower():
        flags |= re.MULTILINE
    return flags


def run_regex_match():
    """Menguji pola regex pada teks target dan menampilkan detail kecocokan."""
    text = get_target_text()
    if not text:
        return

    pattern_str = input("\nMasukkan pola Regex: ").strip()
    if not pattern_str:
        print("⚠️ Pola regex tidak boleh kosong!\n")
        return

    flag_str = input("Flags opsional ('i' = ignore case, 'm' = multiline, Enter untuk none): ").strip()
    flags = parse_flags(flag_str)

    try:
        compiled = re.compile(pattern_str, flags)
    except re.error as e:
        print(f"\n❌ Sintaks Regex Tidak Valid: {e}\n")
        return

    matches = list(compiled.finditer(text))

    print("\n=====================================================================")
    print(" 🔍 HASIL PENCOCOKAN REGEX (Day 035) ")
    print("=====================================================================")
    print(f" Pola         : {pattern_str}")
    print(f" Total Cocok  : {len(matches)} kecocokan")
    print("---------------------------------------------------------------------")

    if not matches:
        print(" 📭 Tidak ditemukan teks yang cocok dengan pola tersebut.")
    else:
        for idx, match in enumerate(matches, 1):
            start, end = match.span()
            print(f" [{idx}] '{match.group(0)}'  (posisi: {start}-{end})")
            if match.groupdict():
                print(f"      Named Groups : {match.groupdict()}")
            elif match.groups():
                print(f"      Groups       : {match.groups()}")

    print("=====================================================================\n")

    save_opt = input("Simpan pola regex ini ke koleksi? (y/N): ").strip().lower()
    if save_opt == "y":
        label = input("Beri nama untuk pola ini: ").strip() or "Custom Pattern"
        save_pattern(label, pattern_str)


def run_regex_replace():
    """Mensimulasikan operasi Find & Replace menggunakan regex."""
    text = get_target_text()
    if not text:
        return

    pattern_str = input("\nMasukkan pola Regex yang dicari: ").strip()
    replacement = input("Masukkan teks pengganti (mendukung \\1, \\2): ")

    try:
        result_text, sub_count = re.subn(pattern_str, replacement, text)
    except re.error as e:
        print(f"\n❌ Error pada pola atau replacement: {e}\n")
        return

    print("\n=====================================================================")
    print(f" 🔄 HASIL SIMULASI REPLACE ({sub_count} bagian diganti) ")
    print("=====================================================================")
    print(result_text)
    print("=====================================================================\n")


def show_pattern_library():
    """Menampilkan daftar pola preset dan pola kustom tersimpan."""
    print("\n=====================================================================")
    print(" 📚 PUSTAKA POLA REGEX SIAP PAKAI ")
    print("=====================================================================")
    print(" 📌 Preset Bawaan:")
    for idx, (name, pat) in enumerate(PRESET_PATTERNS, 1):
        print(f"   [{idx}] {name:<22} : {pat}")

    saved = load_saved_patterns()
    if saved:
        print("\n 💾 Pola Tersimpan (saved_patterns.json):")
        for idx, item in enumerate(saved, 1):
            print(f"   [{idx}] {item['name']:<22} : {item['pattern']}")

    print("=====================================================================\n")


def main():
    while True:
        print("=================================================")
        print(" 🧪 REGEX PLAYGROUND & TESTER CLI (Day 035) ")
        print("=================================================")
        print(" [1] Uji Pencocokan Pola Regex (Match & Groups)")
        print(" [2] Simulasi Find & Replace (re.sub)")
        print(" [3] Lihat Pustaka Pola Regex (Cheat Sheet)")
        print(" [4] Keluar")

        choice = input("\nPilih menu (1-4): ").strip()

        if choice == "1":
            run_regex_match()
        elif choice == "2":
            run_regex_replace()
        elif choice == "3":
            show_pattern_library()
        elif choice == "4":
            print("👋 Sampai jumpa di Day 036!")
            break
        else:
            print("⚠️ Pilihan tidak valid!\n")


if __name__ == "__main__":
    main()