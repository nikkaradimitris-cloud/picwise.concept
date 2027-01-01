"""The two or three facts that tell one product of a page's list from the next, read from its shop's own title.

A category's page lists long titles, cut after two lines: of "Starlight Beds 7\" Deep Hybrid Memory Foam & Spring
Mattress Budget-Friendly Comfort. White - 5ft King Size Mattress (150cm by 200cm)" a phone showed neither the size
nor what the next one differs in (an outside reader's remark; owner, 2026-12-26: «φτιάξε ό,τι θεωρείς μετά από
δική σου έρευνα ότι στέκει και είναι σωστό»). So under each title its size, depth and firmness, or its screen,
memory and disk, short and always in the same order.

Only what the title says, in its own numbers: nothing is worked out, looked up or guessed, and a title that does
not say a fact goes without it. The first fact of a kind that has a number also groups the page's products
(`LEADING`): what laptops of 8GB, 16GB and 32GB cost, from the same titles.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable, Iterable

_INCHES = r"(?:\"|″|”|''|-?\s?inch(?:es)?(?!\w)|-?in(?=\s|,|$))"


@dataclass(frozen=True)
class Fact:
    """A fact as the page writes it, and the number it stands for, to put several in order."""

    text: str
    value: float = 0.0


def _number(text: str) -> float:
    return float(text.replace(",", "."))


def _plain(value: float) -> str:
    return f"{value:g}"


def _in_gb(amount: str, unit: str) -> float:
    return _number(amount) * (1024 if unit.upper() == "TB" else 1)


# ---- computers, tablets and phones ----
_NO_ROOM = r"(?!\d+(?:\.\d+)?\s?[GT]B(?!\w))"
_MEMORY = (
    re.compile(
        rf"(?<![\w./])(\d{{1,3}})\s?GB\s+(?:of\s+)?(?:{_NO_ROOM}[\w-]+\s+)?(?:RAM|(?:LP)?DDR\d\w*(?:-SDRAM)?|Memory|SDRAM)(?!\w)", re.I
    ),
    re.compile(r"(?<!\w)(?:RAM|(?:LP)?DDR\d\w*)[\s:-]+(\d{1,3})\s?GB(?!\w)", re.I),
    # "8GB 512GB SSD", "16GB/512GB SSD": the smaller number right before the disk's.
    re.compile(r"(?<![\w./])(\d{1,2})\s?GB\s?[\s/,+&|]\s?(?=(?:\d{3}\s?GB|\d(?:\.\d)?\s?TB)\s(?:[\w.-]+\s)?(?:SSD|NVMe|eMMC|HDD|UFS))", re.I),
)
_DISK = re.compile(
    rf"(?<![\w.])(\d+(?:\.\d+)?)\s?(TB|GB)\s+(?:(?!RAM|DDR|LPDDR|SDRAM){_NO_ROOM}[\w.+-]+\s+){{0,3}}?(SSD|NVMe|eMMC|HDD|UFS|Storage|ROM|Flash)(?!\w)",
    re.I,
)
_CAPACITY = re.compile(r"(?<![\w./])(\d+(?:\.\d+)?)\s?(TB|GB)(?!\w|ps|/s|\s*/\s*s)", re.I)


def _memory(title: str) -> Fact | None:
    for pattern in _MEMORY:
        found = pattern.search(title)
        if found and 1 <= int(found.group(1)) <= 512:
            return Fact(f"{found.group(1)}GB memory", float(found.group(1)))
    return None


def _disk(title: str) -> Fact | None:
    found = _DISK.search(title)
    if not found or _in_gb(found.group(1), found.group(2)) < 16:
        return None
    kind = {"ssd": "SSD", "nvme": "SSD", "hdd": "hard drive", "emmc": "eMMC"}.get(found.group(3).lower(), "storage")
    return Fact(f"{_plain(_number(found.group(1)))}{found.group(2).upper()} {kind}", _in_gb(found.group(1), found.group(2)))


def _phone_storage(title: str) -> Fact | None:
    """A tablet's or a phone's own room: its number beside "storage", else the largest one that is no memory."""
    said = _DISK.search(title)
    if said and _in_gb(said.group(1), said.group(2)) >= 16:
        return Fact(f"{_plain(_number(said.group(1)))}{said.group(2).upper()} storage", _in_gb(said.group(1), said.group(2)))
    memory = _memory(title)
    rooms = [
        (_in_gb(amount, unit), f"{_plain(_number(amount))}{unit.upper()}") for amount, unit in _CAPACITY.findall(title)
    ]
    rooms = [room for room in rooms if room[0] >= 32 and (memory is None or room[0] != memory.value)]
    if not rooms:
        return None
    value, text = max(rooms)
    return Fact(f"{text} storage", value)


def _screen(least: float, most: float) -> Callable[[str], Fact | None]:
    pattern = re.compile(rf"(?<![\w./-])(\d{{1,3}}(?:[.,]\d{{1,2}})?)\s?{_INCHES}", re.I)

    def read(title: str) -> Fact | None:
        for found in pattern.finditer(title):
            size = _number(found.group(1))
            if least <= size <= most:
                return Fact(f"{_plain(size)}-inch screen", size)
        return None

    return read


_RESOLUTIONS = (
    (re.compile(r"(?<!\w)(?:8K)(?!\w)", re.I), "8K"),
    (re.compile(r"(?<!\w)(?:4K|UHD|Ultra[\s-]?HD|3840\s?[x×]\s?2160)(?!\w)", re.I), "4K"),
    (re.compile(r"(?<!\w)(?:W?QHD|1440p|2560\s?[x×]\s?1440|3440\s?[x×]\s?1440)(?!\w)", re.I), "QHD"),
    (re.compile(r"(?<!\w)(?:Full[\s-]?HD|FHD|1080p|1920\s?[x×]\s?1080)(?!\w)", re.I), "Full HD"),
    (re.compile(r"(?<!\w)WUXGA(?!\w)", re.I), "WUXGA"),
    (re.compile(r"(?<!\w)WXGA(?!\w)", re.I), "WXGA"),
)


def _resolution(title: str) -> Fact | None:
    return next((Fact(name) for pattern, name in _RESOLUTIONS if pattern.search(title)), None)


def _found(pattern: str, text: Callable[[re.Match[str]], Fact | None]) -> Callable[[str], Fact | None]:
    compiled = re.compile(pattern, re.I)

    def read(title: str) -> Fact | None:
        found = compiled.search(title)
        return text(found) if found else None

    return read


_refresh = _found(r"(?<![\w.])(\d{2,3})\s?Hz(?!\w)", lambda found: Fact(f"{found.group(1)}Hz") if int(found.group(1)) >= 50 else None)
_panel = _found(r"(?<!\w)(OLED|QLED|Mini[\s-]?LED|IPS)(?!\w)", lambda found: Fact({"ips": "IPS", "oled": "OLED", "qled": "QLED"}.get(found.group(1).lower(), "Mini LED")))
_lumens = _found(r"(?<![\w.,])(\d{1,2}[,.]?\d{3})\s?(?:ANSI\s)?(?:lumens?|lm)(?!\w)", lambda found: Fact(f"{int(re.sub(r'[,.]', '', found.group(1))):,} lumens"))
_processor = _found(
    r"(?<!\w)(Core\W{0,2}\s?(?:Ultra\s[579X]|i[3579]|[357](?=\s))|Ryzen\W{0,2}\s?(?:AI\s)?[3579](?!\d)|Celeron|Pentium|Snapdragon|M[1-9](?=\s(?:chip|processor|Pro|Max)))",
    lambda found: Fact(re.sub(r"\s+", " ", re.sub(r"[™®]|\((?:tm|r)\)", "", found.group(1), flags=re.I)).strip()),
)


# ---- disks, cards and memory ----
def _capacity(title: str) -> Fact | None:
    """The one capacity a title says; none when it says two that differ ("256 GB, 8 GB cache")."""
    rooms = {(_in_gb(amount, unit), f"{_plain(_number(amount))}{unit.upper()}") for amount, unit in _CAPACITY.findall(title)}
    rooms = {room for room in rooms if room[0] >= 1}
    if len({value for value, _text in rooms}) != 1:
        return None
    value, text = min(rooms, key=lambda room: len(room[1]))
    return Fact(text, value)


_ddr = _found(r"(?<!\w)((?:LP)?DDR\dL?X?)(?!\w)", lambda found: Fact(found.group(1).upper().replace("X", "X")))
_speed = _found(r"(?<![\w.])(\d{4})\s?(?:MHz|MT/s)", lambda found: Fact(f"{found.group(1)}MHz"))
_laptop_memory = _found(r"(?<!\w)SO-?\s?DIMM", lambda _found_: Fact("for laptops"))
_drive_kind = _found(
    r"(?<!\w)(NVMe|M\.2|external|portable|SATA|Serial ATA|SAS)(?!\w)",
    lambda found: Fact({"nvme": "NVMe", "m.2": "M.2", "serial ata": "SATA", "sata": "SATA", "sas": "SAS"}.get(found.group(1).lower(), "external")),
)
_card_kind = _found(r"(?<!\w)(micro\s?SD(?:XC|HC)?|SD(?:XC|HC)?|CFexpress|CompactFlash)(?!\w)", lambda found: Fact(re.sub(r"(?i)^micro\s?sd", "microSD", found.group(1))))


# ---- networks ----
_wifi = _found(r"(?<!\w)Wi[\s-]?Fi\s?([4-7]E?)(?!\w)", lambda found: Fact(f"Wi-Fi {found.group(1).upper()}"))
_bands = _found(r"(?<!\w)(dual|tri|quad)[\s-]?band", lambda found: Fact(f"{found.group(1).capitalize()}-band"))
_ports = _found(r"(?<![\w.])(\d{1,2})[\s-]?ports?(?!\w)", lambda found: Fact(f"{int(found.group(1))} ports", float(found.group(1))) if int(found.group(1)) > 1 else None)
_poe = _found(r"(?<!\w)PoE(?!\w)", lambda _found_: Fact("PoE"))
_socket = _found(r"(?<!\w)(?:Socket\s)?(AM[45]|LGA\s?\d{4})(?!\w)", lambda found: Fact(found.group(1).upper().replace("LGA", "LGA ").replace("  ", " ")))
_board = _found(r"(?<!\w)(E-?ATX|micro[\s-]?ATX|mATX|mini[\s-]?ITX|ATX|ITX)(?!\w)", lambda found: Fact({"m": "micro ATX", "e": "E-ATX", "a": "ATX", "i": "mini ITX"}[found.group(1)[0].lower()] if "itx" not in found.group(1).lower() else "mini ITX"))


# ---- tyres ----
_tyre_size = _found(
    r"(?<!\d)(\d{3})\s?/\s?(\d{2})\s*(?:Z?R|-)\s*(\d{2})(C?)(?!\d)", lambda found: Fact(f"{found.group(1)}/{found.group(2)} R{found.group(3)}{found.group(4).upper()}")
)
_tyre_load = _found(r"R\s?\d{2}C?\s*\(?\s*(\d{2,3}(?:/\d{2,3})?\s?[HJ-NP-WYZ])(?![A-Za-z\d])", lambda found: Fact(f"load and speed {found.group(1).replace(' ', '').upper()}"))
# The year it was made, as its "DOT" mark says it: the cheapest 19 inch tyre of 1 January 2027, a third of the price of its size, was of 2022.
_tyre_year = _found(r"(?<![A-Za-z])DOT\W{0,2}(20[12]\d)(?!\d)", lambda found: Fact(f"made in {found.group(1)}"))
_tyre_kind = _found(r"(?<!\w)(run[\s-]?flat|all[\s-]season|winter)(?!\w)", lambda found: Fact({"r": "Run flat", "a": "All season", "w": "Winter"}[found.group(1)[0].lower()]))


# ---- mattresses and scents ----
def _bed_size(title: str) -> Fact | None:
    found = re.search(r"(?<![\d.])(\d{2,3})\s?(?:cm)?\s?(?:x|by|×)\s?(\d{2,3})\s?cm(?!\w)", title, re.I)
    if not found:
        return None
    wide, long = sorted((int(found.group(1)), int(found.group(2))))
    if not (60 <= wide <= 200 and 150 <= long <= 220):
        return None
    return Fact(f"{wide} x {long} cm", wide * 1000 + long)


def _depth(title: str) -> Fact | None:
    found = re.search(rf"(?<![\w.])(\d{{1,2}}(?:\.\d+)?)\s?(cm|{_INCHES})\s?(?:\(\d{{1,2}}\s?cm\)\s?)?deep(?!\w)", title, re.I)
    if not found:
        return None
    unit = "cm" if found.group(2).lower() == "cm" else "inches"
    return Fact(f"{_plain(_number(found.group(1)))} {unit} deep")


_FIRMNESS = re.compile(
    r"(?<!\w)(?:(medium)[\s-]+(firm|soft)|(firm|medium|soft)(?=\s+(?:mattress|orthopaedic|ortho|support|\d)|\s*$|\s*[-–/,]))(?!\w)", re.I
)


def _firmness(title: str) -> Fact | None:
    found = _FIRMNESS.search(title)
    if not found:
        return None
    return Fact(f"{found.group(1)} {found.group(2)}".capitalize() if found.group(1) else found.group(3).capitalize())


_filling = _found(
    r"(?<!\w)(pocket\s?(?:sprung|springs?)|hybrid|memory\s?foam|reflex\s?foam|latex|open\s?coil)(?!\w)",
    lambda found: Fact({"p": "Pocket springs", "h": "Hybrid", "m": "Memory foam", "r": "Reflex foam", "l": "Latex", "o": "Open coil"}[found.group(1)[0].lower()]),
)
_millilitres = _found(r"(?<![\w.])(\d{1,3}(?:\.\d)?)\s?ml(?!\w)", lambda found: Fact(f"{found.group(1)} ml", _number(found.group(1))))
_scent = _found(
    r"(?<!\w)(eau de parfum|edp|eau de toilette|edt|eau de cologne|extrait|body (?:mist|spray)|gift set)(?!\w)",
    lambda found: Fact(
        {"edp": "Eau de parfum", "edt": "Eau de toilette", "extrait": "Extrait de parfum"}.get(found.group(1).lower(), found.group(1).capitalize())
    ),
)


# ---- tools ----
_volts = _found(
    r"(?<![\w./-])(\d{1,2}(?:\.\d)?|110|230|240)\s?v(?:olts?)?(?![\w/])",
    lambda found: Fact(f"{_plain(_number(found.group(1)))}V", _number(found.group(1))) if _number(found.group(1)) >= 3 else None,
)
_pieces = _found(r"(?<![\w./-])(\d{1,4})[\s-]?(?:piece|pce|pcs?)(?!\w)", lambda found: Fact(f"{int(found.group(1))} pieces", float(found.group(1))) if int(found.group(1)) > 1 else None)
_amps = _found(r"(?<![\w./-])(\d{2,3})\s?amps?(?!\w)", lambda found: Fact(f"{found.group(1)} amps", float(found.group(1))))
_tank = _found(r"(?<![\w./-])(\d{1,3})\s?(?:litres?|l)(?!\w)", lambda found: Fact(f"{found.group(1)} litres", float(found.group(1))))
_DRIVE = re.compile(r"(?<![\w/.])(1/4|3/8|1/2|3/4|1)\s?(?:\"|\u2033|\u201d|''|-?\s?inch(?!\w))", re.I)
_DRIVES = {"1/4": 0.25, "3/8": 0.375, "1/2": 0.5, "3/4": 0.75, "1": 1.0}


def _across(least: int, most: int, what: str) -> Callable[[str], Fact | None]:
    """The width a title gives of a disc or a blade ("115mm"), within what such a tool takes."""
    pattern = re.compile(r"(?<![\w./-])(\d{2,3})\s?mm(?!\w)", re.I)

    def read(title: str) -> Fact | None:
        found = next((int(size) for size in pattern.findall(title) if least <= int(size) <= most), None)
        return Fact(f"{found}mm {what}", float(found)) if found else None

    return read


def _one_drive(title: str) -> Fact | None:
    """The square drive of a socket's tool, in inches as the trade says it; none when a set has two of them."""
    said = set(_DRIVE.findall(title))
    if len(said) != 1:
        return None
    size = said.pop()
    return Fact(f"{size}-inch drive", _DRIVES[size])


