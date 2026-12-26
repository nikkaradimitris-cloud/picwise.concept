"""Which of the catalogue's shops PicWise's Awin account is joined to, and how fresh each
shop's feed is: read from Awin, never by a click (owner, 2026-11-21: «Δεν πατιούνται ποτέ
αυτόματα τα links του Awin, για να μη γίνονται ψεύτικα κλικ»; task 3 of the work split by
model: «Awin's feed list and programmes (joined, last update)»). The look at 95 cards of
21/11 found every button sound on PicWise's side, each leading to an Awin link; what
happens past it is Awin's, and a programme PicWise is not joined to, closed or suspended
is where it can fail.

    ssh picwise 'sudo systemd-run ... -p EnvironmentFile=/etc/picwise/picwise.env /usr/bin/python3 -' \\
        < deployment/server/print_programmes.py

Run once by .github/workflows/server-programmes.yml, on the server, as the site's user,
with the server's secrets in its environment (the Awin token, the feed links whose key the
feed list is read with). It asks Awin, a call every `PAUSE` seconds (Awin allows a
publisher about 20 a minute):

- the account's programmes, by PicWise's relationship to each: joined, pending,
  not joined, suspended, rejected (the Publisher API, `/publishers/<id>/programmes`);
- the product feed list (`productdata.awin.com/datafeed/list`): each feed's advertiser,
  its membership status, when Awin last imported it and how many products it holds.

The catalogue's shops are the advertisers of the feed's copies the preparation downloaded
(one per Awin link), by their id; the products each holds on the site are the night's
public note's (`balance.by_shop`). Prints per shop, the most products first, its
relationship, its feeds' membership and last import; then the products of the site by
relationship. Never the token, a key, a link or the account's id: each is masked before a
line is printed. Changes nothing.

Since 10/12 it also counts the answers to the applications of 9/12
(`docs/awin_applications_2026-12-09.md`; owner, 9/12: «Δεν σε εσύ πότε μαζεύονται αρκετές
απαντήσεις και ενημέρωσέ με»; `docs/PICWISE_DAILY_WORK.md`, "The applications of 9/12"):
each shop applied to, by its advertiser id, under the list Awin now gives it (joined,
pending, rejected...), right after the programmes are read; the record's lines are kept
here as written there (a test holds them to it), since the server runs this file alone.
"""
from __future__ import annotations

import csv
import glob
import gzip
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter, defaultdict
from datetime import datetime, timezone
from typing import Any, Callable, Iterable, Mapping

ACCOUNTS_API = "https://api.awin.com/accounts?type=publisher"
PROGRAMMES_API = "https://api.awin.com/publishers/{publisher}/programmes?relationship={relationship}"
FEED_LIST = "https://productdata.awin.com/datafeed/list/apikey/{key}"
RELATIONSHIPS = ("joined", "pending", "notjoined", "suspended", "rejected")
PAUSE = 3.5
CACHE_DIR = "/srv/picwise/shared/cache"
NOTE = "/srv/picwise/shared/public/prepared.json"
COPIES_APART_HOURS = 30.0
SHOPS_LISTED = 200
# A feed Awin last imported longer ago than this is told apart: its prices and stock may be old.
STALE_DAYS = 7
_GZIP_MAGIC = b"\x1f\x8b"
_KEY = re.compile(r"/apikey/([^/?#]+)")
_LINK = re.compile(r"[A-Za-z][A-Za-z0-9+.-]*://\S+")
csv.field_size_limit(sys.maxsize)

