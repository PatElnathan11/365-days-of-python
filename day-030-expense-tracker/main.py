import csv
import sqlite3
from datetime import datetime

DB_FILE = "expenses.db"
CATEGORIES = ["Makanan & Minuman", "Transportasi", "Tagihan & Utilitas", "Belanja", "Hiburan", "Lainnya"]


def get_connection() -> sqlite3.Connection:
    """Membuka koneksi ke database SQLite."""
    return sqlite3.connect(DB_FILE)


def init_db():
    """Membuat tabel transaksi dan pengaturan budget jika belum ada."""
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                amount REAL NOT NULL,
                category TEXT NOT NULL,
                description TEXT NOT NULL,
                tx_date TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
        """)
        conn.execute(
            "INSERT OR IGNORE INTO settings (key, value) VALUES ('monthly_budget', '3000000')"
        )


def format_idr(amount: float) -> str:
    """Memformat angka menjadi format mata uang Rupiah."""
    return f"Rp {amount:,.0f}".replace(",", ".")


def get_monthly_budget() -> float:
    """Mengambil nilai batas anggaran bulanan dari database."""
    with get_connection() as conn:
        row = conn.execute("SELECT value FROM settings WHERE key = 'monthly_budget'").fetchone()
        return float(row[0]) if row else 0.0


def set_monthly_budget():
    """Memperbarui batas anggaran bulanan."""
    current = get_monthly_budget()
    print(f"\n Anggaran bulanan saat ini: {format_idr(current)}")
    try:
        new_budget = float(input("Masukkan batas anggaran bulanan baru (angka saja): ").strip())
        if new_budget <= 0:
            print(" Anggaran harus lebih dari 0!\n")
            return
    except ValueError:
        print(" Input harus berupa angka!\n")
        return

    with get_connection() as conn:
        conn.execute(
            "UPDATE settings SET value = ? WHERE key = 'monthly_budget'",
            (str(new_budget),)
        )
    print(f"✅ Anggaran bulanan diperbarui menjadi {format_idr(new_budget)}!\n")


def add_expense():
    """Menambahkan catatan pengeluaran baru."""
    try:
        amount = float(input("Nominal pengeluaran (contoh: 25000): ").strip())
        if amount <= 0:
            print(" Nominal harus lebih dari 0!\n")
            return
    except ValueError:
        print(" Nominal harus berupa angka!\n")
        return

    print("\nPilih Kategori:")
    for idx, cat in enumerate(CATEGORIES, 1):
        print(f" [{idx}] {cat}")

    cat_choice = input("Nomor kategori (1-6, default 1): ").strip() or "1"
    if cat_choice.isdigit() and 1 <= int(cat_choice) <= len(CATEGORIES):
        category = CATEGORIES[int(cat_choice) - 1]
    else:
        category = "Lainnya"

    description = input("Keterangan transaksi: ").strip() or "-"
    default_date = datetime.now().strftime("%Y-%m-%d")
    tx_date = input(f"Tanggal (YYYY-MM-DD, Enter untuk {default_date}): ").strip() or default_date

    try:
        datetime.strptime(tx_date, "%Y-%m-%d")
    except ValueError:
        print("⚠️ Format tanggal tidak valid! Menggunakan tanggal hari ini.")
        tx_date = default_date

    with get_connection() as conn:
        conn.execute(
            "INSERT INTO expenses (amount, category, description, tx_date) VALUES (?, ?, ?, ?)",
            (amount, category, description, tx_date)
        )

    print(f"\n✅ Tercatat: {format_idr(amount)} untuk [{category}] ({description})\n")


def show_monthly_summary():
    """Menampilkan ringkasan pengeluaran bulan ini beserta grafik kategori."""
    current_month = datetime.now().strftime("%Y-%m")
    budget = get_monthly_budget()

    with get_connection() as conn:
        total_row = conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE strftime('%Y-%m', tx_date) = ?",
            (current_month,)
        ).fetchone()
        total_spent = float(total_row[0])

        cat_rows = conn.execute(
            """
            SELECT category, SUM(amount) as subtotal
            FROM expenses
            WHERE strftime('%Y-%m', tx_date) = ?
            GROUP BY category
            ORDER BY subtotal DESC
            """,
            (current_month,)
        ).fetchall()

        recent_rows = conn.execute(
            """
            SELECT id, tx_date, category, description, amount
            FROM expenses
            WHERE strftime('%Y-%m', tx_date) = ?
            ORDER BY tx_date DESC, id DESC
            LIMIT 8
            """,
            (current_month,)
        ).fetchall()

    remaining = budget - total_spent
    usage_pct = (total_spent / budget * 100) if budget > 0 else 0.0

    print("\n======================================================================")
    print(f"  RINGKASAN PENGELUARAN & BUDGET ({current_month}) ")
    print("======================================================================")
    print(f"  Batas Anggaran : {format_idr(budget)}")
    print(f"  Total Terpakai : {format_idr(total_spent)} ({usage_pct:.1f}%)")
    print(f"  Sisa Anggaran  : {format_idr(remaining)}")

    if usage_pct >= 100:
        print(" 🚨 PERINGATAN: Pengeluaran bulan ini telah MELEBIHI anggaran!")
    elif usage_pct >= 80:
        print(" ⚠️  PERHATIAN: Pemakaian anggaran sudah mencapai 80% lebih.")

    print("\n📈 Pengeluaran per Kategori:")
    if not cat_rows:
        print("   📭 Belum ada transaksi tercatat di bulan ini.")
    else:
        for category, subtotal in cat_rows:
            pct = (subtotal / total_spent * 100) if total_spent > 0 else 0
            bar = "█" * int((pct / 100) * 20)
            print(f"   {category:<20} | {bar:<20} | {format_idr(subtotal):>14} ({pct:>4.1f}%)")

    if recent_rows:
        print("\n Transaksi Terakhir Bulan Ini:")
        print("-" * 70)
        print(f" {'ID':<4} | {'Tanggal':<10} | {'Kategori':<18} | {'Nominal':>13} | {'Keterangan'}")
        print("-" * 70)
        for tx_id, tx_date, cat, desc, amt in recent_rows:
            print(f" {tx_id:<4} | {tx_date:<10} | {cat:<18} | {format_idr(amt):>13} | {desc}")
        print("-" * 70)

    print("======================================================================\n")


def export_to_csv():
    """Mengekspor seluruh data transaksi ke file CSV."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, tx_date, category, description, amount FROM expenses ORDER BY tx_date DESC, id DESC"
        ).fetchall()

    if not rows:
        print("\n📭 Belum ada data transaksi untuk diekspor.\n")
        return

    filename = f"expenses_export_{datetime.now().strftime('%Y%m%d')}.csv"
    with open(filename, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["ID", "Tanggal", "Kategori", "Keterangan", "Nominal"])
        writer.writerows(rows)

    print(f"\n Berhasil mengekspor {len(rows)} transaksi ke file: {filename}\n")


def main():
    init_db()
    while True:
        print("=================================================")
        print(" PERSONAL EXPENSE & BUDGET TRACKER (Day 030) ")
        print("=================================================")
        print(" [1] Catat Pengeluaran Baru")
        print(" [2] Lihat Ringkasan Bulanan & Grafik")
        print(" [3] Atur Batas Anggaran Bulanan")
        print(" [4] Export Riwayat ke CSV")
        print(" [5] Keluar")

        choice = input("\nPilih menu (1-5): ").strip()

        if choice == "1":
            add_expense()
        elif choice == "2":
            show_monthly_summary()
        elif choice == "3":
            set_monthly_budget()
        elif choice == "4":
            export_to_csv()
        elif choice == "5":
            print("Berhasil keluar")
            break
        else:
            print("Pilihan tidak valid!\n")


if __name__ == "__main__":
    main()