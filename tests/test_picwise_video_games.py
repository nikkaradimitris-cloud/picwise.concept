"""Video games: what a game runs on says which it is, and its name may hold any word ("Video games, 2026-12-28" in
docs/PICWISE_DECISION_CONTRACT.md). The titles are written as ShopTo.Net's, 27 December 2026."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for folder in (HERE, ROOT, ROOT / "src"):
    if str(folder) not in sys.path:
        sys.path.insert(0, str(folder))

from picwise_nlu.concept_understanding import ACCESSORY_MARKER, annotate_product_concepts, understand_product_query
from picwise_nlu.game_words import with_both_names, with_its_machine
from picwise_nlu.product_concepts import broader_concepts
from picwise_providers.ai_shelves import AI_KEY_COLUMN, key_of
from picwise_providers.awin_adapter import _with_aisle
from picwise_providers.contracts import ProviderProduct
from picwise_providers.search_selection import select_provider_products_for_query
from picwise_search.general_words import general_search
from test_picwise_price_first import _ean

GAMES = "Software > Video Game Software"
CONSOLES = "Electronics > Video Game Consoles"
BESIDE = "Electronics > Video Game Console Accessories > Home Game Console Accessories"
CONTROLLERS = "Electronics > Electronics Accessories > Computer Components > Input Devices > Game Controllers"


def kinds(title: str, product_type: str = "PS5 > action", category: str = GAMES) -> set[str]:
    return set(annotate_product_concepts(product_type, category, title))


class AProductTests(unittest.TestCase):
    def test_a_game_is_its_machines_whatever_its_name_holds(self) -> None:
        for title, product_type, machine in (
            ("Elden Ring - PS5", "PS5 > role playing", {"ps5_game"}),
            ("LEGO Harry Potter Collection (Switch)", "Switch > adventure", {"switch_game"}),
            ("Watch Dogs Legion - PlayStation 4", "PS4", {"ps4_game"}),
            ("Dragon Ball Sparking Zero", "Switch 2 > fighting", {"switch_2_game"}),
            ("Football Manager 26 - Xbox Series X", "XBOX X > sports", {"xbox_series_game", "xbox_game"}),
            ("Dead Space Xbox One X|S", "XBOX DIGITAL > action", {"xbox_one_game", "xbox_series_game", "xbox_game"}),
            ("Iron Harvest (Windows 10)", "PC DIGITAL > full game", {"pc_game"}),
            ("HITMAN 2 - Gold Edition", "XBOX DIGITAL > action", {"xbox_game"}),
            ("7 Days to Die - Console Edition - PS5", "PS5 > horror", {"ps5_game"}),
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, product_type), {"video_game", *machine})

    def test_what_is_added_to_a_game_is_none(self) -> None:
        for title in (
            "RESIDENT EVIL 7: biohazard - Season Pass", "EA SPORTS FC 26 5900 FC POINTS", "Red Dead Redemption 2: 150 Gold Bars",
            "GTA Online: Whale Shark Cash Card", "The Sims 4 Snowy Escape Expansion Pack", "Forza Horizon 6: Premium Upgrade",
            "Halo Infinite: 5000 Halo Credits +600 Bonus", "Xbox Game Pass Ultimate 1 Month Membership", "Nintendo eShop Guthaben 15 \u20ac",
            "Kirby and the Forgotten Land + Star-Crossed World Nintendo Switch 2 Edition UPGRADE PACK",
        ):
            with self.subTest(title=title):
                self.assertEqual(kinds(title, "XBOX DIGITAL > download"), {ACCESSORY_MARKER})

    def test_a_console_and_what_goes_with_it(self) -> None:
        self.assertEqual(kinds("Nintendo Switch 2 Console", "Switch 2 > switch 2 console", CONSOLES), {"game_console", "switch_2_console"})
        self.assertEqual(kinds("Metroid Switch Case - Switch", "Switch > carry cases", BESIDE), {"console_case"})
        self.assertEqual(kinds("Joy-Con 2 Pair - Light Blue/Light Red - Switch 2", "Switch 2 > accessories", BESIDE), {"game_controller"})
        self.assertEqual(kinds("Joy-Con 2 Charging Grip - Switch 2", "Switch 2 > accessories", BESIDE), {ACCESSORY_MARKER})
        self.assertEqual(kinds("DualSense Wireless Controller White - PlayStation 5", "PS5 > controllers", CONTROLLERS), {"game_controller"})

    def test_a_title_says_its_machine_and_that_it_is_a_download(self) -> None:
        for title, product_type, said in (
            ("RESIDENT EVIL 7: biohazard", "XBOX DIGITAL > action", "RESIDENT EVIL 7: biohazard (Xbox download)"),
            ("Hitman 3 Xbox", "XBOX DIGITAL", "Hitman 3 Xbox (download)"),
            ("Super Mario Bros. Wonder -", "NINTENDO DIGITAL", "Super Mario Bros. Wonder (Nintendo download)"),
            ("Jitsu Squad", "PS5 > fighting", "Jitsu Squad (PS5)"),
            ("Elden Ring - PS5", "PS5", ""),
            ("Kirby Air Riders Switch 2 Download (UK - EU)", "NINTENDO DIGITAL", ""),
            ("Forza Horizon 6: Premium Upgrade", "XBOX DIGITAL", ""),
        ):
            with self.subTest(title=title):
                self.assertEqual(with_its_machine(title, product_type, GAMES), said)
        self.assertEqual(with_its_machine("DLX Stand", "PS5 > charging station", BESIDE), "")

    def test_the_row_keeps_its_machine_its_shelf_and_the_key_the_ai_was_asked_by(self) -> None:
        raw = {"merchant_name": "Fixture Games", "product_type": "XBOX DIGITAL", "merchant_category": "DOWNLOAD",
               "merchant_product_third_category": "RPG", "category_name": "Console", "google_product_category": ""}
        product = ProviderProduct(
            provider_key="awin", provider_product_id="g1", title="Digimon Survive", brand="Fixturon", category_text="Video Gaming",
            product_url="https://fixture.example.invalid/1", image_url="https://fixture.example.invalid/1.jpg", price_text="32.85",
            availability_text="in stock", currency="GBP", raw=dict(raw),
        )
        asked_by = key_of(product.title, product.brand, dict(raw))
        changed = _with_aisle(product)
        self.assertEqual(changed.raw["product_type"], "XBOX DIGITAL > role playing")
        self.assertEqual(changed.raw[AI_KEY_COLUMN], asked_by)

    def test_both_names_of_a_machine_are_found(self) -> None:
        self.assertIn("ps5", with_both_names("dualsense wireless controller - playstation 5"))
        self.assertIn("playstation 5", with_both_names("access controller - ps5"))
        self.assertEqual(with_both_names("electric psu 5v"), "electric psu 5v")


class ASearchTests(unittest.TestCase):
    def reads(self, query: str) -> tuple[str, tuple[str, ...]]:
        read = understand_product_query(query)
        return read.concept_id or "", tuple(read.filters)

    def test_a_machines_games(self) -> None:
        for query, kind, filters in (
            ("ps5 games", "ps5_game", ()),
            ("playstation 5 games", "ps5_game", ()),
            ("games for ps5", "ps5_game", ()),
            ("xbox series x games", "xbox_series_game", ()),
            ("nintendo switch games", "switch_game", ()),
            ("nintendo switch 2 games", "switch_2_game", ()),
            ("steam games", "pc_game", ()),
            ("ps5 racing games", "ps5_game", ("racing",)),
            ("elden ring ps5", "ps5_game", ("elden", "ring")),
            ("mario kart switch", "switch_game", ("mario", "kart")),
            ("fifa 26 ps5", "ps5_game", ("fc", "26")),
            ("elden ring", "video_game", ("elden", "ring")),
            ("gta 6", "video_game", ("grand", "theft", "auto", "vi")),
            ("playstation games", "video_game", ("playstation",)),
        ):
            with self.subTest(query=query):
                self.assertEqual(self.reads(query), (kind, filters))

    def test_what_goes_with_a_machine_and_other_switches(self) -> None:
        for query, kind in (
            ("ps5 controller", "game_controller"), ("ps5 headset", "headphones"), ("ps5 console", "ps5_console"), ("ps5 slim", "ps5_console"),
            ("nintendo switch 2 console", "switch_2_console"), ("nintendo switch case", "console_case"), ("network switch", "network_switch"),
            ("light switch", ""), ("8 port switch", ""), ("xbox gift card", ""), ("gaming pc", "desktop_pc"), ("engagement ring", "ring"),
            ("watch", "watch"), ("lego", "lego"), ("football", "football"), ("console table", "table"),
        ):
            with self.subTest(query=query):
                self.assertEqual(self.reads(query)[0], kind)

    def test_a_machine_alone_asks_what(self) -> None:
        self.assertEqual(general_search("PS5").searches[:2], ("ps5 console", "ps5 games"))
        self.assertEqual(general_search("nintendo switch").searches[:2], ("nintendo switch console", "nintendo switch 2 console"))
        self.assertEqual(general_search("nintendo switch 2").searches[0], "nintendo switch 2 console")
        self.assertIn("board game", general_search("games").searches)
        self.assertIsNone(general_search("ps5 games"))


def _rows(*rows: tuple[str, str, str]):
    """(title, the shop's type, Google's line) rows, cheapest first."""
    return tuple(
        ProviderProduct(
            provider_key="awin", provider_product_id=f"v{number}", title=title, brand="Fixturon", category_text=line,
            product_url=f"https://fixture.example.invalid/out/v{number}", image_url=f"https://fixture.example.invalid/img/v{number}.jpg",
            price_text=f"{20 + number}.00", availability_text="in stock", currency="GBP",
            raw={"merchant_name": "Fixture Games", "product_type": product_type, "google_product_category": line, "ean": _ean(500000120000 + number)},
        )
        for number, (title, product_type, line) in enumerate(rows, start=1)
    )


SHOP = _rows(
    ("Mario Kart Question Block Light", "MERCHANDISE", "Home & Garden > Lighting > Night Lights & Ambient Lighting"),
    ("New Mario Kart Case - Switch", "Switch > carry cases", BESIDE),
    ("Nintendo Switch Mario Kart 8 Deluxe (download)", "NINTENDO DIGITAL", GAMES),
    ("Mario Kart World Switch 2 Download", "NINTENDO DIGITAL", GAMES),
    ("Call of Duty: Modern Warfare 4 - PS5", "PS5 > shooter", GAMES),
    ("Cats on Duty: Meow Edition - PS5", "PS5 > strategy", GAMES),
    ("Dark Souls Trilogy - PS5", "PS5 > role playing", GAMES),
    ("WWE 2K26 - PS5", "PS5 > sports", GAMES),
    ("WWE 2K26 - Switch 2", "Switch 2 > wrestling", GAMES),
    ("WWE 2K26 Season Pass", "XBOX DIGITAL > season pass", GAMES),
    ("Access Controller - PS5", "PS5 > controllers", CONTROLLERS),
    ("DualSense Wireless Controller White - PlayStation 5", "PS5 > controllers", CONTROLLERS),
    ("White Compact Controller - Xbox Series X", "XBOX X > controllers", CONTROLLERS),
)


class AnswersTests(unittest.TestCase):
    def _found(self, query: str, *marks: str) -> None:
        with self.subTest(query=query):
            titles = [product.title for product in select_provider_products_for_query(query, SHOP, shown=12).selected_products]
            self.assertEqual(sorted(titles), sorted(title for title in titles if any(mark in title for mark in marks)), titles)
            for mark in marks:
                self.assertTrue(any(mark in title for title in titles), f"{mark}: {titles}")

    def test_a_games_name_asks_for_the_game(self) -> None:
        self._found("mario kart", "Mario Kart 8", "Mario Kart World")
        self._found("wwe 2k26", "WWE 2K26 - PS5", "WWE 2K26 - Switch 2")
        self._found("call of duty ps5", "Modern Warfare 4")
        self._found("dark souls ps5", "Dark Souls")

    def test_a_controller_by_either_name_of_its_machine(self) -> None:
        self._found("ps5 controller", "Access Controller", "DualSense")
        self._found("playstation 5 controller", "Access Controller", "DualSense")

    def test_every_machines_game_is_a_video_game(self) -> None:
        for kind in ("ps5_game", "ps4_game", "xbox_game", "xbox_series_game", "xbox_one_game", "switch_game", "switch_2_game", "pc_game"):
            self.assertIn("video_game", broader_concepts(kind))


if __name__ == "__main__":
    unittest.main()
