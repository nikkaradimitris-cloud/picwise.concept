"""What the general words show on the server's catalogue: a read-only look (30/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_general_words.py [FIRST]

For each general word (`picwise_search.general_words`), from the one named FIRST on: how many products its first kind has, the choices the
page offers, and its first four cards. Titles, prices and shops' names as the site shows them, never a link. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    prepared_catalogue.read_prepared_catalogue_to_measure(path)
    from picwise_search import resolve_live_search
    from picwise_search.general_words import _BY_NAMES

    names = [(entry[0].split(",")[0].strip(), entry[1]) for entry in _BY_NAMES]
    first = sys.argv[1] if len(sys.argv) > 1 else names[0][0]
    names = names[next((at for at, (name, _searches) in enumerate(names) if name == first), 0):]
    for name, searches in names:
        answer = resolve_live_search(name, shown=4)
        lost = [search for search in searches if search not in tuple(answer.kind_choices or ())]
        print(f"G|{name}|{answer.provider_feed_total_count}|{answer.understood_concept_name}|offers {', '.join(answer.kind_choices or ()) or '-'}|without {', '.join(lost) or '-'}")
        for product in tuple(answer.provider_feed_selected_products)[:4]:
            print(f"   > {str(product.get('title'))[:80]} [{product.get('price_text')} {product.get('merchant_name')}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
