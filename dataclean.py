#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any, NamedTuple

Record = dict[str, Any]
NULL_TOKENS = frozenset({"", "null", "none", "nan", "n/a"})
SUPPORTED_SUFFIXES = (".csv", ".json")


class CleanResult(NamedTuple):
    records: list[Record]
    nulls_dropped: int
    duplicates_removed: int


def clean_value(value: Any) -> Any:
    if isinstance(value, str):
        text = " ".join(value.split())
        return None if text.lower() in NULL_TOKENS else text
    if isinstance(value, list):
        return [clean_value(item) for item in value]
    if isinstance(value, dict):
        return {key: clean_value(item) for key, item in value.items()}
    return value


def is_empty(value: Any) -> bool:
    return value is None or value == [] or value == {}


def clean_records(
    records: list[Record], *, drop_nulls: bool = False, dedup: bool = False
) -> CleanResult:
    cleaned: list[Record] = []
    seen: set[str] = set()
    nulls_dropped = duplicates_removed = 0
    for record in records:
        row = {key.strip(): clean_value(val) for key, val in record.items()}
        if drop_nulls and any(is_empty(val) for val in row.values()):
            nulls_dropped += 1
            continue
        if dedup:
            fingerprint = json.dumps(row, sort_keys=True, ensure_ascii=False)
            if fingerprint in seen:
                duplicates_removed += 1
                continue
            seen.add(fingerprint)
        cleaned.append(row)
    return CleanResult(cleaned, nulls_dropped, duplicates_removed)


def check_suffix(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(
            f"unsupported file type '{path.suffix}' (use .csv or .json)"
        )
    return suffix


def load_records(path: Path) -> list[Record]:
    if check_suffix(path) == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as handle:
            return [
                {key: val for key, val in row.items() if key is not None}
                for row in csv.DictReader(handle)
            ]
    with path.open(encoding="utf-8-sig") as handle:
        data = json.load(handle)
    if not isinstance(data, list) or not all(
        isinstance(item, dict) for item in data
    ):
        raise ValueError("JSON input must be a list of objects")
    return data


def save_records(records: list[Record], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if check_suffix(path) == ".json":
        with path.open("w", encoding="utf-8") as handle:
            json.dump(records, handle, indent=2, ensure_ascii=False)
            handle.write("\n")
        return
    fieldnames = list(dict.fromkeys(key for row in records for key in row))
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(records)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dataclean",
        description="Clean messy CSV/JSON files: trim, dedup, fix nulls.",
    )
    parser.add_argument(
        "--input", required=True, type=Path, help="input .csv or .json file"
    )
    parser.add_argument(
        "--output",
        type=Path,
        help="output file (default: <input>.clean.<ext>)",
    )
    parser.add_argument(
        "--drop-nulls",
        action="store_true",
        help="drop rows that contain any empty/null field",
    )
    parser.add_argument(
        "--dedup", action="store_true", help="remove duplicate rows"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    source: Path = args.input
    target: Path = args.output or source.with_name(
        f"{source.stem}.clean{source.suffix}"
    )
    try:
        check_suffix(target)
        if target.resolve() == source.resolve():
            raise ValueError("output must be different from input")
        records = load_records(source)
        result = clean_records(
            records, drop_nulls=args.drop_nulls, dedup=args.dedup
        )
        save_records(result.records, target)
    except (OSError, ValueError, csv.Error) as error:
        print(f"dataclean: error: {error}", file=sys.stderr)
        return 1

    print(
        f"Rows processed    : {len(records)}\n"
        f"Null rows dropped : {result.nulls_dropped}\n"
        f"Duplicates removed: {result.duplicates_removed}\n"
        f"Rows written      : {len(result.records)}\n"
        f"Saved to          : {target}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())