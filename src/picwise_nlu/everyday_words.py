"""The ordinary words of clothes, lights, jewellery, beauty and the garden, read on the shelf they stand on (27 December 2026).

Of the 82,096 products on the site 7,600 were read as no kind, so that no search of a kind showed them: Fila's "Knit Short",
Homespace Direct's "Empire 4Lt Flush", 631 pieces of body jewellery, 477 plant foods. On the live site "body jewellery" and
"moisturiser" found nothing, "fairy lights", "blazer" and "knee support" ended in "PicWise is not sure which product you mean", and
"vitamins" showed perfume.

`second_kind` is asked only about a product that the rules of `concept_understanding` left without a kind or in doubt. It gives one
when two of what a shop says agree: Google's shelf, and the title's own noun. The shop's type by itself does not stand in the way:
Santoro Milan types its jeans "Suits".
"""
from __future__ import annotations

import re
from functools import lru_cache

# The colours a title ends with, and the words that go before them: "Hoodie Bottle Green", "Jumper Sky Blue".
_COLOUR = (
    r"(?:black|white|gr[ea]y|blue|navy|green|red|pink|purple|yellow|orange|brown|beige|cream|gold|silver|khaki|olive|teal|turquoise|"
    r"burgundy|maroon|lilac|mauve|coral|mustard|rust|charcoal|stone|sand|tan|camel|ivory|ecru|multi|multicolou?r|wine|tobacco|mint|"
    r"nude|natural|heather|marl|melange|denim|indigo|rose|berry|plum|peach|aqua|emerald|sage|chocolate|mocha|dust)"
)
_SHADE = (
    r"(?:sky|navy|bottle|burnt|cocktail|racing|forest|royal|dark|light|pale|deep|bright|hot|baby|dusty|rose|army|heather|sport|powder|"
    r"ice|steel|slate|ash|jet|off|washed|vintage|desert|moss|midnight|electric|neon|soft|true|cool|warm|french|petrol|optic|tibetan)"
)
_ENDS_WITH_A_COLOUR_RE = re.compile(
    rf"\s+(?:in\s+)?(?:{_SHADE}\s+){{0,2}}{_COLOUR}(?:\s*(?:&|/|and)\s*(?:{_SHADE}\s+)?{_COLOUR})*\s*\Z", flags=re.IGNORECASE
)
_SIZE_RE = re.compile(r"\s*(?:/\s*(?:\d?x{0,4}[sml]|\d{1,2}|one size|uk \w+)|-(?:\d?x{0,3}[sml]|sml|med|lge|lrg))\s*\Z", flags=re.IGNORECASE)
# Where the name of the product stops: a mark, a spaced dash, or a dash joined to one side of a word ("Table Lamp- Chrome").
_NAME_STOPS_RE = re.compile(r"[(\[,;:|]|\s[-\u2013\u2014]|[-\u2013\u2014]\s")


def name_of(title: str) -> str:
    """A title's own name, before its first mark, without the size and the colour it ends with."""
    name = " ".join(_NAME_STOPS_RE.split(str(title or ""), maxsplit=1)[0].split())
    name = _SIZE_RE.sub("", name)
    return _ENDS_WITH_A_COLOUR_RE.sub("", name) or name


def _rules(*pairs: tuple[str, str]) -> tuple[tuple[re.Pattern[str], str], ...]:
    return tuple((re.compile(words, flags=re.IGNORECASE), kind) for words, kind in pairs)


# What a garment's title ends with. The first that fits says the kind.
_PYJAMAS = (r"(?<!\w)(?:pj|pyjama|pajama)s?(?: \w+)? (?:pants?|bottoms?|trousers?|shirt|shorts?|top|set)\Z", "pyjamas")
_ZIP = r"(?:quarter|half|1/4|1/2|\u00bc)[ -]zip(?:[ -]up)?"
_TOPS = (
    (rf"(?<![\w/]){_ZIP}(?: \w+)?(?: (?:top|pullover|jumper|sweatshirt|fleece))?\Z", "quarter_zip"),
    (r"(?<!\w)(?:full[ -]zip|zip[ -]up|zip)(?: \w+)? top\Z|(?<!\w)track top\Z", "track_top"),
    (r"(?<!\w)(?:base ?layer|baselayer|compression)(?: \w+)?(?: top)?\Z", "base_layer"),
    (r"(?<!\w)(?:sports?|gym|long line|yoga|running)?\s*bra(?: top)?\Z", "sports_bra"),
    (r"(?<!\w)crop(?:ped)?(?: \w+)? top\Z|(?<!\w)crop\Z", "crop_top"),
    (r"(?<!\w)(?<!knit )(?<!knitted )(?:tank|vest|cami|camisole|halter)(?: top)?\Z", "tank_top"),
    (r"(?<!\w)blouse\Z", "blouse"),
    (r"(?<!\w)(?:t[ -]?shirt|tee)\Z", "t_shirt"),
    (r"(?<!\w)polo(?: shirt)?\Z", "polo_shirt"),
    (r"(?<!\w)hood(?:ie|y)\Z", "hoodie"),
    (r"(?<!\w)knit(?:ted)? (?:\w+ )?(?:crew(?:[ -]?neck)?|vest)\Z|(?<!\w)(?:jumper|sweater|pullover|cardigan|(?:roll|polo|turtle|mock) ?neck)\Z", "sweater"),
    (r"(?<!\w)(?:sweatshirt|crew sweat|sweat|crew ?neck|crew)\Z", "sweatshirt"),
    (r"(?<!\w)(?:over)?shirt\Z", "shirt"),
    (r"(?<!\w)(?:bodysuit|unitard|leotard)\Z", "bodysuit"),
    (r"(?<!\w)jersey\Z", "jersey"),
    (r"(?<!\w)(?:top|tunic)\Z", "top"),
    (rf"(?<![\w/]){_ZIP}(?!\w)", "quarter_zip"),
    # "Midlayer Fleece", "Zip Through Fleece", "Essentials Crew Fleece": what is worn as one, not what is made of it.
    (r"(?<!\w)fleece(?: (?:pullover|crew|top))?\Z", "fleece"),
)
_BOTTOMS = (
    (r"(?<!\w)(?:sweatpants?|sweats|track (?:pants?|bottoms?)|joggers?|jogging bottoms)\Z", "joggers"),
    (r"(?<!\w)jeans\Z", "jeans"),
    (r"(?<!\w)skorts?\Z", "skort"),
    (r"(?<!\w)skirt\Z", "skirt"),
    (r"(?<!\w)leggings?\Z", "leggings"),
    (r"(?<!\w)tights\Z", "tights"),
    (r"(?<!\w)shorts?\Z", "shorts"),
    (r"(?<!\w)(?:dungarees?|overalls)\Z", "dungarees"),
    (r"(?<!\w)(?:trousers?|chinos?|pants?)\Z", "trousers"),
)
_OUTER = (
    (r"(?<!\w)waistcoat\Z", "waistcoat"),
    (r"(?<!\w)(?:gilet|bodywarmer|body warmer|fleece vest)(?: (?:ladies|mens|women'?s|men'?s))?\Z", "gilet"),
    (r"(?<!\w)blazer\Z", "blazer"),
    (r"(?<!\w)(?:jacket|coat|parka|windbreaker)\Z", "jacket"),
)
_CLOTHES = _rules(_PYJAMAS, (r"(?<!\w)bikini(?!\w)", "swimwear"), *_OUTER, *_TOPS, *_BOTTOMS)
# A shop that types its slogans by the garment they are printed on: Chargrilled's "Suits Suck classic fit.", a "Novelty T-Shirts".
_TYPED_BY_GARMENT = _rules((r"(?<!\w)t-?\s?shirts?\Z", "t_shirt"), (r"(?<!\w)hoodies?\Z", "hoodie"), (r"(?<!\w)jumpers?\Z", "sweater"))
# A slogan's "for", "with" and "like" stand before the garment ("Run for the Oceans"), so nothing is read past them but as `_garment_of` reads it.
_A_SLOGAN_RE = re.compile(r"(?<!\w)(?:for|with|without|like|if|when|don'?t|it'?s|i'?m|you|your)(?!\w)", flags=re.IGNORECASE)
# The parts of a title: its maker, its name, its colour and size ("HUGO - San Peter Knit Polo Shirt - Light Pastel Green").
_PARTS_RE = re.compile(r"\s+[-\u2013\u2014|]\s+")
# What is said of a garment after its name: "Knit Vest with Tipping", "Gym Top in Imperial Two Tone Rib".
_SAID_AFTER_IT_RE = re.compile(r"\s+(?:with|without|in)\s+.*\Z", flags=re.IGNORECASE)
_FOR_RE = re.compile(r"(?<!\w)for(?!\w)", flags=re.IGNORECASE)
_JOINED_TO_IT_RE = re.compile(r"(?:&|\+|(?<!\w)(?:and|or))\s*\Z", flags=re.IGNORECASE)
# What is sold for a garment, on its shelf: "Hanger for Dress Shirt", "Patches for Denim Jacket".
_SOLD_FOR_ONE_RE = re.compile(
    r"(?<!\w)(?:hangers?|extenders?|clips?|straps?|buttons?|zips?|zippers?|patch(?:es)?|pins?|badges?|brooch(?:es)?|belts?|braces|suspenders|bags?|covers?|cases?|"
    r"stays|garters?|pads?|inserts?|tapes?|liners?|collars?|cufflinks?|cords?|laces|dyes?|sprays?|needles?|threads?|labels?|stickers?|transfers?|folders?|boards?|"
    r"hoods?|trims?|patterns?|templates?|stencils?|vinyl|elastic|ribbons?|replacement|spare)(?!\w)",
    flags=re.IGNORECASE,
)


# Whom it is for, after its name: "EQT 90s Track Pants Mens - Black".
_FOR_WHOM_AFTER_IT_RE = re.compile(r"\s+(?:mens|womens|men's|women's|unisex|ladies|adults?)\Z", flags=re.IGNORECASE)
# A garment named before its print or its line: "Runner Tee Dynamic", "Champion Sweatshirt Small Script Logo Embroidery". Not what is made of
# one or like one ("T-Shirt Dress", "Hoodie Blanket").
_BEFORE_ITS_PRINT_RE = re.compile(r"(?<!\w)(?:t[ -]?shirt|tee|hoodie|sweatshirt|joggers|leggings|track pants|overshirt)(?!\w)", flags=re.IGNORECASE)
_MADE_LIKE_ONE_RE = re.compile(
    r"(?<!\w)(?:dress(?:es)?|gown|bra|blankets?|sets?|bundle|packs?|towel|quilt|costume|robe|romper|jumpsuit|playsuit|onesie|yarn|rug|press|printer|printing|"
    r"kit|gift|shorts|skirt|jacket|coat|mini|midi|maxi|and|&|\+)(?!\w)",
    flags=re.IGNORECASE,
)