def _drives(title: str) -> Fact | None:
    said = sorted(set(_DRIVE.findall(title)), key=_DRIVES.get)
    if not said:
        return None
    return Fact(f"{' and '.join(said) if len(said) < 3 else ', '.join(said[:-1]) + ' and ' + said[-1]}-inch drive", _DRIVES[said[0]])


# ---- golf: Discount Golf Store writes what a club is after its name ("Hand:Right-Loft:10.5*-Flex:Regular") ----
_hand = _found(r"(?<!\w)hand\s*:\s*(right|left)(?!\w)", lambda found: Fact(f"{found.group(1).capitalize()}-handed"))
_loft = _found(r"(?<!\w)loft\s*:\s*(\d{1,2}(?:\.\d)?)\s?[*\u00b0]", lambda found: Fact(f"{_plain(_number(found.group(1)))}\u00b0 loft", _number(found.group(1))))
# A wedge's bounce or grind may stand behind its loft: "56.10", "52.08".
_wedge_loft = _found(r"(?<!\w)loft\s*:\s*([4-6]\d)(?!\d)", lambda found: Fact(f"{found.group(1)}\u00b0 loft", float(found.group(1))))
_flex = _found(
    r"(?<!\w)flex\s*:\s*(regular|x-?\s?stiff|extra stiff|stiff|senior|ladies|lite|light|junior)(?!\w)",
    lambda found: Fact(f"{'Extra stiff' if found.group(1).lower().startswith(('x', 'extra')) else found.group(1).capitalize()} flex"),
)
_shaft = _found(r"(?<!\w)(steel|graphite)\s+shaft(?!\w)", lambda found: Fact(f"{found.group(1).capitalize()} shaft"))
_irons = _found(r"(?<!\w)set\s*:\s*([3-9]\s?-\s?(?:pw|sw|aw|gw|9))(?!\w)", lambda found: Fact(f"{found.group(1).upper().replace(' ', '')} set"))
_putter_length = _found(r"(?<!\w)length\s*:\s*(3\d(?:\.\d)?)(?!\d)", lambda found: Fact(f"{_plain(_number(found.group(1)))} inches long", _number(found.group(1))))
_glove_hand = _found(r"(?<!\w)dexterity\s*:\s*(left|right)(?!\w)", lambda found: Fact(f"For the {found.group(1).lower()} hand"))
_grip_size = _found(
    r"(?<!\w)(undersize|standard|midsize|jumbo|oversize)(?!\w)",
    lambda found: Fact(found.group(1).capitalize(), float(("undersize", "standard", "midsize", "oversize", "jumbo").index(found.group(1).lower()))),
)


