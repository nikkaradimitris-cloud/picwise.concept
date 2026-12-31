"""How long a search takes with a checkout's code on the server's catalogue, copied to GitHub's runner: read-only (31/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_times.py ROOT "samsung" "super mario" ...

For each: the best of three, in milliseconds, how many products it finds and its first card. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
import time
from pathlib import Path


def main(root: str, queries: list[str]) -> int:
    sys.path[:0] = [root, str(Path(root) / "src")]
    from picwise_providers import prepared_catalogue

    path = Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"])
    with gzip.open(path, "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search
    from picwise_search import several_kinds

    resolve_live_search("kettle")
    whole = 0.0
    for query in queries:
        best, answer = None, None
        for _ in range(3):
            several_kinds._KEPT.clear()
            began = time.perf_counter()
            answer = resolve_live_search(query)
            took = time.perf_counter() - began
            best = took if best is None or took < best else best
        whole += best
        first = next(iter(answer.provider_feed_selected_products or ()), {})
        print(f"T|{query}|{1000 * best:.0f} ms|{answer.provider_feed_total_count}|{str(first.get('title') or '')[:70]}")
    print(f"T|all {len(queries)}|{1000 * whole:.0f} ms")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1], sys.argv[2:]))
