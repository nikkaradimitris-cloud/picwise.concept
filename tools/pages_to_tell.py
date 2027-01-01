"""Which of our pages the feed that Google's hub is told of holds: writes `data/feed_first.json`.

    python3 tools/pages_to_tell.py ORDER_LOG HEADS_LOG [--most 150] [--until 2026-12-31]

Google's reader takes the feed the minute its hub is told of it and reads some forty of our pages a day, about half of them from the feed
and in no order (31 December 2026: 17 of 31 were led to by no page it had read). So the feed holds the pages it has not read that a search
is most likely to find: a colour and a kind, a stone and a shape ("glass pendant lights"), at several shops; not the wide words where the
great shops stand first. Run again when most of them are read, with a light release after it (nothing is prepared anew).

ORDER_LOG: what `deployment/server/look_google_order.py` printed (`claude/look-visitors`, its "G|" lines: the pages Google asked). HEADS_LOG:
what `deployment/server/look_heads.py` printed (`claude/look-live`, its "T|" lines: each page's title and the first words of its description).
Our own pages' names alone; nothing of a visitor.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from picwise_surface import category_pages as pages  # noqa: E402

# How a department weighs: where a new site can be found, and where the great shops and makers stand before it.
_DEPARTMENTS = {"lighting": 1.5, "furniture": 1.0, "garden": 1.0, "tools": 2.0, "jewellery-and-watches": 0.5, "fashion": -1.0, "perfume": -1.0, "tyres": -3.0}
# The kinds whose shops pay a commission nearly all (golf and video games stand inside other departments).
_THAT_PAY = frozenset({"golf", "video-games", "safes"})


def read_by_google(log: str) -> set[str]:
    return {match.group(1) for match in re.finditer(r"^G\|[^|]*\|[^|]*\|/uk/([^/|]+)/\|200\|", log, re.M)}


def standing(log: str) -> dict[str, tuple[int, int]]:
    """How many products each page has tonight and at how many shops, by its slug."""
    found = {}
    for match in re.finditer(r"^T\|/uk/([^/|]+)/\|[^|]*\|\d+\|([^|]*)\|", log, re.M):
        slug, says = match.groups()
        count = re.match(r"([\d,]+) ", says)
        shops = re.search(r"by (\d+) UK shops", says)
        if count:
            found[slug] = (int(count.group(1).replace(",", "")), int(shops.group(1)) if shops else 1)
    return found


def ranked(read: set[str], counts: dict[str, tuple[int, int]]) -> list[str]:
    rows = []
    for page in pages.open_pages():
        count, shops = counts.get(page.slug, (0, 0))
        line = pages.path_to(page)
        # A page of one word, "Tables", is found where the great shops are not, if anywhere; it is reached by our links all the same.
        if page.slug in read or not page.query or count < 8 or len(line) < 3:
            continue
        pays = 2.0 if any(step.slug in _THAT_PAY for step in line) else 0.0
        rows.append((min(shops, 5) + math.log2(count) / 2 + pays + _DEPARTMENTS.get(line[0].slug, 0.0), page.slug))
    return [slug for _score, slug in sorted(rows, key=lambda row: (-row[0], row[1]))]


def main(argv: list[str] | None = None) -> int:
    asked = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    asked.add_argument("order_log", type=Path)
    asked.add_argument("heads_log", type=Path)
    asked.add_argument("--most", type=int, default=150)
    asked.add_argument("--until", default="")
    given = asked.parse_args(argv)
    read = read_by_google(given.order_log.read_text(encoding="utf-8", errors="replace"))
    slugs = ranked(read, standing(given.heads_log.read_text(encoding="utf-8", errors="replace")))
    held = json.loads(pages.FIRST_PATH.read_text(encoding="utf-8")) if pages.FIRST_PATH.is_file() else {}
    text = json.dumps({"_about": held.get("_about", ""), "until": given.until, "read": len(read), "left": len(slugs), "slugs": slugs[: given.most]}, ensure_ascii=False, indent=1)
    pages.FIRST_PATH.write_text(text + "\n", encoding="utf-8")
    print(f"{len(read)} of our pages read by Google; {len(slugs)} left that a search may find; the first {min(given.most, len(slugs))} written")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