def _numbered_club(what: str) -> Callable[[str], Fact | None]:
    """A wood or a hybrid by its number and loft: "Loft:3Wood 15*" is a 3 wood of 15 degrees."""
    pattern = re.compile(rf"(?<!\w)loft\s*:\s*(\d\+?)\s?{what}(?:\s?hl)?(?:\s*(\d{{1,2}}(?:\.\d)?)\s?[*\u00b0])?", re.I)

    def read(title: str) -> Fact | None:
        found = pattern.search(title)
        if not found:
            return None
        loft = f", {_plain(_number(found.group(2)))}\u00b0" if found.group(2) else ""
        return Fact(f"{found.group(1)} {what}{loft}", float(found.group(1).rstrip("+")) + (0.5 if found.group(1).endswith("+") else 0))

    return read


def _club_number(what: str) -> Callable[[str], Fact | None]:
    whole = _numbered_club(what)

    def read(title: str) -> Fact | None:
        fact = whole(title)
        return Fact(fact.text.partition(",")[0], fact.value) if fact else None

    return read


_golf_bag = _found(
    r"(?<!\w)(stand|cart|carry|tour)\s+bag(?!\w)",
    lambda found: Fact(f"{found.group(1).capitalize()} bag", float(("carry", "stand", "cart", "tour").index(found.group(1).lower()))),
)
_trolley = _found(r"(?<!\w)(electric|push)(?!\w)", lambda found: Fact(found.group(1).capitalize()))


