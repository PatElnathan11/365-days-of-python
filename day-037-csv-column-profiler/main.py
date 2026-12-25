import argparse
import csv
import json
import math
import sys


DEFAULT_NULLS = {"", "na", "n/a", "null", "none", "nan"}


def parse_number(value):
    try:
        num = float(value)
    except ValueError:
        return None
    if not math.isfinite(num):
        return None
    return num


def profile_csv(path, delimiter=",", encoding="utf-8", null_tokens=None):
    """Read a CSV file and compute per-column summary statistics."""
    tokens = DEFAULT_NULLS if null_tokens is None else null_tokens

    with open(path, mode="r", encoding=encoding, newline="") as handle:
        reader = csv.reader(handle, delimiter=delimiter)
        try:
            headers = next(reader)
        except StopIteration:
            return {"file": path, "row_count": 0, "column_count": 0, "columns": []}

        col_count = len(headers)
        stats = []
        for idx, name in enumerate(headers):
            label = name.strip() or f"column_{idx + 1}"
            stats.append({
                "name": label,
                "missing": 0,
                "unique_values": set(),
                "numeric_count": 0,
                "numeric_sum": 0.0,
                "min": None,
                "max": None,
                "all_numeric": True,
            })

        row_count = 0
        for row in reader:
            row_count += 1
            for idx in range(col_count):
                col = stats[idx]
                raw = row[idx].strip() if idx < len(row) else ""
                if raw.lower() in tokens:
                    col["missing"] += 1
                    continue

                col["unique_values"].add(raw)
                num = parse_number(raw)
                if num is None:
                    col["all_numeric"] = False
                else:
                    col["numeric_count"] += 1
                    col["numeric_sum"] += num
                    if col["min"] is None or num < col["min"]:
                        col["min"] = num
                    if col["max"] is None or num > col["max"]:
                        col["max"] = num

    columns = []
    for col in stats:
        non_missing = row_count - col["missing"]
        is_numeric = non_missing > 0 and col["all_numeric"]
        avg = (col["numeric_sum"] / col["numeric_count"]) if is_numeric else None
        columns.append({
            "name": col["name"],
            "non_missing": non_missing,
            "missing": col["missing"],
            "unique": len(col["unique_values"]),
            "type": "numeric" if is_numeric else "text",
            "min": col["min"] if is_numeric else None,
            "max": col["max"] if is_numeric else None,
            "average": avg,
        })

    return {
        "file": path,
        "row_count": row_count,
        "column_count": col_count,
        "columns": columns,
    }


def format_num(value):
    if value is None:
        return "-"
    text = f"{value:.4f}".rstrip("0").rstrip(".")
    return "0" if text == "-0" else text


def render_report(profile):
    lines = [
        f"File: {profile['file']}",
        f"Rows: {profile['row_count']}",
        f"Columns: {profile['column_count']}",
    ]
    if not profile["columns"]:
        return "\n".join(lines)

    headers = ["Column", "Missing", "Unique", "Type", "Min", "Max", "Average"]
    rows = []
    for col in profile["columns"]:
        rows.append([
            col["name"],
            str(col["missing"]),
            str(col["unique"]),
            col["type"],
            format_num(col["min"]),
            format_num(col["max"]),
            format_num(col["average"]),
        ])

    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(cell))

    def pad_row(cells):
        parts = [cells[0].ljust(widths[0])]
        parts.append(cells[1].rjust(widths[1]))
        parts.append(cells[2].rjust(widths[2]))
        parts.append(cells[3].ljust(widths[3]))
        parts.append(cells[4].rjust(widths[4]))
        parts.append(cells[5].rjust(widths[5]))
        parts.append(cells[6].rjust(widths[6]))
        return "  ".join(parts)

    lines.append("")
    lines.append(pad_row(headers))
    for row in rows:
        lines.append(pad_row(row))
    return "\n".join(lines)


def build_parser():
    parser = argparse.ArgumentParser(
        description="Inspect a CSV file and report column counts and numeric statistics."
    )
    parser.add_argument("file", help="Path to the CSV file to profile.")
    parser.add_argument(
        "-d",
        "--delimiter",
        default=",",
        help="Field delimiter character (default: ',').",
    )
    parser.add_argument(
        "-e",
        "--encoding",
        default="utf-8",
        help="File encoding (default: utf-8).",
    )
    parser.add_argument(
        "--null-values",
        default=None,
        help="Comma-separated case-insensitive tokens treated as missing.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output the profile report as JSON.",
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    delimiter = "\t" if args.delimiter == "\\t" else args.delimiter
    if len(delimiter) != 1:
        parser.error("--delimiter must be a single character.")

    null_tokens = None
    if args.null_values is not None:
        null_tokens = {item.strip().lower() for item in args.null_values.split(",")}

    try:
        profile = profile_csv(
            args.file,
            delimiter=delimiter,
            encoding=args.encoding,
            null_tokens=null_tokens,
        )
    except OSError as exc:
        print(f"Error reading file: {exc}", file=sys.stderr)
        return 1
    except UnicodeDecodeError as exc:
        print(f"Encoding error: {exc}", file=sys.stderr)
        return 1
    except csv.Error as exc:
        print(f"CSV parse error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(json.dumps(profile, indent=2))
    else:
        print(render_report(profile))
    return 0


if __name__ == "__main__":
    sys.exit(main())
