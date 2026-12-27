"""The trial of the shops that say yes at Awin coming in by themselves
(`picwise_providers.joined_shops`; the general manager's order, step 1), on GitHub's runner,
never on the server. Read-only: nothing on the server or the site changes, no shop is asked,
nothing is asked of any AI.

    trial_joined_shops.py ask  <folder>   # Awin's lists read, the feeds named, both links downloaded
    trial_joined_shops.py rows <folder>   # why rows of the shops that came are left out before judging
    trial_joined_shops.py only <folder>   # the joined shops' feeds alone (joined.bin), beside a first feed of
                                          # one invented product (first.csv), to prepare them by themselves
    trial_joined_shops.py tell <folder>   # after tools/prepare_catalogue.py: what each shop brings

`ask` goes the night's own way: the programmes and the feed list read as the checks' recording
reads them (`print_programmes`), the feeds named (`choose_feeds`; every shop that could come at
once, not a few a night, so that the largest night is the one measured), the second link asked
for them beside its own by the preparation's own code (`awin_adapter`). It says whether Awin
gave the longer link and which shops its copy holds more. `tell` prints the catalogue's
products and shops, then for each shop that came its rows in the feed, those a card can show
and those the caps kept, by department. The runner has no checks, no shops' catalogues and no
AI's lines (the server's): what it says a shop brings is the most, before its products are asked
on its own site.

The repository is public and so is the log: counts and shops' names; never a link, a key, the
account's number or a feed's.
"""
from __future__ import annotations

import json
import os
import sys
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for folder in (ROOT / "src", ROOT / "deployment" / "server"):
    sys.path.insert(0, str(folder))

import print_programmes as awin  # noqa: E402
from picwise_providers import awin_adapter, joined_shops as J  # noqa: E402
from picwise_providers.eligibility import LEFT_OUT_SHOPS  # noqa: E402

CAME = "came.json"


def ask(folder: Path) -> int:
    environ = os.environ
    links = [str(environ.get(name) or "").strip() for name in ("AWIN_FEED_URL", "AWIN_FEED_URL_AWIN")]
    token, publisher = str(environ.get("AWIN_API_TOKEN") or "").strip(), str(environ.get("AWIN_PUBLISHER_ID") or "").strip()
    key = awin.feed_key(*links)
    mask = awin.Masked([token, publisher, key, *links])

    def say(line: str) -> None:
        print(mask(line), flush=True)

    for number, link in enumerate(links, start=1):
        say(f"the feed's link {number}, how it asks: {awin.link_shape(link)}")
    first, _errors = awin_adapter.materialize_feed_url(links[0])
    if first is None:
        say("the first link could not be read")
        return 1
    # As the server holds it the night before: the second link's copy, asked as the owner gave it.
    before, _errors = awin_adapter.materialize_feed_url(links[1])
    if before is None:
        say("the second link could not be read")
        return 1
    size = os.stat(before).st_size
    firsts = awin.feed_shops(first)
    in_copies = {**awin.feed_shops(before), **firsts}
    if not publisher:
        publisher = awin.find_publisher(token, awin._get)
        mask.values = sorted({*mask.values, publisher}, key=len, reverse=True)
    listed = awin.programmes(publisher, token, awin._get, time.sleep, say)
    joined = {ident for ident, programme in listed.items() if programme.get("relationship") == "joined"}
    feed_rows = awin.feed_list(key, awin._get)
    say(f"joined at Awin: {len(joined)}; in the two links' copies: {len(in_copies)} advertisers, "
        f"{len(joined & set(in_copies))} of them joined")
    words = {"in_copies": set(in_copies), "today": datetime.now(timezone.utc).date(), "left_out": LEFT_OUT_SHOPS}
    say("a night: " + J.say_choice(J.choose_feeds(joined, feed_rows, links, **words), on=True))
    J.MOST_NEW = 1000
    choice = J.choose_feeds(joined, feed_rows, links, **words)
    say("every one at once (this trial): " + J.say_choice(choice, on=True))
    J.write_list(folder / J.LIST_NAME, choice)
    aside = {name for name, _why in choice.left_aside}
    for row in feed_rows:
        if awin._column(row, "Advertiser Name") in aside:
            say("  left aside: " + " | ".join([awin._column(row, name) or "-" for name in (
                "Advertiser Name", "Feed Name", "Language", "Primary Region", "No of products", "Last Imported")]))
    longer = J.with_feeds(links[1], (feed.feed for feed in choice.feeds))
    say(f"the second link names {len(J.feeds_of_link(links[1]))} feeds; with the joined shops' {len(J.feeds_of_link(longer))}")
    os.utime(before, (0, 0))
    started = time.time()
    path, _errors = awin_adapter.materialize_feed_url(links[1], with_joined=longer)
    say(f"the second link with them: {awin_adapter.last_joined()} by Awin, in {time.time() - started:.0f} s; "
        f"{size / 1048576:.1f} MB before, {(os.stat(path).st_size if path else 0) / 1048576:.1f} MB with them")
    held = awin.feed_shops(path) if path else {}
    came = {ident: name for ident, name in held.items() if ident not in in_copies}
    lost = sorted(name for ident, name in in_copies.items() if ident not in held and ident not in firsts)
    say(f"shops more in its copy: {len(came)}: " + (", ".join(sorted(came.values(), key=str.casefold)) or "none")
        + f"; shops it lost: {', '.join(lost) or 'none'}")
    (folder / CAME).write_text(json.dumps({"came": sorted(came.values()), "asked": [feed.shop for feed in choice.feeds]}),
                               encoding="utf-8")
    return 0


