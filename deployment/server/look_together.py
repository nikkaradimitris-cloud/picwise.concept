"""What every open page says its prices did in the last 30 nights: a read-only look (2/1/2027).

    PICWISE_PREPARED_CATALOGUE_FILE=... PICWISE_PRICE_NOTES_FILE=... look_together.py

One line a page: its section's words as a visitor reads them. Counts and percentages only.
"""
from __future__ import annotations

import gzip
import html
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue, state
    from picwise_providers.price_history import read_price_notes
    from picwise_surface import category_facts, category_view
    from picwise_surface.category_pages import open_pages

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    notes = read_price_notes(Path(os.environ["PICWISE_PRICE_NOTES_FILE"]))
    state._PREPARED_STATE["prepared"] = held
    state._is_fresh = lambda _prepared: True
    category_facts.notes_for_catalogue = lambda _when: notes
    began = time.perf_counter()
    worked = category_facts.refresh_category_facts(pause=0)
    print(f"T|{len(held.products):,} products; {worked} pages' facts in {time.perf_counter() - began:.0f} s; the notes of {notes.night}")
    forms = Counter()
    for page in open_pages():
        facts = category_facts.known_facts(page.slug)
        if facts is None or not page.query:
            continue
        section = category_view._changes_html(page, facts)
        words = re.search(r"</h2><p>(.*?)</p>", section)
        said = html.unescape(words.group(1)) if words else ""
        moved = "came down" in said or "went up" in said
        together = "together" if "Taken together" in said else "kept" if "costs the same tonight" in said else "none"
        forms[("moved" if moved else "still", together)] += 1
        print(f"G|{page.slug}|{facts.count}|{facts.stood} then, {facts.kept} kept|{said}")
    print("F|", dict(forms))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
