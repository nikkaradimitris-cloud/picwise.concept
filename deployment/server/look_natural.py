"""How the search answers what people in the UK really type: a read-only look (26/12/2026).

    PICWISE_PREPARED_CATALOGUE_FILE=... look_natural.py "GamingKit"

Some 380 searches as shoppers write them (another word for a thing, a maker with a kind, a size, a budget, who it is for): how
many products, what the search left out, the kind it read, the Recommended and the first two. No AI, nothing kept. The shop named
is left out (it leaves tonight). Titles, prices and shops' names as the site shows them. Always exits 0.
"""
from __future__ import annotations

import gzip
import os
import re
import sys
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src"), str(Path(__file__).resolve().parent)]

ASKED = """best laptop|best laptop for students|laptop deals|laptop sale|laptops on sale|cheapest laptop|buy laptop|laptop uk|new laptop|laptop with ssd|touchscreen laptop|lightweight laptop|windows 11 laptop|17.3 inch laptop|15 inch laptop|13 inch laptop|16 inch laptop|laptop 16gb ram|laptop 1tb ssd|i7 laptop|laptop bag|laptop stand
phone|mobile phone|samsung phone|samsung galaxy|iphone|iphone 17|google pixel|android phone|sim free phone|motorola phone|phone for elderly|big button phone|flip phone|phone charger|home phone|cordless phone
television|smart tv|50 inch tv|samsung tv|lg tv|4k tv|tv wall bracket
sofa|couch|settee|corner sofa|l shaped sofa|sofa bed|2 seater sofa|grey sofa|velvet sofa|recliner sofa|recliner chair|armchair|accent chair|dining table and chairs|dining set|dining table for 6|6 seater dining table|extendable dining table|round dining table|coffee table|side table|end table|console table|hallway table|tv unit|tv stand|media unit|sideboard|chest of drawers|drawers|bedside table|bedside cabinet|nightstand|wardrobe|sliding wardrobe|double wardrobe|bed|bed frame|double bed|king size bed|ottoman bed|storage bed|bunk bed|single bed with mattress|kids bed|mattress|king size mattress|double mattress|memory foam mattress|mattress topper|orthopaedic mattress|cot mattress|desk|computer desk|standing desk|corner desk|office chair|gaming chair|ergonomic chair|bookcase|bookshelf|shoe rack|coat stand|mirror|bar stool|kitchen stool|breakfast bar stools|bench|hallway bench|footstool|pouffe|bean bag|garden furniture|garden table and chairs|rattan garden furniture|sun lounger|parasol|gazebo|garden bench|shed|greenhouse
lamp|table lamp|bedside lamp|floor lamp|reading lamp|standing lamp|ceiling light|bathroom ceiling light|kitchen lights|pendant light|chandelier|wall light|outdoor lights|solar lights|security light|spotlight|led strip lights|light bulb|lampshade|desk lamp|fairy lights|bedroom lights|living room lights
watch|mens watch|ladies watch|womens watch|gold watch|casio watch|seiko watch|smart watch|engagement ring|wedding ring|diamond ring|mens ring|gold necklace|silver necklace|pearl necklace|necklace for women|gold hoop earrings|earrings|mens bracelet|charm bracelet|jewellery|gift for her|gifts for men|birthday gift for mum
perfume|aftershave|mens aftershave|cologne|dior sauvage|chanel no 5|creed aventus|lattafa|yara perfume|tom ford perfume|perfume for women|womens perfume|vanilla perfume
tyres|car tyres|205/55 r16|205/55r16 tyres|225/45 r17 tyres|winter tyres|all season tyres|michelin tyres|van tyres|motorbike tyres|run flat tyres
treadmill|exercise bike|dumbbells|adjustable dumbbells|10kg dumbbells|kettlebell|weight bench|yoga mat|boxing gloves|rowing machine|golf clubs|golf balls|football boots|gym equipment|home gym|cross trainer|bike
hoodie|mens hoodie|trainers|mens trainers|womens trainers|nike trainers|adidas trainers|nike air force 1|nike air max 90|new balance trainers|jordan 1|running shoes|shoes|dress|black dress|wedding guest dress|mens jeans|jeans|mens shirt|polo shirt|winter coat|coat|puffer jacket|leather jacket|motorbike jacket|motorcycle boots|tracksuit|fila tracksuit|leggings|joggers|baseball cap|wallet|handbag|sunglasses|socks
air fryer|kettle|toaster|kettle and toaster set|coffee machine|microwave|slow cooker|blender|food processor|frying pan|pan set|cookware set|vacuum cleaner|cordless vacuum|hoover|steam iron|heater|electric heater|fan|ceiling fan with light|dehumidifier|washing machine|fridge
drill|cordless drill|impact driver|dewalt drill|makita drill|circular saw|ladder|step ladder|tool box|screwdriver set|socket set|pressure washer|safe|key safe|fireproof safe|lawn mower|hedge trimmer
monitor|gaming monitor|27 inch monitor|curved monitor|keyboard|wireless keyboard|mechanical keyboard|mouse|wireless mouse|gaming mouse|headset|headphones|wireless headphones|noise cancelling headphones|earbuds|earphones|webcam|printer|wireless printer|laser printer|hp printer|ink cartridges|router|wifi router|wifi extender|mesh wifi|external hard drive|hard drive|ssd|1tb ssd|usb stick|memory card|micro sd card|sd card|graphics card|rtx 5070|ryzen 7|ram|32gb ddr5 ram|pc case|power supply|tablet|ipad|samsung tablet|kindle|speaker|bluetooth speaker|soundbar|projector|games console|ps5|xbox|nintendo switch|desktop computer|computer|gaming pc|all in one computer|microphone|scanner|calculator
laptop under £300|sofa under £500|office chair under £100|watch under £200|trainers under £50|laptop between £300 and £500|mattress under 200 pounds|tv under 300|perfume under £20|gifts under £20|£500 laptop|laptop around £400|dining table less than £200|monitor up to £150|cheap sofa|cheap office chair|sofa 3 seater under £600""".replace("\n", "|").split("|")


