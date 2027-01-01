"""Titles that list the colours a thing comes in and end with the one it is ("Beige & Grey Sofa - Grey"), and lights whose light is white
("Cool White in Black"): how many, of which kinds. Read-only; titles alone, no shop (1 January 2027).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_listed_colours.py
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.title_colours import _SHADES, _names_a_colour

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    shades = "|".join(sorted(_SHADES, key=len, reverse=True))
    one = rf"(?:[a-z]+ )?(?:{shades})"
    listed = re.compile(rf"(?<![\w-]){one}(?:\s*,\s*{one})*\s*(?:,|&|/|and)\s*{one}(?![\w-])")
    own = re.compile(r"^.*(\s[-\u2013\u2014|]\s)(.+)$")
    white = re.compile(r"(?<!\w)(?:cool|warm|daylight|day|natural|neutral|soft|bright|pure|milky|opal)[ -]white(?!\w)")
    by_kind: dict[str, Counter[str]] = defaultdict(Counter)
    lights: dict[str, Counter[str]] = defaultdict(Counter)
    for product, kinds in zip(held.products, held.kinds):
        title = " ".join(str(product.title or "").lower().split())
        kind = "+".join(sorted(kind for kind in kinds if not kind.startswith("__")))[:40] or "none"
        last = own.search(title)
        if last is not None:
            mine = re.split(r"\s*/\s*", last[2].strip())[0]
            found = listed.search(title[: last.start(1)])
            if found is not None and _names_a_colour(mine):
                names = re.findall(rf"(?<!\w)(?:{shades})(?!\w)", found[0])
                by_kind[kind][f"{'in ' if set(re.findall(r'[a-z]+', mine)) & set(names) else 'NOT '}|{found[0]} => {mine} | {title[:80]}"] += 1
        for word in white.findall(title):
            lights[kind][word] += 1
    for kind, titles in sorted(by_kind.items(), key=lambda pair: -sum(pair[1].values())):
        print(f"C|{kind}|{sum(titles.values())}|" + " ¦ ".join(f"{name} x{count}" for name, count in titles.most_common(60 if kind.startswith(('sofa', 'bed', 'chair', 'garden', 'sideboard', 'table')) else 8)))
    for kind, words in sorted(lights.items(), key=lambda pair: -sum(pair[1].values()))[:40]:
        print(f"W|{kind}|{sum(words.values())}|" + "; ".join(f"{name} {count}" for name, count in words.most_common(9)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