def _garment_of(text: str) -> str | None:
    """The garment that the first part of a title ends with, or the second after a maker's name alone, whatever its slogan says before it:
    "I Do It for the Ho's Funny Christmas T-Shirt - Black / S". Never what a thing is for or comes with: two words or more stand between
    a "for" and the garment, no hanger before it, and nothing is joined to it ("Mug & T-Shirt")."""
    parts = _PARTS_RE.split(text)[:2]
    for at, part in enumerate(parts):
        part = _SIZE_RE.sub("", part)
        whole = _FOR_WHOM_AFTER_IT_RE.sub("", _ENDS_WITH_A_COLOUR_RE.sub("", part) or part)
        for name in dict.fromkeys((whole, _SAID_AFTER_IT_RE.sub("", whole))):
            found = next(((kind, words.search(name)) for words, kind in _CLOTHES if words.search(name)), None)
            if found is None:
                continue
            before = name[: found[1].start()]
            if at and (len(parts[0].split()) > 3 or not before.strip()) or _JOINED_TO_IT_RE.search(before):
                return None
            last_for = [said for said in _FOR_RE.finditer(before)][-1:]
            if last_for and (len(before[last_for[0].end():].split()) < 2 or _SOLD_FOR_ONE_RE.search(before[: last_for[0].start()])):
                return None
            if re.search(r"(?<!\w)(?:with|without)(?!\w)", before, flags=re.IGNORECASE):
                # "Dress with Crop Top": the garment after it comes with another thing.
                continue
            return found[0]
    first = _PARTS_RE.split(text)[0]
    named = _BEFORE_ITS_PRINT_RE.search(first)
    if named is None or _MADE_LIKE_ONE_RE.search(first) or _SOLD_FOR_ONE_RE.search(first) or _A_SLOGAN_RE.search(first):
        return None
    return next((kind for words, kind in _CLOTHES if words.search(named.group())), None)


_A_SET_RE = re.compile(r"(?<!\w)set\Z", flags=re.IGNORECASE)
_TRACKSUIT_RE = re.compile(r"(?<!\w)tracksuit(?!\w)", flags=re.IGNORECASE)

# A light named by how it hangs: "Empire 4Lt Flush", "Louisiana Pendant", "Alex 183cm Outdoor Post".
_A_LIGHT_RE = re.compile(
    r"(?<!\w)(?:(?:semi[ -]*)?flush|pendants?|multi[ -]*drop|posts?|lanterns?|bollards?|bulkheads?|chandeliers?|spotlights?|downlights?|"
    r"floodlights?|uplighters?|high bay|light bar|(?:garden |ground |pond )?spike|(?:wall|ceiling|table|floor|track|picture|mirror|shaver|post|deck|"
    r"ground|stake|path|step|spike|night|led|outdoor|shelf|hanging) (?:light|lamp|lighting)s?|(?:led )?(?:floor|table)(?= \d+(?:\.\d+)?w\b))(?!\w)",
    flags=re.IGNORECASE,
)
# What goes on, in or beside a light, and what lights something else.
_OF_A_LIGHT_RE = re.compile(
    r"(?<!\w)(?:shades?|lampshades?|bulbs?|reflectors?|connectors?|drivers?|transformers?|dimmer switch|cord sets?|rails?|circuit track|"
    r"base only|brackets?|ceiling mount|end caps?|live ends?|joiners?|couplers?|adapt[eo]rs?|strips?|hub|(?<!track light )(?<!track lighting )kits?|packs?|solid|shampoo|figurine|sensors? \d+)(?!\w)",
    flags=re.IGNORECASE,
)
_STRING_LIGHTS_RE = re.compile(
    r"(?<!\w)(?:string|fairy|festoon|cluster|compact|curtain|icicle|net|rope|christmas(?: tree)?(?: [\w-]+)?|glow[ -]worm|twinkle|party)"
    r" lights?(?!\w)",
    flags=re.IGNORECASE,
)
# A shop's own type that holds them: "Christmas Lighting".
_TYPED_STRING_LIGHTS_RE = re.compile(r"(?<!\w)(?:christmas|xmas|fairy|festoon|string|party) (?:lighting|lights?)\s*\Z", flags=re.IGNORECASE)
_CEILING_FAN_RE = re.compile(r"(?<!\w)(?:ceiling )?fan(?: with)? light(?!\w)|(?<!\w)ceiling fan(?!\w)", flags=re.IGNORECASE)
_SHELVES_OF_LIGHTS = frozenset(
    {
        "lighting", "lighting fixtures", "ceiling light fixtures", "wall light fixtures", "chandeliers", "lamps", "picture lights",
        "landscape pathway lighting", "in-ground lights", "flood & spot lights", "track lighting fixtures", "track lighting",
        "night lights & ambient lighting", "cabinet light fixtures", "security lights",
    }
)

# What keeps, cleans or sizes a jewel, whatever the shelf: a "Ring Box Velvet", a "Ring Sizer Tool".
_OF_A_JEWEL_RE = re.compile(
    r"(?<!\w)(?:rings?|earrings?|necklaces?|bracelets?|bangles?|jewell?e?ry|chains?|watch(?:es)?|cufflinks?) (?:\w+ )?"
    r"(?:box(?:es)?|clean(?:er|ing)|siz(?:er|ing)|holder|stand|dish|tray|display|pouch|guard|adjusters?|organi[sz]er|extenders?|mandrel|"
    r"tool|repair|making|polish(?:ing)?|cloth)(?!\w)",
    flags=re.IGNORECASE,
)
_JEWELLERY = _rules(
    # One piece worn both ways, filed by its shop with the sets: ANCHOR & CREW's "SKINNY Necklace x Wrap Bracelet".
    (r"(?<!\w)necklace x wrap(?!\w)", "necklace"),
    (r"(?<!\w)jewell?e?ry set|(?<!\w)set jewell?e?ry|(?<!\w)(?:necklaces?|bracelets?|earrings?|rings?)\b.{0,40}(?:&|,| and )\s?.{0,40}"
     r"(?:necklaces?|bracelets?|earrings?|rings?)\b.{0,20}(?:set|bundle)", "jewellery_set"),
    (r"(?<!\w)(?:bracelets?|bangles?)(?!\w)", "bracelet"),
    (r"(?<!\w)(?:earrings?|ear ?studs?|ear cuffs?|hoops|huggies)(?!\w)", "earrings"),
    (r"(?<!\w)(?:necklaces?|pendants?|choker|collar|(?:\w+ )?chain)(?!\w)", "necklace"),
    (r"(?<!\w)rings?(?!\w)|(?<!\w)band\Z", "ring"),
    (r"(?<!\w)(?:cufflinks?|cuff links?)(?!\w)", "cufflinks"),
)
_CHARMS = _rules((r"(?<!\w)(?:pendants?|necklaces?)(?!\w)", "necklace"), (r"(?<!\w)charms?(?!\w)", "charm"))
_BEAUTY = _rules(
    (r"(?<!\w)(?:body|fragrance|hair)(?: & body)? (?:mists?|sprays?)(?!\w)|(?<!\w)mist \d+ ?ml", "body_mist"),
    (r"(?<!\w)(?:body ?wash|shower gel)", "body_wash"),
    (r"(?<!\w)(?:soaps?|bath bar|soap bar)(?!\w)", "soap"),
    (r"(?<!\w)(?:face wash|cleanser|facial wash)(?!\w)", "face_wash"),
    (r"(?<!\w)serums?(?!\w)", "serum"),
    (r"(?<!\w)conditioners?(?!\w)", "conditioner"),
    (r"(?<!\w)shampoos?(?!\w)", "shampoo"),
    (r"(?<!\w)(?:body|hand|foot) ?(?:lotion|cream|butter)|(?<!\w)(?<!shave )(?<!aftershave )lotions?(?!\w)", "body_lotion"),
    # What lightens the skin is another thing, and no first answer to "moisturiser".
    (r"\A(?!.*(?<!\w)(?:lightening|whitening|bleaching|fairness)(?!\w)).*(?<!\w)(?:cream|moisturi[sz]er|creme|cr\u00e8me)(?!\w)", "face_cream"),
)
_A_PERFUME = _rules(
    (r"(?<!\w)(?:eau de parfum|edp)(?!\w)", "eau_de_parfum"),
    (r"(?<!\w)(?:eau de toilette|edt)(?!\w)", "eau_de_toilette"),
    (r"(?<!\w)(?:parfums?|perfume|cologne|extrait|aftershave|eau de cologne)(?!\w)(?! (?:\w+ )?(?:balm|cream|gel|moisturi[sz]er))", "perfume"),
)
_GLASSES_RE = r"(?<!\w)(?:wine|cocktail|gin|whisk(?:e)?y|pint|hi(?:gh)? ?ball|martini|champagne|drinking|balloon|beer|shot|tall|stemmed)(?: \w+)? (?:glass(?:es)?|goblets?|tumblers?)(?!\w)"

