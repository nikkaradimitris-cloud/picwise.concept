"""The words a buyer of computers, phones and printers types (found on 2026-12-26 with the categories' pages).

On the server's catalogue "16gb ram" found nothing beside 678 memory modules, "laptop 512gb ssd" was read as a
disk, "micro sd card" found 2 of 150, "wifi 6 router" a third of them, "5g phone" the phones with buttons,
"laser printer" half of them. Pinned here:

- "ram" is a name of the memory, read in a search and never in a title; beside a computer's name, with its
  number, it is part of the computer, and so is a disk; "laptop ram" is the laptop's kind, a SO-DIMM;
- "16gb ram" and "512gb ssd" are a number and what it counts, side by side in a title;
- a "Wi-Fi 6" is a standard, an "M.2" a disk's shape, a "LaserJet" a laser printer, a "bar code reader" a
  barcode scanner, a "microSDXC" a micro SD card, an "Ultra HD" television 4K;
- a "5g phone" is a smartphone; "keyboard and mouse" is the keyboard that comes with one;
- the furniture's narrower names: a dining bench, a shoe bench, a pouffe, a tallboy;
- "jewellery" is a department, not a kind: a shop typing all it sells "Men's Jewellery" sells rings.

Every product is a fixture: fictional brands and shops, `.invalid` addresses.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for path in (HERE, ROOT, ROOT / "src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import ACCESSORY_MARKER, annotate_product_concepts, understand_product_query  # noqa: E402
from picwise_providers.contracts import ProviderProduct  # noqa: E402
from picwise_providers.search_selection import select_provider_products_for_query  # noqa: E402
from test_picwise_price_first import _ean  # noqa: E402


def _products(*rows: tuple[str, str]) -> tuple[ProviderProduct, ...]:
    """(title, type) rows, each its own product, cheapest first in the order written."""
    return tuple(
        ProviderProduct(
            provider_key="awin", provider_product_id=f"c{number}", title=title, brand="Fixturon", category_text=kind,
            product_url=f"https://fixture.example.invalid/out/c{number}",
            image_url=f"https://fixture.example.invalid/img/c{number}.jpg", price_text=f"{20 + number}.00",
            availability_text="in stock", currency="GBP",
            raw={"merchant_name": f"Fixture Store {number % 3}", "product_type": kind, "ean": _ean(500000080000 + number)},
        )
        for number, (title, kind) in enumerate(rows, start=1)
    )


STOCK = _products(
    ("Fixturon Book 14\" Laptop - Core i5, 8GB RAM, 256GB SSD, Windows 11 Home", "Laptops"),
    ("Fixturon Book Pro 14\" Laptop - Core Ultra 5, 16 GB DDR5 RAM, 512GB PCIe NVMe SSD", "Laptops"),
    ("Fixturon Beast 16GB 5600MT/s DDR5 CL40 DIMM", "Memory Modules"),
    ("Testmark memory module 16 GB 1 x 16 GB DDR4 260-pin SO-DIMM", "Memory Modules"),
    ("Testmark 990 M.2 1 TB PCI Express 4.0 NVMe V-NAND MLC", "Internal Solid State Drives"),
    ("Testmark 870 2.5\" 500 GB Serial ATA III SSD", "Internal Solid State Drives"),
    ("Fixturon Archer wireless router Gigabit Ethernet Dual-band Wi-Fi 6 (802.11ax)", "Routers"),
    ("Fixturon Archer wireless router Dual-band Wi-Fi 5 (802.11ac) Cat 6 cable", "Routers"),
    ("Fixturon MFC multifunction printer Laser A4 1200 x 1200 DPI 34 ppm Wi-Fi", "Multifunction Printers"),
    ("Testmark Color LaserJet Pro 3202dn", "Laser Printers"),
    ("Testmark Handheld bar code reader 1D/2D LED Black", "Scanners"),
    ("Testmark WorkForce Flatbed & ADF scanner", "Scanners"),
    ("Fixturon MK270 keyboard Mouse included RF Wireless QWERTY UK English", "Keyboards"),
    ("Fixturon KC 1000 keyboard USB QWERTY UK English", "Keyboards"),
    ("Fixturon Easy 2.4\" Black Senior phone", "Mobile Phones"),
    ("Fixturon Star 6.7\" 5G Smartphone - 256GB, 8GB RAM, Dual SIM", "Smartphones"),
    ("Fixturon Go 128GB microSDXC Card + Adapter", "Memory Cards"),
    ("Fixturon Go 16GB Micro SDHC Class 10", "Memory Cards"),
    ("Fixturon Pro 64 GB SDXC Class 10", "Memory Cards"),
    ("Fixturon 55 55\" Ultra HD Smart TV", "Televisions"),
)


def _found(query: str, products: tuple[ProviderProduct, ...] = STOCK) -> list[str]:
    answer = select_provider_products_for_query(query, products, shown=100)
    found = tuple(answer.selected_products) + tuple(answer.more_products or ())
    return [" ".join(product.title.split()[:3]) for product in sorted(found, key=lambda product: float(product.price_text))]


class MemoryTests(unittest.TestCase):
    def test_ram_is_the_memory_in_a_search(self) -> None:
        both = ["Fixturon Beast 16GB", "Testmark memory module"]
        self.assertEqual(_found("ram"), both)
        self.assertEqual(_found("16gb ram"), both)
        self.assertEqual(_found("16gb ddr5 ram"), ["Fixturon Beast 16GB"])
        self.assertEqual(_found("laptop ram"), ["Testmark memory module"])
        self.assertEqual(_found("so-dimm"), ["Testmark memory module"])

    def test_ram_beside_a_model_s_name_is_the_products_to_say(self) -> None:
        # "elitebook 16gb ram" is the laptops that carry the words; the memory's own words name the memory.
        self.assertIsNone(understand_product_query("fixbook 16gb ram").concept_id)
        for query in ("16gb ddr4 3200mhz ram", "ecc ram 32gb", "2 x 8gb ram kit", "best ram", "ram for fixbook"):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, "ram_memory")

    def test_a_screen_s_part_is_no_television(self) -> None:
        shelf = "Electronics > Video > Televisions"
        self.assertNotIn("television", annotate_product_concepts("", shelf, "Fixturon 11.6-inch WXGA HD LED disply"))
        self.assertEqual(annotate_product_concepts("", shelf, "Fixturon 32LQ TV 81.3 cm (32\") LED display"), frozenset({"television"}))

    def test_a_tablet_s_warranty_is_no_tablet(self) -> None:
        shelf = "Electronics > Computers > Tablet Computers"
        self.assertEqual(annotate_product_concepts("Tablets", shelf, "Fixturon EXTWAR-PLUS-18 MOS-TABLET"), frozenset({ACCESSORY_MARKER}))
        self.assertEqual(annotate_product_concepts("Tablets", shelf, "Fixturon Tab A11 64 GB"), frozenset({"tablet"}))

    def test_ram_in_a_title_names_no_memory(self) -> None:
        self.assertEqual(annotate_product_concepts("", "", "Fixturon Book 14\" Laptop, 16GB RAM"), frozenset({"laptop"}))

    def test_a_computer_told_by_its_parts(self) -> None:
        pro = ["Fixturon Book Pro"]
        for query in ("laptop 16gb ram", "16gb ram laptop", "laptop 512gb ssd", "512gb ssd laptop", "laptop 16gb ram 512gb ssd", "laptop with 16gb ram"):
            with self.subTest(query=query):
                self.assertEqual(understand_product_query(query).concept_id, "laptop")
                self.assertEqual(_found(query), pro)
        self.assertEqual(understand_product_query("laptop ssd 1tb").concept_id, "storage_drive")
        self.assertEqual(understand_product_query("1tb ssd").concept_id, "storage_drive")


class ShopsWordsTests(unittest.TestCase):
    def test_what_the_shops_write_for_a_buyer_s_word(self) -> None:
        for query, found in (
            ("ssd", ["Testmark 990 M.2", "Testmark 870 2.5\""]),
            ("m.2 ssd", ["Testmark 990 M.2"]),
            ("nvme ssd", ["Testmark 990 M.2"]),
            ("wifi 6 router", ["Fixturon Archer wireless"]),
            ("wifi router", ["Fixturon Archer wireless", "Fixturon Archer wireless"]),
            ("laser printer", ["Fixturon MFC multifunction", "Testmark Color LaserJet"]),
            ("colour laser printer", ["Testmark Color LaserJet"]),
            ("barcode scanner", ["Testmark Handheld bar"]),
            ("document scanner", ["Testmark WorkForce Flatbed"]),
            ("keyboard and mouse", ["Fixturon MK270 keyboard"]),
            ("wireless keyboard and mouse set", ["Fixturon MK270 keyboard"]),
            ("micro sd card", ["Fixturon Go 128GB", "Fixturon Go 16GB"]),
            ("128gb micro sd card", ["Fixturon Go 128GB"]),
            ("4k tv", ["Fixturon 55 55\""]),
        ):
            with self.subTest(query=query):
                self.assertEqual(_found(query), found)

    def test_a_5g_phone_is_a_smartphone(self) -> None:
        # The owner's rule of 2026-10-16 stands: "mobile phone" and "phone" are the basic ones alone.
        self.assertEqual(_found("mobile phone"), ["Fixturon Easy 2.4\""])
        self.assertEqual(_found("phone"), ["Fixturon Easy 2.4\""])
        self.assertEqual(_found("smartphone"), ["Fixturon Star 6.7\""])
        self.assertEqual(_found("5g phone"), ["Fixturon Star 6.7\""])
        self.assertEqual(_found("senior phone"), ["Fixturon Easy 2.4\""])


class NumbersReadWholeTests(unittest.TestCase):
    def test_a_number_is_not_the_tail_of_another(self) -> None:
        drives = _products(("Testmark Small Disk internal hard drive 1.8 TB 10000 RPM", "Internal Hard Drives"),
                           ("Fixturon Large Disk internal hard drive 8 TB 7200 RPM", "Internal Hard Drives"))
        self.assertEqual(_found("8tb hard drive", drives), ["Fixturon Large Disk"])
        routers = _products(("Fixturon Fusion Wired router 2.5G VDSL", "Routers"), ("Fixturon Eagle Mobile router 5G NR AX3000", "Routers"))
        self.assertEqual(_found("5g router", routers), ["Fixturon Eagle Mobile"])

    def test_a_line_by_its_number(self) -> None:
        stock = _products(("Testmark Chip One Ryzen 5 7500F processor 3.7 GHz 32 MB L3 Box", "Processors"),
                          ("Testmark Chip Two Ryzen 7 7700 processor 3.8 GHz 32 MB L3 Tray", "Processors"),
                          ("Testmark Chip Three Ryzen™ 7 PRO 8700G processor 5 GHz", "Processors"))
        self.assertEqual(_found("ryzen 7 processor", stock), ["Testmark Chip Two", "Testmark Chip Three"])
        self.assertEqual(_found("ryzen 5 processor", stock), ["Testmark Chip One"])
        self.assertEqual(_found("core ultra 5 laptop"), ["Fixturon Book Pro"])

    def test_a_document_scanner_is_no_till_s(self) -> None:
        stock = _products(("Testmark LS2208 Laser Black", "Scanners"), ("Fixturon CanoScan 300 flatbed scanner", "Scanners"))
        self.assertEqual(_found("document scanner", stock), ["Fixturon CanoScan 300"])

    def test_a_laptop_s_screen_is_no_monitor(self) -> None:
        shelf = "Electronics > Video > Computer Monitors"
        self.assertNotIn("monitor", annotate_product_concepts("Monitors", shelf, "Fixturon HD IPS disply uni for"))
        self.assertEqual(annotate_product_concepts("Monitors", shelf, "Fixturon 24\" IPS display"), frozenset({"monitor"}))


class FurnitureNamesTests(unittest.TestCase):
    def test_the_part_of_a_kind_its_name_says(self) -> None:
        stock = _products(
            ("Fixturon Wooden Dining Bench Oak", "Dining Benches"), ("Fixturon Shoe Storage Bench White", "Storage Benches"),
            ("Fixturon Large Storage Ottoman Grey", "Footstools"), ("Fixturon Upholstered Pouffe", "Footstools"),
            ("Fixturon 5 Drawer Tallboy Sage", "Chests of Drawers"), ("Fixturon 3 Drawer Chest White", "Chests of Drawers"),
        )
        for query, found in (
            ("dining bench", ["Fixturon Wooden Dining"]), ("shoe bench", ["Fixturon Shoe Storage"]),
            ("storage bench", ["Fixturon Shoe Storage"]), ("pouffe", ["Fixturon Upholstered Pouffe"]),
            ("storage ottoman", ["Fixturon Large Storage"]), ("tallboy", ["Fixturon 5 Drawer"]),
            ("chest of drawers", ["Fixturon 5 Drawer", "Fixturon 3 Drawer"]),
        ):
            with self.subTest(query=query):
                self.assertEqual(_found(query, stock), found)


class JewelleryTests(unittest.TestCase):
    def test_a_shop_of_jewellery_sells_rings(self) -> None:
        shelf = "Apparel & Accessories > Jewelry > "
        self.assertEqual(annotate_product_concepts("Men's Jewellery", shelf + "Rings", "Bone Ring"), frozenset({"ring"}))
        self.assertEqual(annotate_product_concepts("Men's Jewellery", shelf + "Bracelets", "7g Silver Ribbon Bracelet"), frozenset({"bracelet"}))


if __name__ == "__main__":
    unittest.main()
