"""The shops whose own page's price stands by hand (the checks' rules 7.5).

A shop's page overrules its feed where its reader says what the feed says on most products
(`brakes.reader_proven`), or the feed's price and the VAT (`brakes.feed_leaves_vat_out`). Where it
never does, the feed's price stands until a look names the cause: here, with the look's date and
what it found, the shops whose page was found right and their feed not. Their page's price is the
card's (owner, 2026-11-21: «Δείχνουμε την τιμή της σελίδας»), however far from the feed's it is.

The look: `deployment/bot/shop_price_look.py` on `claude/look-shop-prices`, three products of each shop
asked from the server, in London, as a buyer in the UK is answered: the page's price for machines, its
currency and the words a reader sees beside it. Left at their feed's price by the same look: Optimum
Nutrition UK, whose pages answered in euros, for Ireland, and WAU, whose answered in euros, for France.

A shop goes in only after such a look; it comes out when its feed says what its pages do.
"""
from __future__ import annotations

PAGE_PRICE_STANDS: dict[str, str] = {
    "MyBeauty.Boutique": "2026-12-26: its feed gives the regular price, its pages sell at the sale price beside it, "
                         "on all 365 of its products shown: \"Sale price £27.99 Regular price £40.99\", £40.99 in the feed.",
    "Santoro Milan": "2026-12-26: the same, on 713 of 1,796: \"Sale price £199.99 Regular price £300.00\", £300.00 in the feed.",
    "Webbs Motorcycles": "2026-12-26: the same, on 308 of 574: \"Was: £124.99 Now: £117.99\", £124.99 in the feed.",
    "Chargrilled": "2026-12-26: £14.00 on its pages, £17.95 in its feed, on 26 of 27.",
    "Finediam": "2026-12-26: its pages say 8% more than its feed on all 4,727, in pounds, to a buyer in the UK: £309.96, "
                "£287.00 in the feed.",
    "Happy Days Factory Flowers": "2026-12-26: £24.99 on its page, £14.99 in its feed; dearer on 5 of 6.",
}