# The applications of 2026-12-09, a line a department as `docs/awin_applications_2026-12-09.md`
# writes it ("- Department: Shop (advertiser id), Shop (advertiser id)..."). A shop's name may
# hold a comma or a bracket of its own ("Earfun, Inc", "Ooni (UK)"); its id is the last bracket.
APPLIED_ON = "2026-12-09"
APPLIED_LINES = """
- Υπολογιστές: Box.co.uk (100685), Laptop Outlet (111534), Back Market UK (25205), Music Magpie (5792), Endgame Gear GBP (39626), noblechairs GBP (39622), EE Tech & Gaming (112400), Tech Trade (9002), ShopTo.Net (2943)
- Ηλεκτρονικά: Cambridge Audio UK (36294), Q Acoustics UK (102307), PURE Audio UK (115539), Earfun, Inc (61233), McIntosh UK (104883), AV.com (3586), Clifton Cameras (25687), Honor UK (28529), Unistellar UK (62307), Mozillion (31539)
- Ηλεκτρικές συσκευές: Appliance City (797), Appliance Centre (30679), Morphy Richards UK (115194), Hoover UK (18546), SEBO UK LTD (22851), Ecovacs UK (30761), Meaco UK (31711), Levoit UK (119839), Polti UK Affiliate Programme (115431), Daewoo Electricals (78424)
- Κουζίνα: Kuvings (121398), Cosori UK (119831), Tefal (82985), Salter (32559), Joseph Joseph UK (30663), Zwilling UK (34687), Hexclad UK (44987), Circulon (18358), Ooni (UK) (77076), Rocket Espresso (38418)
- Εργαλεία: Power Tools Direct (50133), JCB Tools (47665), Express Tools (100171), My Tool Shed (49385), Machine Mart (3131), Hyundai Power Equipment (17213), Trotec - UK (115373), Yale Store (19571), OLIGHT UK (19285), Kaiser Kraft UK (23877)
- Κήπος: Mowers Online (32077), Crocus (7833), Burford Garden Co. (59881), Garden Furniture Sales (81917), Buy Sheds Direct (25446), Shedstore (44687), Heat Outdoors (67648), Haws (110098), Niwaki (117415), Water Butts Direct (29601)
- Έπιπλα: Cult Furniture UK (125698), Furniture48 UK (84517), Furniture Direct Online UK (115831), FurnitureBox (116681), Oak&More (4430), Aspire Furniture LTD (23001), Office Furniture Online (29979), Beds.co.uk (32987), Mattressnextday (7807), Poltronesofà at SCS (3682)
- Σπίτι: Bedding Envy (55113), The Towel Shop (5611), Christy (15661), Bedeck Home (6321), Blinds2go UK (111426), Wallpaperdirect (3509), Durovin Bathrooms (29537), Hugrug.co.uk (120027), nkuku (18225), LSA International (6367)
- Φωτισμός: Lightbulbs Direct (6331), Simple Lighting Ltd UK (28401), Lights4fun (1531), Net Lighting (20013), Lights.co.uk (7574)
- Μόδα: Lacoste UK (15878), Ben Sherman (5032), Farah (11558), Original Penguin (11559), Lyle & Scott UK (24469), Hawes & Curtis (3321), Karen Millen UK (123576), Suitsupply UK (85913), Burton UK (1052), boohooMAN.com (7009)
- Παπούτσια: Clarks UK (2515), Shoe Zone (4253), Hunter Boots (67170), Herring Shoes (23568), Oliver Sweeney Trading Limited (15370), Dunlop Boots (127595), Xero Shoes (122850), Magnum Boots (82987), Foot Locker UK (15594), Reef Sandals (66592)
- Κοσμήματα και ρολόγια: Astley Clarke UK (123444), THOMAS SABO UK (17078), Citizen Watch (99383), Rotary (UK) (124386), The Jewel Hut (4277), Nixon UK (18251), Miles Jewellery (129311), Stephen Webster (42921), Philip Jones Jewellery (48301), Rachel Galley (49413)
- Ομορφιά και αρώματα: LOOKFANTASTIC UK (2082), Cult Beauty Global (29063), Escentual (2991), Perfume Click (6561), Parfumdreams UK (84335), allbeauty.com UK (911), Space NK - UK (59805), Lancôme UK (15734), Kiehls UK (15733), Wahl UK (21101)
- Αθλητικά: lululemon UK (57911), Speedo (7697), Canterbury of New Zealand (17180), Go Outdoors (3549), Millets (1521), JTX Fitness (5606), Tredz Limited (6821), Discount Golf Store (10153), Endura (18140), INOV8 (11023)
- Παιχνίδια: The Entertainer (1736), The Early Learning Centre (18463), Funko (30617), Tinney's Toys (117759), PlayPress Toys UK (101445), The Minifigure Store (114518), Liberty Games (7567), The Happy Puzzle Company (72473), Eurogames.com (29805), Smiffys (112290)
- Αυτοκίνητο: Euro Car Parts (3997), GSF Car Parts (12707), Wiper Blades UK (121990), My Motor World (47487), ARB 4X4 (127737), Direnza (104933), The Green Spark Plug Company (16976)
"""
_APPLIED_SHOP = re.compile(r"\s*(.+?)\s*\((\d+)\)\s*(?:,|$)")
# The order the applications' lists are told in; a shop in none of Awin's lists comes last.
APPLIED_ORDER = ("joined", "pending", "rejected", "suspended", "notjoined", "in no list")