# Google's shelf, by its last step, and what a product's name says on it.
_CUSHIONS = _rules((r"(?<!\w)(?:cushions?|pillow) covers?(?!\w)", "cushion_cover"), (r"(?<!\w)(?:cushions?|(?:seat|chair|bench|lounger|back(?:rest)?) ?pads?)(?!\w)(?! (?:storage|bag|box|spray|cleaner)s?(?!\w))", "cushion"))
_BLINDS = _rules((r"\A(?!.*(?<!\w)(?<!with )(?:motor|slats?|spares?|replacement|weights?|headrail|side channels?|kit|cleaner|duster|sail|car|windscreen|lamp)(?!\w)).*(?<!\w)(?:blind|shade)s?(?!\w)(?! (?:bracket|chain|cord|control|hook|fitting|part)s?(?!\w))", "window_blind"))
_CURTAINS = _rules(
    (r"(?<!\w)(?<!shower )(?:curtain|drape|voile)s?(?: panels?)?(?!\w)(?! (?:pole|rail|track|rod|hook|ring|clip|tie|tie ?back|hold ?back|light|weight|lining|header)s?(?!\w))", "curtains"),
)
_OVER_A_MATTRESS = _rules((r"(?<!\w)toppers?(?!\w)(?! (?:cover|protector|strap)s?(?!\w))", "mattress_topper"), (r"(?<!\w)(?:(?<!pillow )(?<!duvet )(?<!sofa )protectors?|encasements?|mattress (?:covers?|pads?))(?!\w)", "mattress_protector"))
_DUVETS = _rules((r"(?<!\w)(?:duvet|quilt|comforter)s?(?!\w)(?! covers?(?!\w))", "duvet"), (r"(?<!\w)(?:bedspread|coverlet)s?(?!\w)", "bedspread"))
_TOWELS = _rules((r"(?<!\w)(?<!tea )(?<!paper )towels?(?!\w)(?! (?:bar|ladder|clip|peg|basket|bag|robe|rail|ring|rack|holder|radiator|warmer|hook|stand)s?(?!\w))", "towels"))
_ON_THE_SHELF: dict[str, tuple[tuple[re.Pattern[str], str], ...]] = {
    "charms & pendants": _CHARMS,
    "necklaces": _JEWELLERY,
    "earrings": _JEWELLERY,
    "bracelets": _JEWELLERY,
    "rings": _JEWELLERY,
    "jewellery sets": _JEWELLERY + _rules((r"(?<!\w)set(?!\w)", "jewellery_set")),
    "jewelry sets": _JEWELLERY + _rules((r"(?<!\w)set(?!\w)", "jewellery_set")),
    "jewelry": _JEWELLERY,
    "watches": _rules((r"(?<!\w)watch(?!\w)", "watch")) + _JEWELLERY,
    "clothing accessories": _JEWELLERY,
    "body jewellery": _rules((r"\A(?!.*(?<!\w)(?:aftercare|spray|oil|cleaner|tool|pliers|needles?|gauge|display)(?!\w))", "body_jewellery")),
    "jewellery holders": _rules((r"(?<!\w)jewell?e?ry (?:travel )?(?:case|box|organiser|holder|stand|roll)", "jewellery_box")),
    "fertilizers": _rules((r"", "fertiliser")),
    "soil": _rules((r"\A(?!.*(?<!\w)kit(?!\w)).*(?<!\w)(?:plugs?|cubes?|mix|soil|coco|pellets|clay|pebbles|compost|rockwool)(?!\w)", "compost")),
    "sands & soils": _rules((r"(?<!\w)(?:mix|soil|coco|pellets|clay|pebbles|compost)(?!\w)", "compost")),
    "gardening": _rules((r"(?<!\w)(?:alien (?:rain|aero|rdwc)|autopot system|easyfeed)(?!\w)", "hydroponic_system"),
                        (r"(?<!\w)(?:rockwool|cultilene)(?!\w)", "compost"), (r"(?<!\w)propagator(?!\w)", "propagator")),
    "watering & irrigation": _rules((r"(?<!\w)(?:easyfeed|flood (?:&|and) drain system|autopot system)(?!\w)(?!.*(?<!\w)remote(?!\w))", "hydroponic_system")),
    "water filters": _rules((r"(?<!\w)flood (?:&|and) drain system", "hydroponic_system")),
    "humidifiers": _rules((r"(?<!\w)humid(?:i)?fi?er(?!\w)", "humidifier")),
    "supports & braces": _rules((r"(?<!\w)shin (?:guard|pad)s?(?!\w)", "shin_guards"),
                                (r"(?<!\w)(?:sleeves?|supports?|braces?|wraps?|straps?)(?!\w)", "joint_support")),
    # A house's washer of carpets that its shop files with a car's cleaners: it says its watts.
    "vehicle carpet & upholstery cleaners": _rules((r"(?<!\w)carpet (?:washer|cleaner)(?!\w).*(?<!\w)\d{3,4} ?w(?!\w)", "carpet_cleaner")),
    "vitamins & supplements": _rules((r"", "vitamins")),
    "perfume & cologne": _rules((r"(?<!\w)(?:body|hair|fragrance|perfume)(?: hair)? (?:mists?|sprays?)(?!\w)", "body_mist")) + _A_PERFUME,
    "bath & body gift baskets": _A_PERFUME,
    "bath & body": _A_PERFUME[:2] + _BEAUTY + _A_PERFUME[2:],
    "skincare": _BEAUTY,
    "lotions & moisturisers": _BEAUTY,
    "body wash": _BEAUTY,
    "bar soap": _BEAUTY,
    "conditioner": _BEAUTY,
    "shampoo": _BEAUTY,
    "haircare": _BEAUTY,
    "hair-loss treatments": _BEAUTY,
    "toners": _BEAUTY,
    "facial cleansers": _BEAUTY,
    "motion sensors": _rules((r"(?<!\w)(?:sensor|detector)(?!\w)", "motion_sensor")),
    "stemware": _rules((_GLASSES_RE, "glassware")),
    "tumblers": _rules((_GLASSES_RE, "glassware")),
    "beer glasses": _rules((_GLASSES_RE, "glassware")),
    "playing cards": _rules((r"(?<!\w)cards(?!\w)", "card_game")),
    "card games": _rules((r"(?<!\w)(?:playing cards|card game|cards)(?!\w)", "card_game")),
    "board games": _rules((r"(?<!\w)(?:board )?game(?!\w)", "board_game")),
    "jigsaw puzzles": _rules((r"(?<!\w)(?:puzzle(?! (?:cube|box|ball|ring|lock)(?!\w))|jigsaw)(?!\w)|(?<!\w)\d{2,4} (?:piece|pcs|pc)(?!\w)", "jigsaw_puzzle")),
    "dice sets & games": _rules((r"(?<!\w)dice (?:\w+ )?(?:tower|tray|box|bag|vault|holder)|(?<!\w)(?:tower|tray)(?!\w)", "dice_tray"), (r"(?<!\w)(?:dice|d20|d6)(?!\w)", "dice")),
    "intercoms": _rules((r"(?<!\w)intercom(?!\w)", "intercom")),
    "navigational compasses": _rules((r"(?<!\w)compass(?!\w)", "compass")),
    "hand exercisers": _rules((r"(?<!\w)(?:hand )?grip(?:s|per|pers)?(?!\w)", "hand_grips")),
    "aerobic steps": _rules((r"(?<!\w)step(?!\w)", "aerobic_step")),
    "weight lifting machines & racks": _rules((r"(?<!\w)multi ?gym(?!\w)", "multi_gym"), (r"(?<!\w)(?:rack|stands?)(?!\w)", "power_rack")),
    "exercise benches": _rules((r"(?<!\w)bench(?!\w)", "weight_bench")),
    "free weights": _rules((r"(?<!\w)(?:weight )?plates?(?!\w)", "weight_plates"), (r"(?<!\w)dumbbells?(?!\w)", "dumbbells"), (r"(?<!\w)kettlebells?(?!\w)", "kettlebell")),
    "ping pong tables": _rules((r"(?<!\w)table(?!\w)", "game_table")),
    "basketball hoops": _rules((r"(?<!\w)(?:hoop|stand|net)(?!\w)", "basketball_hoop")),
    "beds & bed frames": _rules((r"\A(?!.*(?<!\w)(?:with|and|bed|beds|day ?bed|bunk)(?!\w).*(?<!\w)under ?bed).*(?<!\w)under ?bed storage drawers?(?!\w)", "underbed_storage"),
                                (r"\A(?!.*(?<!\w)(?:mattress only|headboard only)(?!\w)).*(?<!\w)(?:day ?bed|bed|underbed|bedframe|bunk)(?!\w)", "bed")),
    # Beside slats and feet, which stay accessories, the drawers sold for under any bed.
    "bed & bed frame accessories": _rules((r"(?<!\w)under ?bed (?:storage )?(?:drawers?|box(?:es)?)(?!\w)", "underbed_storage")),
    "headboards & footboards": _rules((r"(?<!\w)headboard(?!\w)", "headboard")),
    "mattresses": _rules((r"\A(?!.*(?<!\w)(?:topper|protector|cover)(?!\w)).*(?<!\w)mattress(?!\w)", "mattress")),
    "china cabinets & hutches": _rules((r"(?<!\w)(?:cabinet|display unit|hutch|dresser)(?!\w)", "display_cabinet")),
    "cabinets & storage": _rules(
        (r"(?<!\w)sideboard(?!\w)", "sideboard"), (r"(?<!\w)display (?:unit|cabinet)(?!\w)", "display_cabinet"),
        (r"(?<!\w)(?:blanket|ottoman) box(?!\w)", "blanket_box"), (r"(?<!\w)(?:cabinet|cupboard)(?!\w)", "storage_cabinet"),
    ),
    "storage chests": _rules((r"(?<!\w)(?:blanket|ottoman|storage) (?:box|chest)(?!\w)", "blanket_box")),
    "filing cabinets": _rules((r"(?<!\w)filing cabinet(?!\w)", "filing_cabinet")),
    "furniture": _rules((r"(?<!\w)day ?bed(?!\w)", "bed"), (r"(?<!\w)sideboard(?!\w)", "sideboard")),
    "tables": _rules((r"\A(?!.*(?<!\w)(?:tennis|ping pong|pool|snooker|football|poker|massage)(?!\w)).*(?<!\w)tables?(?!\w)", "table")),
    "sofa tables": _rules((r"(?<!\w)(?:console|table)(?!\w)", "table")),
    "accent tables": _rules((r"(?<!\w)(?:console|table)(?!\w)", "table")),
    "kitchen & dining room tables": _rules((r"(?<!\w)(?:console|table)(?!\w)", "table")),
    "slipcovers": _rules((r"(?<!\w)covers?(?!\w)", "sofa_cover")),
    "coasters": _rules((r"(?<!\w)coasters?(?!\w)", "coaster")),
    "hats": _rules((r"(?<!\w)(?:caps?|hats?|beanies?|visor)(?!\w)", "hat")),
    "gloves & mittens": _rules((r"(?<!\w)(?:gloves?|mitts?|mittens?)(?!\w)", "gloves")),
    "cosmetic & toiletry bags": _rules((r"(?<!\w)(?:bag|pouch|case)(?!\w)", "makeup_bag")),
    # A florist's titles are its bouquets' names: "Pretty Scented Roses & Freesias".
    "fresh cut flowers": _rules((r"", "flowers")),
    "vases": _rules((r"(?<!\w)vases?(?!\w)", "vase")),
    "axes": _rules((r"(?<!\w)(?:axes?|hatchets?|mauls?)(?!\w)", "axe")),
    "umbrellas": _rules((r"(?<!\w)umbrellas?(?!\w)", "umbrella")),
    "ties": _rules((r"(?<!\w)ties?(?!\w)", "tie")),
    "power generators": _rules((r"(?<!\w)generators?(?!\w)", "generator")),
    "posters, prints & visual artwork": _rules((r"(?<!\w)(?:posters?|prints?|wall art|canvas|paintings?|portraits?)(?!\w)", "wall_art")),
    "posters, prints, & visual artwork": _rules((r"(?<!\w)(?:posters?|prints?|wall art|canvas|paintings?|portraits?)(?!\w)", "wall_art")),
    "kitchen appliances": _rules((r"(?<!\w)(?:hot ?plate|induction cooker)(?!\w)", "hob")),
    "cooktops": _rules((r"(?<!\w)(?:hot ?plate|cooker|stove)(?!\w)", "hob")),
    "electric riding vehicles": _rules((r"(?<!\w)ride[ -]on(?!\w)|(?<!\w)electric(?!\w)", "ride_on_car")),
    "riding toys": _rules((r"(?<!\w)ride[ -]on(?!\w)|(?<!\w)electric(?!\w)", "ride_on_car")),
    "mugs": _rules((r"(?<!\w)(?:mug|cup)(?!\w)", "mug")),
    "golf training aids": _rules((r"", "golf_training_aid")),
    "golf gloves": _rules((r"(?<!\w)mitts?(?!\w)|thermamitts", "golf_glove")),
    "practice nets & screens": _rules((r"(?<!\w)net(?!\w)", "golf_net")),
    # Rooms and gardens.
    "office & desk chairs": _rules((r"(?<!\w)chair(?!\w)", "office_chair")),
    "armchairs, recliners & sleeper chairs": _rules((r"(?<!\w)(?:chair|armchair|recliner|rocker)(?!\w)", "chair")),
    "chairs": _rules((r"(?<!\w)swing chairs?(?!\w)", "garden_swing"), (r"(?<!\w)bar cabinet(?!\w)", "storage_cabinet")),
    "outdoor chairs": _rules((r"(?<!\w)swing chairs?(?!\w)", "garden_swing"), (r"(?<!\w)(?:chair|bench|seat)s?(?!\w)", "garden_furniture")),
    "rocking chairs": _rules((r"(?<!\w)(?:chair|rocker)(?!\w)", "chair")),
    "benches": _rules((r"(?<!\w)stool(?!\w)", "stool"), (r"(?<!\w)bench(?!\w)", "bench")),
    "table & bar stools": _rules((r"(?<!\w)(?:bar)?stool(?!\w)", "stool")),
    "foot rests": _rules((r"(?<!\w)(?:footstool|ottoman|pouffe|stool)(?!\w)", "footstool")),
    "ottomans": _rules((r"(?<!\w)(?:footstool|ottoman|pouffe|stool)(?!\w)", "footstool")),
    "kitchen & dining furniture sets": _rules((r"(?<!\w)(?:dining|table)(?!\w)", "table")),
    "bedroom furniture sets": _rules((r"(?<!\w)(?:set|package|piece)(?!\w)", "bedroom_set")),
    "dressers": _rules((r"(?<!\w)(?:chest of drawers?|drawers? chest|chest|dresser)(?!\w)", "chest_of_drawers")),
    "mattress foundations": _rules((r"(?<!\w)bed (?:base|frame)", "bed")),
    "entertainment centers & tv stands": _rules((r"(?<!\w)(?:tv (?:stand|unit|bench|cabinet)|media unit)(?!\w)", "tv_stand")),
    "tv & monitor mounts": _rules((r"(?<!\w)tv stand(?!\w)", "tv_stand"), (r"(?<!\w)monitor(?!\w)", "monitor_arm"), (r"(?<!\w)tv(?!\w)", "tv_bracket")),
    "bathroom vanity units": _rules((r"(?<!\w)(?:unit|cabinet|vanity)(?!\w)", "bathroom_cabinet")),
    "wine & liquor cabinets": _rules((r"(?<!\w)cabinet(?!\w)", "storage_cabinet")),
    "wine & spirit cabinets": _rules((r"(?<!\w)cabinet(?!\w)", "storage_cabinet")),
    "cabinet doors": _rules((r"(?<!\w)cabinet(?! doors?)(?!\w)", "storage_cabinet")),
    "media storage cabinets & racks": _rules((r"(?<!\w)cabinet(?!\w)", "storage_cabinet")),
    "carts & islands": _rules((r"(?<!\w)(?:trolley|cart)(?!\w)", "drinks_trolley")),
    "kitchen & dining carts": _rules((r"(?<!\w)(?:trolley|cart)(?!\w)", "drinks_trolley")),
    "kitchen & dining trolleys": _rules((r"(?<!\w)(?:trolley|cart)(?!\w)", "drinks_trolley")),
    "sheds, garages & carports": _rules((r"(?<!\w)shed(?!\w)", "garden_shed")),
    "canopies & gazebos": _rules((r"(?<!\w)pergola(?!\w)", "pergola"), (r"(?<!\w)(?:gazebo|party tent|marquee)(?!\w)", "gazebo")),
    "garden arches, trellises, arbours & pergolas": _rules((r"(?<!\w)pergola(?!\w)", "pergola"), (r"(?<!\w)arch(?!\w)", "garden_arch")),
    "outdoor furniture sets": _rules((r"(?<!\w)(?:set|sofa|lounge|dining|bistro)(?!\w)", "garden_furniture")),
    "outdoor tables": _rules((r"(?<!\w)table(?!\w)", "garden_furniture")),
    "sunloungers": _rules((r"(?<!\w)(?:chair|lounger|recliner)(?!\w)", "garden_furniture")),
    "outdoor umbrella bases": _rules((r"(?<!\w)(?:base|stand)(?!\w)", "parasol_base")),
    "porch swings": _rules((r"(?<!\w)swing(?!\w)", "garden_swing")),
    "hammocks": _rules((r"(?<!\w)hammock(?!\w)", "hammock")),
    "play swings": _rules((r"(?<!\w)swing(?!\w)", "playset")),
    "slides": _rules((r"(?<!\w)(?:slide|climber)(?!\w)", "playset")),
    "outdoor play equipment": _rules((r"(?<!\w)(?:swing|slide|climber|playset)(?!\w)", "playset")),
    "sandboxes": _rules((r"(?<!\w)sand(?!\w)", "sandpit")),
    "billiards tables": _rules((r"(?<!\w)table(?!\w)", "game_table")),
    "outdoor grills": _rules((r"(?<!\w)(?:barbecue|bbq|grill)(?!\w)", "grill")),
    "outdoor grill carts": _rules((r"(?<!\w)(?:barbecue|bbq|grill)(?!\w)", "grill")),
    "heating radiators": _rules((r"(?<!\w)radiator(?!\w)", "radiator")),
    "fireplaces": _rules((r"(?<!\w)fireplaces? tv|(?<!\w)tv (?:stand|cabinet)", "tv_stand"), (r"(?<!\w)fireplaces?(?!\w)", "heater")),
    "ceiling fans": _rules((r"(?<!\w)fan(?!\w)", "ceiling_fan")),
    "ventilation fans": _rules((r"(?<!\w)extract(?:or|ion)?(?: \w+)? fan(?!\w)", "extractor_fan"), (r"(?<!\w)(?:fan|duct)(?!\w)", "ventilation_fan")),
    "heating, ventilation & air conditioning": _rules(
        (r"(?<!\w)(?:heat recovery|mvhr|kinetic|comfoair)(?!\w)", "heat_recovery_unit"), (r"(?<!\w)(?:piv|pozidry|positive input)(?!\w)", "piv_unit"),
        (r"(?<!\w)(?:extract(?: ventilation)? unit|ventilation unit|multivent)(?!\w)", "ventilation_unit"), (r"(?<!\w)air curtain(?!\w)", "air_curtain"),
        (r"(?<!\w)extract(?:or|ion)?(?: \w+)? fan(?!\w)", "extractor_fan"), (r"(?<!\w)fan(?!\w)", "ventilation_fan"),
    ),
    "in-line water filters": _rules((r"(?<!\w)system(?!\w)", "water_filter")),
    "portable water filters & purifiers": _rules((r"(?<!\w)system(?!\w)", "water_filter")),
    "water filter cartridges": _rules((r"(?<!\w)(?:ultra|ceramic|cartridge|candle|sterasyl|biotect)(?!\w)", "water_filter_cartridge")),
    "food mixers & blenders": _rules((r"(?<!\w)(?:mixer grinder|wet (?:and|&) dry)(?!\w)", "mixer_grinder"), (r"(?<!\w)blender(?!\w)", "blender")),
    # A desk's machines, whose titles say their maker's line alone: "Epson WorkForce WF-7830DTWF".
    "printers, photocopiers & fax machines": _rules((r"(?<!\w)(?:pixma|workforce|ecotank|expression|laserjet|officejet|deskjet|envy|maxify|i-sensys|versalink|ecosys|(?:mfc|dcp|hl)-\w+)(?!\w)", "printer")),
    "graphics cards & video adaptors": _rules((r"(?<!\w)(?:radeon|geforce|rtx|gtx|quadro)(?!\w)", "graphics_card")),
    "tablet computers": _rules((r"(?<!\w)(?:galaxy tab|ipad|tablet|surface pro)(?!\w)", "tablet")),
    "desktop computer & server cases": _rules((r"(?<!\w)(?:case|tower)(?!\w)", "pc_case")),
    "computer system cooling parts": _rules((r"(?<!\w)cooler(?!\w)", "pc_cooling")),
    "network cards & adaptors": _rules((r"(?<!\w)(?:adapter|card)(?!\w)", "network_card")),
    "mice & trackballs": _rules((r"(?<!\w)(?:mouse|trackball)(?!\w)", "mouse")),
    "general purpose battery chargers": _rules((r"(?<!\w)safe(?!\w)", "safe")),
    "security safe accessories": _rules((r"(?<!\w)safe body(?!\w)", "safe")),
    "suspenders": _rules((r"(?<!\w)braces(?!\w)", "trouser_braces")),
    # Tools.
    "tool sets": _rules((r"(?<!\w)(?:socket|ratchet)(?!\w).*(?<!\w)set(?!\w)", "socket_set"), (r"(?<!\w)screwdriver(?!\w).*(?<!\w)set(?!\w)", "screwdriver_set")),
    "hand tool sets": _rules((r"(?<!\w)(?:socket|ratchet)(?!\w).*(?<!\w)set(?!\w)", "socket_set"), (r"(?<!\w)screwdriver(?!\w).*(?<!\w)set(?!\w)", "screwdriver_set"),
                             (r"(?<!\w)pliers set(?!\w)", "pliers")),
    "handheld power drills": _rules((r"(?<!\w)screwdriver(?!\w)", "screwdriver")),
    "screwdrivers": _rules((r"(?<!\w)screwdriver(?!\w).*(?<!\w)set(?!\w)", "screwdriver_set"), (r"(?<!\w)screwdriver(?!\w)", "screwdriver")),
    "wrenches": _rules((r"(?<!\w)(?:spanner|wrench)(?!\w)", "spanner")),
    "hardware": _rules((r"(?<!\w)(?:spanner|wrench)(?!\w)", "spanner")),
    "wire & cable hand tools": _rules((r"(?<!\w)(?:spanner|wrench)(?!\w)", "spanner")),
    "sanders": _rules((r"(?<!\w)(?:sander|sanding roller)(?!\w)", "sander")),
    "grinders": _rules((r"(?<!\w)die grinder(?!\w)", "die_grinder"), (r"(?<!\w)bench grinder(?!\w)", "bench_grinder"), (r"(?<!\w)grinder(?!\w)", "angle_grinder")),
    "polishers & buffers": _rules((r"(?<!\w)polisher(?!\w)", "polisher")),
    "compressors": _rules((r"(?<!\w)compressor(?!\w)", "air_compressor"), (r"(?<!\w)wrench(?!\w)", "impact_wrench")),
    "nailers & staplers": _rules((r"(?<!\w)(?:tacker|stapler)(?!\w)", "staple_gun"), (r"(?<!\w)nailer(?!\w)", "nail_gun")),
    "laser levels": _rules((r"(?<!\w)laser(?!\w)(?!.*(?<!\w)tripod(?!\w))", "laser_level")),
    "bubble levels": _rules((r"(?<!\w)level(?!\w)", "spirit_level")),
    "calipers": _rules((r"(?<!\w)calipers?(?!\w)", "calipers")),
    "lathes": _rules((r"(?<!\w)lathe(?!\w)", "lathe")),
    "plungers": _rules((r"(?<!\w)plunger(?!\w)", "plunger")),
    "measuring wheels": _rules((r"(?<!\w)wheel(?!\w)", "measuring_wheel")),
    "straight edges": _rules((r"(?<!\w)edge(?!\w)", "steel_rule")),
    "glass cutters": _rules((r"(?<!\w)cutter(?!\w)", "glass_cutter")),
    "abrasive blasters": _rules((r"(?<!\w)blast(?:er|ing)(?!\w)", "shot_blaster")),
    "handheld metal shears & nibblers": _rules((r"(?<!\w)(?:snips|shears|nibbler)(?!\w)", "tin_snips")),
    "construction lines": _rules((r"(?<!\w)(?:line|chalk)(?!\w)", "chalk_line")),
    "floats": _rules((r"(?<!\w)float(?!\w)", "plastering_float")),
    "masonry tools": _rules((r"(?<!\w)hawk(?!\w)", "plastering_float")),
    "brick tools": _rules((r"(?<!\w)(?:chisel|bolster)(?!\w)", "chisel")),
    "electrical testing tools": _rules((r"(?<!\w)clamp meter(?!\w)", "multimeter"), (r"(?<!\w)tester(?!\w)", "circuit_tester")),
    "soldering irons": _rules((r"(?<!\w)solder(?:ing)?(?!\w)", "soldering_iron")),
    "reamers": _rules((r"(?<!\w)reamer(?!\w)", "reamer")),
    "inspection mirrors": _rules((r"\A(?!.*(?<!\w)(?:with|creeper)(?!\w)).*(?<!\w)inspection mirror(?!\w)", "inspection_mirror")),
    "log splitters": _rules((r"(?<!\w)splitter(?!\w)", "log_splitter")),
    "weight bars": _rules((r"(?<!\w)(?:barbell|curl bar|bar set)(?!\w)", "barbell")),
    "push up & pull up bars": _rules((r"(?<!\w)push[ -]?up(?!\w)", "pull_up_bar")),
    "drying racks & hangers": _rules((r"(?<!\w)airer(?!\w)", "clothes_airer")),
    "puzzles": _rules((r"(?<!\w)puzzle(?!\w)(?! (?:cube|box|ball|ring|lock)(?!\w))", "jigsaw_puzzle")),
    "wooden & pegged puzzles": _rules((r"(?<!\w)puzzle(?!\w)(?! (?:cube|box|ball|ring|lock)(?!\w))", "jigsaw_puzzle")),
    "lawn & garden sprayers": _rules((r"(?<!\w)spray(?:er| bottle)(?!\w)", "garden_sprayer")),
    "shoes": _rules((r"(?<!\w)(?:trainers?|sneakers?)(?!\w)", "athletic_shoes"),
                    (r"\A(?:unisex |mens |womens )?(?:nike|adidas|converse|new balance|jordan|vans|puma|asics|reebok|salomon|on)(?!\w)", "shoes"),
                    (r"(?<!\w)(?:pump|plimsoll|loafer|shoe|clog|slide|mule)s?(?!\w)", "shoes")),
    "suits": _rules((r"(?<!\w)(?:suit|tuxedo)(?!\w)", "suit")) + _CLOTHES,
    "tuxedos": _rules((r"(?<!\w)tuxedo(?!\w)", "suit")),
    # Rugs, mirrors, curtains, blinds and cushions (2 January 2027): a shop of garden cushions says "Garden Bench Cushion" and "Chair Seat Pads", and its
    # shelf, "Chair & Sofa Cushions", made each of them an accessory of the chair.
    "chair & sofa cushions": _CUSHIONS,
    # A shop that says no more of its shelf than "Home & Garden": the cushions of what stands outdoors by their own name, and no bench sold with them.
    "home & garden": _rules(
        (r"\A(?!.*(?<!\w)(?:with|includ\w*|incl|plus|and)\s(?:[\w-]+\s){0,3}cushions?(?!\w)).*(?<!\w)cushions? covers?(?!\w)", "cushion_cover"),
        (r"\A(?!.*(?<!\w)(?:with|includ\w*|incl|plus|and)\s(?:[\w-]+\s){0,3}(?:cushions?|seat pads?)(?!\w))(?!(?:(?!cushion|seat pad).)*(?<!\w)(?:folding|recliner|storage|car|toilet|wheelchair)(?!\w)).*(?<!\w)(?:scatter|chair|bench|lounger|sofa|seat|garden|outdoor|furniture) (?:cushions?|seat pads?)(?!\w)"
         r"(?! (?:storage|bag|box|spray|cleaner|cover)s?(?!\w))", "cushion"),
    ),
    "throw pillows": _CUSHIONS + _rules((r"(?<!\w)pillows?(?!\w)(?! (?:protector|case))", "cushion")),
    "rugs": _rules((r"\A(?!.*(?<!\w)(?:for|under) (?:[\w-]+ )?(?:rug|carpet)s?(?!\w)).*(?<!\w)(?:rug|carpet|runner)s?(?!\w)(?! (?:gripper|underlay|pad|tape|cleaner|beater|tile)s?(?!\w))", "rug")),
    "mirrors": _rules((r"\A(?!.*(?<!\w)(?:with|and|&)\s(?:[\w-]+\s){0,2}mirrors?(?!\w)).*(?<!\w)mirrors?(?!\w)(?! (?:cabinet|wardrobe|tile|light|lamp|bulb|polish|clip|hook|bracket|ball|cleaner|frame|candle)s?(?!\w))", "mirror")),
    "curtains & drapes": _CURTAINS,
    "window blinds & shades": _BLINDS,
    "window treatments": _BLINDS + _CURTAINS,
    # Bedding and towels (the same day): a mattress's protector was an accessory of it.
    "mattress protectors": _OVER_A_MATTRESS,
    "mattress pads": _OVER_A_MATTRESS,
    "blankets": _rules((r"(?<!\w)(?<!picnic )(?<!fire )(?<!dog )(?:(?:under)?blanket|throw)s?(?!\w)(?! (?:cover|ladder|storage|box|rack|controller|yarn|pillow)s?(?!\w))", "blanket")),
    "pillows": _rules((r"(?<!\w)cushions?(?!\w)", "cushion"), (r"(?<!\w)pillows?(?!\w)(?! (?:protector|case|cover)s?(?!\w))", "pillow")),
    "quilts & comforters": _DUVETS,
    "quilts & duvets": _DUVETS,
    "duvet covers": _rules((r"(?<!\w)(?:duvet|quilt) (?:covers?|sets?)(?!\w)", "bed_linen")),
    "bed sheets": _rules((r"(?<!\w)(?:sheets?|valances?)(?!\w)", "bed_linen")),
    "towels": _TOWELS,
    "bath towels & washcloths": _TOWELS,
    "bath towels & flannels": _TOWELS,
    "beach towels": _TOWELS,
}
_SHELVES_OF_JEWELS = frozenset(
    {"charms & pendants", "necklaces", "earrings", "bracelets", "rings", "jewellery sets", "jewelry sets", "jewelry", "watches", "clothing accessories"}
)
_CLOTHES_SHELVES = frozenset(
    {
        "clothing", "shirts & tops", "activewear", "shorts", "pants", "trousers & jeans", "trousers", "outerwear", "vests", "gilets", "coats & jackets",
        "loungewear", "pyjamas", "nightwear & loungewear", "swimwear", "bodysuits & unitards", "sweatshirts", "hoodies", "jeans", "skirts",
        "apparel & accessories",
    }
)