def main(names: list[str]) -> int:
    from picwise_providers import prepared_catalogue
    from picwise_providers.decision_labels import parse_price_amount
    from picwise_providers.normalization import extract_merchant_name, is_no_picture
    from picwise_providers.product_photos import set_gone_photos

    with gzip.open(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"], "rt", encoding="ascii") as handle:
        stated = re.search(r'"code": "([0-9a-f]{64})"', handle.read(4000))
    prepared_catalogue.code_fingerprint = lambda **_kwargs: stated.group(1)
    from picwise_search import resolve_live_search

    held = prepared_catalogue.read_prepared_catalogue_to_measure(Path(os.environ["PICWISE_PREPARED_CATALOGUE_FILE"]))
    out = {name.casefold() for name in names}
    gone = {str(product.image_url) for product in held.products
            if " ".join(str(extract_merchant_name(product.raw) or "").split()).casefold() in out or is_no_picture(str(product.image_url or ""))}
    del held
    set_gone_photos(gone)
    print(f"{len(ASKED)} searches")
    for query in ASKED:
        answer = resolve_live_search(query, shown=8)
        first = list(answer.provider_feed_selected_products or ())
        count = int(getattr(answer, "provider_feed_total_count", 0) or 0)
        lost = [str(term) for term in (answer.provider_feed_unmatched_query_terms or ())] + [f"{term}:{many}" for term, many in (answer.provider_feed_partially_matched_terms or ())]
        kind = str(getattr(answer, "understood_concept_id", "") or "-")
        recommended = str(answer.provider_feed_recommended_product_id or "")
        shown = [("★" if str(product.get("provider_product_id") or "") == recommended else "") + f"{str(product.get('title') or '')[:46]} £{parse_price_amount(str(product.get('price_text') or '')) or 0:,.0f}"
                 for product in first[:3]]
        flag = "!" if (not count or lost) else " "
        print(f"N{flag}|{query}|{count}|{kind}|{'not ' + ','.join(lost) if lost else ''}|" + " ¦ ".join(shown))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