Get = Callable[[str, Mapping[str, str]], tuple[int, bytes]]


def _get(url: str, headers: Mapping[str, str]) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers=dict(headers))
    try:
        with urllib.request.urlopen(request, timeout=120) as answer:
            return answer.status, answer.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()[:2000]
    except (urllib.error.URLError, OSError) as error:
        return 0, type(error).__name__.encode()


class Masked:
    """Every secret value, and each key a feed link carries, masked before a line is printed."""

    def __init__(self, values: Iterable[str]) -> None:
        self.values = sorted({value for value in values if value and len(value) >= 6}, key=len, reverse=True)

    def __call__(self, line: str) -> str:
        for value in self.values:
            line = line.replace(value, "***")
        return _LINK.sub("<link>", line)


def feed_key(*links: str) -> str:
    """The key a feed link carries (`.../apikey/<key>/...`), the feed list's key too."""
    for link in links:
        match = _KEY.search(str(link or ""))
        if match:
            return match.group(1)
    return ""


def feed_copies(cache_dir: str) -> list[str]:
    """Every copy of the feed the preparation downloaded, one per Awin link: those written
    within `COPIES_APART_HOURS` of the newest (as the nightly bot reads them)."""
    copies = glob.glob(os.path.join(cache_dir, "picwise_awin_feed_*.bin"))
    if not copies:
        return []
    written = {path: os.path.getmtime(path) for path in copies}
    newest = max(written.values())
    return sorted((path for path in copies if newest - written[path] <= COPIES_APART_HOURS * 3600),
                  key=lambda path: -written[path])


def feed_shops(path: str) -> dict[str, str]:
    """The advertisers of one copy of the feed: id -> name, read row by row."""
    with open(path, "rb") as probe:
        gzipped = probe.read(2) == _GZIP_MAGIC
    binary = gzip.open(path, "rb") if gzipped else open(path, "rb")
    with io.TextIOWrapper(binary, encoding="utf-8-sig", errors="replace", newline="") as text:
        reader = csv.reader(text)
        header = [name.strip().lower() for name in next(reader, None) or []]
        id_at = next((header.index(name) for name in ("merchant_id", "advertiser_id") if name in header), None)
        name_at = next((header.index(name) for name in ("merchant_name", "advertiser_name") if name in header), None)
        if id_at is None:
            return {}
        shops: dict[str, str] = {}
        for row in reader:
            ident = row[id_at].strip() if id_at < len(row) else ""
            if ident.isdigit() and ident not in shops:
                shops[ident] = " ".join(row[name_at].split()) if name_at is not None and name_at < len(row) else ""
        return shops


def note_products(path: str) -> dict[str, int]:
    """The products each shop holds on the site, by its name folded: the night's note."""
    try:
        with open(path, encoding="utf-8") as handle:
            note = json.load(handle)
    except (OSError, ValueError):
        return {}
    rows = ((note.get("balance") or {}).get("by_shop") or []) if isinstance(note, dict) else []
    return {" ".join(str(row.get("shop") or "").split()).casefold(): int(row.get("products") or 0)
            for row in rows if isinstance(row, dict)}


def _json(body: bytes) -> Any:
    try:
        return json.loads(body.decode("utf-8") or "null")
    except ValueError:
        return None


def find_publisher(token: str, get: Get) -> str:
    status, body = get(ACCOUNTS_API, {"Authorization": f"Bearer {token}", "Accept": "application/json"})
    answer = _json(body) if status == 200 else None
    rows = answer.get("accounts") if isinstance(answer, dict) else answer
    found = [str(row.get("accountId") or row.get("id") or "").strip() for row in (rows if isinstance(rows, list) else ())
             if isinstance(row, dict) and str(row.get("accountType") or row.get("type") or "publisher").lower() == "publisher"]
    found = [ident for ident in found if ident]
    if len(found) != 1:
        raise ValueError(f"the accounts call answered {status}, {len(found)} publisher accounts")
    return found[0]


