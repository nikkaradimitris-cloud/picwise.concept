"""The site's routes, written once (the clean-up of 2026-11-12, approved by the owner:
«Ναι, προχώρα με όλα»). Until then `api/index.py` and the local server's handler in
`app.py` each held a copy of every route, and a change to one was forgotten in the other.

`answer(environ, start_response, local_app)` is a WSGI answer for the given app: the
server's entry point passes its one `PicwiseLocalApp`, the local server its own.
"""
from __future__ import annotations

from typing import TYPE_CHECKING

import json
import mimetypes

# The site's font (`picwise_surface.fonts`): its type named here, not left to the table
# of the Python the server runs.
mimetypes.add_type("font/woff2", ".woff2")
import re
from pathlib import Path
from typing import Callable
from html import escape
from urllib.parse import parse_qs, quote, unquote

from .app import (  # noqa: E402
    ASSET_CACHE_CONTROL,
    INFO_PAGE_CACHE_CONTROL,
    NOINDEX_HEADER,
    SECURITY_HEADERS,
)
from . import channel_word  # noqa: E402
from .buying_routes import render_best_slug_html, render_buying_sitemap_xml  # noqa: E402
from .prepared_renewal import RENEWAL_PATH, request_prepared_feed_renewal  # noqa: E402
from .search_log import SEARCH_LOG_PATH, record_search  # noqa: E402
from picwise_integrations import (  # noqa: E402
    UrllibSubbyBridgeEventSender,
    send_subby_live_proof_event,
)
from picwise_search.live_search_resolver import parse_min_price, parse_shown_count  # noqa: E402
from picwise_search.price_words import asked  # noqa: E402
from picwise_surface.category_facts import last_changed  # noqa: E402
from picwise_surface.category_pages import PREFIX, batches_told, department_href_of, indexed_paths, indexed_paths_of, open_page  # noqa: E402
from picwise_surface.category_view import feed_rows, render_category_page  # noqa: E402
from picwise_surface.price_check import asks_for_a_sale, current_price_check, price_check_csv, price_check_now, price_check_row, render_price_check  # noqa: E402
from picwise_surface import price_drops, site_address  # noqa: E402
from picwise_surface.seo import (  # noqa: E402
    GOOGLE_PROOF_PATH,
    INDEXABLE_PATHS,
    INDEXNOW_KEY,
    INDEXNOW_PATH,
    METHOD_PATHS,
    NEW_PAGES_PATH,
    OLD_ICON_FILE,
    OLD_ICON_PATH,
    PRICE_CHECK_FILE_PATH,
    PRICE_CHECK_PATH,
    SITEMAP_PATH,
    declares_to_google,
    google_proof,
    new_pages_xml,
    robots_txt,
    only_calls_itself_a_browser,
    says_it_is_a_robot,
    sitemap_xml,
)
from picwise_surface.home_store import PART_ADDRESSES, PARTS_BUILT, home_store_on  # noqa: E402
from picwise_surface.store_pages import dress_info_page, home_row, offer_page, render_offer_products, store_page  # noqa: E402
from picwise_surface import (  # noqa: E402
    render_about_page,
    render_affiliate_disclosure_page,
    render_branded_not_found_page,
    render_contact_page,
    render_cookies_page,
    render_picwise_reference_surface,
    render_privacy_page,
    render_review_safe_landing_page,
    render_terms_page,
)

StartResponse = Callable[[str, list[tuple[str, str]]], None]
# The repository's root, where the site's own files are (`assets/`).
ROOT = Path(__file__).resolve().parents[2]

if TYPE_CHECKING:
    from .app import PicwiseLocalApp

_SUGGESTIONS_CACHE_CONTROL = "public, max-age=3600"
# A category's page is the same for everyone until the night's catalogue: a browser keeps it for ten
# minutes, so that going back to it is immediate.
CATEGORY_CACHE_CONTROL = "public, max-age=600"
# The list of one batch of those pages (`seo.batch_sitemap_path`).
_BATCH_SITEMAP_RE = re.compile(r"/sitemap-([1-9]\d?)\.xml")
# Beside the categories' pages, what answers a request for its headers alone.
_HEAD_PATHS = frozenset({"/", "/robots.txt", GOOGLE_PROOF_PATH, INDEXNOW_PATH, SITEMAP_PATH, NEW_PAGES_PATH, PRICE_CHECK_PATH, PRICE_CHECK_FILE_PATH, *INDEXABLE_PATHS, *METHOD_PATHS})


