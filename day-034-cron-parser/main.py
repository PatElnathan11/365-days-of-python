import json
from datetime import datetime, timedelta

MONTH_NAMES = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "Mei", 6: "Jun",
    7: "Jul", 8: "Agu", 9: "Sep", 10: "Okt", 11: "Nov", 12: "Des"
}

DAY_NAMES = {
    0: "Minggu", 1: "Senin", 2: "Selasa", 3: "Rabu",
    4: "Kamis", 5: "Jumat", 6: "Sabtu"
}

PRESETS = [
    ("Setiap 15 menit", "*/15 * * * *"),
    ("Setiap hari pukul 00:00 (Tengah Malam)", "0 0 * * *"),
    ("Hari kerja (Senin-Jumat) pukul 09:00", "0 9 * * 1-5"),
    ("Setiap tanggal 1 dan 15 pukul 08:30", "30 8 1,15 * *"),
    ("Setiap akhir pekan (Sabtu-Minggu) tiap 2 jam", "0 */2 * * 0,6"),
]


def parse_cron_field(field_str: str, min_val: int, max_val: int, allow_seven_sunday: bool = False) -> set[int]:
    """Mengurai satu kolom ekspresi cron menjadi himpunan angka valid."""
    valid_values = set()
    parts = field_str.split(",")

    for part in parts:
        part = part.strip()
        if not part:
            raise ValueError("Bagian ekspresi tidak boleh kosong.")

        step = 1
        if "/" in part:
            base, step_str = part.split("/", 1)
            if not step_str.isdigit() or int(step_str) <= 0:
                raise ValueError(f"Nilai step tidak valid: '{step_str}'")
            step = int(step_str)
        else:
            base = part

        if base == "*":
            start, end = min_val, max_val
        elif "-" in base:
            start_str, end_str = base.split("-", 1)
            if not start_str.isdigit() or not end_str.isdigit():
                raise ValueError(f"Rentang angka tidak valid: '{base}'")
            start, end = int(start_str), int(end_str)
        else:
            if not base.isdigit():
                raise ValueError(f"Nilai angka tidak valid: '{base}'")
            start = end = int(base)

        max_allowed = 7 if allow_seven_sunday else max_val
        if start < min_val or end > max_allowed or start > end:
            raise ValueError(f"Nilai '{part}' di luar batas ({min_val}-{max_allowed}).")

        for val in range(start, end + 1, step):
            if allow_seven_sunday and val == 7:
                valid_values.add(0)
            else:
                valid_values.add(val)

    return valid_values


def parse_cron_expression(expr: str) -> dict:
    """Memvalidasi dan mengurai 5 kolom ekspresi cron."""
    fields = expr.strip().split()
    if len(fields) != 5:
        raise ValueError("Ekspresi cron harus terdiri dari tepat 5 kolom (menit jam tanggal bulan hari).")

    return {
        "expression": " ".join(fields),
        "minutes": parse_cron_field(fields[0], 0, 59),
        "hours": parse_cron_field(fields[1], 0, 23),
        "days_of_month": parse_cron_field(fields[2], 1, 31),
        "months": parse_cron_field(fields[3], 1, 12),
        "days_of_week": parse_cron_field(fields[4], 0, 6, allow_seven_sunday=True),
        "raw_dom": fields[2],
        "raw_dow": fields[4],
    }


def matches_cron(dt: datetime, parsed: dict) -> bool:
    """Mengecek apakah objek datetime cocok dengan jadwal cron."""
    if dt.minute not in parsed["minutes"]:
        return False
    if dt.hour not in parsed["hours"]:
        return False
    if dt.month not in parsed["months"]:
        return False

    # Konversi Python weekday (Senin=0..Minggu=6) ke Cron (Minggu=0..Sabtu=6)
    cron_dow = (dt.weekday() + 1) % 7
    dom_match = dt.day in parsed["days_of_month"]
    dow_match = cron_dow in parsed["days_of_week"]

    # Aturan standar cron: jika kedua DOM dan DOW dibatasi (bukan '*'), cukup salah satu cocok
    if parsed["raw_dom"] != "*" and parsed["raw_dow"] != "*":
        return dom_match or dow_match
    return dom_match and dow_match


