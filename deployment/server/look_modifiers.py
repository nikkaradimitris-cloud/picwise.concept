"""Which words titles say beside a kind's name and which anywhere: a read-only look (owner, 2026-12-26, 14:45
Athens: «φτιάξε ό,τι θεωρείς μετά από δική σου έρευνα ότι στέκει»; "gucci perfume" and "amd motherboard" were
answered with every perfume and every motherboard, "could not match", though the shops have 17 and 115).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_modifiers.py [LEAST]

For each kind of LEAST products or more, its titles' own words: in how many titles each stands beside the kind's
name, as the search reads a word typed before it, and in how many anywhere, with titles of the rest. Titles only;
never a link or an id. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]

_STOP = set("""with and for the from its your that this set pack new per all any one two uk size small large medium
in of to by on or x cm mm inch inches ft kg ml gb tb""".split())


def _spread(rows: list[str], many: int) -> list[str]:
    rows = sorted(set(rows))
    if len(rows) <= many:
        return rows
    return [rows[round(index * (len(rows) - 1) / (many - 1))] for index in range(many)]


def main(least: int) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers import search_selection as S

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared = prepared_catalogue.read_prepared_catalogue_to_measure(path)
    of_kind: dict[str, list] = defaultdict(list)
    for product, fields, kinds in zip(prepared.products, prepared.search_fields, prepared.kinds):
        for kind in kinds:
            if not kind.startswith("__"):
                of_kind[kind].append((product, fields))
    anywhere_known = S._qualifier_feed_words()
    print(f"{len(of_kind)} kinds")
    for kind, rows in sorted(of_kind.items(), key=lambda pair: -len(pair[1])):
        if len(rows) < least:
            break
        names = S._kind_name_pattern(kind)
        if not names:
            continue
        own = set(re.findall(r"\w+", names.replace("\\", " ")))
        brands = {word for _product, fields in rows for word in fields.get("brand", "").split()}
        said, near, rest = Counter(), Counter(), defaultdict(list)
        # The word right before the name, or one word between, as the search reads a typed one.
        beside = re.compile(rf"(?<!\w)([^\W\d_][\w'’]*)(?:[\s-]+(\w+))?[\s-]+(?:{names})(?!\w)", re.I)
        for product, fields in rows:
            title = str(product.title or "")
            low = fields.get("title", "") or title.lower()
            words = {word for word in re.findall(r"[^\W\d_][\w'’]{2,}", low)} - own - _STOP - anywhere_known
            text = " ".join(fields[name] for name in S._KIND_PHRASE_FIELDS if fields.get(name))
            close = set()
            for found in re.finditer(rf"(?=(?<!\w)([^\W\d_][\w'’]*)[\s-]+(?:\w+[\s-]+)?(?:{names})(?!\w))", text, re.I):
                close.add(found.group(1).lower())
            for word in words:
                said[word] += 1
                if word in close:
                    near[word] += 1
                elif len(rest[word]) < 400:
                    rest[word].append(title)
        lines = []
        for word, many in said.items():
            if many < 8 or not near[word] or word in brands or many - near[word] < 3:
                continue
            lines.append((many - near[word], word))
        lines.sort(reverse=True)
        print(f"K|{kind}|{len(rows)}")
        for more, word in lines[:14]:
            print(f"  {word} {near[word]}->{said[word]}: " + " ¦ ".join(title[:78] for title in _spread(rest[word], 3)))
        # Brands the shops name in the title and not in the brand field: nothing beside, much anywhere.
        lost = [(many, word) for word, many in said.items() if many >= 8 and word not in brands and near[word] <= 0.15 * many]
        lost.sort(reverse=True)
        print("  only elsewhere: " + ", ".join(f"{word} {many}" for many, word in lost[:28]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(int(sys.argv[1]) if len(sys.argv) > 1 else 60))
