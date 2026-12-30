"""What a maker is known for, for a search of its name alone when the shops have nothing of it (30 December 2026).

"Casio", "dyson", "timberland" and "tefal" ended on "No products found". Beside a thing the same names were answered with the thing and the note
"PicWise could not match: casio"; so is the name alone now, with the thing people want of it. Asked only when the search has found nothing: a
maker the shops have is answered with its own products (`brand_list`), and one whose thing they do not have either stays without an answer.

Only makers known in the UK for one thing before all others. Left out are the shops ("ikea", "argos"), and the names whose word is a thing or
another maker's line ("omega", "tiffany", "ninja", "shark", "wilson").
"""
from __future__ import annotations

_BY_THING: tuple[tuple[str, str], ...] = (
    ("watch", "casio, g shock, gshock, tissot, rolex, tag heuer, swatch, timex, rotary, sekonda, lorus, longines, breitling, tudor, daniel wellington, cluse, "
              "olivia burton, accurist, bulova, festina, patek philippe, audemars piguet, hublot, panerai, raymond weil, vostok"),
    ("smart watch", "garmin, amazfit, withings, suunto"),
    ("vacuum cleaner", "dyson, vax, henry, numatic, bissell, gtech, irobot, roomba, roborock, ecovacs, dreame"),
    ("coffee machine", "nespresso, gaggia, tassimo, dolce gusto, jura, lavazza, krups, de longhi, delonghi, sage appliances"),
    ("kettle", "russell hobbs, morphy richards, breville, smeg, dualit"),
    ("air fryer", "cosori"),
    ("pan", "tefal, le creuset, circulon, meyer, greenpan, hexclad, our place"),
    ("mixer", "kitchenaid, kenwood"),
    ("jacket", "north face, the north face, patagonia, barbour, canada goose, moncler, columbia, helly hansen, regatta, craghoppers, trespass, berghaus, rab, "
               "arcteryx, jack wolfskin, mountain warehouse, superdry, stone island, parajumpers, napapijri, belstaff, schott"),
    ("jeans", "levis, levi, levi's, levi strauss, wrangler, true religion"),
    ("polo shirt", "fred perry"),
    ("leggings", "gymshark, lululemon, sweaty betty, alo yoga"),
    ("shoes", "clarks, kickers, hotter, rieker, hush puppies, geox, kurt geiger, dune london, steve madden, loake, grenson, jimmy choos, louboutin, toms, start rite"),
    ("boots", "timberland, dr martens, doc martens, merrell, blundstone, red wing"),
    ("running shoes", "hoka, on running, brooks, salomon, altra"),
    ("trainers", "skechers, balenciaga, golden goose, veja, axel arigato"),
    ("handbag", "radley, kipling, mulberry, kate spade, longchamp, louis vuitton, hermes, fiorelli, strathberry, telfar, lulu guinness"),
    ("backpack", "herschel, eastpak, fjallraven, jansport"),
    ("water bottle", "chillys, chilly's, hydro flask, yeti, camelbak, stanley cup"),
    ("mattress", "emma, simba, silentnight, sealy, tempur, dormeo, otty, nectar, sleepeezee, hypnos, slumberland, rest assured, vispring, casper"),
    ("drill", "ryobi, hikoki, metabo, parkside, erbauer, hilti, mac allister"),
    ("chainsaw", "stihl, husqvarna"),
    ("lawn mower", "flymo, hayter, qualcast, mountfield, atco"),
    ("headphones", "bose, beats, beats by dre, jbl, sennheiser, skullcandy, soundcore, audio technica, bang and olufsen"),
    ("bluetooth speaker", "sonos, marshall, ultimate ears"),
    ("smart speaker", "google nest, google home, amazon echo, echo dot, echo show, alexa"),
    ("gaming headset", "steelseries, hyperx, turtle beach"),
    ("tv", "hisense, tcl, toshiba, panasonic"),
    ("smartphone", "oneplus, google pixel, motorola, nokia, oppo, huawei"),
    ("toys", "playmobil, sylvanian families, jellycat, squishmallow, squishmallows, nerf, scalextric, hornby, fisher price, vtech, melissa and doug, "
             "paw patrol, peppa pig, bluey, my little pony, polly pocket, transformers"),
    ("necklace", "monica vinader, missoma, swarovski, astrid and miyu, abbott lyon, mejuri"),
    ("charm bracelet", "pandora, thomas sabo"),
    ("perfume", "dior, chanel, jo malone, maison margiela, byredo, le labo, diptyque, penhaligons, maison francis kurkdjian, acqua di parma, "
                "estee lauder, elizabeth arden, molton brown, aesop"),
    ("bicycle", "raleigh, specialized, trek, brompton, cannondale, ribble, boardman"),
    ("exercise bike", "peloton, wattbike"),
    ("treadmill", "nordictrack, bowflex"),
    ("rowing machine", "concept 2, concept2, hydrow, waterrower"),
    ("garden shed", "keter, rowlinson, yardmaster, biohort"),
    ("pizza oven", "ooni, gozney"),
    ("golf clubs", "pxg, honma, wilson staff, ben hogan golf, macgregor golf"),
)
_THING_OF = {name.strip(): thing for thing, names in _BY_THING for name in names.split(",")}


def known_for(search: str) -> str:
    """The thing a maker is known for, when the search is the maker's name and nothing more; "" for any other search."""
    return _THING_OF.get(" ".join(str(search or "").lower().replace("\u2019", "'").split()), "")
