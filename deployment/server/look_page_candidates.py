"""What the site's own search answers for a list of searches: a read-only look
(owner, 2026-12-25: «δες πόσες υποκατηγορίες έχει, φτιάξε τα pages»).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_page_candidates.py ask ROOT SEARCHES.json OUT.json
    look_page_candidates.py pages SEARCHES.json NEW.json
    look_page_candidates.py changes OLD.json NEW.json
    look_page_candidates.py standing OLD.json NEW.json

`ask`: each search as the site makes it with the code at ROOT, with no AI and kept nowhere: how many
products, their shops and prices, the words it could not match, its first four and the time it took. A
catalogue another version of the code prepared is read all the same: only how a search is read differs.
`pages`: the candidates for pages, each with the share of its parent's products it holds and an earlier
candidate with nearly the same products. `changes`: the searches two versions answer differently. `standing`: the pages of
`data/category_pages.json` two versions answer differently, those that no longer meet a page's rule, and the
candidates with no page that meet it now.
Titles, prices and shops' names as the site shows them; never a link or an id. Always exits 0.
"""
from __future__ import annotations

import dataclasses
import gzip
import json
import os
import re
import statistics
import sys
import time
from collections import Counter
from pathlib import Path

LEAST = 6


def ask(root: Path, searches: Path, out: Path) -> None:
    for folder in (root, root / "src"):
        sys.path.insert(0, str(folder))
    from picwise_providers import prepared_catalogue

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    if stated:
        prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    other_kinds = os.environ.get("PICWISE_LOOK_KINDS", "")
    if other_kinds:
        # The products another version of the code gives another kind (`look_kinds_changed.py`).
        changed = {int(place): frozenset(kinds) for place, kinds in json.loads(Path(other_kinds).read_text()).items()}
        as_prepared = prepared_catalogue._catalogue_from_payload

        def with_changes(*args, **kwargs):
            prepared = as_prepared(*args, **kwargs)
            kinds = [changed.get(place, held) for place, held in enumerate(prepared.kinds)]
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from look_names import as_this_code_names, as_this_code_prepares

            products, fields, _places = as_this_code_names(prepared.products, prepared.search_fields)
            return dataclasses.replace(
                prepared, kinds=type(prepared.kinds)(kinds), products=type(prepared.products)(products),
                search_fields=type(prepared.search_fields)(fields), **as_this_code_prepares(products, kinds, prepared.non_new),
            )

        prepared_catalogue._catalogue_from_payload = with_changes
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.state import peek_search_catalogue_counts, prepared_catalogue_status
    from picwise_search import resolve_live_search
    from picwise_surface.reference import provider_feed_cards_will_render

    began = time.monotonic()
    resolve_live_search("kettle")
    print("the catalogue:", prepared_catalogue_status(), peek_search_catalogue_counts(), f"loaded in {time.monotonic() - began:.0f} s")
    found, took_all = {}, []
    for query in json.loads(searches.read_text(encoding="utf-8")):
        began = time.monotonic()
        try:
            answer = resolve_live_search(query, shown=100_000)
        except Exception as error:  # noqa: BLE001
            found[query] = {"failed": type(error).__name__}
            continue
        took = time.monotonic() - began
        took_all.append(took)
        if not provider_feed_cards_will_render(answer):
            found[query] = {"total": 0, "state": str(getattr(answer, "provider_feed_selection_status", ""))}
            continue
        products = tuple(answer.provider_feed_selected_products) + tuple(answer.provider_feed_more_products or ())
        prices = sorted(price for price in (parse_price_amount(str(product.get("price_text") or "")) or 0.0 for product in products) if price)
        found[query] = {
            "total": int(answer.provider_feed_total_count or 0),
            "ids": [str(product.get("provider_product_id") or "") for product in products],
            "titles": [f"{str(product.get('title') or '')[:80]}" for product in products],
            "shops": Counter(str(product.get("merchant_name") or "") for product in products).most_common(),
            "low": prices[0] if prices else 0, "middle": statistics.median(prices) if prices else 0, "high": prices[-1] if prices else 0,
            "unmatched": [str(term) for term in (answer.provider_feed_unmatched_query_terms or ())],
            "partial": [[str(term), int(count)] for term, count in (answer.provider_feed_partially_matched_terms or ())],
            "recommended": str(answer.provider_feed_decision_status or ""),
            "rank": (sum(1 for price in prices if price < (parse_price_amount(str(products[0].get("price_text") or "")) or 0.0)) / max(1, len(prices) - 1)) if products else 0,
            "ms": round(1000 * took),
            "first": [f"{str(product.get('title') or '')[:64]} [{product.get('price_text')} {str(product.get('merchant_name') or '')[:12]}]" for product in products[:int(os.environ.get("PICWISE_LOOK_FIRST", "6"))]],
        }
    out.write_text(json.dumps(found, ensure_ascii=False), encoding="utf-8")
    took_all.sort()
    if took_all:
        print(f"{len(took_all)} searches, {sum(took_all):.0f} s; the middle {1000 * took_all[len(took_all) // 2]:.0f} ms, the slowest {1000 * took_all[-1]:.0f} ms")


def _line(row: dict) -> str:
    shops = row["shops"]
    top = shops[0] if shops else ("", 0)
    return (f"{row['total']}|{len(shops)}|{100 * top[1] // max(1, len(row['ids']))}% {top[0]}|£{row['low']:,.0f} £{row['middle']:,.0f} £{row['high']:,.0f}"
            + (f"|not {','.join(row['unmatched'])}" if row["unmatched"] else "")
            + (f"|some {','.join(f'{term}:{count}' for term, count in row['partial'])}" if row["partial"] else "")
            + ("" if row["recommended"] == "recommended" else "|no Recommended"))


