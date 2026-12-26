# JSON Key Diff Checker

A standalone Python CLI utility that recursively compares two JSON files and reports added, removed, and modified dot-path keys in plain text or JSON format.

## Usage

```text
python json_key_diff.py [OPTIONS] old_file new_file
```

Options:
- `-f, --format {text,json}`: Output format (default: `text`)
- `-v, --values`: Include values in plain text output
- `--flatten`: Expand added or removed objects and arrays into leaf dot-paths
- `--atomic-lists`: Treat lists as single values rather than comparing by index
- `--exit-code`: Exit with status `1` when differences exist (useful in scripts)
- `-h, --help`: Show help message and exit

## Examples

Compare two JSON files in plain text:

```bash
python json_key_diff.py config_old.json config_new.json
```

Show changed keys along with their values:

```bash
python json_key_diff.py config_old.json config_new.json --values
```

Output structured JSON with flattened added/removed leaf keys:

```bash
python json_key_diff.py config_old.json config_new.json --format json --flatten
```

Fail a CI check if any keys changed:

```bash
python json_key_diff.py schema_v1.json schema_v2.json --exit-code
```
