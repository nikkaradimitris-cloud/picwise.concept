"""The products a card can show, on disk, and only a light copy of each in memory until the caps
are worked out (the packages' plan, step 3; owner, 2026-11-25: «Το αρχείο κατεβαίνει ολόκληρο και
αποθηκεύεται στο σκληρό δίσκο», 2026-12-05: «Ναι άναψε τα πακέτα ... το κομμάτι που λείπει», and
of the server: «ο αποθηκευτικός χώρος είναι το δυνατό μας σημείο»; `docs/PICWISE_PACKAGES_PLAN.md`).

Judged in packages, the feed still held every product a card can show, whole, until the caps
chose the few the site keeps (the trial of 25/11: 1,579,372 products, about 4.5 KB each, 8 GB of
the night's 10). Here each one, as a package is judged, is written whole to a file on disk with
its search fields, and what the night needs of it until the caps is kept in memory:

- its kinds, its condition and its search fields' work done once, on the whole product
  (`state`, as a package is judged), so that nothing after needs its long texts;
- the product itself with its own fields (title, price, links...) and only the columns of its
  row the rules after it read (`HOT`), in a `LightRaw`: a row's every other column is still
  there for any rule that asks for it, read back from the disk (`LightRaw` is the row, exactly,
  whatever is asked of it: a rule that asks a column not kept is only slower, and the night's
  note counts how often, by column, so that `HOT` can follow).

Once the caps have chosen, the products the site keeps, and those the bot and the AI are given
next, are read back whole (`full_products`) and the catalogue is made of them, as before. The
same catalogue, the same notes, in every field (pinned: `tests/test_picwise_eligible_store.py`).

The file is the night's packages' folder's, removed with it.
"""
from __future__ import annotations

import os
import pickle
import zlib
from array import array
from collections import Counter
from pathlib import Path
from typing import Any, Iterable, Iterator, Mapping, Sequence

# The columns the rules after the judging read of a row (the shop's name, the codes that make the
# same product of two shops, the stock and condition columns, the shelf and type the AI's key is
# made of, the checks' own columns...): kept in memory with the product. Every other column stays
# on disk; asked for, it is read back (`LightRaw`). A column missing here costs time, never a
# different answer. Measured on the fixtures of both formats and on the night's feed (the note's
# `light.read_back`).
HOT = frozenset({
    # The shop (`normalization._MERCHANT_KEYS`) and its ids.
    "merchant_name", "merchant", "advertiser_name", "advertiser", "retailer_name", "retailer", "store_name", "store",
    "merchant_id", "advertiser_id",
    # The codes that make the same product of two shops (`product_identity.GTIN_KEYS`, `MPN_KEYS`).
    "ean", "product_GTIN", "gtin", "upc", "isbn", "mpn", "manufacturer_part_number",
    # The shelf, the type and the AI's key (`ai_shelves.key_of`, `picwise_ai.shelves.shop_words`, the cap's shelves).
    "product_type", "merchant_category", "merchant_product_category_path", "merchant_product_second_category",
    "merchant_product_third_category", "category_name", "category", "product_category", "google_product_category",
    "ai_shelf_key",
    # Stock, offer and condition as the rules after the judging read them (`offer_health`'s context
    # columns, the checks).
    "in_stock", "stock_status", "availability", "availability_text", "stock_quantity", "is_for_sale", "pre_order",
    "preorder", "valid_from", "valid_to", "purchasability_state", "shop_stock", "condition", "product_condition",
    "item_condition",
})

_STORE: "EligibleStore | None" = None


