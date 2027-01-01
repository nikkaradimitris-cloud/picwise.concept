"""What a search of one general word means: "furniture", "clothes", "living room" (26 December 2026).

They are what a visitor types first, and the shops' titles do not say them: on the live site "clothes" showed lamps (a
shop's shelf named "clothes & lamps"), "sports" a Seiko 5 Sports watch, "bedding" and "mens clothes" nothing, and
"furniture" the sentence "PicWise is not sure which product you mean", with a whole page of furniture beside it.

Each is answered as a search that fits several kinds (`several_kinds`): the products of the first of what people look for
by that word, and a link to each of the rest. Only a whole search is read so: "garden chair", "office chair" and
"kitchen light" are searches of their own.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from picwise_nlu.aisle_words import golf_makers_searches
from picwise_nlu.everyday_words import for_men_or_for_women
from picwise_nlu.game_words import machines_searches


@dataclass(frozen=True)
class GeneralSearch:
    searches: tuple[str, ...]
    # What the page asks above the cards; "" asks "What kind of furniture?".
    ask: str = ""


# Asked of a place, which has no kinds.
_LOOKING_FOR = "What are you looking for?"
_BY_NAMES: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("furniture, home furniture, house furniture, household furniture, indoor furniture",
     ("sofa", "bed", "wardrobe", "dining table", "chest of drawers", "bookcase"), ""),
    ("living room, living room furniture, lounge, lounge furniture, front room",
     ("sofa", "coffee table", "tv stand", "armchair", "sideboard", "floor lamp"), _LOOKING_FOR),
    ("bedroom, bedroom furniture, bed room", ("bed", "mattress", "wardrobe", "bedside table", "chest of drawers"), _LOOKING_FOR),
    ("dining room, dining room furniture", ("dining table", "dining chair", "sideboard", "bar stool", "dining room light"), _LOOKING_FOR),
    ("office, home office, office furniture, home office furniture", ("desk", "office chair", "desk lamp", "bookcase", "printer"), _LOOKING_FOR),
    ("kitchen, kitchenware, kitchen appliances, small kitchen appliances, kitchen accessories, kitchen equipment",
     ("kettle", "air fryer", "toaster", "microwave", "coffee machine", "blender"), _LOOKING_FOR),
    ("appliances, home appliances, household appliances, small appliances, domestic appliances",
     ("microwave", "vacuum cleaner", "kettle", "air fryer", "heater", "iron"), ""),
    ("heating, home heating, heating appliances", ("electric heater", "radiator", "electric fireplace", "oil filled radiator", "towel radiator"), ""),
    ("bathroom, bathroom accessories, bathroom furniture", ("bathroom light", "bathroom mirror", "bathroom cabinet", "bath mat", "towel"), _LOOKING_FOR),
    ("garden, gardening, outdoor, outdoors, garden and outdoor", ("garden furniture", "garden chair", "outdoor light", "plant pot", "hedge trimmer", "greenhouse"),
     _LOOKING_FOR),
    ("home, house, home decor, decor, home accessories, homeware, homewares, home and garden",
     ("table lamp", "mirror", "rug", "cushion", "side table", "pendant light"), _LOOKING_FOR),
    ("lighting, lights, light, home lighting, indoor lighting, light fittings, light fixtures",
     ("ceiling light", "pendant light", "table lamp", "wall light", "floor lamp", "outdoor light"), ""),
    # A lamp stands on something: "lamp" opened with floodlights and tracks of spotlights.
    ("lamp, lamps", ("table lamp", "floor lamp", "desk lamp", "wall light", "ceiling light"), "What kind of lamp?"),
    ("shelf, shelves", ("shelving unit", "bookcase", "wall shelf"), "What kind of shelves?"),
    # The word alone: what most people mean by it, then the others. "Mobile phone" keeps to the basic ones (the contract, B's point 4).
    ("phone, phones", ("smartphone", "mobile phone", "cordless phone", "office phone"), "What kind of phone?"),
    # "28mm scale" is a miniature's.
    ("scales, scale, weighing scales", ("kitchen scale", "bathroom scales", "digital scales", "luggage scale"), ""),
    ("clothes, clothing, fashion, apparel", ("jacket", "dress", "hoodie", "jeans", "t shirt", "jumper"), ""),
    ("mens clothes, mens clothing, menswear, mens fashion, clothes for men, mens wear",
     ("mens jacket", "mens hoodie", "mens t shirt", "mens trousers", "mens jumper", "mens shorts"), ""),
    ("womens clothes, womens clothing, womenswear, womens fashion, ladies clothes, ladies clothing, clothes for women, womens wear",
     ("dress", "womens jacket", "womens jumper", "skirt", "leggings", "womens trousers"), ""),
    # A vest is worn under a shirt, over a jumper, or by a road.
    ("vest, vests, mens vest, mens vests", ("vest top", "gilet", "waistcoat", "safety vest"), "What kind of vest?"),
    ("womens vest, womens vests, ladies vest, ladies vests", ("womens vest top", "womens gilet"), "What kind of vest?"),
    ("jewellery, jewelry, jewellry, jewelery, jewels", ("necklace", "bracelet", "ring", "earrings", "watch"), ""),
    ("mens jewellery, mens jewelry, jewellery for men, jewellery gifts for men, jewellery gift for men", ("mens bracelet", "mens necklace", "mens ring", "cufflinks"), ""),
    ("womens jewellery, womens jewelry, ladies jewellery, jewellery for women, jewellery gifts for women, jewellery gift for women, jewellery gifts, jewellery gift",
     ("womens bracelet", "necklace for women", "earrings for women", "ring for women"), ""),
    ("tools, tool, diy, diy tools", ("drill", "angle grinder", "circular saw", "sander", "screwdriver set", "spanner"), ""),
    ("power tools, power tool, cordless tools, electric tools", ("drill", "angle grinder", "circular saw", "sander", "impact driver", "nail gun"), ""),
    # No drill: these are turned, struck and gripped by hand.
    ("hand tools, hand tool", ("spanner", "pliers", "screwdriver", "socket set", "hammer", "hand saw"), ""),
    ("tool set, tool sets, tools set, toolset, tool kit, tool kits, toolkit", ("socket set", "screwdriver set", "spanner set", "pliers set"),
     "What kind of tool set?"),
    ("garden tools, garden tool, gardening tools", ("hedge trimmer", "grass trimmer", "lawn mower", "chainsaw", "garden hose", "garden sprayer"), ""),
    ("saw, saws", ("circular saw", "mitre saw", "hand saw", "reciprocating saw", "cordless jigsaw", "table saw"), "What kind of saw?"),
    ("driver, drivers", ("impact driver", "golf driver"), "What kind of driver?"),
    ("chest, chests", ("chest of drawers", "blanket box", "tool chest"), "What kind of chest?"),
    # To drink from, or to see with.
    ("glasses, glass", ("drinking glasses", "wine glasses", "whisky glasses", "sunglasses", "reading glasses"), "What kind of glasses?"),
    ("electronics, electronic, electronic devices, tech, technology, gadgets, gadget, electricals, electrical goods",
     ("laptop", "headphones", "monitor", "tablet", "speaker", "smartphone"), ""),
    ("computer, computers, computing, computer equipment", ("laptop", "desktop pc", "monitor", "keyboard", "printer"), _LOOKING_FOR),
    ("gaming, gaming setup, gaming gear, gaming accessories", ("gaming laptop", "gaming monitor", "gaming chair", "gaming mouse", "gaming headset"), _LOOKING_FOR),
    # A puzzle to most, a saw to the rest; a child's and a shoe.
    ("jigsaw, jigsaws", ("jigsaw puzzle", "cordless jigsaw", "corded jigsaw"), "What kind of jigsaw?"),
    ("slide, slides", ("kids slide", "sliders"), "What kind of slide?"),
    ("games, game", ("video game", "board game", "card game", "jigsaw puzzle"), "What kind of games?"),
    # At a table first: a console's cheapest are for grown-ups.
    ("kids games, games for kids, childrens games, games for children", ("board game", "card game", "jigsaw puzzle", "video game"), "What kind of games?"),
    ("sports, sport, sports equipment, sporting goods, fitness, fitness equipment, gym, gym equipment, home gym, exercise equipment, "
     "workout equipment, home gym equipment", ("dumbbells", "weight bench", "exercise bike", "treadmill", "kettlebell", "boxing gloves"), _LOOKING_FOR),
    # A sport by its name alone: its cheapest is a grip or a box of balls, whatever is looked for.
    ("tennis", ("tennis racket", "tennis balls", "tennis bag", "tennis shoes"), _LOOKING_FOR),
    ("squash", ("squash racket", "squash balls"), _LOOKING_FOR),
    ("badminton", ("badminton racket", "shuttlecocks", "badminton net"), _LOOKING_FOR),
    ("padel, padel tennis", ("padel racket", "padel balls", "padel shoes", "padel bag"), _LOOKING_FOR),
    ("table tennis, ping pong", ("table tennis table", "table tennis bat", "table tennis balls"), _LOOKING_FOR),
    ("boxing, mma, kickboxing", ("boxing gloves", "punch bag", "boxing pads"), _LOOKING_FOR),
    ("yoga, pilates", ("yoga mat", "resistance band", "leggings", "sports bra"), _LOOKING_FOR),
    ("running, jogging", ("running shoes", "running shorts", "running top", "running jacket"), _LOOKING_FOR),
    # Sports whose word alone found cufflinks, a lapel's pin and a slogan on a sweatshirt.
    ("swimming, swim, swimming gear", ("swim shorts", "swimwear", "swimming goggles", "swim cap"), _LOOKING_FOR),
    ("fishing, angling, fishing gear, fishing equipment, fishing tackle", ("fishing rod", "fishing reel", "fishing line", "fishing chair"), _LOOKING_FOR),
    ("cricket, cricket gear, cricket equipment", ("cricket bat", "cricket ball", "cricket pads"), _LOOKING_FOR),
    ("rugby, rugby gear", ("rugby ball", "rugby shirt", "rugby boots"), _LOOKING_FOR),
    ("skiing, ski, snowboarding, ski gear, ski wear, skiwear", ("ski jacket", "ski goggles", "ski gloves", "snowboard"), _LOOKING_FOR),
    ("cycling, cycling gear, bike accessories", ("bike", "bike helmet", "cycling shorts", "cycling jersey", "bike lock"), _LOOKING_FOR),
    ("hiking, trekking, hillwalking, hiking gear", ("hiking shoes", "hiking boots", "waterproof jacket", "backpack", "walking poles"), _LOOKING_FOR),
    ("camping, camping gear, camping equipment", ("tent", "sleeping bag", "camping chair", "camping stove", "cool box"), _LOOKING_FOR),
    ("snooker, billiards", ("snooker table", "pool table", "snooker cue"), _LOOKING_FOR),
    # "Golf clubs" are bought one by one and in sets, and a shop's cheapest are a child's.
    ("golf, golfing, golf equipment, golf gear, golf stuff, golf kit",
     ("golf club set", "golf driver", "golf irons", "putter", "golf balls", "golf bag", "golf trolley"), _LOOKING_FOR),
    ("golf clubs, golf club, golfclubs", ("golf club set", "golf driver", "golf irons", "putter", "golf wedge", "fairway wood", "golf hybrid"), ""),
    ("golf accessories", ("golf gloves", "golf balls", "golf headcover", "golf grips", "golf rangefinder", "golf travel cover"), _LOOKING_FOR),
    ("beauty, beauty products, cosmetics, toiletries", ("perfume", "makeup", "shampoo", "moisturiser", "soap"), _LOOKING_FOR),
    ("skincare, skin care, skincare products", ("face cream", "serum", "face wash", "body lotion", "sunscreen", "face mask"), ""),
    ("pet, pets, pet supplies, pet products, pet accessories", ("dog bed", "cat tree", "dog crate", "dog lead", "cat bed"), _LOOKING_FOR),
    ("kids, children, childrens, for kids", ("toys", "kids bed", "bunk bed", "kids bean bag", "board games"), _LOOKING_FOR),
    ("baby, babies, baby stuff, nursery", ("cot", "pram", "baby toy", "baby clothes", "high chair"), _LOOKING_FOR),
    ("bedding, bed linen, bedding sets, bedding set", ("duvet cover", "duvet", "pillow", "fitted sheet", "mattress topper"), ""),
    # Since 30 December 2026: general words that were looked for in the titles ("sportswear" found adidas's line of that name, "pc parts"
    # whole computers, "storage" and "home security" nothing). A search that finds nothing is never offered.
    ("storage, storage solutions, home storage, storage furniture",
     ("storage cabinet", "shelving unit", "storage box", "storage bench", "chest of drawers", "wardrobe"), _LOOKING_FOR),
    ("kitchen storage", ("kitchen cabinet", "kitchen trolley", "storage jars", "spice rack", "shelving unit"), _LOOKING_FOR),
    ("bathroom storage", ("bathroom cabinet", "bathroom shelf", "laundry basket"), _LOOKING_FOR),
    ("bedroom storage", ("chest of drawers", "wardrobe", "ottoman bed", "blanket box", "underbed storage"), _LOOKING_FOR),
    ("garden storage, outdoor storage", ("garden shed", "garden storage box", "log store"), _LOOKING_FOR),
    ("seating", ("sofa", "armchair", "dining chair", "bar stool", "office chair"), ""),
    ("smart home, smart home devices, home automation", ("video doorbell", "smart lock", "security camera", "smart bulb", "smart plug", "smart speaker"), _LOOKING_FOR),
    ("home security, security, house security, security system, security systems, home security system",
     ("burglar alarm", "security camera", "video doorbell", "smart lock", "safe", "padlock"), _LOOKING_FOR),
    ("networking, network, network equipment, networking equipment", ("router", "network switch", "wifi access point", "network card", "network cable"), _LOOKING_FOR),
    ("pc parts, computer parts, pc components, computer components, pc building, pc build",
     ("graphics card", "processor", "motherboard", "ram", "ssd", "pc power supply", "pc case"), _LOOKING_FOR),
    ("computer accessories, pc accessories, laptop accessories", ("keyboard", "mouse", "webcam", "headset", "usb hub", "laptop bag"), _LOOKING_FOR),
    ("phone accessories, mobile phone accessories, mobile accessories", ("phone case", "phone charger", "power bank", "earphones"), _LOOKING_FOR),
    ("camera accessories, photography accessories, photography", ("camera lens", "camera bag", "memory card", "camera battery"), _LOOKING_FOR),
    ("accessories, fashion accessories, clothing accessories", ("belt", "wallet", "hat", "scarf", "sunglasses", "handbag"), ""),
    ("mens accessories, accessories for men", ("mens belt", "wallet", "mens hat", "cufflinks", "mens sunglasses", "tie"), ""),
    ("womens accessories, ladies accessories, accessories for women", ("handbag", "womens belt", "scarf", "womens sunglasses", "womens hat"), ""),
    ("footwear", ("trainers", "boots", "sandals", "slippers", "shoes"), ""),
    ("coats and jackets, jackets and coats, outerwear, outer wear", ("jacket", "coat", "gilet", "raincoat", "puffer jacket"), ""),
    ("mens coats and jackets, mens jackets and coats, mens outerwear", ("mens jacket", "mens coat", "mens gilet"), ""),
    ("womens coats and jackets, womens jackets and coats, ladies coats and jackets, womens outerwear", ("womens jacket", "womens coat", "womens gilet"), ""),
    ("gym clothes, gym clothing, gym wear, gymwear, workout clothes, workout wear, fitness clothes, sportswear, sports wear, sports clothes, "
     "sports clothing, activewear, active wear, running clothes", ("leggings", "joggers", "sports bra", "gym shorts", "track top", "trainers"), ""),
    ("mens gym clothes, mens gym wear, mens sportswear, mens activewear", ("mens joggers", "mens gym shorts", "mens t shirt", "mens hoodie", "mens trainers"), ""),
    ("womens gym clothes, womens gym wear, womens sportswear, womens activewear, ladies gym wear, gym clothes for women",
     ("leggings", "sports bra", "womens joggers", "womens shorts", "womens trainers"), ""),
    ("nightwear, night wear, sleepwear, sleep wear", ("pyjamas", "dressing gown", "slippers"), ""),
    ("loungewear, lounge wear", ("joggers", "hoodie", "pyjamas", "dressing gown"), ""),
    ("knitwear, knit wear", ("jumper", "cardigan", "knitted vest"), ""),
    ("workwear, work wear, work clothes, work clothing", ("work trousers", "safety boots", "safety vest", "work gloves"), ""),
    ("beachwear, beach wear, beach clothes, holiday clothes, summer clothes, summer wear", ("swim shorts", "bikini", "swimsuit", "sandals", "shorts"), ""),
    ("winter clothes, winter clothing, winter wear, warm clothes", ("winter coat", "jumper", "hat", "scarf", "gloves", "boots"), ""),
    ("headwear, head wear", ("hat", "cap", "beanie"), ""),
    ("eyewear, eye wear", ("sunglasses", "reading glasses"), ""),
    ("formal wear, formalwear, mens formal wear", ("suit", "blazer", "waistcoat", "tie", "cufflinks"), ""),
    ("party wear, partywear, party clothes, party outfits", ("party dress", "sequin top", "skirt", "blazer"), ""),
    ("golf clothes, golf clothing, golf wear, golfwear, golf apparel",
     ("golf polo shirt", "golf trousers", "golf jacket", "golf shoes", "golf shorts", "golf hat"), ""),
    ("motorcycle gear, motorbike gear, biker gear, motorcycle clothing, motorbike clothing, motorcycle clothes, motorbike clothes",
     ("motorcycle jacket", "motorcycle gloves", "motorcycle helmet", "motorcycle boots", "motorcycle trousers"), ""),
    ("wedding jewellery, wedding jewelry, bridal jewellery", ("wedding ring", "engagement ring", "pearl necklace", "pearl earrings"), ""),
    ("haircare, hair care, hair products, hair", ("shampoo", "conditioner", "hair dryer", "hair straighteners"), _LOOKING_FOR),
    ("grooming, mens grooming", ("electric shaver", "beard trimmer", "aftershave", "hair clippers"), _LOOKING_FOR),
    ("glassware, glass ware, drinkware", ("wine glasses", "whisky glasses", "beer glasses", "champagne flutes", "tumbler"), ""),
    ("tableware, crockery", ("dinner set", "plates", "bowls", "mug"), ""),
    ("barware, bar accessories, home bar", ("cocktail shaker", "whisky glasses", "wine glasses", "hip flask", "drinks trolley"), _LOOKING_FOR),
    ("kitchen utensils, cooking utensils, utensils, kitchen gadgets, kitchen tools", ("knife set", "frying pan", "chopping board", "kitchen scale"), _LOOKING_FOR),
    ("cleaning, cleaning products, cleaning supplies, cleaning equipment, household cleaning",
     ("vacuum cleaner", "carpet cleaner", "mop", "broom", "pressure washer"), _LOOKING_FOR),
    ("laundry, ironing", ("iron", "ironing board", "clothes airer", "laundry basket"), _LOOKING_FOR),
    ("fire, fires", ("electric fireplace", "fire pit", "electric heater"), _LOOKING_FOR),
    ("soft furnishings, home furnishings, home textiles", ("cushion", "rug", "throw", "curtains"), _LOOKING_FOR),
    ("wall decor, wall decoration, wall decorations, wall hangings", ("wall art", "mirror", "wall clock", "wall light"), ""),
    ("outdoor toys, garden toys, outdoor play", ("trampoline", "swing set", "kids slide", "climbing frame", "playhouse"), ""),
    ("home fragrance, home fragrances, home scents, scents for home", ("candle", "reed diffuser", "wax melts"), ""),
    ("office supplies", ("printer", "toner cartridge", "ink cartridge", "office chair"), _LOOKING_FOR),
    ("ball, balls, sports balls, sports ball", ("football", "golf balls", "gym ball", "tennis balls", "medicine ball", "basketball"), "What kind of ball?"),
)
_BY_NAME = {name.strip(): GeneralSearch(searches, ask) for names, searches, ask in _BY_NAMES for name in names.split(",")}


def general_search(query: str) -> GeneralSearch | None:
    """What a search of a general word alone means, or None for every other search."""
    machines = machines_searches(query)
    if machines:
        return GeneralSearch(machines, _LOOKING_FOR)
    words = re.findall(r"[a-z]+", for_men_or_for_women(str(query or "")).lower().replace("&", " and ").replace("'", "").replace("\u2019", ""))
    if not words or re.search(r"\d", str(query)):
        return None
    said = " ".join(words)
    makers = golf_makers_searches(said)
    return _BY_NAME.get(said) or (GeneralSearch(makers, _LOOKING_FOR) if makers else None)


def one_name_of_each() -> tuple[str, ...]:
    """The first name of each general word, for what is kept ready of them (`live_search_resolver.keep_general_words_ready`)."""
    return tuple(names.split(",")[0].strip() for names, _searches, _ask in _BY_NAMES)
