import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import dataclean


class DataCleanTests(unittest.TestCase):
    def test_clean_value_trims_and_nullifies(self) -> None:
        self.assertEqual(dataclean.clean_value("  a   b "), "a b")
        self.assertIsNone(dataclean.clean_value("  NULL "))
        self.assertIsNone(dataclean.clean_value("   "))
        self.assertEqual(dataclean.clean_value(42), 42)

    def test_dedup_and_drop_nulls_counts(self) -> None:
        records = [
            {"name": " Alice ", "city": "Delhi"},
            {"name": "Alice", "city": "Delhi  "},
            {"name": "Bob", "city": ""},
            {"name": "Carol", "city": "Pune"},
        ]
        result = dataclean.clean_records(
            records, drop_nulls=True, dedup=True
        )
        self.assertEqual(result.nulls_dropped, 1)
        self.assertEqual(result.duplicates_removed, 1)
        self.assertEqual(
            result.records,
            [
                {"name": "Alice", "city": "Delhi"},
                {"name": "Carol", "city": "Pune"},
            ],
        )

    def test_main_cleans_csv_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "messy.csv"
            target = Path(tmp) / "out" / "clean.json"
            source.write_text(
                "name,city\n Alice ,Delhi\nAlice,Delhi\nBob,\nCarol,Pune\n",
                encoding="utf-8",
            )
            buffer = io.StringIO()
            with contextlib.redirect_stdout(buffer):
                code = dataclean.main(
                    [
                        "--input", str(source),
                        "--output", str(target),
                        "--drop-nulls",
                        "--dedup",
                    ]
                )
            saved = json.loads(target.read_text(encoding="utf-8"))

        self.assertEqual(code, 0)
        self.assertIn("Rows processed    : 4", buffer.getvalue())
        self.assertIn("Duplicates removed: 1", buffer.getvalue())
        self.assertEqual(
            saved,
            [
                {"name": "Alice", "city": "Delhi"},
                {"name": "Carol", "city": "Pune"},
            ],
        )


if __name__ == "__main__":
    unittest.main()