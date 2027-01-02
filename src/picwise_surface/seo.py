from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import date
from html import escape
from typing import Iterable, Mapping
from urllib.parse import urlsplit

from picwise_contracts import DecisionOutput

# Tells search engines not to index a page: the site's own search and its demo stay out
# of Google while the pages meant for it are built (owner, 2026-10-23;
# docs/PICWISE_GOOGLE_PAGES_SPEC.md, section 2).
NOINDEX_META = '<meta name="robots" content="noindex">'
# On the pages of products Google may index: a picture of the page may be shown large beside its result ("standard", a small one, is what
# it keeps to when a page says nothing; its own page, "Robots Meta Tags Specifications").
LARGE_PICTURE_META = '<meta name="robots" content="max-image-preview:large">'

# What every page Google may index says of itself (the audit, 2026-11-10; owner, the same
# day: «Ζητώ διόρθωση και βελτίωση ... τις προδιαγραφές google»). The audit found, on the
# live site: no canonical address on any page, while the same pages also answer on the
# Vercel backup's hostname; no sitemap, and none named in robots.txt; no icon
# (`/favicon.ico` answered 404), so a result in Google would carry none; no structured
# data; one title for every search. These add no page to Google: the pages it may index
# are the same seven (`INDEXABLE_PATHS`), the site's own search still carries `noindex`.
#
# The one address the site is known by: its primary domain (`PROJECT_RULES.md` section
# 8). Another origin, should the site ever move, is named here without changing code.
CANONICAL_ORIGIN_ENV = "PICWISE_CANONICAL_ORIGIN"
DEFAULT_CANONICAL_ORIGIN = "https://picwise.subby.cloud"
SITE_NAME = "PicWise"
# English as written for the United Kingdom: the site's market (`_HOME_HEADING`).
SITE_LANGUAGE = "en-GB"
THEME_COLOUR = "#2f6fe4"
ICON_SVG_PATH = "/assets/picwise/favicon.svg"
ICON_PNG_PATH = "/assets/picwise/favicon-48.png"
# The same picture by the address that readers which look at no page's head ask for: 166 times in the nine days to 30 December 2026.
OLD_ICON_PATH = "/favicon.ico"
OLD_ICON_FILE = "/assets/picwise/favicon.ico"
TOUCH_ICON_PATH = "/assets/picwise/apple-touch-icon.png"
LARGE_ICON_PATH = "/assets/picwise/icon-512.png"
MANIFEST_PATH = "/assets/picwise/site.webmanifest"
SITEMAP_PATH = "/sitemap.xml"
# The pages Google may index beside the categories': the home page without a search, the pages
# that say who runs PicWise and how (`legal.FOOTER_LINKS`) and, once the site declares itself, the
# four that say how it works (`METHOD_PATHS`). The categories' pages (`category_pages`) join the
# sitemap batch by batch.
INDEXABLE_PATHS = ("/", "/about", "/terms", "/privacy", "/cookies", "/affiliate-disclosure", "/contact")
# "How PicWise works", "How we choose the Recommended", "Our checks", "Our shops": what Google's
# guide asks a site to say of itself (who, how and why), read on 2026-12-26.
METHOD_PATHS = ("/how-picwise-works", "/how-we-choose", "/our-checks", "/our-shops")
# What the prices of UK shops did in 30 nights (`price_check`): in the sitemap and the footer on the nights it is there.
PRICE_CHECK_PATH = "/uk-price-check"
# The same figures by department as a table a spreadsheet opens (`price_check.price_check_csv`): for whoever writes of them.
PRICE_CHECK_FILE_PATH = "/uk-price-check.csv"
# Whether the site declares itself to Google: the sitemap of the pages Google may index
# (`/sitemap.xml`), its line in `robots.txt`, and the home page's structured data. It was off on
# the owner's word of 2026-11-12 («Δεν θέλω να δηλωθεί τίποτα στην google ακόμα») until his word of
# 2026-12-25, 15:50: «βγάλε live σελίδες των κατηγοριών ... η σελίδες είναι η υποδομή στο google
# φτιάξε με τα κριτήρια της google το καλύτερο δυνατό αποτέλεσμα ... και τμηματικά ανεβαζέτα». Off,
# `/sitemap.xml` answers as a page not found and the four of `METHOD_PATHS` say `noindex`.
DECLARE_TO_GOOGLE = True
# Google's proof that the site is its owner's: the file Search Console asks for at the site's root, for his
# account, and reads again from time to time (his word of 2026-12-26, 14:12, of the sitemap to be given there:
# «Άνοιξε το εσύ με το chrome»). Its name is no secret. Without it his account loses the site there.
GOOGLE_PROOF_PATH = "/google3a978441923837e0.html"
# The same for Pinterest, in the home page's head: with it the account picwiseuk may say the site is its own (Settings, claimed
# websites), so that a pin of our pages carries its name and is counted for it. The tag alone declares nothing (27 December 2026).
PINTEREST_PROOF_HTML = '<meta name="p:domain_verify" content="1080a18de92104e29174c5994d0d16cd">'
# The same for the engines that are told of new pages by IndexNow (Bing, and by it DuckDuckGo and Yahoo): the file they
# read at the site's root to know that the one who tells them holds the site (indexnow.org/documentation, read on
# 2026-12-26). No account and no secret: the protocol has it open to everyone. `.github/scripts/indexnow.py` tells
# them, when a batch of pages opens.
INDEXNOW_KEY = "edda8b0182de82ec33ac6e99518bd69a"
INDEXNOW_PATH = f"/{INDEXNOW_KEY}.txt"
# The same pages as an Atom feed, the ones opened last first, named in `robots.txt` beside the sitemap. Google takes a feed as a sitemap, and
# "if you use Atom or RSS, you can use WebSub to broadcast your changes to search engines, including Google" (developers.google.com/search/docs/
# crawling-indexing/sitemaps/build-sitemap, read on 2026-12-31): it had come for `/sitemap.xml` once in five days, and 438 pages opened since
# were unknown to it. The hub is told by `.github/scripts/websub.py`, when a batch opens and when a night changed the pages; no account, no secret.
NEW_PAGES_PATH = "/new-pages.xml"
WEBSUB_HUB = "https://pubsubhubbub.appspot.com/"
# Crawlers stay off the redirect to the shops, which records a click, and off the two
# routes that act when called. The search is not blocked: its pages carry `noindex`,
# which Google reads only on a page it may fetch (the spec, section 2). But for what a
# price band or a "More" makes of it (`min`, `max`, `shown`): the same products cut
# again, without end, which Google had begun to read in place of new pages (62 of the 250
# pages it asked on 28 December 2026, `nofollow` or not). "Use robots.txt to disallow
# crawling of faceted navigation URLs" (developers.google.com/crawling/docs/faceted-navigation). And, since 31 December, the
# later pages of a list (`?page=2`): they say `noindex` and lead only to the shops, and took 42 of the 283 pages Google asked
# under /uk/ in its first five days, one in five on the 30th, while 611 pages waited to be read.
_ROBOTS_RULES = (
    "User-agent: *",
    "Disallow: /out/",
    "Disallow: /subby-proof",
    "Disallow: /cron/",
    "Disallow: /search?*min=",
    "Disallow: /search?*max=",
    "Disallow: /search?*shown=",
    "Disallow: /searched",
    "Disallow: /uk/*?page=",
)
# What a robot, a link's preview or a tool says it is, in the line where a browser names itself. Not every
# robot listens to `robots.txt`: on 2026-12-26, hours after the categories' pages opened, one asked 1,750 of the
# shops' buttons, and a shop's network counts whoever follows them as a visitor's click. "Cubot" is a phone.
_ROBOT = re.compile(
    r"(?<!cu)bot\b|crawl|spider|slurp|external(?:hit|agent|fetcher)|headless|lighthouse|^whatsapp/|scrapy|"
    r"\bcurl/|\bwget/|python-|python/|aiohttp|httpx|libwww|go-http-client|okhttp|java/|axios|node-fetch|"
    r"claude|anthropic|perplexity|googleother|\bgoogle-[a-z]",
    re.IGNORECASE,
)