def _response(
    status: str,
    content_type: str,
    body: bytes,
    start_response: StartResponse,
    *,
    cache_control: str = "",
) -> list[bytes]:
    headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(body))),
        *SECURITY_HEADERS,
    ]
    if cache_control:
        headers.append(("Cache-Control", cache_control))
    if content_type.startswith("application/json"):
        # Not a page: kept out of Google (owner, 2026-10-23).
        headers.append(NOINDEX_HEADER)
    start_response(status, headers)
    return [body]


def _search_asked(params: dict[str, list[str]]) -> dict[str, object]:
    """The search a page answers: its words, and its price, chosen on the price bar (`min`, `max`) or else written
    among the words ("laptop under £300", `picwise_search.price_words`), where it leaves them."""
    typed = asked(params.get("q", [""])[0])
    low, high = (parse_min_price(params.get(name, [""])[0]) for name in ("min", "max"))
    if low is None and high is None:
        written = typed.low is not None or typed.high is not None
        return {"query": typed.words, "min_price": typed.low, "max_price": typed.high, "price_written": written}
    return {"query": typed.words, "min_price": low, "max_price": high}


def answer(environ: dict[str, object], start_response: StartResponse, local_app: "PicwiseLocalApp") -> list[bytes]:
    """Every request to the site, answered with `local_app`: the one table of routes, for
    the server (`api/index.py`, `deployment/server/wsgi_server.py`) and the local server
    (`app.PicwiseRequestHandler`) alike."""
    method = str(environ.get("REQUEST_METHOD", "GET")).upper()
    path = str(environ.get("PATH_INFO", "/"))
    if method in {"GET", "HEAD"}:
        moved = site_address.moved_to(environ, kept=(GOOGLE_PROOF_PATH, INDEXNOW_PATH))
        if moved:
            # An address the site had before (`data/site_address.json`): the same page at the one it has now.
            start_response("301 Moved Permanently", [("Location", moved), ("Content-Length", "0"), ("Cache-Control", site_address.MOVED_CACHE_CONTROL), *SECURITY_HEADERS])
            return [b""]
    if method == "HEAD" and (path.startswith(PREFIX) or path in _HEAD_PATHS or _BATCH_SITEMAP_RE.fullmatch(path)):
        # What a page would answer, without its words: asked by crawlers and link checkers of the
        # pages Google may index. Never of the redirect to a shop, which records a click.
        answer({**environ, "REQUEST_METHOD": "GET"}, start_response, local_app)
        return [b""]
    host = str(environ.get("HTTP_HOST") or environ.get("SERVER_NAME") or site_address.host())
    scheme = str(environ.get("wsgi.url_scheme", "https"))

    if method != "GET":
        body = json.dumps({"error": "method_not_allowed"}, ensure_ascii=True).encode("utf-8")
        return _response("405 Method Not Allowed", "application/json; charset=utf-8", body, start_response)

    if path == "/health":
        payload = {
            "status": "ok",
            "app": "picwise",
            "mode": "production",
            "domain_plan_primary": site_address.host(),
        }
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        return _response("200 OK", "application/json; charset=utf-8", body, start_response)

    if path.startswith("/assets/") or path == OLD_ICON_PATH:
        asset_result = _asset_response(OLD_ICON_FILE if path == OLD_ICON_PATH else path)
        if asset_result is not None:
            content_type, body = asset_result
            return _response("200 OK", content_type, body, start_response, cache_control=ASSET_CACHE_CONTROL)

    if path == "/robots.txt":
        body = (robots_txt(batches_told(), feed=True) if home_store_on() else robots_txt()).encode("utf-8")
        return _response("200 OK", "text/plain; charset=utf-8", body, start_response)

    if path == GOOGLE_PROOF_PATH:
        return _response("200 OK", "text/html; charset=utf-8", google_proof().encode("utf-8"), start_response)

    if path == INDEXNOW_PATH:
        return _response("200 OK", "text/plain; charset=utf-8", INDEXNOW_KEY.encode("utf-8"), start_response)

    if path == SITEMAP_PATH and declares_to_google():
        # The pages Google may index, each at its one address (`picwise_surface.seo`): the
        # categories' open ones with them; while nothing is declared to Google, a page not found.
        check = current_price_check() if home_store_on() else None
        more = (*indexed_paths(), *((PRICE_CHECK_PATH,) if check is not None else ())) if home_store_on() else ()
        changed = {**last_changed(), **{path: night for path, _title, _says, night in (*price_check_row(), *home_row())}} if more else {}
        body = sitemap_xml(more, changed).encode("utf-8")
        return _response("200 OK", "application/xml; charset=utf-8", body, start_response)

    if (batch_list := _BATCH_SITEMAP_RE.fullmatch(path)) and declares_to_google() and home_store_on():
        # One batch of the categories' pages, in a list of its own named in `robots.txt` (`category_pages.batches_told`).
        paths = indexed_paths_of(int(batch_list.group(1)))
        if paths:
            body = sitemap_xml(paths, last_changed(), whole=False).encode("utf-8")
            return _response("200 OK", "application/xml; charset=utf-8", body, start_response)

    if path == NEW_PAGES_PATH and declares_to_google() and home_store_on() and (feed := new_pages_xml([*price_check_row(), *home_row(), *feed_rows()])):
        # The same pages as a feed, the ones opened last first after the night's price check and the home page, whose hub is told when it changes.
        return _response("200 OK", "application/atom+xml; charset=utf-8", feed.encode("utf-8"), start_response)

    if path == PRICE_CHECK_PATH and home_store_on() and (check := price_check_now()) is not None:
        # What the prices of UK shops did in 30 nights; on a night without its figures, a page not found.
        body = render_price_check(check).encode("utf-8")
        return _response("200 OK", "text/html; charset=utf-8", body, start_response, cache_control=CATEGORY_CACHE_CONTROL)

    if path == PRICE_CHECK_FILE_PATH and home_store_on() and (check := price_check_now()) is not None:
        # Its figures by department, a file to keep: no page of Google's, which has the page itself.
        body = price_check_csv(check).encode("utf-8")
        name = f"picwise-uk-price-check-{check.night.isoformat()}.csv"
        start_response("200 OK", [("Content-Type", "text/csv; charset=utf-8"), ("Content-Length", str(len(body))), ("Content-Disposition", f'attachment; filename="{name}"'),
                                  ("Cache-Control", CATEGORY_CACHE_CONTROL), NOINDEX_HEADER, *SECURITY_HEADERS])
        return [body]

    if path == "/":
        # Honour an inbound purchase-intent query: a visitor arriving from Google
        # on /?q=<intent> must see the decision result, not an empty landing.
        query_string = str(environ.get("QUERY_STRING", ""))
        params = parse_qs(query_string)
        html = local_app.root_landing_html(
            shown=parse_shown_count(params.get("shown", [""])[0]),
            assist_refresh=params.get("assist", [""])[0] == "1",
            **_search_asked(params),
        )
        body = html.encode("utf-8")
        return _response("200 OK", "text/html; charset=utf-8", body, start_response)

    if path == "/demo":
        query_string = str(environ.get("QUERY_STRING", ""))
        query = parse_qs(query_string).get("q", ["power bank 20000mah for iphone"])[0]
        html = local_app.demo_html(query)
        body = html.encode("utf-8")
        return _response("200 OK", "text/html; charset=utf-8", body, start_response)

    if path == "/terms":
        html = render_terms_page()
        if home_store_on():
            html = dress_info_page(html)
        body = html.encode("utf-8")
        return _response(
            "200 OK", "text/html; charset=utf-8", body, start_response, cache_control=INFO_PAGE_CACHE_CONTROL
        )

    if path == "/privacy":
        html = render_privacy_page()
        if home_store_on():
            html = dress_info_page(html, strip_line=True)
        body = html.encode("utf-8")
        return _response(
            "200 OK", "text/html; charset=utf-8", body, start_response, cache_control=INFO_PAGE_CACHE_CONTROL
        )

    if path == "/cookies":
        html = render_cookies_page()
        if home_store_on():
            html = dress_info_page(html, strip_line=True)
        body = html.encode("utf-8")
        return _response(
            "200 OK", "text/html; charset=utf-8", body, start_response, cache_control=INFO_PAGE_CACHE_CONTROL
        )

    if path == "/affiliate-disclosure":
        html = render_affiliate_disclosure_page()
        if home_store_on():
            html = dress_info_page(html)
        body = html.encode("utf-8")
        return _response(
            "200 OK", "text/html; charset=utf-8", body, start_response, cache_control=INFO_PAGE_CACHE_CONTROL
        )

    if path == "/contact":
        html = render_contact_page()
        if home_store_on():
            html = dress_info_page(html)
        body = html.encode("utf-8")
        return _response(
            "200 OK", "text/html; charset=utf-8", body, start_response, cache_control=INFO_PAGE_CACHE_CONTROL
        )

    if path == "/about":
        html = render_about_page()
        if home_store_on():
            html = dress_info_page(html)
        body = html.encode("utf-8")
        return _response(
            "200 OK", "text/html; charset=utf-8", body, start_response, cache_control=INFO_PAGE_CACHE_CONTROL
        )

    if path == "/assist-status":
        # The search page's script asking whether a complex search's answer is there
        # (`picwise_app.assist_wiring`); never kept by a browser or a cache.
        key = parse_qs(str(environ.get("QUERY_STRING", ""))).get("k", [""])[0]
        body = local_app.assist_status_json(key).encode("utf-8")
        return _response(
            "200 OK", "application/json; charset=utf-8", body, start_response, cache_control="no-store"
        )

    if path == SEARCH_LOG_PATH:
        # The search page's script reporting a search once the page has loaded in a
        # browser: its words are kept where the server keeps searches (owner,
        # 2026-11-07; `picwise_app.search_log`), and nowhere else. A robot that runs a page's
        # scripts, as Google's does, is no visitor (28 December 2026: its readings of our own
        # links stood among the visitors' searches).
        if not says_it_is_a_robot(environ.get("HTTP_USER_AGENT")):
            record_search(parse_qs(str(environ.get("QUERY_STRING", ""))).get("q", [""])[0])
        return _response(
            "204 No Content", "application/json; charset=utf-8", b"", start_response, cache_control="no-store"
        )

    if path == "/suggest.json":
        # The search box's suggestions, fetched once by the page and kept by the
        # browser for an hour, so a keystroke costs no request (step 4).
        body = local_app.search_suggestions_json().encode("utf-8")
        return _response(
            "200 OK",
            "application/json; charset=utf-8",
            body,
            start_response,
            cache_control=_SUGGESTIONS_CACHE_CONTROL,
        )

    if path in {"/search", "/results"}:
        query_string = str(environ.get("QUERY_STRING", ""))
        params = parse_qs(query_string)
        query = params.get("q", [""])[0]
        source_page = "results" if path == "/results" else "search"
        if asks_for_a_sale(query) and home_store_on() and price_check_now() is not None:
            # "January sales": what fell in price tonight, counted, in place of what a shop calls a sale. Worked out here by a
            # worker that has not come to it yet: after a release two of the three said "No products found" for minutes.
            start_response("302 Found", [("Location", PRICE_CHECK_PATH), ("Content-Length", "0"), ("Cache-Control", "no-store"), *SECURITY_HEADERS])
            return [b""]
        offer_id = params.get("offer", [""])[0].strip()
        if offer_id and home_store_on() and "offers" in PARTS_BUILT:
            # An offer's products (docs/PICWISE_HOME_STORE_SPEC.md, 7.2): the search
            # narrowed to them; an offer that is not tonight's leaves the search as ever.
            html = render_offer_products(query, offer_id, shown=parse_shown_count(params.get("shown", [""])[0]))
            if html is not None:
                body = html.encode("utf-8")
                return _response("200 OK", "text/html; charset=utf-8", body, start_response)
        html = local_app.picwise_reference_html(
            source_page=source_page,
            shown=parse_shown_count(params.get("shown", [""])[0]),
            assist_refresh=params.get("assist", [""])[0] == "1",
            product_gone=params.get("gone", [""])[0] == "1",
            **_search_asked(params),
        )
        body = html.encode("utf-8")
        return _response("200 OK", "text/html; charset=utf-8", body, start_response)

    if path == "/picwise-reference":
        query_string = str(environ.get("QUERY_STRING", ""))
        params = parse_qs(query_string)
        query = params.get("q", [""])[0]
        html = local_app.picwise_reference_html(
            query,
            source_page="search",
            shown=parse_shown_count(params.get("shown", [""])[0]),
        )
        body = html.encode("utf-8")
        return _response("200 OK", "text/html; charset=utf-8", body, start_response)

    if path == price_drops.PATH and price_drops.price_drops_on():
        # The night's lower prices for the visitor's own browser to compare its favourites with, behind its switch, off
        # (`picwise_surface.price_drops`; the general manager's order, step 6): while off, an address like any unknown one.
        drops_body = price_drops.tonights_body()
        if drops_body is None:
            return _response("503 Service Unavailable", "application/json; charset=utf-8", b'{"drops":null}',
                             start_response, cache_control="no-store")
        return _response("200 OK", "application/json; charset=utf-8", drops_body, start_response,
                         cache_control=price_drops.CACHE_CONTROL)

    if path == "/out/feed":
        if says_it_is_a_robot(environ.get("HTTP_USER_AGENT")) or only_calls_itself_a_browser(environ):
            # `robots.txt` asks every robot to stay off the shops' buttons; one that comes all the same, by its own name or by
            # a browser's, is given no shop's address, and nothing is recorded: it is no visitor's click.
            body = b"This address takes a visitor to a shop. Robots are asked to stay off it: /robots.txt\n"
            start_response(
                "403 Forbidden",
                [
                    ("Content-Type", "text/plain; charset=utf-8"),
                    ("Content-Length", str(len(body))),
                    ("Cache-Control", "no-store"),
                    ("X-Robots-Tag", "noindex, nofollow"),
                    *SECURITY_HEADERS,
                ],
            )
            return [body]
        query_string = str(environ.get("QUERY_STRING", ""))
        query_params = parse_qs(query_string)
        product_id = (query_params.get("pid") or [""])[0]
        query = (query_params.get("q") or [""])[0]
        source_page = (query_params.get("src") or ["unknown"])[0]
        rec_param = (query_params.get("rec") or [""])[0].strip().lower()
        is_recommended = True if rec_param == "1" else False if rec_param == "0" else None
        resolved = local_app.resolve_outbound_feed_redirect(product_id)
        if resolved is None:
            local_app.record_feed_outbound_click(
                product_id=product_id,
                query=query,
                source_page=source_page,
                is_recommended=is_recommended,
                provider_key="unknown",
                merchant_name="unknown",
                redirect_url="",
                event_name="redirect_failure",
            )
            safe_query = quote(str(query or "").strip(), safe="")
            if safe_query:
                # No dead end (owner, 2026-11-21, of a picture of this page and of the
                # search's current results with one line above them: «Οι τωρινές
                # επιλογές»): the buyer lands on the same search's choices as they are now,
                # told in one line why (`app.PRODUCT_GONE_NOTE`). Never the product's shop.
                start_response(
                    "302 Found",
                    [
                        ("Content-Type", "text/plain; charset=utf-8"),
                        ("Content-Length", "0"),
                        ("Location", f"/search?q={safe_query}&gone=1"),
                        ("Cache-Control", "no-store"),
                        *SECURITY_HEADERS,
                    ],
                )
                return [b""]
            back_href = "/"
            html = (
                "<!doctype html>"
                '<html lang="en"><head><meta charset="utf-8">'
                '<meta name="viewport" content="width=device-width, initial-scale=1">'
                "<title>PicWise Option Unavailable</title>"
                "<style>"
                "body{margin:0;font-family:Inter,Segoe UI,Arial,sans-serif;background:#f6f9ff;color:#102744;}"
                ".pw-wrap{max-width:860px;margin:0 auto;padding:30px 20px;}"
                ".pw-card{background:#fff;border:1px solid #dbe8fb;border-radius:14px;padding:18px 20px;box-shadow:0 8px 24px rgba(17,44,91,.08);}"
                ".pw-note{margin:10px 0 0;line-height:1.6;color:#355174;}"
                ".pw-btn{display:inline-flex;align-items:center;justify-content:center;height:42px;padding:0 18px;border-radius:999px;background:#1f6dff;border:1px solid #1f6dff;color:#fff;font-size:14px;font-weight:700;text-decoration:none;margin-top:16px;}"
                "</style></head><body><main class=\"pw-wrap\"><section class=\"pw-card\">"
                "<h1>This option is no longer available</h1>"
                "<p class=\"pw-note\">PicWise could not confirm this offer is still "
                "showable, so it will not send you to it. This happens when an offer "
                "leaves the provider feed or is no longer in stock.</p>"
                f"<a class=\"pw-btn\" href=\"{escape(back_href, quote=True)}\">Back to results</a>"
                "</section></main></body></html>"
            )
            body = html.encode("utf-8")
            return _response("200 OK", "text/html; charset=utf-8", body, start_response)
        local_app.record_feed_outbound_click(
            product_id=product_id,
            query=query,
            source_page=source_page,
            is_recommended=is_recommended,
            provider_key=resolved["provider_key"],
            merchant_name=resolved["merchant_name"],
            redirect_url=resolved["redirect_url"],
            event_name="recommended_click" if is_recommended else "non_recommended_click",
        )
        local_app.record_feed_outbound_click(
            product_id=product_id,
            query=query,
            source_page=source_page,
            is_recommended=is_recommended,
            provider_key=resolved["provider_key"],
            merchant_name=resolved["merchant_name"],
            redirect_url=resolved["redirect_url"],
            event_name="redirect_success",
        )
        # The word of our link the page was reached by, as Awin's click reference, behind its switch, off
        # (`channel_word`; the general manager's order, step 3): the shop's address as it is while off.
        location = channel_word.passed_on(resolved["redirect_url"], environ.get("HTTP_REFERER"), host)
        start_response(
            "302 Found",
            [
                ("Content-Type", "text/plain; charset=utf-8"),
                ("Content-Length", "0"),
                ("Location", location),
                # A click is never answered from a browser's or a cache's memory.
                ("Cache-Control", "no-store"),
                *SECURITY_HEADERS,
            ],
        )
        return [b""]

    if path.startswith("/best/"):
        slug = path.removeprefix("/best/")
        status_code, html = render_best_slug_html(slug)
        body = html.encode("utf-8")
        status = "200 OK" if status_code == 200 else "404 Not Found"
        return _response(status, "text/html; charset=utf-8", body, start_response)

    if path == "/sitemap-buying-pages.xml":
        xml = render_buying_sitemap_xml(base_url=f"{scheme}://{host}")
        body = xml.encode("utf-8")
        return _response("200 OK", "application/xml; charset=utf-8", body, start_response)

    if path == "/subby-proof":
        payload = send_subby_live_proof_event(sender=UrllibSubbyBridgeEventSender())
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        return _response("200 OK", "application/json; charset=utf-8", body, start_response)

    if path == "/private-beta-readiness":
        payload = local_app.private_beta_readiness_payload()
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        return _response("200 OK", "application/json; charset=utf-8", body, start_response)

    if path == RENEWAL_PATH:
        # Vercel's daily scheduled job (vercel.json "crons"), with CRON_SECRET.
        status, payload = request_prepared_feed_renewal(str(environ.get("HTTP_AUTHORIZATION") or ""))
        body = json.dumps(payload, ensure_ascii=True).encode("utf-8")
        return _response(
            status, "application/json; charset=utf-8", body, start_response, cache_control="no-store"
        )

    if home_store_on() and (path.startswith(PREFIX) or path == PREFIX.rstrip("/")):
        # The categories' pages (`picwise_surface.category_pages`): an open page at its one
        # address; the same without its last slash, or in capitals, leads there.
        found = _category_answer(path, str(environ.get("QUERY_STRING", "")))
        if found is not None:
            status, headers, body = found
            if status.startswith("301"):
                start_response(status, [*headers, ("Content-Length", "0"), *SECURITY_HEADERS])
                return [b""]
            return _response(status, "text/html; charset=utf-8", body, start_response, cache_control=CATEGORY_CACHE_CONTROL)

    if home_store_on() and path.startswith("/department/") and path.count("/") == 2:
        # A department's page has moved to its category page once that is open.
        moved = department_href_of(unquote(path[len("/department/"):]))
        if moved:
            start_response("301 Moved Permanently", [("Location", moved), ("Content-Length", "0"), *SECURITY_HEADERS])
            return [b""]

    if home_store_on():
        # The store's other pages (docs/PICWISE_HOME_STORE_SPEC.md, section 7), only while
        # its switch is on and only those built; never indexed (`noindex` on each).
        offers_prefix = PART_ADDRESSES["offers"] + "/"
        if "offers" in PARTS_BUILT and path.startswith(offers_prefix) and path.count("/") == 2:
            found = offer_page(unquote(path[len(offers_prefix):]))
            if found is not None and found[0] == "redirect":
                start_response("302 Found", [("Location", found[1]), ("Content-Length", "0"), *SECURITY_HEADERS])
                return [b""]
            if found is not None:
                body = found[1].encode("utf-8")
                return _response("200 OK", "text/html; charset=utf-8", body, start_response, cache_control="no-store")
        page = store_page(path)
        if page is not None:
            body = page.encode("utf-8")
            return _response("200 OK", "text/html; charset=utf-8", body, start_response, cache_control="no-store")

    html = render_branded_not_found_page()
    body = html.encode("utf-8")
    return _response("404 Not Found", "text/html; charset=utf-8", body, start_response)