# What stands there and is read as an accessory of another thing is asked about again.
_SHELVES_WITH_NO_ACCESSORIES = _CLOTHES_SHELVES | {
    "vehicle carpet & upholstery cleaners", "bed & bed frame accessories", "chair & sofa cushions", "throw pillows", "window blinds & shades", "curtains & drapes", "rugs", "mirrors",
    "mattress protectors", "mattress pads", "blankets", "pillows", "quilts & comforters", "quilts & duvets", "duvet covers", "bed sheets", "towels",
    "bath towels & washcloths", "bath towels & flannels", "beach towels",
}


def _shelf_of(category: str) -> str:
    return " ".join(str(category or "").split(" || ")[0].split(">")[-1].lower().split())


# Several things sold as one, whose title names each of them: "Matching Top & Shorts Set", "Necklace & Ring Set".
_SOLD_TOGETHER_RE = re.compile(r"(?<!\w)(?:set|sets|bundle)(?!\w)", flags=re.IGNORECASE)


def kind_of_a_set(category: str, title: str) -> str | None:
    """What a set on Google's shelves of sets is, whatever single piece its title names: outfits and jewellery."""
    shelf = _shelf_of(category)
    if shelf not in {"outfit sets", "jewellery sets", "jewelry sets"} or not _SOLD_TOGETHER_RE.search(str(title or "")):
        return None
    if shelf != "outfit sets":
        return "jewellery_set"
    return "tracksuit" if _TRACKSUIT_RE.search(title) else "co_ord"


