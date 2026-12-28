"""Whom a product is for, as the shops' own columns say it (`gender`, `age_group`, `Fashion:suitable_for`), counted by shop
before any rule reads them: a read-only look (28/12/2026).

    AWIN_FEED_URL=... AWIN_FEED_URL_AWIN=... python3 .github/scripts/measure_whom.py

The links are secrets, never printed; shops' names, the columns' values, words of titles and counts only.
"""
from __future__ import annotations

import csv
import gzip
import io
import os
import re
import sys
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from measure_awin_feed import download, why  # noqa: E402

csv.field_size_limit(sys.maxsize)
MEN = re.compile(r"(?<!\w)(?:men|mens|men's|gents|homme)(?!\w)", re.I)
WOMEN = re.compile(r"(?<!\w)(?:women|womens|women's|ladies|femme)(?!\w)", re.I)
WORN = re.compile(r"cloth|apparel|shoe|footwear|jewel|watch|perfume|fragrance|accessor|bag|sunglass", re.I)


def main() -> int:
    for name in ("AWIN_FEED_URL", "AWIN_FEED_URL_AWIN"):
        url = os.environ.get(name, "")
        if not url:
            print(f"WHOM {name}: not set")
            continue
        path = Path(tempfile.mkdtemp()) / "feed"
        try:
            download(url, path)
        except Exception as error:  # noqa: BLE001 - only the kind of failure is told
            print(f"WHOM {name}: {why(error)}")
            continue
        opener = gzip.open if path.open("rb").read(2) == b"\x1f\x8b" else open
        rows = Counter()
        said: dict[str, Counter] = defaultdict(Counter)
        ages: dict[str, Counter] = defaultdict(Counter)
        agree: dict[str, Counter] = defaultdict(Counter)
        worn = Counter()
        odd: dict[str, list] = defaultdict(list)
        with opener(path, "rt", encoding="utf-8", errors="replace", newline="") as handle:
            reader = csv.reader(handle)
            header = next(reader)
            at = {column.strip().lower(): index for index, column in enumerate(header)}
            print(f"WHOM {name}: columns that say whom:", [c for c in header if re.search(r"gender|age|suitable|audience", c, re.I)][:12])
            shop_at = next((at[c] for c in ("merchant_name", "advertiser_name") if c in at), None)
            title_at = next((at[c] for c in ("title", "product_name") if c in at), None)
            whom_at = next((at[c] for c in ("gender", "fashion:suitable_for") if c in at), None)
            age_at = at.get("age_group")
            shelf_at = [at[c] for c in ("google_product_category", "category_name", "product_type", "merchant_category") if c in at]
            if shop_at is None or title_at is None:
                print(f"WHOM {name}: no shop or title column")
                continue
            for row in reader:
                if len(row) <= max(shop_at, title_at):
                    continue
                shop, title = row[shop_at], row[title_at]
                rows[shop] += 1
                shelf = " ".join(row[i] for i in shelf_at if i < len(row))
                worn[shop] += bool(WORN.search(shelf))
                value = (row[whom_at].strip().lower() if whom_at is not None and whom_at < len(row) else "")
                said[shop][value or "-"] += 1
                if age_at is not None and age_at < len(row):
                    ages[shop][row[age_at].strip().lower() or "-"] += 1
                men, women = bool(MEN.search(title)), bool(WOMEN.search(title))
                if men != women and value:
                    right = value.startswith(("male", "men", "unisex")) if men else value.startswith(("female", "women", "unisex", "ladies"))
                    agree[shop]["agree" if right else "differ"] += 1
                    if not right and len(odd[shop]) < 2:
                        odd[shop].append(f"{title[:70]} = {value}")
                agree[shop]["title men" if men and not women else "title women" if women and not men else "title both" if men else "title none"] += 1
        filled = [shop for shop in rows if set(said[shop]) - {"-"}]
        print(f"WHOM {name}: {len(rows)} shops, {sum(rows.values()):,} rows; {len(filled)} shops fill whom")
        for shop in sorted(filled, key=lambda s: -rows[s]):
            print(f"WHOM| {shop} | {rows[shop]:,} rows, worn {worn[shop]:,} | {dict(said[shop].most_common(6))} | age {dict(ages[shop].most_common(5))} | {dict(agree[shop])}"
                  + (f" | odd: {' ; '.join(odd[shop])}" if odd[shop] else ""))
        print(f"WHOM {name}: shops of things worn that do not fill it:")
        for shop in sorted((s for s in rows if s not in filled and worn[s] >= 0.4 * rows[s]), key=lambda s: -rows[s])[:60]:
            print(f"WHOM- {shop} | {rows[shop]:,} rows, worn {worn[shop]:,} | {dict(agree[shop])}")
        path.unlink()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - never the message: it could hold the link
        print("the look stopped:", type(error).__name__)
        raise SystemExit(0)
