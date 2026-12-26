"""The sizes, colours and other choices a shop's own page names in stock, as a card may say them.

The owner, 2026-11-24: «καταστήματα όπως το fila ... έχουν ένα προϊόν το οποίο συμπεριλαμβάνει πολλά νούμερα στη δική
μας κάρτα δεν φαίνεται συγκεντρωτικά»; asked which, «Μόνο τα διαθέσιμα». The checks' bot keeps them as the shop writes
them (`page_reader.options_in_stock`), and a shop writes there more than a choice of its product: how it is delivered
("In Stock, First 5 Orders, Special Deal"), an offer ("Buy 4 Save 5%"), a yes or a no. The look of 2026-12-26 at one
catalogue page of each Shopify shop (2,060 products of 55 shops with options of their own) gave the rules here:

- a card names a choice of the product alone: no way of delivery, quantity, offer or yes and no;
- one line a kind, from one option: two options of a kind ("Metal Color", "Stone Color") never read as one list;
- what is neither a colour nor a size keeps the shop's own name for it ("Lock type", "Firmness"), and is named only
  with two values or more, a real choice;
- sizes read in their order, "Small" before "Large" as "S" before "L", and a mattress's without the words every one of
  them repeats.

Text in, text out: nothing is asked of a shop here, and no price is worked out.
"""
from __future__ import annotations

import html
import json
import re
from collections.abc import Iterable, Sequence

COLOURS = "colours"
SIZES = "sizes"
CAPACITIES = "capacities"
POWER = "power"
# Any other option, with the shop's own name for it after this: "option:Lock type".
NAMED = "option:"
# What the page says of its prices beside its choices (`page_reader.prices_of_choices`), and how a card is told it: the
# price is the lowest of the choices in stock ("From £32.50"), or one of several.
FROM, DIFFER = "from", "differ"
PRICE_FROM = "price_from"
PRICES_DIFFER = "prices_differ"
# How many lines of choices a card holds, a size before a colour before anything else; shown in the kinds' own order.
LINES = 2
_FIRST_KEPT = (SIZES, COLOURS, CAPACITIES, POWER)
_ORDER = (COLOURS, NAMED, SIZES, CAPACITIES, POWER)
LONGEST_NAME = 24
LONGEST_VALUE = 44

_COLOUR_NAME = re.compile(r"\b(?:colou?rs?|colou?rways?|shades?|finish(?:es)?)\b", re.I)
_SIZE_NAME = re.compile(r"\bsizes?\b", re.I)
_CAPACITY_VALUE = re.compile(r"^\d+(?:[.,]\d+)?\s?(?:mb|gb|tb|mah|ah|ml|l|ltrs?|litres?|liters?)$", re.I)
_POWER_VALUE = re.compile(r"^\d+(?:[.,]\d+)?\s?(?:k?w|watts?|v|volts?)$", re.I)
# Two names a shop misspells (the look of 26/12).
_MISSPELT = re.compile(r"\bpattren\b|\bcapcity\b", re.I)
_ASKED_FIRST = re.compile(r"^(?:choose|select|pick)\s+(?:(?:your|a|an|the)\s+)?", re.I)
_NAME_IN_BRACKETS = re.compile(r"\(([^()]{2,30})\)\s*$")
# An option that is not a choice of the product: its delivery, quantity, wrapping, cover, or a code; a question.
_NOT_A_CHOICE = re.compile(
    r"\b(?:deliver\w*|shipping|dispatch|postage|orders?|offers?|quan\w*ty|qty|gift\w*|wrap\w*|warranty|insurance"
    r"|protection|sku|upc|ean|mpn|barcode)\b|\?", re.I)
# A value that is none: yes or no, a promise of the shop's, a thing not in stock now.
_NOT_A_VALUE = re.compile(
    r"^(?:yes|no|none|n/?a|included?|not included|default(?: title)?|in[ -]?stock)$"
    r"|\b(?:deals?|sale|save|offers?|discount|first \d+)\b|%\s*off\b|\b(?:sold out|out of stock)\b", re.I)
_PRE_ORDER = re.compile(r"\b(?:pre|back)[ -]?orders?\b", re.I)
_ONE_SIZE = re.compile(r"^(?:one|one[ -]?size.*|o/?s|universal|free size|standard|regular|default)$", re.I)
_BEDS_WORD = re.compile(r"\s*\b(?:mattress|bed|topper)(?:\s+size)?\b", re.I)
_LAST_BRACKETS = re.compile(r"\s*\([^()]*\)\s*$")
_LETTERS = {name: rank for rank, names in enumerate(
    ("xxs 2xs", "xs", "s", "m", "l", "xl", "xxl 2xl", "xxxl 3xl", "xxxxl 4xl", "5xl", "6xl", "7xl")) for name in names.split()}
