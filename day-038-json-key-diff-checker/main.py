import argparse
import json
import sys
from pathlib import Path


def load_json(path: Path):
    try:
        with path.open("r", encoding="utf-8") as fh:
            return json.load(fh)
    except OSError as exc:
        raise ValueError(f"Cannot read '{path}': {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"Invalid JSON in '{path}': {exc}") from exc


def join_path(base: str, key: str) -> str:
    return f"{base}.{key}" if base else key


def join_index(base: str, index: int) -> str:
    return f"{base}[{index}]"


def values_equal(a, b) -> bool:
    """Compare JSON values strictly by type so 1 and true are not treated as equal."""
    if type(a) is not type(b):
        return False
    if isinstance(a, list):
        return len(a) == len(b) and all(values_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return a.keys() == b.keys() and all(values_equal(a[k], b[k]) for k in a)
    return a == b


def collect_leaves(value, path: str, flatten: bool) -> list:
    if not flatten:
        return [(path or "$", value)]
    if isinstance(value, dict) and value:
        items = []
        for k in sorted(value):
            items.extend(collect_leaves(value[k], join_path(path, str(k)), flatten))
        return items
    if isinstance(value, list) and value:
        items = []
        for i, item in enumerate(value):
            items.extend(collect_leaves(item, join_index(path, i), flatten))
        return items
    return [(path or "$", value)]


def diff_values(old, new, path: str, flatten: bool, atomic_lists: bool, result: dict) -> None:
    if isinstance(old, dict) and isinstance(new, dict):
        old_keys = set(old.keys())
        new_keys = set(new.keys())
        for k in sorted(new_keys - old_keys):
            for leaf_path, leaf_val in collect_leaves(new[k], join_path(path, str(k)), flatten):
                result["added"].append({"path": leaf_path, "value": leaf_val})
        for k in sorted(old_keys - new_keys):
            for leaf_path, leaf_val in collect_leaves(old[k], join_path(path, str(k)), flatten):
                result["removed"].append({"path": leaf_path, "value": leaf_val})
        for k in sorted(old_keys & new_keys):
            diff_values(old[k], new[k], join_path(path, str(k)), flatten, atomic_lists, result)
        return

    if isinstance(old, list) and isinstance(new, list) and not atomic_lists:
        common_len = min(len(old), len(new))
        for i in range(common_len):
            diff_values(old[i], new[i], join_index(path, i), flatten, atomic_lists, result)
        for i in range(common_len, len(new)):
            for leaf_path, leaf_val in collect_leaves(new[i], join_index(path, i), flatten):
                result["added"].append({"path": leaf_path, "value": leaf_val})
        for i in range(common_len, len(old)):
            for leaf_path, leaf_val in collect_leaves(old[i], join_index(path, i), flatten):
                result["removed"].append({"path": leaf_path, "value": leaf_val})
        return

    if not values_equal(old, new):
        result["modified"].append({"path": path or "$", "old": old, "new": new})


def format_text(result: dict, show_values: bool) -> str:
    added = result["added"]
    removed = result["removed"]
    modified = result["modified"]
    if not added and not removed and not modified:
        return "No differences found."

    lines = []
    if added:
        lines.append(f"Added ({len(added)}):")
        for item in added:
            if show_values:
                val = json.dumps(item["value"], ensure_ascii=True)
                lines.append(f"  + {item['path']} = {val}")
            else:
                lines.append(f"  + {item['path']}")
    if removed:
        if lines:
            lines.append("")
        lines.append(f"Removed ({len(removed)}):")
        for item in removed:
            if show_values:
                val = json.dumps(item["value"], ensure_ascii=True)
                lines.append(f"  - {item['path']} = {val}")
            else:
                lines.append(f"  - {item['path']}")
    if modified:
        if lines:
            lines.append("")
        lines.append(f"Modified ({len(modified)}):")
        for item in modified:
            if show_values:
                old_val = json.dumps(item["old"], ensure_ascii=True)
                new_val = json.dumps(item["new"], ensure_ascii=True)
                lines.append(f"  ~ {item['path']}: {old_val} -> {new_val}")
            else:
                lines.append(f"  ~ {item['path']}")
    return "\n".join(lines)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Compare two JSON files recursively and report added, removed, and modified dot-path keys."
    )
    parser.add_argument("old_file", type=Path, help="Path to the original JSON file")
    parser.add_argument("new_file", type=Path, help="Path to the updated JSON file")
    parser.add_argument(
        "-f",
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format (default: text)",
    )
    parser.add_argument(
        "-v",
        "--values",
        action="store_true",
        help="Include values in plain text output",
    )
    parser.add_argument(
        "--flatten",
        action="store_true",
        help="Expand added or removed containers into leaf dot-paths",
    )
    parser.add_argument(
        "--atomic-lists",
        action="store_true",
        help="Treat lists as single values instead of comparing elements by index",
    )
    parser.add_argument(
        "--exit-code",
        action="store_true",
        help="Exit with status 1 when differences are found",
    )
    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        old_data = load_json(args.old_file)
        new_data = load_json(args.new_file)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    diff_result = {"added": [], "removed": [], "modified": []}
    diff_values(old_data, new_data, "", args.flatten, args.atomic_lists, diff_result)

    has_changes = any(diff_result.values())
    if args.format == "json":
        payload = {
            "added": diff_result["added"],
            "removed": diff_result["removed"],
            "modified": diff_result["modified"],
            "summary": {
                "added": len(diff_result["added"]),
                "removed": len(diff_result["removed"]),
                "modified": len(diff_result["modified"]),
            },
        }
        print(json.dumps(payload, indent=2, ensure_ascii=True))
    else:
        print(format_text(diff_result, args.values))

    if args.exit_code and has_changes:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