def programmes(publisher: str, token: str, get: Get, sleep: Callable[[float], None],
               say: Callable[[str], None], read: set[str] | None = None) -> dict[str, dict[str, Any]]:
    """Advertiser id -> its programme as Awin lists it, with PicWise's relationship to it.
    `read`, when given, gets each relationship whose list Awin gave."""
    found: dict[str, dict[str, Any]] = {}
    keys: set[str] = set()
    for relationship in RELATIONSHIPS:
        sleep(PAUSE)
        status, body = get(PROGRAMMES_API.format(publisher=publisher, relationship=relationship),
                           {"Authorization": f"Bearer {token}", "Accept": "application/json"})
        answer = _json(body)
        rows = answer if isinstance(answer, list) else (answer or {}).get("data") if isinstance(answer, dict) else None
        if status != 200 or not isinstance(rows, list):
            say(f"programmes, {relationship}: Awin answered {status}")
            continue
        if read is not None:
            read.add(relationship)
        statuses = Counter(str(row.get("status") or "-") for row in rows if isinstance(row, dict))
        say(f"programmes, {relationship}: {len(rows):,}" + (f" ({', '.join(f'{k} {v}' for k, v in statuses.most_common())})"
                                                            if statuses else ""))
        for row in rows:
            if isinstance(row, dict) and str(row.get("id") or "").strip():
                keys.update(row)
                found.setdefault(str(row["id"]).strip(), {**row, "relationship": relationship})
    if keys:
        say("  a programme's fields: " + ", ".join(sorted(keys)))
    return found


def applications(text: str) -> dict[str, tuple[str, str]]:
    """Advertiser id -> (shop, department), from the record's lines
    ("- Department: Shop (id), Shop (id)"); any other line is passed over."""
    found: dict[str, tuple[str, str]] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("- ") or ":" not in line:
            continue
        department, _, shops = line[2:].partition(":")
        for match in _APPLIED_SHOP.finditer(shops):
            found.setdefault(match.group(2), (" ".join(match.group(1).split()), department.strip()))
    return found


def report_applications(applied: Mapping[str, tuple[str, str]], listed: Mapping[str, Mapping[str, Any]],
                        read: Iterable[str], say: Callable[[str], None], *, on: str = APPLIED_ON) -> None:
    """How many of the shops applied to stand in each of Awin's lists now; each one that is
    not pending named with its department; the approved counted by department. A list Awin
    did not give is said, since its shops then show as in no list."""
    by_list: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for ident, (name, department) in applied.items():
        relationship = str((listed.get(ident) or {}).get("relationship") or "in no list")
        by_list[relationship].append((department, name, ident))
    say(f"the applications of {on}: {len(applied)} shops; "
        + ", ".join(f"{relationship} {len(by_list[relationship])}" for relationship in APPLIED_ORDER
                    if by_list.get(relationship)))
    not_read = [relationship for relationship in RELATIONSHIPS if relationship not in set(read)]
    if not_read:
        say("  not whole: Awin did not give the list of " + ", ".join(not_read)
            + "; a shop of it shows as in no list")
    for relationship in APPLIED_ORDER:
        members = sorted(by_list.get(relationship) or [])
        if relationship == "pending" or not members:
            continue
        say(f"  {relationship}: " + "; ".join(f"{name} ({ident}, {department})" for department, name, ident in members))
    joined = Counter(department for department, _, _ in by_list.get("joined") or [])
    if joined:
        say("  joined by department: " + ", ".join(f"{department} {count}" for department, count in
                                                   sorted(joined.items(), key=lambda item: (-item[1], item[0]))))


def report_joined_feeds(applied: Mapping[str, tuple[str, str]], listed: Mapping[str, Mapping[str, Any]],
                        feeds: Iterable[Mapping[str, str]], say: Callable[[str], None], *,
                        on: str = APPLIED_ON) -> None:
    """For each shop applied to that Awin now lists as joined, its feeds in Awin's feed list:
    each feed's name, language, region, membership, products and last import, the most
    products first; "no feed listed" when it has none (added 23/12, the day the question of
    adding the approved shops goes to the owner: what each would bring). Never a feed's link
    or id: only the columns named here are printed."""
    by_advertiser: dict[str, list[Mapping[str, str]]] = defaultdict(list)
    for row in feeds:
        ident = _column(row, "Advertiser ID", "advertiser_id")
        if ident:
            by_advertiser[ident].append(row)
    joined = sorted((department, name, ident) for ident, (name, department) in applied.items()
                    if str((listed.get(ident) or {}).get("relationship") or "") == "joined")
    if not joined:
        return
    with_feed = sum(1 for _, _, ident in joined if by_advertiser.get(ident))
    say(f"the applications of {on}, the joined shops' feeds in Awin's feed list: {len(joined)} joined, "
        f"{with_feed} with a feed listed")

    def products(row: Mapping[str, str]) -> int:
        digits = re.sub(r"[^0-9]", "", _column(row, "No of products", "no_of_products"))
        return int(digits) if digits else 0

    for department, name, ident in joined:
        own = sorted(by_advertiser.get(ident) or [], key=lambda row: -products(row))
        if not own:
            say(f"  {name} ({ident}, {department}): no feed listed")
            continue
        parts = []
        for row in own:
            parts.append(" | ".join([
                _column(row, "Feed Name", "feed_name") or "-",
                _column(row, "Language", "language") or "-",
                _column(row, "Primary Region", "primary_region") or "-",
                _column(row, "Membership Status", "membership_status") or "-",
                f"{products(row):,} products",
                "last imported " + (_column(row, "Last Imported", "last_imported") or "-"),
            ]))
        say(f"  {name} ({ident}, {department}): " + "; ".join(parts))


