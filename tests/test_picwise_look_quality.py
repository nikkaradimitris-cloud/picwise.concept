"""Why the quality of the 40 searches fell (`deployment/server/look_quality.py`): a read-only
look on copies of the meter's files and of the server's catalogue (owner, 2026-12-02: «ναι»).

Pinned here, on a prepared catalogue and meter files of the test's own (nothing is asked of
any AI and nothing leaves the machine): the meter's days are said from a week before the day
counted from; a product is one whatever its price, its first day the earliest, its verdict
that of its card seen last; what came and went is counted by shop and by search and the
wrong ones named; a card of the copy is matched to the meter's product by its shop and title
(the page's title may be the product's without its size); the kind-itself answers kept are
said for each wrong card; with the answers read the cards that leave and come are counted
with the meter's verdicts; nothing printed is a link or an id.

Every product is local test data: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import gzip
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "deployment" / "server", ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import look_quality  # noqa: E402
from fixture_support import fixture_description  # noqa: E402
from picwise_providers.ai_shelves import key_of  # noqa: E402
from picwise_providers.catalogue_memory import remember_night  # noqa: E402
from picwise_providers.contracts import ProviderFeedStatus, ProviderProduct  # noqa: E402
from picwise_providers.offer_health import build_feed_availability_context  # noqa: E402
from picwise_providers.prepared_catalogue import PreparedCatalogue, write_prepared_catalogue  # noqa: E402
from picwise_providers.search_selection import _product_concepts, _product_search_fields  # noqa: E402

KETTLES = "Home & Garden > Kitchen & Dining > Kitchen Appliances > Kettles"
DRILLS = "Hardware > Tools > Drills"
SHOP = "Fictional Store One"
LINE = f"{SHOP} via Awin"


def _product(number: int, title: str, category: str, price: float) -> ProviderProduct:
    raw = {"merchant_name": SHOP, "in_stock": "1", "description": fixture_description(),
           "gtin": f"50000000{number:05d}", "google_product_category": category}
    return ProviderProduct(
        provider_key="awin", provider_product_id=f"row-{number}", title=title, brand="Fixturon", category_text=category,
        product_url=f"https://shop.invalid/p/{number}", image_url=f"https://shop.invalid/i/{number}.jpg",
        price_text=f"{price:.2f}", availability_text="in stock", currency="GBP", raw=raw,
    )


def _catalogue(path: Path) -> PreparedCatalogue:
    products = []
    for title, category, count, base in (
        ("Fixturon Electric Kettle {n}", KETTLES, 6, 20.0),
        ("Fixturon Cordless Drill {n} 18V", DRILLS, 9, 60.0),
        # Read as drills by their shelf, and the cheapest: the meter calls them wrong.
        ("Fixturon Pilot Drill {n} for hole saws", DRILLS, 4, 3.0),
    ):
        for step in range(count):
            products.append(_product(len(products) + 1, title.format(n=step + 1), category, base + step))
    products = tuple(products)
    fields = tuple(_product_search_fields(product) for product in products)
    prepared = PreparedCatalogue(
        prepared_at=datetime.now(timezone.utc),
        feed_status=ProviderFeedStatus(
            status="provider_feed_ready", provider_key="awin", product_count=len(products), eligible_count=len(products)
        ),
        availability_context=build_feed_availability_context(products),
        products=products,
        non_new=tuple("" for _product in products),
        kinds=tuple(_product_concepts(product, product_fields) for product, product_fields in zip(products, fields)),
        eligible_count=len(products),
        shop_count=1,
        suggestions=(),
        search_fields=fields,
    )
    write_prepared_catalogue(prepared, path)
    return prepared


def _verdict(q: str, title: str, price: str, said: str, at: str, seen: str, why: str = "") -> dict:
    return {"c": f"{q}|{title}|{price}", "is": said, "why": why, "v": "1.test", "at": at, "seen": seen, "q": q,
            "title": title, "shop": LINE, "price": price}


def _meter(folder: Path) -> None:
    folder.mkdir()
    days = [
        {"day": "2026-11-18", "share": 0.9, "yes": 9, "no": 1, "unsure": 0, "not_judged": 0},
        {"day": "2026-11-20", "share": 0.95, "yes": 19, "no": 1, "unsure": 1, "not_judged": 0},
        {"day": "2026-11-27", "share": 0.9, "yes": 9, "no": 1, "unsure": 0, "not_judged": 0},
        {"day": "2026-12-02", "share": 0.6667, "yes": 8, "no": 4, "unsure": 0, "not_judged": 0},
    ]
    (folder / "days.jsonl").write_text("".join(json.dumps(day) + "\n" for day in days), encoding="utf-8")
    verdicts = [
        # The cordless drills, right from 20/11, on the last day: the third, the Recommended, too.
        *(_verdict("drill", f"Fixturon Cordless Drill {n} 18V", f"£{59 + n}.00", "yes", "2026-11-20", "2026-12-02")
          for n in range(1, 9)),
        # The first cordless drill at an older price: the same product, its first day earlier.
        _verdict("drill", "Fixturon Cordless Drill 1 18V", "£59.00", "yes", "2026-11-15", "2026-11-25"),
        # The ninth went from the first cards after 28/11.
        _verdict("drill", "Fixturon Cordless Drill 9 18V", "£68.00", "yes", "2026-11-20", "2026-11-28"),
        # The pilot drills came on 29/11, cheaper than every drill, and are wrong.
        *(_verdict("drill", f"Fixturon Pilot Drill {n} for hole saws", f"£{2 + n}.00", "no", "2026-11-29", "2026-12-02",
                   "A pilot drill bit, not a drill") for n in range(1, 5)),
        # A stand, wrong, last seen on 27/11 itself: gone.
        _verdict("drill", "Sampleworks Drill Stand", "£15.00", "no", "2026-11-20", "2026-11-27", "A stand"),
        # Another search's verdict is no product of the 40 counted here when its words are not one.
        _verdict("hole saw", "Fixturon Hole Saw", "£9.00", "no", "2026-11-29", "2026-12-02"),
    ]
    with gzip.open(folder / "verdicts.jsonl.gz", "wt", encoding="utf-8") as handle:
        for entry in verdicts:
            handle.write(json.dumps(entry) + "\n")


def _memory(path: Path, prepared: PreparedCatalogue) -> None:
    """The kettles and the cordless drills kept from 20/11, the pilot drills from 29/11."""
    older = [product for product in prepared.products if "Pilot Drill" not in product.title]
    remember_night(path, older, prepared_at=datetime(2026, 11, 20, 4, 45, tzinfo=timezone.utc))
    remember_night(path, list(prepared.products), prepared_at=datetime(2026, 11, 29, 4, 45, tzinfo=timezone.utc))


def _answers(path: Path, prepared: PreparedCatalogue) -> None:
    pilot = next(product for product in prepared.products if "Pilot Drill" in product.title)
    key = key_of(pilot.title, pilot.brand, pilot.raw)
    reading = {"is": "accessory", "what": "a pilot drill bit", "by": "test", "at": "2026-11-23"}
    with gzip.open(path, "wt", encoding="utf-8") as handle:
        handle.write(json.dumps({"k": key, "kind": "drill", "v": "test", "first": reading, "second": reading}) + "\n")


class LookQualityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        cls.catalogue = folder / "catalogue.json.gz"
        cls.prepared = _catalogue(cls.catalogue)
        _meter(folder / "meter")
        _answers(folder / "itself.jsonl.gz", cls.prepared)
        _memory(folder / "memory.sqlite", cls.prepared)
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = look_quality.main([str(cls.catalogue), "--meter", str(folder / "meter"), "--since", "2026-11-27",
                                            "--itself", str(folder / "itself.jsonl.gz"),
                                            "--memory", str(folder / "memory.sqlite")])
        cls.printed = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        from picwise_providers import state

        state._PREPARED_STATE.clear()
        state.remember_product_kinds({})
        cls.folder.cleanup()

    def test_it_ends_well_and_prints_no_link_or_id(self) -> None:
        self.assertEqual(self.status, 0, self.printed)
        self.assertNotIn("http", self.printed)
        self.assertNotIn("row-", self.printed)
        self.assertNotIn("failed", self.printed)

    def test_the_days_from_a_week_before(self) -> None:
        self.assertNotIn("2026-11-18:", self.printed)
        self.assertIn("2026-11-20: 19 of 20 cards right (95.0%); wrong 1, cannot be told 1, not judged 0; cards 21", self.printed)
        self.assertIn("2026-12-02: 8 of 12 cards right (66.7%); wrong 4, cannot be told 0, not judged 0; cards 12", self.printed)

    def test_a_product_is_one_whatever_its_price(self) -> None:
        with gzip.open(Path(self.folder.name) / "meter" / "verdicts.jsonl.gz", "rt", encoding="utf-8") as handle:
            verdicts = {entry["c"]: entry for entry in map(json.loads, handle)}
        seen = look_quality.products_seen(verdicts, ["drill", "kettle"])
        self.assertEqual(len(seen), 14)
        first = seen[("drill", "fixturon cordless drill 1 18v", "fictional store one")]
        self.assertEqual((first.first, first.last, first.price, first.shop), ("2026-11-15", "2026-12-02", "£60.00", SHOP))

    def test_what_came_and_went_by_shop_and_search(self) -> None:
        self.assertIn("the meter's last day: 2026-12-02; its products then 12 (right 8, wrong 4, cannot be told 0)", self.printed)
        self.assertIn("there on 2026-11-27 (first seen then or before, last then or after): 10 (right 9, wrong 1", self.printed)
        self.assertIn("came after 2026-11-27, there on 2026-12-02: 4 (right 0, wrong 4, cannot be told 0)", self.printed)
        self.assertIn("gone: seen on 2026-11-27 or after, not on 2026-12-02: 2 (right 1, wrong 1, cannot be told 0)", self.printed)
        self.assertIn(f"  {SHOP}: came wrong 4, gone wrong 1, came right 0, gone right 1", self.printed)
        self.assertIn('  "drill": came wrong 4, gone wrong 1, came right 0, gone right 1', self.printed)
        self.assertIn('  "drill": Fixturon Pilot Drill 1 for hole saws (Fictional Store One, £3.00), first 2026-11-29: '
                      "A pilot drill bit, not a drill", self.printed)
        self.assertIn('  "drill": Sampleworks Drill Stand (Fictional Store One, £15.00), last 2026-11-27: A stand', self.printed)
        self.assertIn('  "drill": Fixturon Cordless Drill 9 18V (Fictional Store One, £68.00), last 2026-11-28', self.printed)
        self.assertNotIn("Hole Saw", self.printed)

    def test_a_card_is_matched_by_its_shop_and_title(self) -> None:
        pool = [look_quality.Seen("boots", "Fixturon Boot", SHOP, "2026-11-20", "2026-12-02", "yes", "£40.00", "")]
        self.assertIsNotNone(look_quality.match(pool, "Fixturon Boot - UK 9", SHOP))
        self.assertIsNotNone(look_quality.match(pool, "fixturon  boot", SHOP))
        self.assertIsNone(look_quality.match(pool, "Fixturon Boot", "Another Shop"))
        self.assertIsNone(look_quality.match(pool, "Sampleworks Boot", SHOP))
        self.assertEqual(look_quality.shop_name("GamingKit via Awin"), "GamingKit")
        self.assertEqual(look_quality.shop_name("Tooled Up"), "Tooled Up")

    def test_the_searches_on_the_copy_and_the_answers_kept(self) -> None:
        self.assertIn('"drill" (drill, 13 products): 12 cards; right 8, wrong 4, cannot be told 0, not matched 0;'
                      " first kept after 2026-11-27 4", self.printed)
        self.assertIn("3.00 | Fixturon Pilot Drill 1 for hole saws | Fictional Store One | kind | kept from 2026-11-29,"
                      " the nights from 2026-11-27 + | drill: first accessory, second accessory", self.printed)
        self.assertIn('"kettle" (kettle, 6 products): 6 cards; right 0, wrong 0, cannot be told 0, not matched 6;'
                      " first kept after 2026-11-27 0", self.printed)
        self.assertIn("in all: right 8, wrong 4, cannot be told 0, not matched 6 (66.7% of those matched);"
                      " first kept after 2026-11-27 4, of them wrong 4", self.printed)

    def test_with_the_answers_read(self) -> None:
        self.assertIn("would leave a kind: 4 products (accessory 4)", self.printed)
        self.assertIn('"drill": leave 4, come 1', self.printed)
        self.assertIn("leaves: 3.00 | Fixturon Pilot Drill 1 for hole saws | Fictional Store One | kind | the meter: no",
                      self.printed)
        self.assertIn("comes: 68.00 | Fixturon Cordless Drill 9 18V | Fictional Store One | kind | the meter: yes", self.printed)
        self.assertIn("in all, cards that leave 4: wrong 4, right 0, cannot be told 0, not matched 0", self.printed)
        self.assertIn("cards that come 1: right 1, wrong 0, cannot be told 0, never judged 0", self.printed)
        self.assertIn("the 40 searches' cards right, of those judged: now 66.7%; with the answers read 100.0%,"
                      " 6 cards never judged left out", self.printed)

    def test_the_nights_a_product_was_kept(self) -> None:
        self.assertEqual(look_quality.memory_reader("")(self.prepared.products[0]), ("", ""))
        memory = str(Path(self.folder.name) / "memory.sqlite")
        # A kettle kept on both nights; a pilot drill on the second only.
        self.assertEqual(look_quality.memory_reader(memory, "2026-11-01")(self.prepared.products[0]), ("2026-11-20", "++"))
        pilot = next(product for product in self.prepared.products if "Pilot Drill" in product.title)
        self.assertEqual(look_quality.memory_reader(memory, "2026-11-01")(pilot), ("2026-11-29", "-+"))
        with tempfile.TemporaryDirectory() as folder:
            # Kept on the first and third nights, not on the second.
            gaps = str(Path(folder) / "memory.sqlite")
            for day, products in ((20, self.prepared.products), (21, self.prepared.products[1:]), (22, self.prepared.products)):
                remember_night(Path(gaps), list(products), prepared_at=datetime(2026, 11, day, 4, 45, tzinfo=timezone.utc))
            self.assertEqual(look_quality.memory_reader(gaps, "2026-11-20")(self.prepared.products[0]), ("2026-11-20", "+-+"))
            self.assertEqual(look_quality.memory_reader(gaps, "2026-11-21")(self.prepared.products[1]), ("2026-11-20", "++"))

    def test_no_answers_kept_say_so(self) -> None:
        self.assertEqual(look_quality.answers_said({}, "a key", {"drill"}, "drill"),
                         "no question kept (the asking has not reached it)")
        self.assertEqual(look_quality.answers_said({}, "", {"drill"}, "drill"), "no question (no kind of its own)")


class WrongSeenTests(unittest.TestCase):
    """Look 0 (`--wrong-days`, the daily task of 14/12): every card the meter judged wrong and last saw within
    the days asked, up to its last day, by shop and by search, the searches with the most first; `--only-wrong`
    prints it alone."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        _meter(folder / "meter")
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = look_quality.main([str(folder / "none.json.gz"), "--meter", str(folder / "meter"),
                                            "--wrong-days", "7", "--only-wrong"])
        cls.printed = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_the_wrong_cards_seen_in_the_days_asked(self) -> None:
        self.assertEqual(self.status, 0, self.printed)
        # The meter's last day is 2/12: from 26/11, the four pilot drills, the stand (27/11) and the hole saw.
        self.assertIn("look 0: the cards the meter judged wrong and saw last from 2026-11-26 to 2026-12-02: 6 of", self.printed)
        self.assertIn(f"  by shop: {SHOP} 6", self.printed)

    def test_by_search_the_most_first_with_the_reason(self) -> None:
        drill = self.printed.index('  "drill": 5')
        saw = self.printed.index('  "hole saw": 1')
        self.assertLess(drill, saw)
        self.assertIn(f"    £3.00 | Fixturon Pilot Drill 1 for hole saws | {SHOP} | A pilot drill bit, not a drill", self.printed)
        self.assertIn(f"    £15.00 | Sampleworks Drill Stand | {SHOP} | A stand", self.printed)

    def test_alone_it_reads_no_catalogue(self) -> None:
        self.assertNotIn("look 1", self.printed)
        self.assertNotIn("look 3", self.printed)


if __name__ == "__main__":
    unittest.main()
