"""Products shown far under their own price of the nights before (`deployment/server/look_price_drops.py`):
a read-only look on copies of the server's catalogue and of its memory (the daily task of 9/12, PCHUB.UK's
products at £3).

Pinned here, on a prepared catalogue and a memory of the test's own (nothing leaves the machine): where a
shown product's price comes from (the shop's page after the checks, the feed's sale price in force, the
feed's usual price); a product shown at under half the price the memory held before is counted by shop
and by where its price comes from, with the night it came and the price before; one at under a tenth is
counted apart; a price many of one shop's products are shown at is listed; the shop named is told by
price band with its cheapest, with its nights in the memory, what of it left and came, tonight's by the
feed's top shelf and with a barcode, and its main category and cap from the night's note; nothing printed
is a link or an id; a catalogue that cannot be read is said, and the look still exits 0.

Every product is local test data: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "deployment" / "server", ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import look_price_drops  # noqa: E402
from fixture_support import fixture_description  # noqa: E402
from picwise_providers.catalogue_memory import remember_night  # noqa: E402
from picwise_providers.checks_applied import PRICE_SOURCE_COLUMN, SHOP_SITE  # noqa: E402
from picwise_providers.contracts import ProviderFeedStatus, ProviderProduct  # noqa: E402
from picwise_providers.offer_health import build_feed_availability_context  # noqa: E402
from picwise_providers.prepared_catalogue import PreparedCatalogue, write_prepared_catalogue  # noqa: E402
from picwise_providers.search_selection import _product_concepts, _product_search_fields  # noqa: E402

TABLETS = "Electronics > Electronics Accessories > Computer Accessories > Input Devices > Graphics Tablets"
KETTLES = "Home & Garden > Kitchen & Dining > Kitchen Appliances > Kettles"
ONE = "Fictional Store One"
TWO = "Fictional Store Two"
FIRST_NIGHT = datetime(2026, 12, 6, 4, 45, tzinfo=timezone.utc)
SECOND_NIGHT = datetime(2026, 12, 8, 19, 55, tzinfo=timezone.utc)


def _product(number: int, shop: str, title: str, category: str, price: float, **fields: str) -> ProviderProduct:
    raw = {"merchant_name": shop, "in_stock": "1", "description": fixture_description(),
           "gtin": f"50000000{number:05d}", "google_product_category": category, "price": f"{price:.2f} GBP", **fields}
    return ProviderProduct(
        provider_key="awin", provider_product_id=f"row-{number}", title=title, brand="Fixturon", category_text=category,
        product_url=f"https://shop.invalid/p/{number}", image_url=f"https://shop.invalid/i/{number}.jpg",
        price_text=f"{price:.2f}", availability_text="in stock", currency="GBP", raw=raw,
    )


def _shown_at(product: ProviderProduct, amount: float, **fields: str) -> ProviderProduct:
    return replace(product, price_text=f"{amount:.2f}", raw={**product.raw, **fields})


def _nights() -> tuple[list[ProviderProduct], list[ProviderProduct]]:
    """The first night at the shops' usual prices; the second: a sale at 3.00 of a £400 tablet (under a
    tenth), the shop's page at £150 of a £160 one (near), a kettle from £100 to £30 by its usual price
    (under half, not a tenth), and 21 pens at £3 (Fictional Store One's common low price); an old pen left, a new one without a barcode
    came."""
    tablet = _product(1, ONE, "Fixturon Pro Large graphic tablet", TABLETS, 400.0)
    near = _product(2, ONE, "Fixturon Small graphic tablet", TABLETS, 160.0)
    kettle = _product(3, TWO, "Fixturon Kettle 1.7L", KETTLES, 100.0)
    steady = _product(4, TWO, "Fixturon Kettle 1.5L", KETTLES, 40.0)
    pens = [_product(10 + step, ONE, f"Fixturon Stylus Pen {step}", TABLETS, 3.0) for step in range(21)]
    old_pen = _product(40, ONE, "Fixturon Old Pen", TABLETS, 5.0)
    new_pen = _product(41, ONE, "Fixturon New Pen", TABLETS, 3.0)
    new_pen = replace(new_pen, raw={name: value for name, value in new_pen.raw.items() if name != "gtin"})
    first = [tablet, near, kettle, steady, *pens, old_pen]
    second = [
        _shown_at(tablet, 3.0, sale_price="3.00 GBP"),
        _shown_at(near, 150.0, **{PRICE_SOURCE_COLUMN: SHOP_SITE}),
        _shown_at(kettle, 30.0, price="30.00 GBP"),
        steady,
        *pens,
        new_pen,
    ]
    return first, second


def _write(folder: Path) -> tuple[Path, Path]:
    first, second = _nights()
    memory = folder / "memory.sqlite"
    remember_night(memory, first, prepared_at=FIRST_NIGHT)
    remember_night(memory, second, prepared_at=SECOND_NIGHT)
    products = tuple(second)
    fields = tuple(_product_search_fields(product) for product in products)
    prepared = PreparedCatalogue(
        prepared_at=SECOND_NIGHT,
        feed_status=ProviderFeedStatus(
            status="provider_feed_ready", provider_key="awin", product_count=len(products), eligible_count=len(products)
        ),
        availability_context=build_feed_availability_context(products),
        products=products,
        non_new=tuple("" for _product in products),
        kinds=tuple(_product_concepts(product, product_fields) for product, product_fields in zip(products, fields)),
        eligible_count=len(products),
        shop_count=2,
        suggestions=(),
        search_fields=fields,
    )
    catalogue = folder / "catalogue.json.gz"
    write_prepared_catalogue(prepared, catalogue)
    return catalogue, memory


class LookPriceDropsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        cls.catalogue, cls.memory = _write(Path(cls.folder.name))
        note = Path(cls.folder.name) / "prepared.json"
        note.write_text(json.dumps({"categories": {"under_floor": 9, "under_floor_by_shop": [
            {"shop": TWO, "under_floor": 2}, {"shop": ONE, "under_floor": 7}]}, "checks": {
            "main_department": {"shops": [{"shop": ONE, "main": "electronics", "main_rows": 30, "rows": 40,
                                           "closed": False, "products": 24, "kept": 24}]},
            "shop_cap": {"shops": [{"shop": ONE, "kept": 24, "products": 100, "waiting_at_the_gate": 76,
                                    "kept_by_step": {"the rest": 20, "thin kinds": 0, "with a kind": 4}}]},
        }}), encoding="utf-8")
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = look_price_drops.main([str(cls.catalogue), "--memory", str(cls.memory), "--shop", ONE,
                                                "--note", str(note)])
        cls.text = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_it_exits_0_and_names_the_catalogue_and_the_memory(self) -> None:
        self.assertEqual(self.status, 0)
        self.assertIn("26 products a card can show, 2 shops", self.text)
        self.assertIn("the memory: 2 nights", self.text)

    def test_where_each_price_comes_from(self) -> None:
        self.assertIn("where the prices come from: the shop's page 1; the feed's sale price 1; the feed's usual price 24",
                      self.text)
        self.assertIn(f"{ONE}: 24; its page 1, the feed's sale price 1, the feed's usual price 22", self.text)

    def test_the_far_drops_by_shop_with_their_night_and_price_before(self) -> None:
        self.assertIn("shown at under half their price before: 2 products of 2 shops; under a tenth: 1", self.text)
        self.assertIn(f"{ONE}: 1 (the feed's sale price 1); under a tenth 1; the night each came: 2026-12-08 1", self.text)
        self.assertIn("£3.00 (the feed's sale price, since 2026-12-08), was £400.00 (2026-12-06): "
                      "Fixturon Pro Large graphic tablet | price=400.00 GBP; sale_price=3.00 GBP", self.text)
        self.assertIn(f"{TWO}: 1 (the feed's usual price 1); under a tenth 0", self.text)
        self.assertIn("£30.00 (the feed's usual price, since 2026-12-08), was £100.00 (2026-12-06): Fixturon Kettle 1.7L",
                      self.text)

    def test_a_near_price_and_a_steady_one_are_no_drop(self) -> None:
        self.assertNotIn("was £160.00", self.text)
        drops = self.text.split("shown at under half", 1)[1].split("prices under", 1)[0]
        self.assertNotIn("Fixturon Kettle 1.5L", drops)
        self.assertNotIn("Stylus Pen", drops)

    def test_a_low_price_many_of_a_shop_are_shown_at(self) -> None:
        self.assertIn("prices under £10 that 20 or more of one shop's products are shown at: 1", self.text)
        self.assertIn(f"  {ONE}: 23 at £3.00", self.text)

    def test_the_shop_named_by_band_with_its_cheapest(self) -> None:
        self.assertIn(f"{ONE}: 24 products a card can show; under £5 23, £5 to £20 0, £20 to £100 0, £100 and over 1",
                      self.text)
        self.assertIn("£150.00 (the shop's page): Fixturon Small graphic tablet | price=160.00 GBP; price_source=shop site",
                      self.text)
        self.assertIn("memory: 2026-12-06 £400.00, 2026-12-08 £3.00", self.text)
        self.assertIn(f"{ONE}, under £5, where the price comes from: the shop's page 0; the feed's sale price 1; "
                      "the feed's usual price 22", self.text)

    def test_how_the_shop_named_came_to_show_what_it_shows(self) -> None:
        self.assertIn(f"{ONE}, its last nights in the memory (rows in the feed / a card can show / kept): "
                      "2026-12-06 0/0/24; 2026-12-08 0/0/24", self.text)
        self.assertIn(f"{ONE}, in the memory: kept on 2026-12-06 and not on 2026-12-08 1; first kept on 2026-12-08 1",
                      self.text)
        self.assertIn(f"{ONE}, tonight's 24 by the feed's top shelf: Electronics 24; with a barcode 23", self.text)
        self.assertIn(f"{ONE}, its main category tonight: electronics (30 of 40 rows; closed: False); "
                      "24 a card can show, 24 of its main category", self.text)
        self.assertIn(f"{ONE}, its cap tonight: kept 24 of 100 (the rest 20, with a kind 4); waiting at the gate 76",
                      self.text)
        self.assertIn(f"{ONE}, under the lowest price of their category tonight (the owner's list, 24/11): 7 of its "
                      "products a card can show; of every shop 9", self.text)

    def test_no_link_and_no_id_is_printed(self) -> None:
        self.assertNotIn("http", self.text)
        self.assertNotIn(".invalid", self.text)
        self.assertNotIn("row-", self.text)

    def test_a_catalogue_that_cannot_be_read_is_said(self) -> None:
        broken = Path(self.folder.name) / "broken.json.gz"
        broken.write_bytes(b"not a catalogue")
        out = io.StringIO()
        with redirect_stdout(out):
            status = look_price_drops.main([str(broken)])
        self.assertEqual(status, 0)
        self.assertTrue(out.getvalue().strip())


TVS = "Electronics > Video > Televisions"
KETTLE_LINE = "Home & Garden > Kitchen & Dining > Kitchen Appliances > Kettles"


class CategoriesLookTests(unittest.TestCase):
    """The AI's categories beside the prices (`--shelves`, the daily task of 12/12: three televisions shown
    at £6.68 though the owner's list sets £80 for televisions): each product a card can show has a line,
    none or no answer yet; one shown though its line is closed or its price is under the lowest price its
    line sets is a gap, counted by shop with its line; the shop named is told by its cheapest with each
    one's line and that lowest price (the repository's own list, `data/category_switches.json`)."""

    @classmethod
    def setUpClass(cls) -> None:
        import gzip
        import os

        from picwise_providers import ai_shelves

        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        tv_cheap = _product(60, ONE, "Fixturon 43 inch 4K Smart TV", TVS, 6.68)
        tv_unasked = _product(61, ONE, "Fixturon OLED Television", TVS, 6.68)
        tv_right = _product(62, ONE, "Fixturon QLED Smart TV 65 inch", TVS, 499.0)
        kettle = _product(63, TWO, "Fixturon Kettle 1.7L", KETTLES, 40.0)
        stapler = _product(64, TWO, "Fixturon Stapler", "Office Supplies", 9.0)
        oddity = _product(65, TWO, "Fixturon Oddity", KETTLES, 20.0)
        cls.products = [tv_cheap, tv_unasked, tv_right, kettle, stapler, oddity]
        given = [(tv_cheap, TVS), (tv_right, TVS), (kettle, KETTLE_LINE), (stapler, "Office Supplies"), (oddity, "")]
        shelves = folder / "answers.jsonl.gz"
        with gzip.open(shelves, "wt", encoding="utf-8") as handle:
            for product, line in given:
                key = ai_shelves.key_of(product.title, product.brand, product.raw)
                at = "2026-12-08" if product is tv_cheap or product is oddity else "2026-12-01"
                handle.write(json.dumps({"k": key, "line": line, "tries": 1, "at": at}) + "\n")
        cls.before = os.environ.get("PICWISE_AI_SHELVES_FILE")
        os.environ["PICWISE_AI_SHELVES_FILE"] = str(shelves)
        ai_shelves.reset()
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.categories_look(cls.products, shop_named=ONE, night="2026-12-08")
        cls.text = out.getvalue()
        # The same through the command line, on a prepared catalogue of these products.
        products = tuple(cls.products)
        fields = tuple(_product_search_fields(product) for product in products)
        prepared = PreparedCatalogue(
            prepared_at=SECOND_NIGHT,
            feed_status=ProviderFeedStatus(status="provider_feed_ready", provider_key="awin",
                                           product_count=len(products), eligible_count=len(products)),
            availability_context=build_feed_availability_context(products),
            products=products,
            non_new=tuple("" for _product in products),
            kinds=tuple(_product_concepts(product, product_fields) for product, product_fields in zip(products, fields)),
            eligible_count=len(products),
            shop_count=2,
            suggestions=(),
            search_fields=fields,
        )
        catalogue = folder / "catalogue.json.gz"
        write_prepared_catalogue(prepared, catalogue)
        del os.environ["PICWISE_AI_SHELVES_FILE"]
        ai_shelves.reset()
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = look_price_drops.main([str(catalogue), "--shop", ONE, "--shelves", str(shelves)])
        cls.cli_text = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        import os

        from picwise_providers import ai_shelves

        if cls.before is None:
            os.environ.pop("PICWISE_AI_SHELVES_FILE", None)
        else:
            os.environ["PICWISE_AI_SHELVES_FILE"] = cls.before
        ai_shelves.reset()
        cls.folder.cleanup()

    def test_a_line_none_or_no_answer_yet_by_shop(self) -> None:
        self.assertIn("the AI's categories of the 6 products a card can show: a line 4, no line 1, no answer yet 1",
                      self.text)
        self.assertIn(f"  no answer yet, by shop: {ONE} 1", self.text)
        self.assertIn(f"  no line, by shop: {TWO} 1", self.text)

    def test_a_product_shown_under_its_lines_lowest_price_is_a_gap(self) -> None:
        self.assertIn(f"shown though under the lowest price their line sets: 1 ({ONE} 1)", self.text)
        self.assertIn(f"      £6.68 {ONE}: Fixturon 43 inch 4K Smart TV | {TVS} (answered 2026-12-08)", self.text)

    def test_a_product_shown_though_its_line_is_closed_is_a_gap(self) -> None:
        self.assertIn(f"shown though closed by the categories' list: 1 ({TWO} 1)", self.text)
        self.assertIn(f"      £9.00 {TWO}: Fixturon Stapler | Office Supplies (answered 2026-12-01)", self.text)

    def test_the_shop_named_by_its_cheapest_with_each_line_and_lowest_price(self) -> None:
        self.assertIn(f"{ONE}, its 24 cheapest with the AI's line and the lowest price it sets:", self.text)
        self.assertIn(f"  £6.68: Fixturon 43 inch 4K Smart TV | {TVS}; its lowest price £80 ({TVS}): UNDER IT "
                      "(answered 2026-12-08)", self.text)
        self.assertIn("  £6.68: Fixturon OLED Television | no answer yet", self.text)
        self.assertIn(f"  £499.00: Fixturon QLED Smart TV 65 inch | {TVS}; its lowest price £80 ({TVS}) "
                      "(answered 2026-12-01)\n", self.text)
        self.assertNotIn("Fixturon Kettle", self.text.split("its 24 cheapest", 1)[1])

    def test_the_answers_of_the_catalogues_own_day_are_counted(self) -> None:
        self.assertIn("answered on 2026-12-08, after the night's preparation (the scan runs at 05:20 UTC, the "
                      "preparation at 04:17): 2 of them; closed by the list 0, under their line's lowest price 1, "
                      "no line 1", self.text)

    def test_a_product_over_its_lines_lowest_price_is_no_gap(self) -> None:
        gaps = self.text.split("shown though", 1)[1].split("its 24 cheapest", 1)[0]
        self.assertNotIn("Fixturon Kettle", gaps)
        self.assertNotIn("QLED", gaps)

    def test_the_command_line_reads_the_answers_it_is_given(self) -> None:
        self.assertEqual(self.status, 0)
        self.assertIn("the AI's categories of the 6 products a card can show: a line 4, no line 1, no answer yet 1",
                      self.cli_text)
        self.assertIn(f"  £6.68: Fixturon 43 inch 4K Smart TV | {TVS}; its lowest price £80 ({TVS}): UNDER IT "
                      "(answered 2026-12-08)", self.cli_text)
        # The catalogue's own day is the one its answers are counted for (prepared 2026-12-08).
        self.assertIn("answered on 2026-12-08, after the night's preparation", self.cli_text)
        self.assertNotIn("http", self.cli_text)
        self.assertNotIn(".invalid", self.cli_text)

    def test_without_answers_it_says_so(self) -> None:
        import os

        from picwise_providers import ai_shelves

        saved = os.environ.pop("PICWISE_AI_SHELVES_FILE", None)
        ai_shelves.reset()
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                look_price_drops.categories_look(self.products, shop_named=ONE)
        finally:
            if saved is not None:
                os.environ["PICWISE_AI_SHELVES_FILE"] = saved
            ai_shelves.reset()
        self.assertIn("the AI's categories: no answers could be read", out.getvalue())


class LedgerLookTests(unittest.TestCase):
    """The checks' ledger beside the prices (`--ledger`, the daily task of 12/12): how many of the products
    a card can show it knows and with the site's price read (and read lately), by shop those with none;
    the shop named by its cheapest with each one's state, nights, the site's price and tie."""

    @classmethod
    def setUpClass(cls) -> None:
        from picwise_checks import ledger as checks_ledger
        from picwise_providers.catalogue_memory import product_key

        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        tv = _product(70, ONE, "Fixturon 43 inch 4K Smart TV", TVS, 6.68)
        mouse = _product(71, ONE, "Fixturon Mouse", TABLETS, 10.52)
        kettle = _product(72, TWO, "Fixturon Kettle 1.7L", KETTLES, 40.0)
        stranger = _product(73, ONE, "Fixturon Speaker", TABLETS, 12.0)
        cls.products = [tv, mouse, kettle, stranger]
        book = checks_ledger.Ledger()
        book.products[product_key(tv)] = checks_ledger.Product(
            shop=ONE, state="passed", asked="2026-12-11", passed_on="2026-12-11", cut_on="2026-12-09",
            feed_price="6.68")
        book.products[product_key(mouse)] = checks_ledger.Product(
            shop=ONE, state="passed", asked="2026-12-11", passed_on="2026-12-11", site_price="10.52",
            price_on="2026-12-11", tie="title", feed_price="10.52")
        book.products[product_key(kettle)] = checks_ledger.Product(
            shop=TWO, state="passed", asked="2026-12-01", passed_on="2026-12-01", site_price="40.00",
            price_on="2026-12-01", feed_price="40.00")
        cls.path = folder / "ledger.json.gz"
        checks_ledger.save(book, cls.path)
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.ledger_look(cls.products, cls.path, shop_named=ONE, night="2026-12-12")
        cls.text = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_how_many_it_knows_and_with_the_sites_price(self) -> None:
        self.assertIn("the checks' ledger: 3 products; of the 4 products a card can show, in it 3; the site's price "
                      "read 2 (on 2026-12-12 or the 2 nights before 1); none read 1", self.text)
        self.assertIn(f"  none read, by shop: {ONE} 1", self.text)

    def test_the_shop_named_by_its_cheapest_with_its_checks(self) -> None:
        self.assertIn(f"  £6.68: Fixturon 43 inch 4K Smart TV | passed; asked 2026-12-11; passed 2026-12-11; cut "
                      "2026-12-09; the site's price none read; tie -; the feed's price at its pass 6.68", self.text)
        self.assertIn("  £10.52: Fixturon Mouse | passed; asked 2026-12-11; passed 2026-12-11; cut -; the site's price "
                      "10.52 (2026-12-11); tie title; the feed's price at its pass 10.52", self.text)
        self.assertIn("  £12.00: Fixturon Speaker | not in the ledger", self.text)
        self.assertNotIn("Fixturon Kettle", self.text.split("its 24 cheapest", 1)[1])

    def test_no_link_and_no_id_is_printed(self) -> None:
        self.assertNotIn("http", self.text)
        self.assertNotIn("row-", self.text)

    def test_a_ledger_that_cannot_be_read_is_said(self) -> None:
        broken = Path(self.folder.name) / "broken-ledger.json.gz"
        broken.write_bytes(b"not a ledger")
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.ledger_look(self.products, broken, shop_named=ONE)
        self.assertIn("the checks' ledger could not be read", out.getvalue())


class DecisionsLookTests(unittest.TestCase):
    """The night's decisions of the checks beside the products the categories' list leaves out though shown
    (`--decisions`, the daily task of 12/12): which set each was in (enter, returning, passed, wait, cut) and
    the night of its pass, and the sets' sizes."""

    @classmethod
    def setUpClass(cls) -> None:
        import gzip

        from picwise_providers.catalogue_memory import product_key

        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        tv = _product(80, ONE, "Fixturon 43 inch 4K Smart TV", TVS, 6.68)
        sign = _product(81, ONE, "Fixturon Signage Display", TVS, 560.66)
        phone = _product(82, ONE, "Fixturon Feature Phone", TVS, 47.75)
        cls.products = [sign, tv, phone]
        document = {"format": "picwise-checks-decisions", "version": 1, "night": "2026-12-12",
                    "enter": [product_key(tv), "other-1"], "returning": [product_key(sign)], "passed": [],
                    "wait": {"other-2": "not checked"}, "cut": {product_key(phone): "gone"},
                    "passed_on": {"2026-12-12": [product_key(tv), product_key(sign)]}}
        cls.path = folder / "decisions.json.gz"
        with gzip.open(cls.path, "wt", encoding="utf-8") as handle:
            json.dump(document, handle)
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.decisions_look(cls.products, cls.path)
        cls.text = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_the_sets_sizes(self) -> None:
        self.assertIn("the night's decisions (2026-12-12): enter 2, returning 1, passed 0, wait 1, cut 1", self.text)

    def test_each_product_by_its_set_cheapest_first(self) -> None:
        lines = [line for line in self.text.splitlines() if line.startswith("  Fixturon")]
        self.assertEqual(lines, [
            "  Fixturon 43 inch 4K Smart TV | enter; passed on 2026-12-12",
            "  Fixturon Feature Phone | cut (gone)",
            "  Fixturon Signage Display | returning; passed on 2026-12-12",
        ])
        self.assertIn("  in all: ", self.text)
        self.assertIn("enter 1", self.text)
        self.assertIn("returning 1", self.text)

    def test_no_key_is_printed(self) -> None:
        self.assertNotIn("other-", self.text)
        self.assertNotIn("row-", self.text)

    def test_decisions_that_cannot_be_read_are_said(self) -> None:
        broken = Path(self.folder.name) / "broken-decisions.json.gz"
        broken.write_bytes(b"not decisions")
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.decisions_look(self.products, broken)
        self.assertIn("the night's decisions could not be read", out.getvalue())