# The words of a feed link whose value says nothing private, told as it is; of every other one
# only how many values it holds (its columns by their names).
_TOLD_WHOLE = ("language", "format", "delimiter", "compression", "adultcontent")


def link_shape(link: str) -> str:
    """How a feed link names what it asks for, told without the link: its words in their order,
    each with how many values it holds ("fid (57)"), the columns and the format as they are;
    never the key, a feed's number or the address (25/12, for the shops that pay to come in by
    themselves: whether the second link names its feeds one by one, so that a joined shop's
    feed can be asked for beside them, `docs/PICWISE_DAILY_WORK.md`, the order's step 1)."""
    path, _, query = re.sub(r"^[a-z]+://[^/]+", "", str(link or "").strip(), flags=re.IGNORECASE).partition("?")
    parts = [urllib.parse.unquote(part) for part in path.split("/")]
    if "apikey" not in parts:
        return "no key in its path" if any(parts) else "not set"
    rest = parts[parts.index("apikey") + 2:]
    while rest and not rest[-1]:
        rest.pop()

    def named(word: str) -> str:
        return word if re.fullmatch(r"[A-Za-z][A-Za-z_-]*", word) else "a word not a name"

    said = []
    for word, value in zip(rest[::2], rest[1::2]):
        values = [item for item in value.split(",") if item]
        if word.lower() == "columns":
            said.append(f"columns ({len(values)}): " + ", ".join(named(item) for item in values))
        elif word.lower() in _TOLD_WHOLE:
            said.append(f"{word} {value}")
        else:
            said.append(f"{named(word)} ({len(values)})")
    if len(rest) % 2:
        said.append("one word more")
    if query:
        names = {name for name, _ in urllib.parse.parse_qsl(query, keep_blank_values=True)}
        said.append("asked too: " + ", ".join(sorted(named(name) for name in names)))
    return "; ".join(said) or "nothing after its key"


def feed_list(key: str, get: Get) -> list[dict[str, str]]:
    """The product feed list: one row a feed, its columns named as Awin names them."""
    status, body = get(FEED_LIST.format(key=key), {"Accept": "text/csv"})
    if status != 200:
        raise ValueError(f"the feed list answered {status}")
    text = body.decode("utf-8-sig", errors="replace")
    return [dict(row) for row in csv.DictReader(io.StringIO(text))]


def _column(row: Mapping[str, str], *names: str) -> str:
    folded = {str(key).strip().casefold(): value for key, value in row.items()}
    for name in names:
        value = folded.get(name.casefold())
        if value is not None:
            return " ".join(str(value).split())
    return ""