# ---- video games ----
_PLATFORMS = (
    (re.compile(r"(?<!\w)(?:PS5|PlayStation\s?5)(?!\w)", re.I), "PS5"),
    (re.compile(r"(?<!\w)(?:PS4|PlayStation\s?4)(?!\w)", re.I), "PS4"),
    (re.compile(r"(?<!\w)Switch\s?2(?!\w)", re.I), "Nintendo Switch 2"),
    (re.compile(r"(?<!\w)Switch(?!\w)", re.I), "Nintendo Switch"),
    (re.compile(r"(?<!\w)Xbox\s?Series|(?<!\w)XSX(?!\w)", re.I), "Xbox Series X|S"),
    (re.compile(r"(?<!\w)Xbox|(?<!\w)XBX(?!\w)", re.I), "Xbox"),
    (re.compile(r"(?<!\w)PC(?!\w)|(?<!\w)Windows(?!\w)", re.I), "PC"),
)


def _platform(title: str) -> Fact | None:
    return next((Fact(name, float(place)) for place, (pattern, name) in enumerate(_PLATFORMS) if pattern.search(title)), None)


_download = _found(r"(?<!\w)(game[\s-]?key[\s-]?card|download)(?!\w)", lambda found: Fact("Game key card" if found.group(1).lower().startswith("game") else "Download"))