class FindLookTests(unittest.TestCase):
    """The products whose title holds the words given (`--find`, the daily task of 13/12, a men's eau de
    toilette among the cards of "watches"): each with its shelves from the feed and the kinds the preparation
    read it as; a phrase no title holds is said; never a link or an id."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        cls.catalogue, _memory = _write(Path(cls.folder.name))
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = look_price_drops.main([str(cls.catalogue), "--find", "Graphic TABLET", "--find", "no such thing"])
        cls.text = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_each_product_found_with_its_shelves_and_kinds(self) -> None:
        self.assertEqual(self.status, 0)
        self.assertIn('the products whose title holds "Graphic TABLET": 2', self.text)
        self.assertIn(f"  £3.00 {ONE}: Fixturon Pro Large graphic tablet", self.text)
        self.assertIn(f"  £150.00 {ONE}: Fixturon Small graphic tablet", self.text)
        # A shelf field whole up to 160 characters (15/12: GamingKit's types are long paths of their own).
        self.assertIn("    its category: Electronics > Electronics Accessories > Computer Accessories > Input Devices > "
                      "Graphics...; google_product_category=Electronics > Electronics Accessories > Computer "
                      "Accessories > Input Devices > Graphics Tablets\n", self.text)
        # Its brand too (16/12: a shop's name at a title's start, "Starlight Beds | ... Mattress", read as the product).
        self.assertEqual(self.text.count("; read as: tablet"), 2)
        self.assertIn("    its brand: ", self.text)
        # Read again by this code, its own words' kinds and those the kinds' lists leave it (22/12: two
        # Toshiba drives storage drives by the night, doubtful read again); the AI line only with `--shelves`.
        self.assertEqual(self.text.count("    read again: its own words tablet; with the kinds' lists tablet\n"), 2)
        self.assertNotIn("its AI line", self.text)

    def test_a_phrase_no_title_holds_is_said(self) -> None:
        self.assertIn('the products whose title holds "no such thing": 0', self.text)

    def test_no_link_and_no_id_is_printed(self) -> None:
        self.assertNotIn("invalid", self.text)
        self.assertNotIn("row-", self.text)


class KindLookTests(unittest.TestCase):
    """What a kind holds (`--kind`, the daily task of 14/12, motorcycle tyres among the cards of "car
    tyres"): the products read as each kind named, by category, shelf field and shop, its cheapest first
    with their shelves and every kind each was read as; a kind nothing is read as is said; never a link
    or an id."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.folder = tempfile.TemporaryDirectory()
        cls.catalogue, _memory = _write(Path(cls.folder.name))
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = look_price_drops.main([str(cls.catalogue), "--kind", "kettle", "--kind", "no_such_kind"])
        cls.text = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_the_kind_counted_by_category_and_shop(self) -> None:
        self.assertEqual(self.status, 0)
        self.assertIn('the products read as "kettle": 2', self.text)
        self.assertIn(f"  by its category: {KETTLES} 2", self.text)
        self.assertIn(f"  by shop: {TWO} 2", self.text)

    def test_its_cheapest_first_with_every_kind(self) -> None:
        self.assertIn("  its 2 cheapest:", self.text)
        cheaper = self.text.index(f"  £30.00 {TWO}: Fixturon Kettle 1.7L")
        dearer = self.text.index(f"  £40.00 {TWO}: Fixturon Kettle 1.5L")
        self.assertLess(cheaper, dearer)
        self.assertEqual(self.text.count("    read as: kettle"), 2)

    def test_a_kind_nothing_is_read_as_is_said(self) -> None:
        self.assertIn('the products read as "no_such_kind": 0', self.text)

    def test_its_other_fields_without_codes(self) -> None:
        self.assertEqual(self.text.count("    its other fields: description="), 2)
        self.assertNotIn("gtin=", self.text)
        self.assertNotIn("50000000", self.text)

    def test_no_link_and_no_id_is_printed(self) -> None:
        self.assertNotIn("invalid", self.text)
        self.assertNotIn("row-", self.text)

    def test_other_fields_never_a_link_an_id_or_a_code(self) -> None:
        raw = {"merchant_name": "Shop", "aw_deep_link": "https://x.invalid/a", "merchant_image_url": "https://x.invalid/i",
               "merchant_product_id": "123", "ean": "5000", "product_GTIN": "5001", "size": "2.00 -17",
               "width": "205", "description": "Motorcycle tyre, see https://x.invalid/p and www.x.invalid now",
               "product_type": "Tyres"}
        said = look_price_drops.other_fields(raw)
        self.assertEqual(said, "description=Motorcycle tyre, see (link) and (link) now; size=2.00 -17; width=205")


class KindsAgainLookTests(unittest.TestCase):
    """Each product's kinds read again by the code that runs the look, against those the night's
    preparation read (`--kinds-again`, the daily task of 14/12): the products that change, by their
    kinds before and after, with examples; per kind, gained and lost; nothing when nothing changes."""

    @classmethod
    def setUpClass(cls) -> None:
        from picwise_providers.prepared_catalogue import read_prepared_catalogue_to_measure

        cls.folder = tempfile.TemporaryDirectory()
        cls.catalogue, _memory = _write(Path(cls.folder.name))
        cls.prepared = read_prepared_catalogue_to_measure(cls.catalogue)
        out = io.StringIO()
        with redirect_stdout(out):
            cls.status = look_price_drops.main([str(cls.catalogue), "--kinds-again"])
        cls.same = out.getvalue()
        # As if the night had read both kettles as toasters.
        kinds = tuple(frozenset({"toaster"}) if "Kettle" in product.title else kind
                      for product, kind in zip(cls.prepared.products, cls.prepared.kinds))
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.kinds_again_look(replace(cls.prepared, kinds=kinds))
        cls.moved = out.getvalue()
        # Past the commonest ways (none shown here), every way a product loses a kind is listed.
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.kinds_again_look(replace(cls.prepared, kinds=kinds), pairs=0)
        cls.past = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_nothing_changes_when_the_code_reads_as_the_night_did(self) -> None:
        self.assertEqual(self.status, 0)
        self.assertIn(f"the kinds read again by this code: 0 of {len(self.prepared.products)} products change", self.same)

    def test_the_products_that_change_by_their_kinds_before_and_after(self) -> None:
        self.assertIn(f"the kinds read again by this code: 2 of {len(self.prepared.products)} products change", self.moved)
        self.assertIn("  toaster -> kettle: 2", self.moved)
        cheaper = self.moved.index(f"    £30.00 {TWO}: Fixturon Kettle 1.7L | {KETTLES}")
        dearer = self.moved.index(f"    £40.00 {TWO}: Fixturon Kettle 1.5L | {KETTLES}")
        self.assertLess(cheaper, dearer)
        self.assertIn("  per kind, gained and lost: ", self.moved)
        self.assertIn("kettle +2 -0", self.moved)
        self.assertIn("toaster +0 -2", self.moved)

    def test_past_the_commonest_ways_every_way_losing_a_kind_is_listed(self) -> None:
        self.assertIn("  and 1 more ways, 2 products", self.past)
        self.assertIn("  of those, the ways a product loses a kind it was read as (1 ways, 2 products), each with its "
                      "cheapest:", self.past)
        self.assertIn("    toaster -> kettle: 2", self.past)
        self.assertIn(f"      £30.00 {TWO}: Fixturon Kettle 1.7L | {KETTLES}", self.past)

    def test_a_narrower_kind_gained_or_doubt_left_loses_no_kind(self) -> None:
        self.assertFalse(look_price_drops._loses_a_kind("shirt", "polo_shirt, shirt"))
        self.assertFalse(look_price_drops._loses_a_kind("__uncertain_kind__", "lamp"))
        self.assertFalse(look_price_drops._loses_a_kind("no kind", "__uncertain_kind__"))
        self.assertTrue(look_price_drops._loses_a_kind("t_shirt", "__uncertain_kind__"))
        self.assertTrue(look_price_drops._loses_a_kind("router", "transceiver_module"))

    def test_no_link_and_no_id_is_printed(self) -> None:
        self.assertNotIn("invalid", self.moved)
        self.assertNotIn("row-", self.moved)
        self.assertNotIn("invalid", self.past)
        self.assertNotIn("row-", self.past)


class UnreadLinesLookTests(unittest.TestCase):
    """The products on a kind's own lines that the night read as no kind (`--unread-lines`, the daily task
    of 15/12, when Google's "Perfume & Cologne" held some 1,500 products a card can show and perfume 80):
    for each kind with a list, the products whose AI line is on it, read as the kind, another kind, an
    accessory, or no kind or doubtful; the kinds with the most read as no kind first, with their cheapest
    such; read again by the runner's code too with `--kinds-again`; a product with no answer or no line is
    not counted; nothing printed is a link or an id."""

    PERFUME_LINE = "Health & Beauty > Personal Care > Cosmetics > Perfume & Cologne"
    KETTLE_LINE = "Home & Garden > Kitchen & Dining > Kitchen Appliances > Electric Kettles"

    @classmethod
    def setUpClass(cls) -> None:
        import gzip
        import os

        from picwise_providers import ai_shelves

        cls.folder = tempfile.TemporaryDirectory()
        folder = Path(cls.folder.name)
        cosmetics = "Health & Beauty > Personal Care > Cosmetics"
        unnamed = _product(70, ONE, "Fixturon Nocturne 100ml", cosmetics, 12.0)
        parfum = _product(71, ONE, "Fixturon Aurora Eau de Parfum 50ml Spray", cls.PERFUME_LINE, 15.0)
        perfume = _product(72, ONE, "Fixturon Classic Perfume 30ml", cls.PERFUME_LINE, 20.0)
        refill = _product(73, ONE, "Fixturon Classic Perfume Refill 10ml", cls.PERFUME_LINE, 8.0)
        kettle = _product(74, TWO, "Fixturon Kettle 1.7L", KETTLES, 30.0)
        thing = _product(75, TWO, "Fixturon Steel Thing", "Home & Garden", 25.0)
        unasked = _product(76, TWO, "Fixturon Unasked Thing", "Home & Garden", 5.0)
        no_line = _product(77, TWO, "Fixturon Lineless Thing", "Home & Garden", 6.0)
        products = (unnamed, parfum, perfume, refill, kettle, thing, unasked, no_line)
        # As the night read them, before the perfume knew its trade's names.
        night = (frozenset(), frozenset(), frozenset({"perfume"}), frozenset({"__accessory__"}),
                 frozenset({"kettle"}), frozenset({"__uncertain_kind__"}), frozenset(), frozenset())
        given = [(unnamed, cls.PERFUME_LINE), (parfum, cls.PERFUME_LINE), (perfume, cls.PERFUME_LINE),
                 (refill, cls.PERFUME_LINE), (kettle, cls.KETTLE_LINE), (thing, cls.KETTLE_LINE), (no_line, "")]
        shelves = folder / "answers.jsonl.gz"
        with gzip.open(shelves, "wt", encoding="utf-8") as handle:
            for product, line in given:
                key = ai_shelves.key_of(product.title, product.brand, product.raw)
                handle.write(json.dumps({"k": key, "line": line, "tries": 1, "at": "2026-12-14"}) + "\n")
        # The kinds' lists of the test's own: the repository's hold a line on several kinds' lists.
        kind_lines = folder / "kind_lines.json"
        kind_lines.write_text(json.dumps({"kinds": {"perfume": [cls.PERFUME_LINE], "kettle": [cls.KETTLE_LINE]},
                                          "exact": {}}), encoding="utf-8")
        fields = tuple(_product_search_fields(product) for product in products)
        cls.prepared = PreparedCatalogue(
            prepared_at=SECOND_NIGHT,
            feed_status=ProviderFeedStatus(status="provider_feed_ready", provider_key="awin",
                                           product_count=len(products), eligible_count=len(products)),
            availability_context=build_feed_availability_context(products),
            products=products,
            non_new=tuple("" for _product in products),
            kinds=night,
            eligible_count=len(products),
            shop_count=2,
            suggestions=(),
            search_fields=fields,
        )
        catalogue = folder / "catalogue.json.gz"
        write_prepared_catalogue(cls.prepared, catalogue)
        cls.before = {name: os.environ.get(name) for name in ("PICWISE_AI_SHELVES_FILE", "PICWISE_KIND_LINES_FILE")}
        os.environ["PICWISE_AI_SHELVES_FILE"] = str(shelves)
        os.environ["PICWISE_KIND_LINES_FILE"] = str(kind_lines)
        ai_shelves.reset()
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                look_price_drops.unread_lines_look(cls.prepared)
            cls.text = out.getvalue()
            out = io.StringIO()
            with redirect_stdout(out):
                look_price_drops.unread_lines_look(cls.prepared, again=True)
            cls.again = out.getvalue()
            os.environ.pop("PICWISE_AI_SHELVES_FILE", None)
            ai_shelves.reset()
            out = io.StringIO()
            with redirect_stdout(out):
                cls.status = look_price_drops.main([str(catalogue), "--shelves", str(shelves), "--unread-lines"])
            cls.cli_text = out.getvalue()
        finally:
            os.environ.pop("PICWISE_AI_SHELVES_FILE", None)
            os.environ.pop("PICWISE_KIND_LINES_FILE", None)
            ai_shelves.reset()
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.unread_lines_look(cls.prepared)
        cls.without = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        import os

        from picwise_providers import ai_shelves

        for name, value in cls.before.items():
            if value is None:
                os.environ.pop(name, None)
            else:
                os.environ[name] = value
        ai_shelves.reset()
        cls.folder.cleanup()

    def test_how_many_are_on_some_kinds_lines(self) -> None:
        self.assertIn("8 products a card can show, 6 on some kind's lines, 2 kinds", self.text)
        self.assertIn("  of those on some kind's lines, read as no kind or doubtful: 3 the night\n", self.text)
        self.assertIn("  of those on some kind's lines, read as no kind or doubtful: 3 the night, 2 read again\n",
                      self.again)

    def test_each_kind_by_how_the_night_read_its_lines(self) -> None:
        self.assertIn("  perfume: 2 of 4; read as it 1, as another kind 0, as an accessory 1\n", self.text)
        self.assertIn("  kettle: 1 of 2; read as it 1, as another kind 0, as an accessory 0\n", self.text)

    def test_the_most_read_as_no_kind_first_with_their_cheapest(self) -> None:
        self.assertLess(self.text.index("  perfume: 2 of 4"), self.text.index("  kettle: 1 of 2"))
        listed = self.text.split("  perfume, its 2 cheapest on its lines read as no kind or doubtful:\n", 1)[1]
        cheaper = listed.index(f"    £12.00 {ONE}: Fixturon Nocturne 100ml | Health & Beauty > Personal Care > "
                               f"Cosmetics | the AI's line: {self.PERFUME_LINE} | no kind")
        dearer = listed.index(f"    £15.00 {ONE}: Fixturon Aurora Eau de Parfum 50ml Spray")
        self.assertLess(cheaper, dearer)
        self.assertIn("    £25.00 Fictional Store Two: Fixturon Steel Thing | Home & Garden | the AI's line: "
                      f"{self.KETTLE_LINE} | __uncertain_kind__", self.text)

    def test_the_lines_the_most_read_as_no_kind_first_with_their_words(self) -> None:
        self.assertIn("  by the AI's line, the most read as no kind or doubtful first (2 lines):", self.text)
        first = self.text.index(f"    {self.PERFUME_LINE}: 2 of 4; on the lists of perfume\n")
        second = self.text.index(f"    {self.KETTLE_LINE}: 1 of 2; on the lists of kettle\n")
        self.assertLess(first, second)
        words = self.text.split(f"  {self.PERFUME_LINE}: its unread titles' commonest words: ", 1)[1].split("\n", 1)[0]
        self.assertIn("fixturon 2", words)
        self.assertIn("parfum 1", words)
        self.assertNotIn("100ml", words)
        self.assertIn(f"    £12.00 {ONE}: Fixturon Nocturne 100ml | Health & Beauty > Personal Care > Cosmetics | "
                      "no kind", self.text)

    def test_a_product_with_no_answer_or_no_line_is_not_counted(self) -> None:
        self.assertNotIn("Unasked", self.text)
        self.assertNotIn("Lineless", self.text)

    def test_read_again_by_the_runners_code(self) -> None:
        self.assertIn("  perfume: 2 of 4; read as it 1, as another kind 0, as an accessory 1 | read again: 1 of 4; "
                      "read as it 2, ", self.again)
        self.assertIn("  read as the kind, the night -> read again: perfume 1 -> 2", self.again)

    def test_the_lines_still_unread_by_the_runners_code(self) -> None:
        # The daily task of 16/12: what this code still leaves unread, line by line, the next gaps to read.
        self.assertIn("  by the AI's line, read again by this code, the most still read as no kind or doubtful first "
                      "(2 lines):", self.again)
        self.assertIn(f"    {self.PERFUME_LINE}: 1 of 4 (the night 2)\n", self.again)
        self.assertIn(f"    {self.KETTLE_LINE}: 1 of 2 (the night 1)\n", self.again)
        self.assertIn(f"  {self.PERFUME_LINE}, read again: its unread titles' commonest words: ", self.again)
        self.assertIn(f"    £12.00 {ONE}: Fixturon Nocturne 100ml | Health & Beauty > Personal Care > Cosmetics | no kind",
                      self.again)
        self.assertNotIn("read again by this code", self.text)

    def test_the_command_line_reads_the_answers_it_is_given(self) -> None:
        self.assertEqual(self.status, 0)
        self.assertIn("  perfume: 2 of 4; read as it 1, as another kind 0, as an accessory 1\n", self.cli_text)

    def test_without_answers_it_says_so(self) -> None:
        self.assertIn("the products on a kind's own lines: no answers of the AI could be read", self.without)

    def test_the_examples_of_as_many_kinds_and_lines_as_asked(self) -> None:
        import os

        from picwise_providers import ai_shelves

        os.environ["PICWISE_KIND_LINES_FILE"] = str(Path(self.folder.name) / "kind_lines.json")
        ai_shelves.reset()
        try:
            out = io.StringIO()
            with redirect_stdout(out):
                status = look_price_drops.main([str(Path(self.folder.name) / "catalogue.json.gz"), "--shelves",
                                                str(Path(self.folder.name) / "answers.jsonl.gz"), "--unread-lines",
                                                "--unread-detail", "1"])
        finally:
            os.environ.pop("PICWISE_KIND_LINES_FILE", None)
            os.environ.pop("PICWISE_AI_SHELVES_FILE", None)
            ai_shelves.reset()
        text = out.getvalue()
        self.assertEqual(status, 0)
        self.assertIn("  perfume, its 2 cheapest on its lines read as no kind or doubtful:", text)
        self.assertNotIn("  kettle, its 1 cheapest", text)
        self.assertIn(f"  {self.KETTLE_LINE}: 1 of 2", text.replace(f"    {self.KETTLE_LINE}", f"  {self.KETTLE_LINE}"))

    def test_no_link_and_no_id_is_printed(self) -> None:
        for text in (self.text, self.again, self.cli_text):
            self.assertNotIn("invalid", text)
            self.assertNotIn("row-", text)
            self.assertNotIn("http", text)


class SearchesAgainLookTests(unittest.TestCase):
    """Searches answered on the copy as the site answers them, with the night's kinds and with the kinds
    read again (`--search`, the daily task of 14/12): a search's cards before and after, a card only after
    marked "+", only before "-"; never a link or an id."""

    @classmethod
    def setUpClass(cls) -> None:
        import os

        from picwise_providers import state
        from picwise_providers.prepared_catalogue import read_prepared_catalogue_to_measure

        saved = {name: os.environ.get(name) for name in ("PICWISE_PREPARED_CATALOGUE_FILE", "PICWISE_PREPARED_MAX_AGE_HOURS")}
        cls.folder = tempfile.TemporaryDirectory()
        catalogue, _memory = _write(Path(cls.folder.name))
        prepared = read_prepared_catalogue_to_measure(catalogue)
        # As if the night had read both kettles as toasters.
        wrong = replace(prepared, kinds=tuple(frozenset({"toaster"}) if "Kettle" in product.title else kind
                                              for product, kind in zip(prepared.products, prepared.kinds)))
        cls.catalogue = Path(cls.folder.name) / "wrong.json.gz"
        write_prepared_catalogue(wrong, cls.catalogue)
        out = io.StringIO()
        try:
            with redirect_stdout(out):
                cls.status = look_price_drops.main([str(cls.catalogue), "--search", "kettle"])
        finally:
            for name, value in saved.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
            state._PREPARED_STATE.clear()
        cls.text = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.folder.cleanup()

    def test_the_search_before_and_after(self) -> None:
        self.assertEqual(self.status, 0)
        self.assertIn("the searches on the copy, before (the night's kinds) and after (the kinds read again), first 12 cards:",
                      self.text)
        # Read as toasters, the night's kettles answer nothing; read again, one card (the two sizes of one
        # kettle of one shop are one card at its cheapest, as on the site).
        self.assertIn('  "kettle": read as kettle -> kettle; found 0 -> 1', self.text)
        before, after = self.text.split("   before:")[1].split("   after:")
        self.assertNotIn("£", before)
        self.assertIn(f"    + £30.00 Fixturon Kettle 1.7L | {TWO} | kind", after)

    def test_no_link_and_no_id_is_printed(self) -> None:
        self.assertNotIn("invalid", self.text)
        self.assertNotIn("row-", self.text)


class MemoryNightsLookTests(unittest.TestCase):
    """When each product the categories' list leaves out though shown came to be shown, by the memory
    (the daily task of 13/12, the 79 the night's decisions named in none of their sets): the night its run
    of kept nights began, the night it was first kept, the nights not kept before the run."""

    @classmethod
    def setUpClass(cls) -> None:
        import sqlite3

        cls.folder = tempfile.TemporaryDirectory()
        memory = Path(cls.folder.name) / "memory.sqlite"
        back = _product(90, ONE, "Fixturon Wireless Mouse", TVS, 12.49)
        new = _product(91, ONE, "Fixturon Die-Cast Model", TVS, 34.99)
        steady = _product(92, ONE, "Fixturon Network Switch", TVS, 24.37)
        gone = _product(93, ONE, "Fixturon Old Cable", TVS, 3.0)
        late = _product(94, ONE, "Fixturon Graphics Card", TVS, 983.12)
        days = [datetime(2026, 12, day, 5, 0, tzinfo=timezone.utc) for day in (9, 10, 11, 12, 13)]
        kept = [
            [late, back, steady],
            [steady, gone],
            [steady],
            [back, new, steady],
            [back, new, steady, late],
        ]
        for day, products in zip(days, kept):
            remember_night(memory, products, prepared_at=day)
        cls.products = [late, new, steady, back, _product(95, ONE, "Fixturon Never Kept", TVS, 1.0)]
        cls.db = sqlite3.connect(f"file:{memory}?mode=ro", uri=True)
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.memory_nights_look(cls.products, cls.db)
        cls.text = out.getvalue()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.db.close()
        cls.folder.cleanup()

    def test_each_product_by_when_it_came_cheapest_first(self) -> None:
        lines = [line for line in self.text.splitlines() if line.startswith("  Fixturon")]
        self.assertEqual(lines, [
            "  Fixturon Never Kept | not in the memory",
            "  Fixturon Wireless Mouse | kept since 2026-12-12, first kept 2026-12-09, not kept the 2 nights before",
            "  Fixturon Network Switch | kept since 2026-12-09, first kept then",
            "  Fixturon Die-Cast Model | kept since 2026-12-12, first kept then",
            "  Fixturon Graphics Card | kept since 2026-12-13, first kept 2026-12-09, not kept the 3 nights before",
        ])

    def test_the_tally_and_the_memorys_nights(self) -> None:
        self.assertIn("(the memory's 5 nights, the last 2026-12-13)", self.text)
        self.assertIn("  in all: kept since 2026-12-09, new 1; kept since 2026-12-12, back after 2 nights not kept 1; "
                      "kept since 2026-12-12, new 1; kept since 2026-12-13, back after 3 nights not kept 1; "
                      "not in the memory 1", self.text)

    def test_no_key_is_printed(self) -> None:
        self.assertNotIn("row-", self.text)
        self.assertNotIn("invalid", self.text)

    def test_without_a_memory_or_products_it_says_nothing(self) -> None:
        out = io.StringIO()
        with redirect_stdout(out):
            look_price_drops.memory_nights_look(self.products, None)
            look_price_drops.memory_nights_look([], self.db)
        self.assertEqual(out.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
