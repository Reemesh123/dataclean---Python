# dataclean

A single-file Python CLI that cleans messy `.csv` and `.json` files: trims extra whitespace, normalizes empty/null fields, and removes duplicate records. Zero external dependencies.

## Install

Requires Python 3.9+.

```bash
git clone https://github.com/Reemesh123/dataclean.git
cd dataclean
```

## Run

```bash
python dataclean.py --input messy.csv
python dataclean.py --input messy.csv --output clean.csv --dedup --drop-nulls
python dataclean.py --input data.json --output data_clean.json --dedup
```

To convert between formats (CSV to JSON or JSON to CSV), change the extension of `--output`.

## Flags

| Flag | Description |
|------|-------------|
| `--input` | Input `.csv` or `.json` file (required) |
| `--output` | Output path (default: `<input>.clean.<ext>`) |
| `--drop-nulls` | Drop any row that contains an empty or null field |
| `--dedup` | Remove duplicate rows after cleaning |

## Cleaning rules

- Leading, trailing, and repeated whitespace in strings is collapsed to a single space.
- `""`, `null`, `none`, `nan`, and `n/a` (case-insensitive) are treated as null. They become empty cells in CSV output and `null` in JSON output.
- JSON input must be a top-level list of objects.
- Output path must differ from the input path.

## Sample output

```
Rows processed    : 120
Null rows dropped : 4
Duplicates removed: 7
Rows written      : 109
Saved to          : messy.clean.csv
```

## Test

```bash
python -m unittest -v
```