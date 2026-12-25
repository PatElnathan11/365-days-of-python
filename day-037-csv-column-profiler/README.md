# CSV Column Profiler

A lightweight CLI tool using the Python standard library to inspect CSV files and summarize column completeness, uniqueness, and numeric distributions.

## Usage

```text
python csv_profiler.py <file> [options]
```

Options:
- `-d`, `--delimiter`: Field delimiter character (default: `,`, supports `\t` for tabs).
- `-e`, `--encoding`: Input file encoding (default: `utf-8`).
- `--null-values`: Comma-separated list of case-insensitive values to treat as missing.
- `--json`: Print the report in JSON format.
- `-h`, `--help`: Show help message and exit.

## Examples

Profile a standard CSV file:

```bash
python csv_profiler.py sales.csv
```

Profile a tab-delimited file and output JSON:

```bash
python csv_profiler.py records.tsv -d "\t" --json
```

Specify custom missing value markers:

```bash
python csv_profiler.py survey.csv --null-values "unknown,-,n/a"
```