@lru_cache(maxsize=65536)
def second_kind(product_type: str, category: str, title: str, *, an_accessory: bool = False) -> str | None:
    """The kind that a title's own noun and the shelf of Google's it stands on both say, or None. A product read as an
    accessory is asked about on the shelves of clothes alone, which hold none: a "Shirt & Tie" there is a slogan."""
    shelf = _shelf_of(category)
    text = " ".join(str(title or "").split())
    an_accessory = an_accessory and shelf not in _SHELVES_WITH_NO_ACCESSORIES
    if _TYPED_STRING_LIGHTS_RE.search(str(product_type or "")) and _STRING_LIGHTS_RE.search(text):
        return "string_lights"
    if not shelf or an_accessory:
        return None
    if shelf in _CLOTHES_SHELVES or shelf == "hats" and not any(words.search(text) for words, _kind in _ON_THE_SHELF["hats"]):
        # Shops file their hoodies among hats too.
        typed = next((kind for words, kind in _TYPED_BY_GARMENT if words.search(" ".join(str(product_type or "").split()))), None)
        if typed is not None:
            # "Water Polo - Drowning Horses Since 1874 male t-shirt.": the end of the whole title may say another garment.
            return next((kind for words, kind in _TYPED_BY_GARMENT if words.search(text.rstrip(" ."))), typed)
        name = name_of(text)
        read = None if _A_SLOGAN_RE.search(name) else next((kind for words, kind in _CLOTHES if words.search(name)), None)
        return read or _garment_of(text)
    if shelf in _SHELVES_OF_LIGHTS or shelf == "light ropes & strings":
        if _CEILING_FAN_RE.search(text):
            return "ceiling_fan"
        if _STRING_LIGHTS_RE.search(text) and (shelf in {"light ropes & strings", "lighting"}):
            return "string_lights"
        said = _A_LIGHT_RE.search(text)
        return "lamp" if said and not _OF_A_LIGHT_RE.search(text[: said.end() + 12]) else None
    if shelf in _SHELVES_OF_JEWELS and _OF_A_JEWEL_RE.search(text):
        return None
    return next((kind for words, kind in _ON_THE_SHELF.get(shelf, ()) if words.search(text)), None)