def says_it_is_a_robot(agent: str | None) -> bool:
    """Whether the asker names itself a robot or a tool; one that calls itself a browser is not known."""
    return bool(_ROBOT.search(str(agent or "")))


# A browser tells with every asking how it was asked (`Sec-Fetch-Site` and its like: Chrome since version 76, Firefox since 90, Safari since 16.4)
# and names the page of ours that it leaves for another. Read with room to spare.
_A_BROWSER = re.compile(r"\b(Chrome|Firefox|Version)/(\d+)")
_TELLS_SINCE = {"Chrome": 80, "Firefox": 90, "Version": 17}


def only_calls_itself_a_browser(environ: Mapping[str, object]) -> bool:
    """Whether a press of a shop's button is a tool's that took a browser's name: a version of it that tells how it was asked, and here neither
    that nor a page of ours before it. On 30 December 2026 one that called itself Chrome 131 read 138 pages and pressed 47 buttons in an hour,
    and got no file of a page; a shop's network counts whoever follows a button as a visitor's click."""
    named = _A_BROWSER.search(str(environ.get("HTTP_USER_AGENT") or ""))
    if named is None or int(named.group(2)) < _TELLS_SINCE[named.group(1)]:
        return False
    if any(environ.get(f"HTTP_SEC_FETCH_{word}") for word in ("SITE", "MODE", "DEST", "USER")):
        return False
    before = (urlsplit(str(environ.get("HTTP_REFERER") or "")).hostname or "").lower()
    ours = {(urlsplit(canonical_origin()).hostname or "").lower(), str(environ.get("HTTP_HOST") or "").split(":")[0].lower()} - {""}
    return before not in ours


