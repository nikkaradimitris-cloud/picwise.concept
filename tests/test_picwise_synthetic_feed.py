"""The feed of many more shops for the trial at the size of 600 shops (`tools/synthetic_feed.py`;
the owner, 2026-12-05: «να χωρέσουνε τουλάχιστον 600 καταστήματα»): each copy a shop of its own,
its rows with ids, barcodes (their check digit holding), part numbers and links of their own, the
rest of the row as it was. Every row is local test data: fictional shops, `.invalid` addresses.
"""
from __future__ import annotations

import csv
import gzip
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (ROOT, ROOT / "src", ROOT / "tools"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import synthetic_feed  # noqa: E402
from picwise_providers.product_identity import gtin_is_valid  # noqa: E402

_HEADER = ("advertiser_id", "advertiser_name", "id", "title", "link", "gtin", "mpn", "price")


class SyntheticFeedTests(unittest.TestCase):
    def test_each_copy_is_a_shop_of_its_own_with_rows_of_its_own(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "feed.csv"
            with source.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(_HEADER)
                writer.writerow(("301", "Volt Store", "g1", "Zentra Headphones", "https://shop.example.invalid/p/g1",
                                 "5012345678900", "ZX-1", "20.00 GBP"))
                writer.writerow(("302", "Home Hub", "h1", "Zentra Board", "https://hub.example.invalid/p?x=1",
                                 "", "", "30.00 GBP"))
            target = Path(folder) / "out.csv.gz"
            counts = synthetic_feed.make(str(source), str(target), 3)
            self.assertEqual(counts, {"rows_in": 2, "rows_out": 6, "shops_out": 6})
            with gzip.open(target, "rt", encoding="utf-8", newline="") as handle:
                rows = list(csv.DictReader(handle))
        self.assertEqual([row["advertiser_name"] for row in rows],
                         ["Volt Store", "Volt Store 1", "Volt Store 2", "Home Hub", "Home Hub 1", "Home Hub 2"])
        self.assertEqual(len({row["id"] for row in rows}), 6)
        self.assertEqual(len({row["link"] for row in rows}), 6)
        volt = [row for row in rows if row["advertiser_name"].startswith("Volt")]
        self.assertEqual(len({row["gtin"] for row in volt}), 3)
        self.assertTrue(all(gtin_is_valid(row["gtin"]) for row in volt))
        self.assertEqual([row["mpn"] for row in volt], ["ZX-1", "ZX-1-1", "ZX-1-2"])
        self.assertEqual(rows[4]["link"], "https://hub.example.invalid/p?x=1&pwcopy=1")
        self.assertEqual({row["title"] for row in volt}, {"Zentra Headphones"})

    def test_only_the_shops_up_to_a_size_are_copied(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "feed.csv"
            with source.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.writer(handle)
                writer.writerow(_HEADER)
                for number in range(3):
                    writer.writerow(("301", "Big Store", f"b{number}", "Item", f"https://big.example.invalid/{number}",
                                     "", "", "9.00 GBP"))
                writer.writerow(("302", "Small Shop", "s1", "Item", "https://small.example.invalid/1", "", "", "9.00 GBP"))
            self.assertEqual(synthetic_feed.count_shops(str(source)), {"Big Store": 3, "Small Shop": 1})
            target = Path(folder) / "out.csv.gz"
            counts = synthetic_feed.make(str(source), str(target), 4, up_to=2)
        self.assertEqual(counts, {"rows_in": 4, "rows_out": 7, "shops_out": 5})

    def test_a_check_digit_holds_for_every_length(self) -> None:
        for code in ("96385074", "036000291452", "5012345678900", "15012345678907"):
            for copy in (1, 7, 42):
                made = synthetic_feed.code_copy(code, copy)
                self.assertEqual(len(made), len(code))
                self.assertTrue(gtin_is_valid(made), (code, copy, made))
                self.assertNotEqual(made, code)


if __name__ == "__main__":
    unittest.main()
