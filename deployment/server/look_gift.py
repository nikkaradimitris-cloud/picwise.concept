"""Why "gift for 1 year old" says its age was not matched and "gifts for 1 year old" does not (1 January 2027). Read-only.

    PICWISE_PREPARED_CATALOGUE_FILE=... look_gift.py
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

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import ages, resolve_live_search

    real, calls = ages.fit_for_the_child, []

    def told(products):
        kept = real(products)
        asked = ages._ASKED.get()
        calls.append((ages._KIND.get()[0], len(products), len(kept), None if asked is None else (asked.youngest, len(asked.suited))))
        return kept

    ages.fit_for_the_child = told
    said = ages._Asked.said_by

    def said_by(self, shown):
        out = said(self, shown)
        missing = [str(product.get("title"))[:60] for product in shown if (str(product.get("provider_key") or ""), str(product.get("provider_product_id") or "")) not in self.suited]
        print(f"   SAID_BY {out}: shown {len(shown)}, suited {len(self.suited)}, not among them {missing[:4]}")
        return out

    ages._Asked.said_by = said_by
    for query in ("gift for 1 year old", "gifts for 1 year old", "gift for 1 year old", "present for 1 year old", "gift for baby", "toys for 1 year old"):
        calls.clear()
        found = resolve_live_search(query, shown=100_000)
        print(f"Q|{query}|{found.provider_feed_total_count}|not {found.provider_feed_unmatched_query_terms}|{found.understood_concept_name}|{[c for c in found.kind_choices or ()][:5]}|{[c for c in found.reason_codes if 'feed_status' not in c][:12]}")
        for call in calls:
            print("   FIT", call)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