def declares_to_google() -> bool:
    """Whether the site declares its sitemap and its structured data to Google now
    (`DECLARE_TO_GOOGLE`); read at each answer, so a test can turn it on."""
    return bool(DECLARE_TO_GOOGLE)


def canonical_origin() -> str:
    """The scheme and host the site is known by, without a trailing slash."""
    configured = str(os.environ.get(CANONICAL_ORIGIN_ENV) or "").strip().rstrip("/")
    if re.fullmatch(r"https://[a-z0-9.-]+", configured):
        return configured
    return DEFAULT_CANONICAL_ORIGIN


def canonical_url(path: str) -> str:
    """The one address of a page of the site: `path` on the canonical origin."""
    return canonical_origin() + "/" + str(path or "/").lstrip("/")


def icon_links_html() -> str:
    """The site's icon, for a browser's tab, a phone's home screen and a search result."""
    return (
        f'<link rel="icon" href="{ICON_SVG_PATH}" type="image/svg+xml">'
        f'<link rel="icon" href="{ICON_PNG_PATH}" type="image/png" sizes="48x48">'
        f'<link rel="apple-touch-icon" href="{TOUCH_ICON_PATH}">'
        f'<link rel="manifest" href="{MANIFEST_PATH}">'
        f'<meta name="theme-color" content="{THEME_COLOUR}">'
    )


# What a link to the site shows where it is shared (WhatsApp, Facebook, X, Pinterest): one picture for the site and one
# for each department with pages of its own, 1200 x 630, drawn with the site's own drawings. Until 27 December 2026 it was
# the site's small icon.
_SHARE_PATH = "/assets/picwise/share/"
_SHARE_WORDS = {
    "furniture": "Furniture",
    "lighting": "Lighting",
    "car-tyres": "Car tyres",
    "computers": "Computers & tech",
    "jewellery-watches": "Jewellery & watches",
    "perfume": "Perfume",
    "sports": "Sports",
    "fashion": "Fashion & shoes",
    "garden": "Garden",
    "home-appliances": "Home appliances",
    "toys-games": "Toys & games",
    "tools": "Tools",
}


# A page with a picture of its own that is no department's, and what the picture says.
_SHARE_OWN = {"price-check": "PicWise UK price check: what things cost at UK shops, night by night"}