class EligibleStore:
    """Every product a card can show, whole with its search fields, in one file on disk; read
    back by its place in the file. Written once, a package after another; read after."""

    def __init__(self, folder: Path) -> None:
        folder.mkdir(parents=True, exist_ok=True)
        self.path = folder / "eligible.bin"
        self._handle = self.path.open("w+b")
        self._offsets = array("q")
        self._sizes = array("q")
        self.written = 0
        self.read_back: Counter = Counter()
        self.whole_reads = 0
        self._full: dict[int, tuple[Any, Any]] = {}
        self._dropped: dict[frozenset[str], frozenset[str]] = {}

    def put(self, row: Any, fields: Any) -> int:
        """Write a judged row (`ProviderEligibilityResult`) and its search fields; its place."""
        data = zlib.compress(pickle.dumps((row, fields), protocol=pickle.HIGHEST_PROTOCOL), 1)
        self._handle.seek(0, os.SEEK_END)
        self._offsets.append(self._handle.tell())
        self._sizes.append(len(data))
        self._handle.write(data)
        self.written += len(data)
        return len(self._offsets) - 1

    def _read(self, place: int) -> tuple[Any, Any]:
        self._handle.seek(self._offsets[place])
        return pickle.loads(zlib.decompress(self._handle.read(self._sizes[place])))

    def whole(self, place: int) -> tuple[Any, Any]:
        """The row and its search fields at `place`, kept once read (the products the site keeps,
        and those the bot and the AI are given, are read back so)."""
        found = self._full.get(place)
        if found is None:
            found = self._read(place)
            self._full[place] = found
            self.whole_reads += 1
        return found

    def raw(self, place: int, column: str) -> Mapping[str, Any]:
        """A row's every column, read for one not kept in memory (`LightRaw`); not kept after."""
        self.read_back[column] += 1
        found = self._full.get(place)
        return found[0].product.raw if found is not None else self._read(place)[0].product.raw

    def light(self, product: Any, place: int) -> Any:
        """The product with only its `HOT` columns in memory (`LightRaw`), the rest on disk."""
        from dataclasses import replace

        raw = product.raw if isinstance(product.raw, dict) else None
        if raw is None:
            return product
        kept = {key: value for key, value in raw.items() if key in HOT}
        dropped_now = frozenset(key for key in raw if key not in HOT)
        dropped = self._dropped.setdefault(dropped_now, dropped_now)
        return replace(product, raw=LightRaw(kept, dropped, place))

    def take_whole(self, places: Iterable[int]) -> dict[int, tuple[Any, Any]]:
        """The rows at `places`, read back in the file's order."""
        return {place: self.whole(place) for place in sorted(set(places))}

    def disk_bytes(self) -> int:
        return self.written

    def note(self) -> dict[str, Any]:
        return {
            "products": len(self._offsets),
            "disk_mb": round(self.written / 1e6, 1),
            "read_back_whole": self.whole_reads,
            "read_back": dict(self.read_back.most_common(20)),
        }

    def close(self) -> None:
        try:
            self._handle.close()
        finally:
            self.path.unlink(missing_ok=True)
            self._full.clear()


class LightRaw(dict):
    """A row's columns, the `HOT` ones in memory and the rest on disk: whatever a rule asks of it
    (a column, whether it has one, every column), it answers as the row itself does."""

    __slots__ = ("_dropped", "_place")

    def __init__(self, kept: Mapping[str, Any], dropped: frozenset[str], place: int) -> None:
        dict.__init__(self, kept)
        self._dropped = dropped
        self._place = place

    def _whole(self, column: str = "(every column)") -> Mapping[str, Any]:
        store = _STORE
        if store is None:
            raise RuntimeError("a light row read after its night's store was closed")
        return store.raw(self._place, column)

    def __getitem__(self, key: str) -> Any:
        if dict.__contains__(self, key):
            return dict.__getitem__(self, key)
        if key in self._dropped:
            return self._whole(key)[key]
        raise KeyError(key)

    def get(self, key: str, default: Any = None) -> Any:
        if dict.__contains__(self, key):
            return dict.__getitem__(self, key)
        if key in self._dropped:
            return self._whole(key).get(key, default)
        return default

    def __contains__(self, key: object) -> bool:
        return dict.__contains__(self, key) or key in self._dropped

    def __len__(self) -> int:
        return dict.__len__(self) + len(self._dropped)

    def __iter__(self) -> Iterator[str]:
        return iter(self._whole())

    def keys(self):  # type: ignore[override]
        return self._whole().keys()

    def values(self):  # type: ignore[override]
        return self._whole().values()

    def items(self):  # type: ignore[override]
        return self._whole().items()

    def copy(self) -> dict[str, Any]:  # type: ignore[override]
        return dict(self._whole())

    def __eq__(self, other: object) -> bool:
        return dict(self._whole()) == other

    def __ne__(self, other: object) -> bool:
        return not self.__eq__(other)

    __hash__ = None  # type: ignore[assignment]

    def __reduce__(self):
        return (dict, (dict(self._whole()),))

    def __repr__(self) -> str:
        return f"LightRaw({dict.__repr__(self)}, +{len(self._dropped)} on disk)"

    def _read_only(self, *_args: Any, **_kwargs: Any) -> Any:
        raise TypeError("a light row is read only")

    __setitem__ = __delitem__ = _read_only  # type: ignore[assignment]
    pop = popitem = setdefault = update = clear = _read_only  # type: ignore[assignment]


def open_store(folder: Path) -> EligibleStore:
    """The night's store, in its packages' folder; the one `LightRaw` and `full_products` read."""
    global _STORE
    if _STORE is not None:
        close_store()
    _STORE = EligibleStore(folder)
    return _STORE


def current() -> EligibleStore | None:
    return _STORE


def close_store() -> None:
    global _STORE
    store, _STORE = _STORE, None
    if store is not None:
        store.close()


def is_light(product: Any) -> bool:
    return isinstance(getattr(product, "raw", None), LightRaw)


def full_product(product: Any) -> Any:
    """The whole product of a light one (read back once, then kept); any other as it is."""
    raw = getattr(product, "raw", None)
    if isinstance(raw, LightRaw) and _STORE is not None:
        return _STORE.whole(raw._place)[0].product
    return product


def full_products(products: Sequence[Any]) -> list[Any]:
    """`full_product` of each, the light ones read back in the file's order."""
    store = _STORE
    if store is not None:
        store.take_whole(product.raw._place for product in products if isinstance(getattr(product, "raw", None), LightRaw))
    return [full_product(product) for product in products]
