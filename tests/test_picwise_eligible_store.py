"""Judged in packages, the products a card can show wait for the caps on disk, a light copy of each
in memory (`picwise_providers.eligible_store`; the packages' plan, step 3; owner, 2026-12-05: «Ναι
άναψε τα πακέτα ... το κομμάτι που λείπει», and of the server: «ο αποθηκευτικός χώρος είναι το
δυνατό μας σημείο»).

Pinned:
- a light row answers whatever is asked of it as the row itself does (a column kept in memory or
  left on disk, whether it has one, how many, every column, equality, a copy, pickling); it cannot
  be changed, and read after its night's store is closed it says so rather than answer wrongly;
- the night's tool (`tools/prepare_catalogue.py`, the caps, the gate, the bot's candidates, the
  AI's questions, the pool, the note) gives the same in every field three ways: the feed read
  whole, judged in packages, and judged in packages with the products kept light; on both of
  Awin's formats, with shops over the most a shop shows and categories over the most a category
  keeps, a first night and the night after it (the night before's pool, the gate);
- on those feeds no column a light copy left on disk is read back (`eligible_store.HOT` holds every
  column the rules after the judging read: one missing costs time, never an answer).

Every row is local test data: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import gzip
import json
import os
import pickle
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "src", ROOT / "tools"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import test_picwise_feed_packages as fixtures  # noqa: E402
from picwise_providers import eligible_store, feed_packages, shop_cap, shop_department, state  # noqa: E402
from picwise_providers.contracts import ProviderProduct  # noqa: E402

_ENV = fixtures._ENV + ("PICWISE_FEED_LIGHT", "PICWISE_CAP_CATEGORY_MAX", "PICWISE_SHELF_JOBS")
_GOOGLE = ("advertiser_id", "advertiser_name", "id", "title", "description", "link", "image_link",
           "additional_image_link", "aw_deep_link", "google_product_category", "product_type", "gtin", "mpn", "brand",
           "identifier_exists", "availability", "price", "sale_price", "sale_price_effective_date", "condition", "color",
           "size", "item_group_id", "product_detail", "product_highlight", "shipping")
_HEADPHONES = "Electronics > Audio > Audio Components > Headphones"
_IRONING = "Home & Garden > Household Supplies > Laundry Supplies > Ironing Boards"


def _google_rows() -> list[dict[str, str]]:
    rows = []
    shops = (("Volt Store", "301"), ("Home Hub", "302"), ("Tiny Shop", "303"))
    for number in range(120):
        shop, shop_id = shops[0] if number < 70 else shops[1] if number < 110 else shops[2]
        pid = f"g{number}"
        headphones = number % 3 != 0
        rows.append({
            "advertiser_id": shop_id, "advertiser_name": shop, "id": pid,
            "title": f"Zentra {'Headphones' if headphones else 'Ironing Board'} Model{number % 17} {number}",
            "description": "A fictional product for local tests. " * 3,
            "link": f"https://shop{shop_id}.example.invalid/products/{pid}",
            "image_link": f"https://cdn.example.invalid/{pid}.jpg",
            "additional_image_link": f"https://cdn.example.invalid/{pid}-2.jpg",
            "aw_deep_link": f"https://track.example.invalid/cread.php?awinmid={shop_id}&p={pid}",
            "google_product_category": _HEADPHONES if headphones else _IRONING,
            "product_type": "Headphones" if headphones else "Ironing Boards",
            "gtin": f"50{number % 40:011d}", "mpn": f"ZX-{number % 40}", "brand": "Zentra", "identifier_exists": "yes",
            "availability": "out_of_stock" if number % 19 == 3 else "in_stock", "price": f"{15 + number}.99 GBP",
            "sale_price": f"{12 + number}.99 GBP" if number % 10 == 1 else "", "sale_price_effective_date": "",
            "condition": "refurbished" if number % 23 == 5 else "new", "color": "Black" if number % 2 else "White",
            "size": "", "item_group_id": f"grp{number // 2}", "product_detail": "", "product_highlight": "",
            "shipping": "",
        })
    return rows


def _product(raw: dict) -> ProviderProduct:
    return ProviderProduct(provider_key="awin", provider_product_id="p1", title="Zentra Kettle", brand="Zentra",
                           category_text="", product_url="https://shop.example.invalid/p1",
                           image_url="https://shop.example.invalid/p1.jpg", price_text="20.00",
                           availability_text="in stock", currency="GBP", raw=raw)


class LightRowTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.addCleanup(eligible_store.close_store)
        self.store = eligible_store.open_store(Path(self.tmp.name))
        self.raw = {"merchant_name": "Alpha Shop", "description": "A long text " * 20, "colour": "Red",
                    "ean": "5012345678900", "empty": ""}
        product = _product(dict(self.raw))
        place = self.store.put(_Row(product), {"title": "zentra kettle"})
        self.light = self.store.light(product, place)

    def test_it_answers_as_the_row_does(self) -> None:
        light = self.light.raw
        self.assertIsInstance(light, dict)
        for key in list(self.raw) + ["absent"]:
            self.assertEqual(light.get(key), self.raw.get(key), key)
            self.assertEqual(key in light, key in self.raw, key)
            if key in self.raw:
                self.assertEqual(light[key], self.raw[key], key)
        with self.assertRaises(KeyError):
            light["absent"]
        self.assertEqual(len(light), len(self.raw))
        self.assertEqual(list(light), list(self.raw))
        self.assertEqual(dict(light), self.raw)
        self.assertEqual({**light}, self.raw)
        self.assertEqual(light.copy(), self.raw)
        self.assertEqual(light, self.raw)
        self.assertEqual(pickle.loads(pickle.dumps(light)), self.raw)
        self.assertEqual(json.loads(json.dumps(light)), self.raw)
        self.assertEqual(sorted(light.items()), sorted(self.raw.items()))

    def test_only_the_hot_columns_are_in_memory_and_the_rest_counted_when_read(self) -> None:
        self.assertEqual(sorted(dict.keys(self.light.raw)), ["ean", "merchant_name"])
        self.light.raw.get("colour")
        self.assertEqual(self.store.read_back["colour"], 1)

    def test_it_cannot_be_changed(self) -> None:
        with self.assertRaises(TypeError):
            self.light.raw["merchant_name"] = "Other"
        with self.assertRaises(TypeError):
            self.light.raw.update({"x": "y"})

    def test_read_after_its_store_is_closed_it_says_so(self) -> None:
        eligible_store.close_store()
        self.assertEqual(self.light.raw.get("merchant_name"), "Alpha Shop")
        with self.assertRaises(RuntimeError):
            self.light.raw.get("colour")

    def test_the_whole_product_is_read_back(self) -> None:
        whole = eligible_store.full_product(self.light)
        self.assertEqual(whole.raw, self.raw)
        self.assertIs(type(whole.raw), dict)
        self.assertIs(eligible_store.full_product(whole), whole)


class StaleFilesTests(unittest.TestCase):
    def test_a_night_stopped_half_way_leaves_nothing_after_six_hours(self) -> None:
        import time

        with tempfile.TemporaryDirectory() as folder:
            old, new = Path(folder) / "eligible-old", Path(folder) / "eligible-new"
            for path in (old, new):
                path.mkdir()
                (path / "eligible.bin").write_bytes(b"x")
            past = time.time() - 7 * 3600
            os.utime(old, (past, past))
            keeper = state._LightKeeper(Path(folder))
            try:
                self.assertFalse(old.exists())
                self.assertTrue(new.exists())
                self.assertTrue(keeper.work.exists())
            finally:
                keeper.close()
            self.assertFalse(keeper.work.exists())


class _Row:
    """A judged row as the store keeps it (`ProviderEligibilityResult` is pickled the same)."""

    def __init__(self, product: ProviderProduct) -> None:
        self.product = product


class ThreeWaysTests(unittest.TestCase):
    """The night's tool, three ways, on the same feed and files."""

    def setUp(self) -> None:
        self.case = fixtures.FeedInPackagesTests("test_the_same_with_the_checks_a_shops_catalogue_and_the_categorys_cut")
        self.case.setUp()
        self.addCleanup(lambda: [cleanup[0](*cleanup[1], **cleanup[2]) for cleanup in self.case._cleanups[::-1]])
        saved = {name: os.environ.get(name) for name in _ENV}

        def restore() -> None:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
        self.addCleanup(restore)
        self.folder = self.case.folder
        self.switch = self.folder / "shop_cap_switch.json"
        self.switch.write_text(json.dumps({"cap": True, "most": 20, "asked": 40, "main_department": True}))
        os.environ["PICWISE_CAP_CATEGORY_MAX"] = "12"

    def _night(self, way: str, first: Path, name: str, pool: Path | None = None) -> dict:
        fixtures._fresh()
        shop_department.reset_for_tests()
        out = self.folder / f"{name}-{way}"
        out.mkdir(parents=True, exist_ok=True)
        if pool is not None and pool.exists():
            (out / "google_pool.json.gz").write_bytes(pool.read_bytes())
        jobs = out / "jobs"
        jobs.mkdir(exist_ok=True)
        os.environ["PICWISE_SHELF_JOBS"] = str(jobs)
        decisions = os.environ.get("PICWISE_CHECKS_DECISIONS")
        if decisions:
            # Each way writes its candidates beside its own copy of the decisions.
            copy = out / "decisions.json.gz"
            copy.write_bytes(Path(self.decisions).read_bytes())
            os.environ["PICWISE_CHECKS_DECISIONS"] = str(copy)
        if way == "whole":
            os.environ.pop(feed_packages.PACKAGES_ENV, None)
        else:
            os.environ[feed_packages.PACKAGES_ENV] = str(self.folder / f"packages-{name}-{way}")
        os.environ["PICWISE_FEED_LIGHT"] = "yes" if way == "light" else "no"
        import prepare_catalogue as tool

        with patch.object(feed_packages, "PACKAGE_ROWS", 23), patch.object(shop_cap, "SWITCH_FILE", self.switch), \
                patch.object(shop_department, "SWITCH_FILE", self.switch):
            code = tool.main(["--feed-file", str(first), "--out", str(out / "catalogue.json.gz"), "--static-dir", str(out)])
        self.assertEqual(code, 0)
        result = {
            "catalogue": _without(json.load(gzip.open(out / "catalogue.json.gz", "rt", encoding="utf-8")),
                                  "prepared_at", "code"),
            "note": _without(json.loads((out / "prepared.json").read_text(encoding="utf-8")),
                             "prepared_at", "packages", "written_at", "light"),
            "pool": _without(json.load(gzip.open(out / "google_pool.json.gz", "rt", encoding="utf-8")), "prepared_at"),
            "light": state.last_light(),
            "out": out,
        }
        if decisions:
            candidates = out / "candidates.json.gz"
            result["candidates"] = _without(json.load(gzip.open(candidates, "rt", encoding="utf-8")), "written_at") \
                if candidates.exists() else None
            os.environ["PICWISE_CHECKS_DECISIONS"] = decisions
        # The AI's questions, as written (a gzip file's own header holds its time).
        result["shelf"] = [gzip.decompress(path.read_bytes()) if path.suffix == ".gz" else path.read_bytes()
                           for path in sorted(jobs.glob("*"))]
        return result

    def _three_ways(self, first: Path, name: str) -> None:
        for night in (1, 2):
            results = {}
            for way in ("whole", "packages", "light"):
                pool = self.folder / f"{name}1-{way}" / "google_pool.json.gz" if night == 2 else None
                results[way] = self._night(way, first, f"{name}{night}", pool)
            whole = results["whole"]
            self.assertTrue(whole["catalogue"]["products"])
            for way in ("packages", "light"):
                for part in ("catalogue", "pool", "candidates", "shelf"):
                    self.assertEqual(results[way].get(part), whole.get(part), f"{name}, night {night}, {way}: {part}")
                for key in sorted(set(whole["note"]) | set(results[way]["note"])):
                    self.assertEqual(results[way]["note"].get(key), whole["note"].get(key),
                                     f"{name}, night {night}, {way}: the note's {key}")
            light = results["light"]["light"]
            self.assertIsNotNone(light)
            self.assertEqual(light["read_back"], {}, f"{name}, night {night}: columns read back from disk")
            self.assertGreater(light["products"], 0)
            self.assertIsNone(results["whole"]["light"])
            # The note keeps its counts: the caps did work.
            checks = whole["note"]["checks"]
            self.assertTrue(checks["shop_cap"].get("capped_shops") or checks["main_department"].get("shops_over"))

    def test_the_same_three_ways_on_awins_own_format(self) -> None:
        self.case._decisions()
        self.decisions = os.environ["PICWISE_CHECKS_DECISIONS"]
        self.case._answers(none=5, line=40)
        self.case._catalogues()
        self._three_ways(self.case.first_path, "awin")

    def test_the_same_three_ways_on_googles_format(self) -> None:
        os.environ.pop("AWIN_FEED_FILE_AWIN", None)
        os.environ.pop("PICWISE_CHECKS_DECISIONS", None)
        self.decisions = ""
        first = self.folder / "google.csv"
        fixtures._write_csv(first, _GOOGLE, _google_rows())
        self._three_ways(first, "google")


def _without(payload: dict, *keys: str) -> dict:
    return {key: value for key, value in payload.items() if key not in keys}


if __name__ == "__main__":
    unittest.main()