def _as_it_comes(title: str) -> Fact | None:
    """How a game is delivered when it is no disc and no card of its own: "Download Code in Box" is a code in the box."""
    if re.search(r"code\s+in\s+(?:a\s+|the\s+)?box(?!\w)", title, re.I):
        return Fact("Code in the box")
    return _download(title)


# The sizes of British beds, by their names; a European one is longer and a little wider.
_BED_NAMES = {
    "75 x 190 cm": "Small single", "90 x 190 cm": "Single", "120 x 190 cm": "Small double", "135 x 190 cm": "Double",
    "150 x 200 cm": "King", "180 x 200 cm": "Super king", "90 x 200 cm": "European single",
    "140 x 200 cm": "European double", "160 x 200 cm": "European king",
}


def _named_bed_size(title: str) -> Fact | None:
    size = _bed_size(title)
    if size is None or size.text not in _BED_NAMES:
        return None
    return Fact(f"{_BED_NAMES[size.text]}, {size.text}", size.value)


# What tells one product of a kind from the next, in the order a shopper asks for it.
_FACTS: dict[str, tuple[Callable[[str], Fact | None], ...]] = {
    "laptop": (_screen(10, 19), _memory, _disk),
    "desktop_pc": (_processor, _memory, _disk),
    "tablet": (_screen(6, 16), _phone_storage, _memory),
    "smartphone": (_screen(4, 9), _phone_storage, _memory),
    "monitor": (_screen(12, 60), _resolution, _refresh),
    "television": (_screen(15, 120), _resolution, _panel),
    "projector": (_lumens, _resolution),
    "storage_drive": (_capacity, _drive_kind),
    "usb_flash_drive": (_capacity,),
    "memory_card": (_capacity, _card_kind),
    "ram_memory": (_capacity, _ddr, _laptop_memory),
    "router": (_wifi, _bands),
    "access_point": (_wifi, _bands),
    "network_switch": (_ports, _poe),
    "motherboard": (_socket, _board, _ddr),
    "tyres": (_tyre_size, _tyre_load, _tyre_year, _tyre_kind),
    "mattress": (_bed_size, _depth, _firmness, _filling),
    "perfume": (_millilitres, _scent),
    "eau_de_parfum": (_millilitres,),
    "eau_de_toilette": (_millilitres,),
    "drill": (_volts,),
    "rotary_hammer": (_volts,),
    "impact_driver": (_volts,),
    "impact_wrench": (_drives, _volts),
    "angle_grinder": (_across(75, 230, "disc"), _volts),
    "circular_saw": (_across(80, 355, "blade"), _volts),
    "mitre_saw": (_across(180, 355, "blade"), _volts),
    "reciprocating_saw": (_volts,),
    "jigsaw": (_volts,),
    "sander": (_across(75, 230, "disc"), _volts),
    "wood_router": (_volts,),
    "multi_tool": (_volts,),
    "nail_gun": (_volts,),
    "heat_gun": (_volts,),
    "welder": (_amps,),
    "air_compressor": (_tank,),
    "screwdriver": (_pieces,),
    "screwdriver_set": (_pieces,),
    "spanner": (_pieces, _drives),
    "socket_set": (_pieces, _drives),
    "ratchet": (_drives, _volts),
    "pliers": (_pieces,),
    "golf_driver": (_loft, _flex, _hand),
    "fairway_wood": (_numbered_club("wood"), _flex, _hand),
    "golf_hybrid": (_numbered_club("hybrid"), _flex, _hand),
    "golf_irons": (_irons, _shaft, _hand),
    "golf_wedge": (_wedge_loft, _shaft, _hand),
    "putter": (_putter_length, _hand),
    "golf_set": (_hand, _shaft),
    "golf_bag": (_golf_bag,),
    "golf_trolley": (_trolley,),
    "golf_glove": (_glove_hand,),
    "golf_grip": (_grip_size,),
    "video_game": (_platform, _as_it_comes),
    **{kind: (_as_it_comes,) for kind in ("ps5_game", "ps4_game", "xbox_game", "xbox_one_game", "xbox_series_game", "switch_game", "switch_2_game", "pc_game")},
}
FACTS_SHOWN = 3


