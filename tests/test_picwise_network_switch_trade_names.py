"""A network switch by the trade's own names: gigabit, PoE, managed and unmanaged switches.

The daily task of 2026-12-17, the kinds' own lines still unread with all the code (the price look's
`--unread-lines`, run 49933890950): on Google's "Hubs & Switches" the unread titles' commonest words
were gigabit, managed, ethernet, switch, PoE. The lexicon knew "network switch" and "ethernet switch"
only, and "switch" alone names a console and a light switch too, so "D-Link 8-Port Unmanaged Gigabit
Switch" named no kind. A desktop switch is not added: a KVM desktop switch is no network switch.
"""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
for path in (ROOT, SRC):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

from picwise_nlu.concept_understanding import annotate_product_concepts  # noqa: E402

HUBS = "Electronics > Networking > Hubs & Switches"


def _kinds(category: str, title: str) -> set[str]:
    return set(annotate_product_concepts("", category, title))


class NetworkSwitchNamesTests(unittest.TestCase):
    def test_the_trade_s_names_name_a_network_switch(self) -> None:
        self.assertEqual(_kinds(HUBS, "D-Link 8-Port Unmanaged Gigabit Switch"), {"network_switch"})
        self.assertEqual(_kinds(HUBS, "Netgear GS308P 8-Port Gigabit PoE Switch"), {"network_switch"})
        self.assertEqual(_kinds(HUBS, "Zyxel GS1900-8 8-Port Managed Switch"), {"network_switch"})

    def test_other_switches_are_not_network_switches(self) -> None:
        self.assertNotIn("network_switch", _kinds("Electronics > Computers > Computer Accessories",
                                                  "Aten 2-Port USB DVI KVM Desktop Switch"))
        self.assertEqual(_kinds("Electronics > Video Game Consoles", "Nintendo Switch OLED Console"),
                         {"game_console", "switch_console"})


if __name__ == "__main__":
    unittest.main()