_STAY_CAPITALS = frozenset(_LETTERS) | frozenset("led pvc usb mdf rgb ssd hdd abs eva cctv hdmi xlr rca".split())
_SIZE_WORDS = ((re.compile(r"\b(?:extra extra small|xx-?small)\b"), "xxs"), (re.compile(r"\b(?:extra small|x-?small)\b"), "xs"),
               (re.compile(r"\b(\d)x-?large\b"), r"\1xl"), (re.compile(r"\bxx-?large\b"), "xxl"),
               (re.compile(r"\b(?:extra large|x-?large)\b"), "xl"), (re.compile(r"\bsmall\b"), "s"),
               (re.compile(r"\bmedium\b"), "m"), (re.compile(r"\blarge\b"), "l"))
# An amount's unit, in the smallest a shop writes for the same thing.
_IN_SMALLEST = {"kg": 1000.0, "l": 1000.0, "ltr": 1000.0, "litre": 1000.0, "litres": 1000.0, "cm": 10.0, "m": 1000.0}
_BEDS = tuple((re.compile(rf"\b{words}\b"), rank) for rank, words in enumerate(
    ("cot", "shorty", "small single", "small double", "super king", "emperor", "single", "double", "king")))
_BED_RANK = {0: 0, 1: 1, 2: 2, 6: 3, 3: 4, 7: 5, 8: 6, 4: 7, 5: 8}


def pre_ordered(words: str) -> bool:
    """Whether a shop's words for a variant say that it cannot be had now (rules 5.2: a pre-order is not in stock):
    "Pre-Order - Standard", "Dragonfly - Blue (Pre-Order)"."""
    return bool(_PRE_ORDER.search(words))


def _key(text: str) -> str:
    return re.sub(r"[\W_]+", "", text).lower() or text


def _capitals_down(text: str) -> str:
    """ "KEY LOCK" as "Key Lock" and "pink" as "Pink"; "XL", "PVC", "18G" as they are."""
    if text.isupper() and any(len(word) > 3 for word in re.findall(r"[^\W\d_]+", text)):
        return re.sub(r"[^\W\d_]{3,}", lambda word: word.group(0) if word.group(0).lower() in _STAY_CAPITALS
                      else word.group(0).capitalize(), text)
    return text[:1].upper() + text[1:] if text.islower() and text[:1].isalpha() and len(text) > 2 else text


def option_name(written: str) -> str:
    """A shop's name of an option as a card may say it, "" when it is no choice of the product: "Size" of "Fila Navy
    Gabriele Track Top (Size)", "Size" of "Choose your size", "Lock type" of "LOCK TYPE"."""
    name = " ".join(html.unescape(str(written or "")).split())
    inside = _NAME_IN_BRACKETS.search(name)
    name = _ASKED_FIRST.sub("", inside.group(1) if inside else name).strip(" :-–—")
    if not name or name.lower() == "title" or _NOT_A_CHOICE.search(name):
        return ""
    if name.isupper() and len(name) > 3:
        name = name.lower()
    name = _MISSPELT.sub(lambda word: "pattern" if word.group(0)[0] in "pP" else "capacity", name)
    # "Framing Options" as "Framing options"; "FireMax" and "kW" as they are.
    words = [word.lower() if place and word.istitle() else word for place, word in enumerate(name.split())]
    return words[0][:1].upper() + words[0][1:] + "".join(f" {word}" for word in words[1:]) if words[0] != "kW" else name


def _kind(name: str, values: Sequence[str]) -> str:
    if _COLOUR_NAME.search(name):
        return COLOURS
    if _SIZE_NAME.search(name):
        return SIZES
    if all(_CAPACITY_VALUE.match(value) for value in values):
        return CAPACITIES
    if all(_POWER_VALUE.match(value) for value in values):
        return POWER
    return NAMED + (name if len(name) <= LONGEST_NAME else "Options")


def _size_place(value: str, place: int) -> tuple[int, float, int]:
    """Where a size stands among its product's: letters, "XS" to "6XL" and "Small" to "Extra large"; then numbers, the
    first the value writes, in its unit ("300 g" before "2.25 kg"); a bed's by its name where it writes none; else the
    shop's own order."""
    text = value.lower()
    number = re.search(r"(\d+(?:[.,]\d+)?)\s*([a-z]+)?", text)
    amount = float(number.group(1).replace(",", ".")) * _IN_SMALLEST.get(number.group(2) or "", 1.0) if number else 0.0
    for words, rank in _BEDS:
        if words.search(text):
            return (1, amount if number else float(_BED_RANK[rank]), place)
    for words, letters in _SIZE_WORDS:
        text = words.sub(letters, text)
    first = re.match(r"[a-z0-9]+", text)
    if first and first.group(0) in _LETTERS:
        return (0, float(_LETTERS[first.group(0)]), place)
    return (1, amount, place) if number else (2, 0.0, place)