@dataclass(frozen=True)
class Leading:
    """The fact a kind's products are grouped by: what the page calls it, and how it is read."""

    name: str
    read: Callable[[str], Fact | None]
    # The fact without the word its heading already says ("16GB" under "Memory").
    drop: str = ""


LEADING: dict[str, Leading] = {
    "laptop": Leading("memory", _memory, " memory"),
    "desktop_pc": Leading("memory", _memory, " memory"),
    "tablet": Leading("storage", _phone_storage, " storage"),
    "smartphone": Leading("storage", _phone_storage, " storage"),
    "monitor": Leading("screen size", _screen(12, 60), " screen"),
    "television": Leading("screen size", _screen(15, 120), " screen"),
    "storage_drive": Leading("capacity", _capacity),
    "usb_flash_drive": Leading("capacity", _capacity),
    "memory_card": Leading("capacity", _capacity),
    "ram_memory": Leading("capacity", _capacity),
    "mattress": Leading("size", _named_bed_size),
    "drill": Leading("voltage", _volts),
    "impact_driver": Leading("voltage", _volts),
    "impact_wrench": Leading("drive", _one_drive, " drive"),
    "angle_grinder": Leading("disc size", _across(75, 230, "disc"), " disc"),
    "circular_saw": Leading("blade size", _across(80, 355, "blade"), " blade"),
    "mitre_saw": Leading("blade size", _across(180, 355, "blade"), " blade"),
    "welder": Leading("current", _amps),
    "air_compressor": Leading("tank", _tank),
    "socket_set": Leading("drive", _one_drive, " drive"),
    "ratchet": Leading("drive", _one_drive, " drive"),
    # A torque wrench is a spanner to the site's search; most spanners say no drive, and their page has no such table.
    "spanner": Leading("drive", _one_drive, " drive"),
    "golf_driver": Leading("loft", _loft, " loft"),
    "fairway_wood": Leading("number", _club_number("wood")),
    "golf_hybrid": Leading("number", _club_number("hybrid")),
    "golf_wedge": Leading("loft", _wedge_loft, " loft"),
    "putter": Leading("length", _putter_length, " long"),
    "golf_bag": Leading("type", _golf_bag),
    "golf_grip": Leading("size", _grip_size),
    "video_game": Leading("console", _platform),
}


