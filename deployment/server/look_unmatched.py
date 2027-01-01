"""The words of the searches the page says it could not match, by how many searches hold them, with what their kinds answer: which of them ask for
nothing, and which ask for what we have under another word (1 January 2027). A read-only look on the night's catalogue: words, counts, searches.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_unmatched.py ROOT LIST.json
"""
from __future__ import annotations

import gzip
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path


def main(root: str, listed: str) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    from picwise_providers import prepared_catalogue

    with gzip.open(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]), "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import live_search_resolver as R

    R.resolve_live_search("kettle")
    said: dict[str, list[tuple[str, int]]] = defaultdict(list)
    asked = empty = 0
    for query in dict.fromkeys(json.load(open(listed, encoding="utf-8"))):
        answer = R.resolve_live_search(query)
        asked += 1
        count = answer.provider_feed_total_count or 0
        empty += not count
        for term in answer.provider_feed_unmatched_query_terms or ():
            said[str(term)].append((query, count))
    print(f"T|{asked} searches, {empty} answered with nothing, {len(said)} words not matched")
    for word, rows in sorted(said.items(), key=lambda item: -len(item[1])):
        if len(rows) < 3:
            continue
        print(f"U|{len(rows)}|{word}|{sum(1 for _q, count in rows if not count)} with nothing|{'; '.join(f'{query} {count}' for query, count in rows[:7])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:3]))