def report(shops: Mapping[str, str], products: Mapping[str, int], listed: Mapping[str, Mapping[str, Any]],
           feeds: list[dict[str, str]], say: Callable[[str], None], *, now: datetime) -> None:
    """Per shop of the catalogue its relationship, its feeds' membership and last import; then
    the site's products by relationship."""
    by_advertiser: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in feeds:
        ident = _column(row, "Advertiser ID", "advertiser_id")
        if ident:
            by_advertiser[ident].append(row)
    memberships = Counter(_column(row, "Membership Status", "membership_status") or "-" for row in feeds)
    say(f"the feed list: {len(feeds):,} feeds of {len(by_advertiser):,} advertisers; membership: "
        + ", ".join(f"{status} {count}" for status, count in memberships.most_common()))
    rows = []
    for ident, name in shops.items():
        programme = listed.get(ident) or {}
        own_feeds = by_advertiser.get(ident) or []
        imported = sorted((_column(row, "Last Imported", "last_imported") for row in own_feeds), reverse=True)
        rows.append({
            "id": ident, "name": name, "products": products.get(" ".join(name.split()).casefold(), 0),
            "relationship": programme.get("relationship") or "in no list",
            "status": str(programme.get("status") or "-"),
            # Awin's own word on whether its links track now ("Online"/"Offline": an advertiser
            # whose balance ran out sends every click to a fallback address).
            "link": str(programme.get("linkStatus") or "-"),
            "membership": ", ".join(sorted({_column(row, "Membership Status", "membership_status") or "-"
                                            for row in own_feeds})) or "no feed listed",
            "imported": imported[0] if imported and imported[0] else "-",
        })
    rows.sort(key=lambda row: (-row["products"], row["name"].casefold()))
    total = sum(row["products"] for row in rows) or 1
    say(f"the catalogue's shops: {len(rows)} advertisers in the feed's copies, {total:,} products on the site")
    by_relationship: dict[str, list] = defaultdict(list)
    for row in rows:
        by_relationship[row["relationship"]].append(row)
    for relationship, members in sorted(by_relationship.items(), key=lambda item: -sum(r["products"] for r in item[1])):
        held = sum(row["products"] for row in members)
        links = Counter(row["link"] for row in members)
        say(f"  {relationship}: {len(members)} shops, {held:,} products ({100 * held / total:.1f}%); its links: "
            + ", ".join(f"{link} {count}" for link, count in links.most_common()))
    stale = [row for row in rows if row["imported"] != "-" and _age_days(row["imported"], now) > STALE_DAYS]
    say(f"shops whose newest feed Awin last imported over {STALE_DAYS} days ago: {len(stale)}, "
        f"{sum(row['products'] for row in stale):,} products on the site")
    say(f"{'products':>9}  {'relationship':<12} {'links':<8} {'feed':<22} {'last imported':<20} shop (advertiser id)")
    for row in rows[:SHOPS_LISTED]:
        say(f"{row['products']:>9,}  {row['relationship']:<12} {row['link'][:8]:<8} {row['membership'][:22]:<22} "
            f"{row['imported'][:20]:<20} {row['name']} ({row['id']})")


def _age_days(stamp: str, now: datetime) -> float:
    """Days since an Awin date ("2026-11-21 14:07:16", UTC), or 0 when it is not one."""
    try:
        when = datetime.strptime(stamp[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
    except ValueError:
        return 0.0
    return (now - when).total_seconds() / 86400


def main(*, get: Get = _get, sleep: Callable[[float], None] = time.sleep, environ: Mapping[str, str] = os.environ,
         cache_dir: str = CACHE_DIR, note: str = NOTE, now: datetime | None = None) -> int:
    try:
        sys.stdout.reconfigure(line_buffering=True)
    except (AttributeError, ValueError):
        pass
    token = str(environ.get("AWIN_API_TOKEN") or "").strip()
    links = [str(environ.get(name) or "").strip() for name in ("AWIN_FEED_URL", "AWIN_FEED_URL_AWIN")]
    key = feed_key(*links)
    publisher = str(environ.get("AWIN_PUBLISHER_ID") or "").strip()
    secrets = [token, key, publisher, *links]
    mask = Masked(secrets)

    def say(line: str) -> None:
        print(mask(line))

    for number, link in enumerate(links, start=1):
        say(f"the feed's link {number}, how it asks: {link_shape(link)}")
    copies = feed_copies(cache_dir)
    shops: dict[str, str] = {}
    for copy in copies:
        for ident, name in feed_shops(copy).items():
            shops.setdefault(ident, name)
    say(f"the feed's copies: {len(copies)}; advertisers in them: {len(shops)}")
    listed: dict[str, dict[str, Any]] = {}
    if token:
        try:
            if not publisher:
                publisher = find_publisher(token, get)
                mask.values = sorted({*mask.values, publisher}, key=len, reverse=True)
            read: set[str] = set()
            listed = programmes(publisher, token, get, sleep, say, read)
            if read:
                report_applications(applications(APPLIED_LINES), listed, read, say)
            else:
                say(f"the applications of {APPLIED_ON}: not counted, Awin gave none of its lists")
        except ValueError as error:
            say(f"programmes not read: {error}")
    else:
        say("no Awin token in the server's secrets: the programmes not read")
    feeds: list[dict[str, str]] = []
    if key:
        sleep(PAUSE)
        try:
            feeds = feed_list(key, get)
        except ValueError as error:
            say(f"the feed list not read: {error}")
    else:
        say("no feed link with a key in the server's secrets: the feed list not read")
    if listed and feeds:
        report_joined_feeds(applications(APPLIED_LINES), listed, feeds, say)
    report(shops, note_products(note), listed, feeds, say, now=now or datetime.now(timezone.utc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