def get_next_runs(parsed: dict, count: int = 5) -> list[datetime]:
    """Mencari N jadwal eksekusi berikutnya mulai dari menit depan."""
    current = datetime.now().replace(second=0, microsecond=0) + timedelta(minutes=1)
    results = []
    # Batas pencarian maksimal 2 tahun ke depan agar tidak infinite loop
    max_limit = current + timedelta(days=730)

    while len(results) < count and current <= max_limit:
        if current.month not in parsed["months"]:
            # Lompat ke hari pertama bulan berikutnya
            if current.month == 12:
                current = current.replace(year=current.year + 1, month=1, day=1, hour=0, minute=0)
            else:
                current = current.replace(month=current.month + 1, day=1, hour=0, minute=0)
            continue

        if matches_cron(current, parsed):
            results.append(current)

        current += timedelta(minutes=1)

    return results


def display_schedule(parsed: dict, next_runs: list[datetime]):
    """Menampilkan rincian hasil parsing dan daftar jadwal berikutnya."""
    mins_sorted = sorted(parsed["minutes"])
    hours_sorted = sorted(parsed["hours"])
    dom_sorted = sorted(parsed["days_of_month"])
    months_str = ", ".join(MONTH_NAMES[m] for m in sorted(parsed["months"]))
    days_str = ", ".join(DAY_NAMES[d] for d in sorted(parsed["days_of_week"]))

    print("\n=====================================================================")
    print(f" ⏰ HASIL ANALISIS CRON: '{parsed['expression']}'")
    print("=====================================================================")
    print(f" 🔹 Menit (0-59)    : {mins_sorted if len(mins_sorted) < 60 else 'Setiap menit (*)'}")
    print(f" 🔹 Jam (0-23)      : {hours_sorted if len(hours_sorted) < 24 else 'Setiap jam (*)'}")
    print(f" 🔹 Tanggal (1-31)  : {dom_sorted if len(dom_sorted) < 31 else 'Setiap tanggal (*)'}")
    print(f" 🔹 Bulan           : {months_str if len(parsed['months']) < 12 else 'Setiap bulan (*)'}")
    print(f" 🔹 Hari            : {days_str if len(parsed['days_of_week']) < 7 else 'Setiap hari (*)'}")

    print("\n📅 Jadwal Eksekusi Berikutnya:")
    print("-" * 55)
    if not next_runs:
        print(" ⚠️ Tidak ditemukan jadwal yang cocok dalam 2 tahun ke depan.")
    else:
        for idx, run_dt in enumerate(next_runs, 1):
            cron_dow = (run_dt.weekday() + 1) % 7
            day_label = DAY_NAMES[cron_dow]
            print(f" [{idx}] {run_dt.strftime('%Y-%m-%d %H:%M')}  ({day_label})")
    print("=====================================================================\n")


def main():
    while True:
        print("=================================================")
        print(" 🗓️  CRON EXPRESSION PARSER CLI (Day 034) ")
        print("=================================================")
        print(" [1] Masukkan Ekspresi Cron Kustom")
        print(" [2] Pilih dari Contoh Preset Populer")
        print(" [3] Keluar")

        choice = input("\nPilih menu (1-3): ").strip()

        if choice == "1":
            print("\nFormat: [Menit] [Jam] [Tanggal] [Bulan] [Hari]")
            expr = input("Masukkan ekspresi cron (contoh: 0 9 * * 1-5): ").strip()
            if not expr:
                print("⚠️ Ekspresi tidak boleh kosong!\n")
                continue

        elif choice == "2":
            print("\n📌 Pilih Preset Jadwal:")
            for idx, (desc, code) in enumerate(PRESETS, 1):
                print(f" [{idx}] {code:<16} -> {desc}")
            p_choice = input("\nPilih nomor preset (1-5): ").strip()
            if not p_choice.isdigit() or not (1 <= int(p_choice) <= len(PRESETS)):
                print("Pilihan preset tidak valid!\n")
                continue
            expr = PRESETS[int(p_choice) - 1][1]

        elif choice == "3":
            print("Berhasil keluar")
            break
        else:
            print("Pilihan tidak valid!\n")
            continue

        try:
            parsed = parse_cron_expression(expr)
            next_runs = get_next_runs(parsed, count=5)
            display_schedule(parsed, next_runs)

            save_opt = input("Simpan jadwal simulasi ini ke 'cron_schedule.json'? (y/N): ").strip().lower()
            if save_opt == "y":
                output = {
                    "expression": parsed["expression"],
                    "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "next_runs": [dt.strftime("%Y-%m-%d %H:%M") for dt in next_runs]
                }
                with open("cron_schedule.json", "w", encoding="utf-8") as f:
                    json.dump(output, f, indent=4)
                print(" Disimpan ke cron_schedule.json!\n")

        except ValueError as e:
            print(f"\n Error Parsing Cron: {e}\n")


if __name__ == "__main__":
    main()