# --- A search -------------------------------------------------------------------------------------------------------------

_OF_A_TOP = (
    "black|white|grey|gray|red|blue|green|yellow|orange|pink|purple|brown|beige|cream|navy|teal|ivory|khaki|olive|burgundy|lilac|mint|coral|gold|silver|"
    "nude|neon|womens|women's|ladies|mens|men's|girls|boys|kids|maternity|plus size|petite|lace|satin|silk|cotton|linen|mesh|crochet|sequin|velvet|"
    "charcoal|mustard|rust|tan|camel|sage|plum|emerald|turquoise|maroon|mauve|peach|aqua|lavender|fuchsia|chocolate|mocha|blush|taupe|ecru|wool|cashmere|"
    "jersey|fleece|leopard|zebra|tartan|gingham|paisley|checked|embroidered|beaded|embellished|fluffy|plain|basic|pretty|cute|nice|holiday|beach|"
    "chiffon|ribbed|denim|leather|halter|halterneck|bardot|corset|wrap|peplum|cami|strappy|asymmetric|backless|sheer|see through|off (?:the )?shoulder|one shoulder|"
    "tie (?:front|neck|waist|back|side|dyed?)|knot(?:ted)? front|cable knit(?:ted)?|knitted|knit|smock(?:ed)?|"
    "cold shoulder|long sleeved?|short sleeved?|sleeveless|cropped|oversized|fitted|loose|summer|winter|autumn|spring|party|evening|festival|christmas|"
    "halloween|sparkly|glitter|floral|striped|stripe|leopard print|animal print|polka dot|frill|ruffle|puff sleeve|button up|smart|casual|dressy|"
    "(?:v|square|high|roll|boat|cowl|scoop|crew|round|plunge|funnel|turtle) ?neck|running|cycling|swim|ski|yoga|sports?|training|workout|pilates|dance"
)
# What people put before "light" and "lights" when they mean a lamp of any sort: a colour, a material, a look, a size, a room.
_OF_A_LAMP = (
    "black|white|grey|gray|gold|golden|silver|brass|bronze|copper|chrome|nickel|pewter|cream|beige|brown|pink|green|navy|antique|aged|brushed|polished|"
    "satin|matt|matte|smoked|glass|crystal|rattan|wicker|bamboo|wood|wooden|oak|metal|steel|marble|alabaster|concrete|ceramic|fabric|linen|"
    "velvet|woven|seagrass|modern|contemporary|industrial|vintage|retro|rustic|farmhouse|coastal|nautical|art deco|scandi|scandinavian|boho|tiffany|"
    "moroccan|traditional|classic|luxury|designer|statement|unusual|quirky|decorative|dimmable|large|big|small|mini|home|house|"
    "kids|childrens|children's|nursery|boys|girls|stair|stairs|stairwell|staircase|loft|conservatory|lounge|office"
)
# What is said of a lamp that hangs and of no necklace's pendant, and what may stand beside it.
_OF_A_LAMP_THAT_HANGS = (
    "rattan|wicker|bamboo|rope|jute|woven|handwoven|seagrass|wood|wooden|walnut|oak|paper|fabric|linen|concrete|marble|plaster|ceramic|metal|iron|brass|"
    "copper|chrome|nickel|glass|smoked|opal|ribbed|fluted|globe|dome|cone|cluster|led|dimmable|industrial|modern|minimalist|contemporary|traditional|"
    "retro|scandi|scandinavian|nordic|boho|farmhouse|coastal|rustic|tiffany|art deco|large|big|ceiling|hanging|kitchen|island|breakfast bar|bar|dining|"
    "room|table|living|bedroom|bathroom|hallway|hall|stairwell|office|outdoor|porch|cage|spider|multi"
)
_BESIDE_IT = "black|white|grey|gray|gold|silver|bronze|cream|beige|brown|pink|green|blue|navy|red|yellow|orange|matt|matte|antique|aged|brushed|satin|polished|clear|amber|small|mini|and"
# What stands before "console" when a table is meant and no machine for games.
_OF_A_CONSOLE_TABLE = (
    "hallway|entryway|entrance|narrow|slimline|solid|oak|wood|wooden|walnut|pine|mango|reclaimed|marble|glass|mirrored|rattan|brass|chrome|rustic|"
    "farmhouse|industrial|half moon|demi ?lune|sofa|living room|(?:\\d|one|two|three|four) drawers?"
)
# Where a camera watches, and how, when it takes no pictures of a holiday.
_OF_A_CAMERA_THAT_WATCHES = (
    "outdoor|outside|indoor|wi ?fi|wireless|home|house|garden|driveway|shed|garage|smart|pet|dog|cat|nanny|spy|hidden|battery|solar|night vision|ptz|"
    "dome|bullet|cloud|floodlight|ring"
)
# What people wear, or wear on them, and so give: "watch for him", "slippers for dad" and "necklace for girlfriend" are for men and for women,
# where a "mug for dad" is one that says so.
_GIVEN_TO_WEAR = (
    r"perfumes?|aftershaves?|fragrances?|colognes?|watch(?:es)?|necklaces?|bracelets?|earrings|rings?|jewellery|pendants?|jumpers?|sweaters?|cardigans?|"
    r"hoodies?|sweatshirts?|t[- ]?shirts?|shirts?|polos?|coats?|jackets?|gilets?|fleeces?|scar(?:f|ves)|hats?|beanies?|caps?|gloves|socks|slippers|"
    r"dressing gowns?|robes?|pyjamas|pjs|trainers|shoes|boots|sandals|wellies|wallets?|purses?|handbags?|bags?|belts?|sunglasses|trousers|jeans|shorts|"
    r"leggings|dress(?:es)?|skirts?|tops?|joggers|tracksuits?|clothes|clothing|golf \w+"
)
_FOR_WHOM = _rules(
    (rf"(?<!\w)((?:{_GIVEN_TO_WEAR})(?: \w+){{0,3}}?) for (?:my |a |the )?(?:him|dads?|father|husband|boyfriend|grandad|granddad|grandpa|uncle)(?!\w)", r"\1 for men"),
    (rf"(?<!\w)((?:{_GIVEN_TO_WEAR})(?: \w+){{0,3}}?) for (?:my |a |the )?(?:her|mums?|mother|wife|girlfriend|nana?|gran|grandma|auntie)(?!\w)", r"\1 for women"),
)
_SEARCH_SAYS = _FOR_WHOM + _rules(
    # What people call big the shops call large. "Big Max", "Big Bertha" and a "Big Green Egg" are names, and stand before none of these.
    (r"\Abig ((?:\w+ )*(?:sofas?|rugs?|mirrors?|lamps?|lights?|clocks?|pots?|planters?|vases?|cushions?|umbrellas?|parasols?|chandeliers?|bowls?|"
     r"baskets?|candles?|lanterns?|armchairs?|tables?))\Z", r"large \1"),
    (r"(?<!\w)z[- ]?bed(s?)(?!\w)", r"folding bed\1"),
    # No pillow of a bed; as a name of the kind it took "decorative" from every other search ("decorative fans" found none; look 238).
    (r"(?<!\w)decorative pillow(s?)(?!\w)", r"throw pillow\1"),
    # A cover with its pillowcases: "duvet set king size" had listed the duvets.
    (r"(?<!\w)duvet (sets?)(?!\w)(?!.*\d ?tog(?!\w))", r"duvet cover \1"),
    # A baby's comforter is a small soft toy to hold; a comforter alone is an American's duvet.
    (r"\A(?:baby|newborn|infant) comforters?(?: toys?)?\Z|\Acomforters? for (?:a |my )?(?:baby|babies|newborns?)\Z", "baby comforter"),
    # "Skiing gloves" listed gloves for the gym: no shop here sells ski gloves.
    (r"(?<!\w)skiing (?=(?:gloves?|mitts|mittens|jackets?|coats?|trousers|pants|salopettes|boots?|helmets?|goggles|socks|suits?)(?!\w))", "ski "),
    # A lamp is a "light" to most: "table light" listed tables of light oak.
    (r"(?<!\w)(table|floor|standing|bedside table) light(s?)(?!\w)(?! (?:oak|wood|grey|gray|brown|blue|green|pink))", r"\1 lamp\2"),
    (rf"\A((?:(?:{_OF_A_LAMP}) (?:and )?)+)light(s?)\Z", r"\1lamp\2"),
    (r"(?<![\w/])(?:1/4|\u00bc)[ -]?zip(?!\w)", "quarter zip"),
    (r"(?<![\w/])(?:1/2|\u00bd)[ -]?zip(?!\w)", "half zip"),
    (r"(?<!\w)nike blazers?( (?:mid|low|high|jumbo)(?: ?77)?)?(?! (?:trainer|shoe|sneaker))(?!\w)", lambda found: f"nike blazer{found.group(1) or ''} trainers"),
    # A lamp named by half: "led ceiling" had shown 11 of 484, "led table" two tables beside 55 lamps (look 190, 30 December 2026).
    (r"\A(led|rechargeable|dimmable|solar) (ceiling|wall|outdoor|garden|hallway)\Z", r"\1 \2 light"),
    (r"\A(led|rechargeable|dimmable|touch) (table|floor|bedside)\Z", r"\1 \2 lamp"),
    (r"\Aunder ?(?:cabinet|cupboard)\Z", "under cabinet light"),
    # A phone, a tablet or a pair of earphones by its model alone, as "iphone 16" is one: "galaxy a56" and "samsung a16" had found nothing with
    # others of their line in stock (look 191, 30 December 2026). A "samsung s90" is a television.
    (r"\A(?:samsung galaxy|samsung|galaxy) (s[12]\d|a[0-7]\d|m[0-5]\d|z ?(?:flip|fold) ?\d?)((?: (?:ultra|plus|fe|edge|5g|4g))*)\Z", r"samsung galaxy \1\2 smartphone"),
    (r"\A(?:samsung galaxy|samsung|galaxy) tab( [as]\d{1,2})?((?: (?:ultra|plus|fe|lite))*)\Z", lambda found: f"samsung galaxy tab{found.group(1) or ''}{found.group(2)} tablet"),
    (r"\A(?:samsung galaxy|samsung|galaxy) buds((?: (?:\d|pro|plus|fe|live))*)\Z", r"samsung galaxy buds\1 headphones"),
    (r"\A(?:google )?pixel (\d{1,2}a?)((?: (?:pro|xl|fold))*)\Z", r"google pixel \1\2 smartphone"),
    (r"\A(?:xiaomi )?redmi( note)? (\d{1,2}[a-z]?)((?: (?:pro|plus|5g))*)\Z", lambda found: f"redmi{found.group(1) or ''} {found.group(2)}{found.group(3)} smartphone"),
    # His name alone is the games': "super mario" had shown a pair of trainers first.
    (r"\Asuper mario( bros)?\Z", r"super mario\1 game"),
    (r"\A((?:garden|patio|outdoor|large) )*sun ?shades?\Z", "garden parasol"),
    (r"(?<!\w)co-?ords?(?: sets?)?(?!\w)|(?<!\w)co ords?(?: sets?)?(?!\w)", "co ord set"),
    # Pills, not the tablets of a desk.
    (r"(?<!\w)(vitamin \w+|vitamins?|multivitamins?|magnesium|zinc|iron|calcium|collagen|electrolyte|turmeric|glucosamine|ginseng|garlic|"
     r"cod liver oil|herbal|effervescent|biotin|folic acid|melatonin|ashwagandha|probiotics?|creatine|slimming|sea moss) tablets?(?!\w)",
     r"\1 supplement tablets"),
    # The computer that comes after says what sort of thing it is, not that a desktop is meant.
    (r"(?<!\w)(?:laptop|notebook) (?:laptops?|computers?|pcs?)(?!\w)", "laptop"),
    (r"(?<!\w)tablet (?:computers?|pcs?)(?!\w)", "tablet"),
    # A hundred pieces of anything are a puzzle's; the jigsaw alone is a tool's name too.
    (r"(?<!\w)(\d{2,5} (?:piece|pc|pcs)) jigsaws?(?! puzzles?)(?!\w)", r"\1 jigsaw puzzle"),
    (r"(?<!\w)ping pong(?= tables?(?!\w))", "table tennis"),
    (r"(?<!\w)concrete mixer(s?)(?!\w)", r"cement mixer\1"),
    # Records; dumbbells, floors and Funko's figures say what is made of it.
    (r"\Avinyls?\Z", "vinyl records"),
    (r"(?<!\w)love ?seats?(?!\w)", "2 seater sofa"),
    (r"(?<!\w)electric fires?(?!\w)", "electric fireplace"),
    (r"(?<!\w)hall (tables?|consoles?)(?!\w)", r"hallway \1"),
    # A "biker jacket" is a cut of jacket; boots, gloves and trousers of bikers are for the motorcycle.
    (r"(?<!\w)bikers? (boots?|gloves?|trousers|pants|jeans|suits?|helmets?)(?!\w)", r"motorcycle \1"),
    (r"(?<!\w)(football|rugby) tops?(?!\w)", r"\1 shirt"),
    # A top is worn, where nothing before it is another thing's ("table top", "work top", "roof top tent").
    (rf"\A((?:(?:{_OF_A_TOP}) )*)top\Z", r"\1tops"),
    (r"(?<!\w)swim(?:ming)? trunks(?!\w)", "swim shorts"),
    # The plate alone is eaten from; a hot plate, a number plate and a weight's plate are other things.
    (r"\Aplate\Z", "plates"),
    # "Gold studs", "diamond studs": a jewel's words before them, or nothing. A football boot's have others.
    (r"\A((?:(?:mens|womens|ladies|kids|baby|small|tiny|round|square|star|heart|flower|gold|silver|platinum|titanium|diamond|pearl|sapphire|"
     r"ruby|emerald|opal|crystal|moissanite|turquoise|amethyst|topaz|white|yellow|rose|black|blue|green|pink|red|sterling|real|solid|cz|\d+ct|"
     r"\d+k|\d+) )*)studs\Z", r"\1stud earrings"),
    (r"(?<!\w)edt(?!\w)", "eau de toilette"),
    (r"(?<!\w)edp(?!\w)", "eau de parfum"),
    # Every golf watch is one, so that few titles say it; "GPS" alone is a smartwatch's.
    (r"(?<!\w)(?:golf gps|gps golf) (watch(?:es)?)(?!\w)", r"golf \1"),
    (r"(?<!\w)fleece vest(s?)(?!\w)", r"fleece gilet\1"),
    # The game is played with miniatures, and few titles of the 84 a shop here sells are the game's name.
    (r"\A(?:dungeons (?:&|and) dragons|dnd|d ?& ?d)(?: (?:toys?|figures?|minis?|miniatures?|stuff|gifts?))?\Z", "tabletop miniatures"),
    (r"\Alego (?:video ?)?games?\Z", "lego video games"),
    (r"\Aair ?con(?:ditioning)?(?: units?)?\Z", "air conditioner"),
    # What joins a computer to the wireless network, by any of its names: "wifi adapter" found one of fifteen, the rest calling
    # themselves "WLAN 600 Mbit/s", "Wireless Dual Band USB" or a network card.
    (r"(?<!\w)(?:usb |pc |pcie |laptop |desktop )?(?:wi-?fi|wireless)(?: (?:usb|network|internet|pc|pcie|lan))* (?:adapt[eo]rs?|dongles?|cards?|receivers?)(?!\w)"
     r"(?! (?:headset|headphones?|keyboard|mouse|charg\w*|hdmi|display|carplay|android))", "wifi network card"),
    # The machines as people type them, and their controllers: Microsoft's own plays on an Xbox One and on a Series X or S.
    (r"(?<!\w)ps ([345])(?!\w)", r"ps\1"),
    (r"(?<!\w)(?<!\d )x box(?! (?:files?|frames?))(?!\w)", "xbox"),
    (r"(?<!\w)(xbox(?: one| series [xs])?|ps[345]|play ?station(?: [345])?|control|game) pads?(?!\w)|(?<!\w)joy ?pads?(?!\w)",
     lambda found: f"{'' if found.group(1) in (None, 'control', 'game') else found.group(1) + ' '}controller"),
    (r"(?<!\w)xbox (?:one(?: [xs])?|series [xs](?:[ /|&]+(?:and |or )?[xs])?) (?=(?:(?:wireless|wired|elite) )?controllers?(?!\w))", "xbox "),
    # One word for two things. Every pair of words side by side in the titles, and some 340 phrases, typed as searches (looks 183 and 184, 30
    # December 2026): "rattan pendant" listed necklaces, "hallway console" and "oak console" machines for games, "double ottoman" footstools,
    # "driving iron" steam irons, "sds" and "sds plus" hard drives, "120mm fan" and "noctua fan" ceiling fans, "pc cooling" nothing.
    (rf"\A(?=(?:\w+ )*?(?:{_OF_A_LAMP_THAT_HANGS}) (?:\w+ )*pendants?\Z)((?:(?:{_OF_A_LAMP_THAT_HANGS}|{_BESIDE_IT}|\d) )+)pendant(s?)\Z", r"\1pendant light\2"),
    (rf"(?<!\w)((?:(?:{_OF_A_CONSOLE_TABLE}) )+)console(s?)(?! tables?)(?!\w)", r"\1console table\2"),
    (r"\Aconsoles? with (drawers?|shel(?:f|ves)|storage)\Z", r"console table with \1"),
    (r"(?<!\w)((?:small |super )?(?:single|double|king|queen)(?: size)?|kingsize|[3-6] ?ft(?: ?6(?:in)?)?|(?:end|side|gas|front)[- ]lift(?:[- ]up)?) ottomans?(?! (?:bed|beds|divan|storage bed|stool|footstool|bench|pouffe))(?!\w)",
     r"\1 ottoman bed"),
    (r"(?<!\w)ottomans? ((?:small |super )?(?:single|double|king|queen)(?: size)?|kingsize)(?! (?:bed|beds|divan))(?!\w)", r"\1 ottoman bed"),
    (r"(?<!\w)(?<!golf )(utility|driving|hot metal|cavity back|muscle back|(?:game improvement|blades?|players)(?= irons| iron\Z)|forged(?= irons)) irons?(?!\w)", r"golf \1 irons"),
    (r"(?<!\w)(sds(?: (?:plus|max))?) bits?(?!\w)", r"\1 drill bits"),
    (r"\Asds(?: (plus|max))?(?: (?:tools?|hammers?))?\Z", lambda found: f"sds {found.group(1) + ' ' if found.group(1) else ''}hammer drill"),
    (r"(?<!\w)((?:spiral |straight )?(?:flute|point)|hand|machine|metric|plug|bottoming|unc|unf|bsp|bsw|hss) taps?(?! (?:and|set|washers?|water))(?!\w)", r"\1 thread tap"),
    # A computer's fans and coolers, by where they go, what they do or who makes them.
    (r"(?<!\w)(?:computer|pc|cpu|gpu|processor) cooling(?: (?:fans?|systems?|kits?))?(?!\w)", "computer cooling system"),
    (r"(?<!\w)(?:(?:cpu|processor|pc|computer|aio|all in one|liquid|water) )+(?:water |liquid )?coolers?(?!\w)",
     lambda found: "cpu cooler" if not re.search(r"aio|all in one|liquid|water", found.group(0)) else found.group(0) if found.group(0).startswith("water") else "liquid cooler"),
    (r"(?<!\w)(?:cpu|processor) fans?(?!\w)", "cpu cooler"),
    (r"(?<!\w)computer fans?(?!\w)", "case fan"),
    (r"(?<!\w)(?<!case )((?:(?:noctua|corsair|arctic|be quiet|lian li|phanteks|nzxt|thermaltake|pwm|a ?rgb|rgb|(?:80|92|120|140|200) ?mm) )+)fans?(?!\w)", r"\1case fan"),
    # A camera that watches a door is no photographer's.
    (r"(?<!\w)(?:doorbell cam(?:era)?s?|cam(?:era)?s? door ?bells?|door cam(?:era)?s?)(?!\w)", "video doorbell"),
    (rf"(?<!\w)((?:(?:{_OF_A_CAMERA_THAT_WATCHES}) )+)cam(?:era)?s?(?! (?:bags?|straps?|cases?|lens|lenses|tripods?))(?!\w)", r"\1security camera"),
    # Out of doors, wherever it hangs there.
    (r"(?<!\w)(?:garden|driveway|shed|garage|outside) security camera(s?)(?!\w)", r"outdoor security camera\1"),
    (r"(?<!\w)dash ?cameras?(?!\w)", "dash cam"),
    # What the thing has or does, no second thing.
    (r"(?<!\w)(?:camera (drones?)|fan (?:assisted )?(ovens?))(?!\w)", lambda found: found.group(1) or found.group(2)),
    (r"(?<!\w)((?:ultra )?short|long|standard) throw\Z", r"\1 throw projector"),
    (r"(?<!\w)mobile workstations?(?! laptop)(?!\w)", "mobile workstation laptop"),
    (r"(?<!\w)(?:weights? )?(?:training|workout|exercise|fitness) bench(es)?(?!\w)", r"weight bench\1"),
    (r"(?<!\w)(adjustable|foldable|incline|flat) bench(es)?(?!\w)", r"\1 weight bench\2"),
    (r"(?<!\w)(?<!table )tennis table(s?)(?!\w)", r"table tennis table\1"),
    (r"(?<!\w)ear ring(s?)(?!\w)", r"earring\1"),
    # A shirt for a suit, no dress; a band's shirt; a light with a battery in it, or with a sensor; a flask; a treadmill to walk on.
    (r"(?<!\w)dress shirt(s?)(?!\w)", r"formal shirt\1"),
    (r"(?<!\w)(?:rock |metal |music )?band (?=(?:t ?shirts?|tees?|hoodies?|sweatshirts?|merch)(?!\w))", ""),
    (r"(?<!\w)battery (?:powered |operated )?(?:lights?|lamps?|lanterns?)(?!\w)", "battery lamp"),
    (r"(?<!\w)(?:(?:motion|movement|pir) )?sensor ((?:(?:outdoor|outside|security|wall|ceiling|indoor|led|solar) )*)(?:lights?|lamps?|lighting)(?!\w)", r"sensor \1lamp"),
    (r"(?<!\w)thermos(?:es)?(?: flasks?)?(?!\w)", "vacuum flask"),
    (r"(?<!\w)walking pads?(?!\w)", "treadmill"),
    (r"(?<!\w)egg cooker(s?)(?!\w)", r"egg boiler\1"),
    (r"(?<!\w)(?:veg|onion|salad|nut|garlic|kitchen) choppers?(?!\w)", "food chopper"),
    # Few titles are of pedals alone; most come with their wheel.
    (r"(?<!\w)(?:gaming|driving|(?:sim )?racing|sim) pedals?(?!\w)", "racing wheel and pedals"),
)