def only(folder: Path) -> int:
    """The feeds of the joined shops neither link carries, downloaded alone: what they bring is then
    prepared by itself in minutes (`tools/prepare_catalogue.py --feed-file first.csv` with
    `AWIN_FEED_FILE_AWIN=joined.bin`). The shops the links carry are told by the site's public note."""
    import csv

    link = str(os.environ.get("AWIN_FEED_URL_AWIN") or "").strip()
    token, publisher = str(os.environ.get("AWIN_API_TOKEN") or "").strip(), str(os.environ.get("AWIN_PUBLISHER_ID") or "").strip()
    key = awin.feed_key(link)
    mask = awin.Masked([token, publisher, key, link])
    publisher = publisher or awin.find_publisher(token, awin._get)
    listed = awin.programmes(publisher, token, awin._get, time.sleep, lambda line: None)
    joined = {ident for ident, programme in listed.items() if programme.get("relationship") == "joined"}
    feed_rows = awin.feed_list(key, awin._get)
    note = json.loads((folder / "prepared.json").read_text(encoding="utf-8"))
    on_site = {" ".join(str(entry.get("shop") or "").split()).casefold()
               for entry in ((note.get("intake") or {}).get("shops") or []) if isinstance(entry, dict)}
    names = {awin._column(row, "Advertiser ID"): awin._column(row, "Advertiser Name").casefold() for row in feed_rows}
    J.MOST_NEW = 1000
    # Shops asked for by name, whether the site knows them already or not.
    wanted = {name.strip().casefold() for name in os.environ.get("PICWISE_ONLY_SHOPS", "").split(";") if name.strip()}
    if wanted:
        on_site = {name for name in names.values() if name not in wanted}
        if os.environ.get("PICWISE_LEFT_OUT_TOO") == "1":
            globals()["LEFT_OUT_SHOPS"] = ()
    choice = J.choose_feeds(joined, feed_rows, [link], in_copies={ident for ident, name in names.items() if name in on_site},
                            today=datetime.now(timezone.utc).date(), left_out=LEFT_OUT_SHOPS)
    print(mask(J.say_choice(choice, on=True)))
    alone = J._FEEDS.sub(lambda match: match.group(1) + ",".join(feed.feed for feed in choice.feeds), link, count=1)
    ok, errors = awin_adapter._download_feed(alone, str(folder / "joined.bin"))
    print(mask(f"their feeds alone: {'downloaded' if ok else 'not given: ' + ', '.join(errors)}"))
    with (folder / "first.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["aw_product_id", "product_name", "merchant_id", "merchant_name", "search_price", "currency", "aw_deep_link",
                         "merchant_image_url", "in_stock", "merchant_category"])
        writer.writerow(["1", "Invented kettle", "1", "No shop", "19.99", "GBP", "https://shop.example.invalid/1",
                         "https://shop.example.invalid/1.jpg", "1", "Kettles"])
    return 0 if ok else 1