def _share_picture_html(department: str) -> str:
    named = _SHARE_WORDS.get(department, "")
    words = _SHARE_OWN.get(department) or (
        f"PicWise: {named}, in stock at UK shops, cheapest first" if named else "PicWise: four choices from UK shops, one of them Recommended"
    )
    address = canonical_url(f"{_SHARE_PATH}{department if named or department in _SHARE_OWN else 'site'}.png")
    return (
        f'<meta property="og:image" content="{escape(address, quote=True)}">'
        '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
        f'<meta property="og:image:alt" content="{escape(words, quote=True)}">'
        '<meta name="twitter:card" content="summary_large_image">'
    )


def indexable_head_html(path: str, *, title: str, description: str, department: str = "") -> str:
    """What a page Google may index adds to its head: its one address, and how a link to
    it is shown where it is shared. `title` and `description` are the page's own;
    `department` the one it belongs to, for its picture."""
    address = escape(canonical_url(path), quote=True)
    return (
        f'<link rel="canonical" href="{address}">'
        '<meta property="og:type" content="website">'
        f'<meta property="og:site_name" content="{SITE_NAME}">'
        f'<meta property="og:locale" content="{SITE_LANGUAGE.replace("-", "_")}">'
        f'<meta property="og:title" content="{escape(title, quote=True)}">'
        f'<meta property="og:description" content="{escape(description, quote=True)}">'
        f'<meta property="og:url" content="{address}">'
        f"{_share_picture_html(department)}"
        f"{PINTEREST_PROOF_HTML if path == '/' else ''}"
    )


def home_structured_data_html() -> str:
    """Who publishes the site and what the site is, as schema.org data on the home page:
    only what the page itself says (the name, the address, the icon). No rating, no
    review, no search box of Google's: PicWise invents none and asks for none."""
    home = canonical_url("/")
    data = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "Organization",
                "@id": f"{home}#organization",
                "name": SITE_NAME,
                "url": home,
                "logo": canonical_url(LARGE_ICON_PATH),
            },
            {
                "@type": "WebSite",
                "@id": f"{home}#website",
                "name": SITE_NAME,
                "url": home,
                "inLanguage": SITE_LANGUAGE,
                "publisher": {"@id": f"{home}#organization"},
            },
        ],
    }
    # "<" never ends the script early: written as its escape inside the data.
    text = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{text}</script>'


def batch_sitemap_path(batch: int) -> str:
    """The address of the list of one batch of the categories' pages."""
    return f"/sitemap-{int(batch)}.xml"


def robots_txt(batches: Iterable[int] = (), *, feed: bool = False) -> str:
    """`/robots.txt`: what crawlers stay off, and, once the site declares itself to
    Google (`DECLARE_TO_GOOGLE`), where the sitemap is, the list of each batch of pages opened
    since it was first given there (`batches`; `category_pages.batches_told`) and, with `feed`, the same pages as a feed (`new_pages_xml`)."""
    text = "\n".join(_ROBOTS_RULES) + "\n"
    if declares_to_google():
        named = (SITEMAP_PATH, *(batch_sitemap_path(batch) for batch in batches), *((NEW_PAGES_PATH,) if feed else ()))
        text += "".join(f"Sitemap: {canonical_url(path)}\n" for path in named)
    return text


def new_pages_xml(pages: Iterable[tuple[str, str, str, date]]) -> str:
    """`/new-pages.xml`: the categories' open pages as an Atom feed (RFC 4287), each its address, its title, what it holds and the day it opened or
    its products last changed, in the order given; what the feed's hub is, for WebSub."""
    rows, latest = [], None
    for path, title, summary, day in pages:
        address = escape(canonical_url(path), quote=True)
        latest = day if latest is None or day > latest else latest
        rows.append(
            f'<entry><id>{address}</id><title>{escape(title)}</title><link rel="alternate" type="text/html" href="{address}"/>'
            f"<updated>{day.isoformat()}T00:00:00Z</updated><summary>{escape(summary)}</summary></entry>"
        )
    if latest is None:
        return ""
    home, own = canonical_url("/"), canonical_url(NEW_PAGES_PATH)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<feed xmlns="http://www.w3.org/2005/Atom" xml:lang="{SITE_LANGUAGE}"><id>{own}</id><title>{SITE_NAME}: the pages of its departments</title>'
        f'<link rel="self" type="application/atom+xml" href="{own}"/><link rel="hub" href="{WEBSUB_HUB}"/><link rel="alternate" type="text/html" href="{home}"/>'
        f"<updated>{latest.isoformat()}T00:00:00Z</updated><author><name>{SITE_NAME}</name><uri>{home}</uri></author>{''.join(rows)}</feed>"
    )