# Makers by the short names people type, which no title carries: "ysl perfume" listed 2,453 perfumes and "one million" none (the live
# site, 28 December 2026). A search is read so before anything else is made of it (`resolve_live_search`).
_MAKERS = _rules(
    (r"(?<!\w)ysl(?!\w)", "yves saint laurent"),
    (r"(?<!\w)jpg(?= (?:le|la|scandal|classique|divine|perfume|aftershave|for)(?!\w)|\s*\Z)", "jean paul gaultier"),
    # "Le Male" alone was read as what is for men.
    (r"(?<!\w)(?<!gaultier )le male(?!\w)", "jean paul gaultier le male"),
    (r"(?<!\w)d ?(?:&|and) ?g(?= (?:perfume|aftershave|light|the one|k|devotion|intenso|q|pour|for|sunglasses|watch|bag|belt)(?!\w)|\s*\Z)", "dolce gabbana"),
    (r"(?<!\w)ck(?= (?:perfume|aftershave|watch|bag|jeans|boxers|underwear|t ?shirt|eternity|euphoria|obsession)(?!\w))", "calvin klein"),
    (r"(?<!\w)tnf(?!\w)", "the north face"),
    (r"(?<!\w)wd(?= (?:red|blue|black|purple|gold|green|elements|easystore|passport|hard|external|internal|portable|ssd|hdd|nas|\d+ ?[tg]b)(?!\w)|\s*\Z)", "western digital"),
    # The bottle says "1 Million"; a "1" alone is dropped from a search, and Lady Million is another perfume.
    (r"\A((?:paco )?(?:rabanne )?)(?:1|one) million\s*\Z", r"\g<1>1 million perfume"),
    (r"(?<!\w)one million(?!\w)", "1 million"),
    # Perfumes people know by name: where the shops have none of them, perfumes with the note, and no pair of vintage earrings of the maker's.
    (r"\A((?:bleu de|coco) (?:chanel|mademoiselle)|chanel (?:no\.? ?5|chance)|miss dior|dior sauvage)\Z", r"\1 perfume"),
    # Shoes by the names people call them, where a title gives the maker's model once and in the singular: "gazelles" had found gazebos,
    # "jordans", "air force ones" and "uggs" nothing (30 December 2026).
    (r"(?<!\w)(?:adidas )?gazelles(?!\w)", "adidas gazelle"),
    (r"(?<!\w)(?:adidas )?sambas(?!\w)", "adidas samba"),
    (r"(?<!\w)(?:adidas )?spezials(?!\w)", "adidas spezial"),
    (r"(?<!\w)(?:adidas )?stan smiths?(?!\w)", "adidas stan smith"),
    (r"(?<!\w)(?:nike )?air ?max(?!\w)", "nike air max"),
    (r"(?<!\w)(?:nike air ?force(?: ?(?:1s?|ones?))?|air ?force ?(?:1s?|ones?)|(?:nike )?af ?1s?)(?!\w)", "nike air force 1"),
    (r"(?<!\w)(?:nike )?(?:air )?jordans(?!\w)", "nike air jordan"),
    (r"(?<!\w)(?:nike )?(?:air )?jordan ?(\d{1,2})s?(?!\w)", r"nike air jordan \1"),
    (r"(?<!\w)(?:nike )?panda dunks?(?: lows?)?(?!\w)", "black white nike dunk low"),
    (r"(?<!\w)(?:nike )?dunks(?!\w)", "nike dunk"),
    (r"(?<!\w)(?:converse )?chuck taylors?(?: all stars?)?(?!\w)|(?<!\w)converse (?:all stars?|chucks)(?!\w)|\Achucks\Z", "converse chuck"),
    (r"(?<!\w)uggs(?!\w)", "ugg"),
    (r"(?<!\w)(?:doc|dr|doctor)\.? mart[ei]n'?s?(?!\w)|\A(?:docs|dms)\Z", "dr martens"),
    (r"(?<!\w)(nike|new balance|hoka|salomon)(?:s|'s)(?!\w)(?! (?:trainers|shoes|running|boots|sandals))", r"\1 trainers"),
    (r"(?<!\w)birkenstocks(?!\w)", "birkenstock"),
    (r"(?<!\w)timberlands(?! boots?)(?!\w)", "timberland boots"),
)


def makers_in_full(query: str) -> str:
    """A search with the makers' short names written out: "ysl libre" as "yves saint laurent libre"."""
    for words, said in _MAKERS:
        query = words.sub(said, query)
    return query


def for_men_or_for_women(query: str) -> str:
    """"Jewellery for my wife" as "jewellery for women"; what is not worn as it is ("mug for dad")."""
    for words, said in _FOR_WHOM:
        query = words.sub(said, query)
    return query


def search_in_everyday_words(query: str) -> str:
    """A search with its fractions and joined words written as the vocabulary names them."""
    query = makers_in_full(query)
    for words, said in _SEARCH_SAYS:
        query = words.sub(said, query)
    return query