def rows(folder: Path) -> int:
    """Of each shop that came, how many rows its feed gives and how many the second link's first
    reading leaves out (`awin_adapter.second_row_keep_of`), by what each lacks."""
    came = set(json.loads((folder / CAME).read_text(encoding="utf-8"))["came"])
    path = awin_adapter._feed_cache_path(str(os.environ.get("AWIN_FEED_URL_AWIN") or "").strip())
    told: dict[str, Counter] = {name: Counter() for name in came}
    keep = awin_adapter.second_row_keep_of(set())

    def take(row: dict) -> None:
        shop = " ".join(str(row.get("merchant_name") or "").split())
        if shop not in told:
            return
        count = told[shop]
        count["rows"] += 1
        count["kept"] += 1 if keep(row) else 0
        currency = str(row.get("currency") or "").strip().upper() or "none"
        count[f"currency {currency}"] += 1
        count["with a price"] += 1 if str(row.get("search_price") or row.get("price") or "").strip() not in ("", "0", "0.00") else 0
        stock = str(row.get("in_stock") or row.get("stock_status") or "").strip().lower() or "says nothing"
        count[f"stock {stock}"] += 1
        words = [column for column in ("merchant_product_category_path", "category_name", "merchant_category", "product_type")
                 if str(row.get(column) or "").strip()]
        count["category words in " + (", ".join(words) or "no column")] += 1

    awin_adapter.read_feed_rows_into(path, take)
    for shop in sorted(told, key=lambda name: -told[name]["rows"]):
        count = told[shop]
        print(f"{shop}: {count.pop('rows', 0):,} rows, {count.pop('kept', 0):,} read on: "
              + "; ".join(f"{what} {number:,}" for what, number in count.most_common(9)))
    return 0


def tell(folder: Path) -> int:
    from picwise_providers.catalogue_cap import category_of, shop_of
    from picwise_providers.prepared_catalogue import read_prepared_catalogue_to_measure

    came = set(json.loads((folder / CAME).read_text(encoding="utf-8"))["came"])
    note = json.loads((folder / "run" / "prepared.json").read_text(encoding="utf-8"))
    print(f"the catalogue: prepared {note.get('prepared')}; {note.get('products'):,} products of {note.get('shops')} shops")
    prepared = read_prepared_catalogue_to_measure(folder / "run" / "catalogue.json.gz")
    kept: Counter = Counter()
    departments: dict[str, Counter] = {}
    for product in prepared.products:
        shop = shop_of(product)
        kept[shop] += 1
        if shop in came:
            departments.setdefault(shop, Counter())[category_of(product)] += 1
    print(f"the shops that came: {len(came)}; their products the caps keep: {sum(kept[shop] for shop in came):,} "
          f"of {sum(kept.values()):,}")
    rows = {str(entry.get("shop")): entry for entry in ((note.get("intake") or {}).get("shops") or []) if isinstance(entry, dict)}
    for shop in sorted(came, key=lambda name: -kept[name]):
        entry = rows.get(shop) or {}
        print(f"  {shop}: {int(entry.get('rows') or 0):,} rows, {int(entry.get('shown') or 0):,} a card can show, "
              f"{kept[shop]:,} kept: " + ", ".join(f"{name} {count:,}" for name, count in
                                                   departments.get(shop, Counter()).most_common(4)))
        reasons = entry.get("reasons") or {}
        if reasons:
            print("      held for: " + ", ".join(f"{why} {int(count):,}" for why, count in
                                                 sorted(reasons.items(), key=lambda item: -int(item[1]))[:4]))
    return 0


if __name__ == "__main__":
    raise SystemExit({"ask": ask, "only": only, "rows": rows, "tell": tell}[sys.argv[1]](Path(sys.argv[2])))
