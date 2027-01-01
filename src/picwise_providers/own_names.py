"""What a title says of a thing by a narrower name than a search does (30 December 2026).

An oak table is a wooden one, a velvet sofa a fabric one, a navy jumper a blue one, a charcoal sofa a dark grey one. "Wooden table" had
found the 26 tables whose title says "wooden" and none of the 402 of oak, walnut or "solid wood"; "fabric sofa" none of the 146 of velvet,
linen or bouclé; "blue trousers" none of the 138 navy ones (look 166, the server's catalogue).

Only where the narrower name can say nothing else: of what stands in a house or is worn, never of a tool ("charcoal" grills, "graphite"
shafts, "steel" drill bits). What only looks so is not made of it ("oak effect"), and a search that names a tone asks for that tone:
"light blue" is no navy.
"""
from __future__ import annotations

OF_THE_HOUSE = frozenset(
    """
    sofa sofa_bed chair chaise_longue office_chair nursing_chair kneeling_chair high_chair bed cot headboard mid_sleeper high_sleeper table game_table desk
    bedside_table wardrobe sideboard chest_of_drawers stool step_stool footstool bench shelving wall_shelf bookcase display_cabinet
    storage_cabinet filing_cabinet bathroom_cabinet tv_stand bedroom_set blanket_box shoe_storage coat_stand coat_hook room_divider mirror
    photo_frame lamp lampshade ceiling_fan candle_holder curtain_rail garden_furniture garden_shed pergola garden_arch gazebo trellis fence
    flower_pot drinks_trolley kitchen_island bean_bag radiator_cover hanger jewellery_box laundry_basket underbed_storage serving_tray door
    clothes_airer playhouse dolls_house garden_swing wall_clock
    """.split()
)
_CLOTHS_OF_THE_HOUSE = frozenset("curtains cushion rug blanket bedspread bed_linen bedding towels sofa_cover pillowcase".split())
CARRIED = frozenset("bag handbag backpack waist_bag wallet belt suitcase makeup_bag laptop_bag watch_strap".split())

_WOODS = "oak|walnut|pine|beech|birch|teak|mahogany|acacia|rubberwood|sheesham|hardwood|plywood"
# What only looks so ("Oak Effect", "Walnut Finish", "Wood-Look"), or only its legs are ("Glass Table with Oak Legs").
_LOOKS_SO = r"(?![\s-]+(?:effect|look|style|finish|print|printed|grain|stain|colou?r|green|(?:wood(?:en)?[\s-]+)?(?:legs?|feet|handles?|trim|slats?))(?!\w))"
_LOOKS_SO_OF_A_METAL = r"(?![\s-]+(?:effect|look|style|print|printed|colou?r|gr[ea]y|blue|legs?|feet|handles?|runners?|trim|studs?|studded)(?!\w))"

# The same after the search's own word in a title: a "Wood Effect Sideboard" is not of wood, a "Velvet Dining Chair - Metal Legs" no metal chair.
_ONLY_PART_OF_IT = r"(?:wood(?:en)?[\s-]+)?(?:legs?|feet|handles?|runners?|trim|slats?)"
NOT_OF_IT = {
    **{word: (rf"effect|look|style|print|grain|{_ONLY_PART_OF_IT}", OF_THE_HOUSE) for word in ("wood", "wooden", "metal")},
    **{word: (_ONLY_PART_OF_IT, OF_THE_HOUSE) for word in ("oak", "walnut", "pine", "beech", "steel", "brass", "chrome")},
}

_ITS_PARTS = frozenset("leg legs legged foot feet handle handles trim slats".split())