def google_proof() -> str:
    """The proof's one line, as Google writes it: its own file's name."""
    return f"google-site-verification: {GOOGLE_PROOF_PATH.lstrip('/')}"


def sitemap_xml(more: Iterable[str] = (), changed: Mapping[str, date] | None = None, *, whole: bool = True) -> str:
    """`/sitemap.xml`, served only once the site declares itself to Google
    (`DECLARE_TO_GOOGLE`): the canonical address of each page Google may index, and nothing
    else (the spec, section 2: only canonical, indexable addresses; no `lastmod` where
    the day a page's content changed is not known). `more`: the categories' open pages with
    products enough tonight (`category_pages.indexed_paths`). `changed`: by address, the last night a
    page's products or prices changed (`category_facts.last_changed`), so that a reader that comes for a
    few pages a day takes those with something new first. `whole` false: the pages of `more` alone, the
    list of one batch (`batch_sitemap_path`)."""
    known = changed or {}

    def row(path: str) -> str:
        when = f"<lastmod>{known[path].isoformat()}</lastmod>" if path in known else ""
        return f"<url><loc>{escape(canonical_url(path))}</loc>{when}</url>"

    rows = "".join(row(path) for path in (*(INDEXABLE_PATHS + METHOD_PATHS if whole else ()), *more))
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{rows}</urlset>'
    )


def search_page_title(query: str) -> str:
    """The title of a search's page: the search itself, so that a visitor with several
    of them open can tell them apart. The home page keeps its own."""
    words = " ".join(str(query or "").split())
    if not words:
        return ""
    if len(words) > 70:
        words = words[:69].rstrip() + "…"
    return f"{words} — {SITE_NAME}"


@dataclass(frozen=True)
class SeoLandingBundle:
    slug: str
    canonical_candidates: list[str]
    title: str
    description: str


def build_seo_landing_bundle(
    query: str,
    decision_output: DecisionOutput,
    *,
    base_path: str = "/",
) -> SeoLandingBundle:
    slug = generate_safe_slug(query)
    normalized_base = _normalize_base_path(base_path)
    canonical_candidates = [
        f"{normalized_base}q/{slug}/",
        f"{normalized_base}decision/{decision_output.selected_brain.value}/{slug}/",
    ]

    title = f"{decision_output.page_title} | Query match: {query.strip()}"
    recommended = next(choice for choice in decision_output.choices if choice.is_recommended)
    description = (
        f"Decision-ready options for '{query.strip()}': 4 curated choices and 1 recommended "
        f"option for a direct next step. Recommended pick: {recommended.title}."
    )
    return SeoLandingBundle(
        slug=slug,
        canonical_candidates=canonical_candidates,
        title=title,
        description=description,
    )


def generate_safe_slug(query: str) -> str:
    lowered = query.strip().lower()
    lowered = re.sub(r"[^a-z0-9\s-]", "", lowered)
    lowered = re.sub(r"\s+", "-", lowered)
    lowered = re.sub(r"-{2,}", "-", lowered)
    candidate = lowered.strip("-")
    return candidate or "query"


def _normalize_base_path(base_path: str) -> str:
    normalized = base_path.strip() or "/"
    if not normalized.startswith("/"):
        normalized = f"/{normalized}"
    if not normalized.endswith("/"):
        normalized = f"{normalized}/"
    return normalized