def _apart(values: Sequence[str]) -> bool:
    return all(values) and len({_key(value) for value in values}) == len(values)


def _shorter(values: list[str], kind: str) -> list[str]:
    """Long values without what they can lose and still be told apart: a mattress's word in every size, the centimetres
    in brackets after its name; "Size" before every size."""
    if kind == SIZES:
        if all(re.match(r"sizes?\s+\S", value, re.I) for value in values):
            values = [re.sub(r"^sizes?\s+", "", value, flags=re.I) for value in values]
        bare = [" ".join(_BEDS_WORD.sub("", value).split()) for value in values]
        if _apart(bare):
            values = bare
    if len(values) > 1 and sum(map(len, values)) > 16 * len(values):
        bare = [_LAST_BRACKETS.sub("", value) for value in values]
        if _apart(bare):
            values = bare
    return values


def _choices_of(written: Iterable[str]) -> tuple[dict[str, dict[str, str]], str]:
    """Each kind's values over a card's listings, in the shop's order, each once; and the first listing's word on its
    prices. A kind is one option's: the first of a listing that is a choice, the same option on its other listings."""
    found: dict[str, dict[str, str]] = {}
    option_of: dict[str, str] = {}
    prices = ""
    for number, text in enumerate(written):
        try:
            options = json.loads(text) if text else []
        except ValueError:
            continue
        taken: set[str] = set()
        for item in options if isinstance(options, list) else ():
            if number == 0 and isinstance(item, list) and len(item) == 1 and item[0] in (FROM, DIFFER):
                prices = item[0]
            if not (isinstance(item, list) and len(item) == 2 and isinstance(item[1], list)):
                continue
            name = option_name(item[0])
            values: dict[str, str] = {}
            for value in item[1]:
                shown = _capitals_down(" ".join(html.unescape(str(value)).split()))
                if shown and not _NOT_A_VALUE.search(shown) and not pre_ordered(shown):
                    values.setdefault(_key(shown), shown)
            if not name or not values:
                continue
            kind = _kind(name, tuple(values.values()))
            if kind in taken or option_of.setdefault(kind, _key(name)) != _key(name):
                continue
            taken.add(kind)
            for key, shown in values.items():
                found.setdefault(kind, {}).setdefault(key, shown)
    return found, prices


def choices(written: Iterable[str]) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """The kinds and values a card may name of its listings' options in stock (each listing's `shop_options`, the
    card's own first); with them, as (`PRICE_FROM` or `PRICES_DIFFER`, ("",)), what its page says of their prices."""
    found, prices = _choices_of(written)
    kinds: list[tuple[str, tuple[str, ...]]] = []
    for kind, named in found.items():
        values = [value for value in named.values() if len(value) <= 2 * LONGEST_VALUE]
        if kind == SIZES:
            values = [value for _place, value in sorted(
                (_size_place(value, place), value) for place, value in enumerate(values))]
        values = _shorter(values, kind)
        # A value a card has no room for leaves its option out: a choice with its longest part missing is not told.
        if not values or any(len(value) > LONGEST_VALUE for value in values):
            continue
        # The only size left is a fact; the only value of another option is the product's own.
        if len(values) < 2 and (kind != SIZES or _ONE_SIZE.match(values[0])):
            continue
        kinds.append((kind, tuple(values)))
    if prices:
        kinds.append((PRICE_FROM if prices == FROM else PRICES_DIFFER, ("",)))
    return tuple(kinds)


def price_words(listings: str | None, pages: Sequence[tuple[str, tuple[str, ...]]]) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """How a card says its price beside its choices: "From", with the words of its cheapest listing, where its shop's
    listings differ in price (`listings`, not None); else what its own page says of its choices' prices."""
    if listings is not None:
        return ((PRICE_FROM, (listings,)),)
    return tuple(entry for entry in pages if entry[0] in (PRICE_FROM, PRICES_DIFFER))


def kept(kinds: Sequence[tuple[str, tuple[str, ...]]]) -> tuple[tuple[str, tuple[str, ...]], ...]:
    """The kinds a card has lines for, `LINES` at most, a size and a colour before any other, in the order it says them."""
    def first(kind: str) -> int:
        return _FIRST_KEPT.index(kind) if kind in _FIRST_KEPT else len(_FIRST_KEPT)

    def order(kind: str) -> int:
        return _ORDER.index(kind) if kind in _ORDER else _ORDER.index(NAMED)

    chosen = sorted((entry for entry in kinds if entry[1]), key=lambda entry: first(entry[0]))[:LINES]
    return tuple(sorted(chosen, key=lambda entry: order(entry[0])))