def _category_answer(path: str, query_string: str) -> tuple[str, list[tuple[str, str]], bytes] | None:
    """What a category's address answers: its page, a redirect to its one address, or None for a page
    not found: a slug of no open page, or a page number its list does not have."""
    if path in {PREFIX, PREFIX.rstrip("/")}:
        # The market's own address: the home page is the United Kingdom's.
        return "301 Moved Permanently", [("Location", "/")], b""
    slug = unquote(path[len(PREFIX):]).strip("/")
    page = open_page(slug.lower()) if slug and "/" not in slug else None
    if page is None:
        return None
    asked = parse_qs(query_string).get("page", [])
    if path != f"{PREFIX}{page.slug}/" or asked[:1] == ["1"]:
        kept = f"?page={asked[0]}" if asked and asked[0].isascii() and asked[0].isdigit() and asked[0] != "1" else ""
        return "301 Moved Permanently", [("Location", f"{PREFIX}{page.slug}/{kept}")], b""
    if asked and not (len(asked) == 1 and asked[0].isascii() and asked[0].isdigit() and len(asked[0]) <= 4):
        return None
    html = render_category_page(page, number=int(asked[0]) if asked else 1)
    return None if html is None else ("200 OK", [], html.encode("utf-8"))


def _asset_response(path: str) -> tuple[str, bytes] | None:
    relative_path = path.removeprefix("/")
    asset_path = (ROOT / relative_path).resolve()
    assets_root = (ROOT / "assets").resolve()
    if not str(asset_path).startswith(str(assets_root)):
        return None
    if not asset_path.exists() or not asset_path.is_file():
        return None
    mime_type, _ = mimetypes.guess_type(str(asset_path))
    content_type = (
        f"{mime_type}; charset=utf-8" if mime_type == "text/css" else (mime_type or "application/octet-stream")
    )
    return content_type, asset_path.read_bytes()