def pages(candidates: Path, answers: Path) -> None:
    rows, found = json.loads(candidates.read_text(encoding="utf-8")), json.loads(answers.read_text(encoding="utf-8"))
    sets: dict[str, frozenset] = {}
    order: list[tuple[str, frozenset]] = []
    for row in rows:
        answer = found.get(row["query"]) or {}
        if not answer.get("total"):
            print(f"P|{row['name']}|0|{answer.get('state', answer.get('failed', ''))}")
            continue
        ids = frozenset(answer["ids"])
        sets[row["name"]] = ids
        parent = sets.get(row.get("parent") or "")
        share = f"|of {row['parent']} {100 * len(ids & parent) / max(1, len(parent)):.0f}%" if parent else ""
        twin = next((name for name, other in order if len(ids & other) >= 0.85 * len(ids | other)), "") if len(ids) >= LEAST else ""
        if len(ids) >= LEAST:
            order.append((row["name"], ids))
        print(f"P|{row['name']}|{_line(answer)}{share}" + (f"|twin of {twin}" if twin else ""))
        if answer["total"] >= LEAST and not answer["unmatched"] and not answer["partial"]:
            print("T|" + " ¦ ".join(answer["first"]))


def changes(old_path: Path, new_path: Path) -> None:
    old, new = json.loads(old_path.read_text(encoding="utf-8")), json.loads(new_path.read_text(encoding="utf-8"))
    same = 0
    for query, after in new.items():
        before = old.get(query) or {}
        was, now = set(before.get("ids", [])), set(after.get("ids", []))
        if was == now:
            same += 1
            continue
        came = [title for key, title in zip(after.get("ids", []), after.get("titles", [])) if key not in was]
        went = [title for key, title in zip(before.get("ids", []), before.get("titles", [])) if key not in now]
        told = lambda row: (f"{row.get('total', 0)}" + (f" not {','.join(row['unmatched'])}" if row.get("unmatched") else ""))  # noqa: E731
        spread = lambda rows, many: rows if len(rows) <= many else [rows[round(i * (len(rows) - 1) / (many - 1))] for i in range(many)]  # noqa: E731
        print(f"C|{query}|{told(before)}->{told(after)}|+{len(came)} " + " ¦ ".join(spread(sorted(set(came)), 4))
              + (f" |-{len(went)} " + " ¦ ".join(spread(sorted(set(went)), 3)) if went and not before.get("unmatched") else ""))
    print(f"{len(new)} searches, {same} the same")


def _meets(row: dict) -> str:
    """Why a search may have no page, by the rule of `data/category_pages.json`; empty when it may."""
    if not row.get("total"):
        return "nothing found"
    many, shops = row["total"], row["shops"]
    share = shops[0][1] / max(1, len(row["ids"])) if shops else 1
    if row["unmatched"]:
        return "not " + ",".join(row["unmatched"])
    if many < 8:
        return f"{many} products"
    if len(shops) < 2:
        return "one shop"
    return f"{100 * share:.0f}% {shops[0][0]}" if share > (0.80 if many < 20 else 0.95) else ""


def standing(old_path: Path, new_path: Path) -> None:
    old, new = json.loads(old_path.read_text(encoding="utf-8")), json.loads(new_path.read_text(encoding="utf-8"))
    listed = json.loads((Path.cwd() / "data" / "category_pages.json").read_text(encoding="utf-8"))["pages"]
    pages_now: list[tuple[str, frozenset]] = []
    changed = 0
    for page in listed:
        query = page.get("query")
        if not query or query not in new:
            continue
        before, after = old.get(query) or {}, new[query]
        now, was = frozenset(after.get("ids", [])), frozenset(before.get("ids", []))
        twin = next((slug for slug, other in pages_now if now and len(now & other) >= 0.85 * len(now | other)), "")
        pages_now.append((page["slug"], now))
        why = _meets(after)
        if now != was or why or twin:
            changed += now != was
            print(f"S|{page['batch']}|{page['slug']}|{before.get('total', 0)}->{after.get('total', 0)}|+{len(now - was)} -{len(was - now)}"
                  + (f"|FAILS: {why}" if why else "") + (f"|twin of {twin}" if twin else ""))
    print(f"{len(pages_now)} pages asked, {changed} with other products now")
    have = {page.get("query") for page in listed}
    candidates = json.loads((Path(__file__).resolve().parent / "page_candidates.json").read_text(encoding="utf-8"))
    passing = 0
    for row in candidates:
        query = row["query"]
        after = new.get(query) or {}
        if query in have or _meets(after):
            continue
        now = frozenset(after["ids"])
        twin = next((slug for slug, other in pages_now if len(now & other) >= 0.85 * len(now | other)), "")
        if twin:
            continue
        pages_now.append((row.get("slug") or query, now))
        passing += 1
        print(f"N|{row['name']}|{query}|{_line(after)}|under {row.get('parent') or '-'}|" + " ¦ ".join(after["first"][:3]))
    print(f"{passing} candidates with no page meet the rule now")


def main(argv: list[str]) -> int:
    kind, *paths = argv
    {"ask": ask, "pages": pages, "changes": changes, "standing": standing}[kind](*(Path(path) for path in paths))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