# By the word of a search, what a title may say in its place, for furniture and lamps.
_MADE_OF = {
    "wooden": rf"(?:wood|timber|{_WOODS}){_LOOKS_SO}",
    "wood": rf"(?:wooden|timber|{_WOODS}){_LOOKS_SO}",
    "fabric": r"(?:velvet|linen|boucle|bouclé|chenille|corduroy|tweed|cotton|wool)",
    "metal": rf"(?:steel|iron|aluminium|aluminum|brass|chrome|copper){_LOOKS_SO_OF_A_METAL}",
}
# The shades that are a colour under their own name.
_SHADES = {
    "blue": "navy|cobalt",
    "grey": "charcoal|anthracite",
    "gray": "charcoal|anthracite",
    "red": "burgundy|maroon",
    "green": r"olive(?![\s-]+(?:wood|ash|oil)(?!\w))",
    "brown": "chocolate|tan|mocha",
    "purple": "lilac|mauve",
    "yellow": "mustard",
    "pink": "blush|fuchsia",
}
_DARK = {
    "blue": "navy",
    "grey": "charcoal|anthracite",
    "gray": "charcoal|anthracite",
    "red": "burgundy|maroon",
    "brown": "chocolate",
}
_LIGHT = {
    "blue": r"(?:light|pale|sky|baby|powder|ice)[\s-]*blue",
    "pink": r"(?:light|pale|baby|powder)[\s-]*pink|blush",
    "grey": r"(?:light|pale)[\s-]*gr[ea]y",
    "gray": r"(?:light|pale)[\s-]*gr[ea]y",
}
# With one of these a search names the tone it wants.
_TONES = frozenset("light pale sky baby royal bright powder ice pastel electric hot neon cobalt duck egg teal midnight steel rose dusky dusty".split())


# Leather that is none, whatever stands beside the word: "Faux Leather", "Leather Look", "leather-effect".
NO_LEATHER = r"(?:faux|pu|pvc|vegan|imitation|synthetic|artificial|bonded|fake|eco)[\s-]+(?:suede[\s-]+|nubuck[\s-]+)?leather|leather[\s-]*(?:effect|look|style|like|aire|ette)|leather[\s-]+vegan"
OF_LEATHER = rf"\A(?!.*(?<!\w)(?:{NO_LEATHER})(?!\w)).*(?<!\w)leather(?!\w)"


def _of_a_colour(kind: str, worn: frozenset[str]) -> bool:
    return kind in worn or kind in OF_THE_HOUSE or kind in _CLOTHS_OF_THE_HOUSE or kind in CARRIED


def own_names(word: str, kind: str, search: tuple[str, ...], worn: frozenset[str]) -> str:
    """The narrower names a title of `kind` may say for `word`, as a pattern, or "" ("oak" for "wooden"). `search`: all its words."""
    if kind in OF_THE_HOUSE and word in _MADE_OF:
        names = _MADE_OF[word]
        # "Dining chair with wooden legs" asks for the legs.
        return names if _ITS_PARTS.isdisjoint(search) else names.replace(_LOOKS_SO, "").replace(_LOOKS_SO_OF_A_METAL, "")
    if word in _SHADES and _of_a_colour(kind, worn) and _TONES.isdisjoint(search) and "dark" not in search:
        return rf"(?:{_SHADES[word]})"
    return ""


def own_names_of_two(first: str, second: str, kind: str, worn: frozenset[str]) -> str:
    """The same for two words read side by side: "navy" for "dark blue", "solid oak" for "solid wood"."""
    if (first, second) == ("solid", "wood") and kind in OF_THE_HOUSE:
        return rf"solid[\s-]+(?:{_WOODS}){_LOOKS_SO}"
    if not _of_a_colour(kind, worn):
        return ""
    return {"dark": _DARK, "light": _LIGHT, "pale": _LIGHT}.get(first, {}).get(second, "")


# The tones read side by side with their colour, and apart where no product of the kind says them together.
TONES_OF_A_COLOUR = frozenset(
    {(tone, colour) for tone, colours in (("dark", _DARK), ("light", _LIGHT), ("pale", _LIGHT)) for colour in colours}
    | {("dark", "green"), ("light", "green"), ("light", "brown")}
)