def facts_of_title(title: str, kind: str) -> tuple[str, ...]:
    """The facts of a product of `kind`, as its shop's title says them; () for a kind with none here."""
    found: list[str] = []
    for read in _FACTS.get(kind, ()):
        fact = read(title)
        if fact is not None and fact.text not in found:
            found.append(fact.text)
        if len(found) == FACTS_SHOWN:
            break
    return tuple(found)


@dataclass(frozen=True)
class Group:
    """The page's products that say one value of the leading fact: how many, their lowest and middle price."""

    name: str
    count: int
    low: float
    middle: float


# A fact groups a page's products when most of them say it, in groups large enough to have a middle price.
_SAY_IT = 0.6
_LEAST = 4
_GROUPS_SHOWN = 6


def groups_by_fact(rows: Iterable[tuple[str, float]], kind: str) -> tuple[str, tuple[Group, ...]]:
    """(title, price) rows of a page in groups of its kind's leading fact, smallest first: ("memory", 8GB, 16GB,
    32GB). Nothing when the fact is said by too few, or all say the same."""
    leading = LEADING.get(kind)
    rows = list(rows)
    if leading is None or not rows:
        return "", ()
    held: dict[tuple[float, str], list[float]] = {}
    said = 0
    for title, price in rows:
        fact = leading.read(title)
        if fact is None:
            continue
        said += 1
        name = fact.text.removesuffix(leading.drop) if leading.drop else fact.text
        held.setdefault((fact.value, name), []).append(price)
    if said < _SAY_IT * len(rows):
        return "", ()
    large = [(key, prices) for key, prices in held.items() if len(prices) >= _LEAST]
    # The groups most products are in, then in the fact's own order.
    large = sorted(sorted(large, key=lambda pair: -len(pair[1]))[:_GROUPS_SHOWN], key=lambda pair: pair[0])
    if len(large) < 2:
        return "", ()
    groups = []
    for (_value, name), prices in large:
        prices.sort()
        middle = len(prices) // 2
        groups.append(
            Group(name, len(prices), prices[0], prices[middle] if len(prices) % 2 else (prices[middle - 1] + prices[middle]) / 2)
        )
    return leading.name, tuple(groups)
