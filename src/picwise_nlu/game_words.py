"""Video games: a game is called anything, and what it runs on says which it is (27 December 2026).

The first shop that pays and sells games (ShopTo.Net, 2,899 products a card can show) comes in on the night of the 28th. Its
type is the machine ("PS5", "Switch", "XBOX DIGITAL"), its titles are the games' names, which hold any word ("Elden Ring",
"Watch Dogs", "LEGO Harry Potter Collection", "Dragon Ball"), and four in ten say no machine at all. On the live site "ps5
games", "ps5", "nintendo switch games" and "xbox games" were understood as nothing.

- **A product** on Google's shelf of games is a game of the machine its title names, else its type (`game_kinds`): no word of
  its title makes it a ring or a football. What is added to a game one has (a season pass, points, coins) is no game, and what
  goes with a machine (a controller, a case) is read as everywhere.
- **Its title** says its machine, and that it is a download, where the shop said them in its type alone (`with_its_machine`):
  "RESIDENT EVIL 7: biohazard" of "XBOX DIGITAL" is a card a PlayStation's owner would have bought from.
- **A search** that names a machine asks for its games ("ps5 games", "elden ring ps5", "games for nintendo switch") unless it
  names what goes with it, or the machine alone (`search_for_a_game`, `machines_searches`).
"""
from __future__ import annotations

import re

# --- The machines -------------------------------------------------------------------------------------------------------

_SERIES = r"(?:xbox (?:series )?(?:x ?[|/ ]? ?s|x|s)|xbox one x ?[|/] ?s|xbox series|series (?:x ?[|/ ]? ?s|x|s)|xbx|xsx)"
_MACHINES = (
    # The kind of its games; how a title, a type or a search says it.
    ("switch_2_game", re.compile(r"(?<!\w)(?:nintendo )?switch ?2(?!\w)")),
    ("switch_game", re.compile(r"(?<!\w)(?:nintendo )?switch(?! ?2(?!\w))(?!\w)")),
    ("ps5_game", re.compile(r"(?<!\w)(?:ps ?5|play ?station ?5)(?!\w)")),
    ("ps4_game", re.compile(r"(?<!\w)(?:ps ?4|play ?station ?4)(?!\w)")),
    ("xbox_series_game", re.compile(rf"(?<!\w){_SERIES}(?!\w)")),
    ("xbox_one_game", re.compile(r"(?<!\w)(?:xbox one|xb1)(?!\w)")),
    ("xbox_game", re.compile(r"(?<!\w)xbox(?! (?:360|one|series|x|s)(?!\w))(?!\w)")),
    ("pc_game", re.compile(r"(?<!\w)(?:pc|steam|windows(?: 1[01])?)(?!\w)")),
)
# Machines no longer sold, whose games are no game of the ones above.
_AN_OLD_MACHINE_RE = re.compile(r"(?<!\w)(?:xbox 360|ps ?[123p]|play ?station ?[123]|wii(?: ?u)?|(?:nintendo )?3?ds|ps ?vita|gamecube)(?!\w)")
_BROADER = {"xbox_series_game": ("xbox_game",), "xbox_one_game": ("xbox_game",)}
GAMES_KINDS = frozenset({"video_game", *(kind for kind, _words in _MACHINES)})
# A shop's type that is a machine and nothing else, and how a card says it.
_TYPES = {
    "ps5": "PS5", "ps4": "PS4", "xbox x": "Xbox Series X", "xbox series": "Xbox Series X", "xbox series x": "Xbox Series X",
    "xbox one": "Xbox One", "switch": "Switch", "switch 2": "Switch 2", "pc": "PC", "xbox digital": "Xbox download",
    "pc digital": "PC download", "nintendo digital": "Nintendo download", "psn digital": "PlayStation download",
}
# Google writes them "Video Game" in one language of its list and "Video-Game" in the other.
_GAMES_SHELF_RE = re.compile(r"(?:^|>)\s*video[ -]game software\s*(?:$|\|)", flags=re.IGNORECASE)
_CONSOLES_SHELF_RE = re.compile(r"(?:^|>)\s*video[ -]game consoles\s*(?:$|\|)", flags=re.IGNORECASE)
_BESIDE_A_CONSOLE_RE = re.compile(r"(?:^|>)\s*video[ -]game console accessories\s*(?:$|>|\|)", flags=re.IGNORECASE)
_TOYS_SHELF_RE = re.compile(r"(?:^|>)\s*toys & games\s*(?:$|>|\|)", flags=re.IGNORECASE)
_A_GAMES_TYPE_RE = re.compile(r"\s*(?:video ?gam(?:es?|ing)|gam(?:es|ing))\s*(?:$|>)", flags=re.IGNORECASE)
_A_CASE_FOR_IT_RE = re.compile(r"(?<!\w)(?:cases?|pouch)(?!\w)")
_HELD_IN_THE_HAND_RE = re.compile(r"(?<!\w)(?:joy ?cons?|controllers?|gamepads?|split pads?|(?:fight|fighting|arcade) sticks?)(?!\w)")
_GOES_WITH_IT_RE = re.compile(
    r"(?<!\w)(?:charg\w*|straps?|wheels?|grips?|cases?|covers?|skins?|stands?|docks?|docking|stations?|batter(?:y|ies)|cables?|holders?|sleeves?|"
    r"sticks? caps?|kits?|adapt[eo]rs?)(?!\w)"
)
_SPACES_RE = re.compile(r"\s+")


def _said(text: str) -> str:
    """A text as the machines' names are looked for in it: small letters, dashes, brackets and trade marks away."""
    text = re.sub(r"[\u2122\u00ae\u00a9]", " ", str(text or "").lower())
    return _SPACES_RE.sub(" ", re.sub(r"[()\[\],;:_\u2013\u2014-]", " ", text)).strip()


def on_the_toys_shelf(product_type: str, category: str, title: str) -> bool:
    """A game that the reading of its name put with the toys: "LEGO Worlds - PlayStation 4", "Tekken 6 Platinum (PS3)". Its shop's
    type says a machine or games, and its title ends with the machine, or holds it in brackets."""
    if not _TOYS_SHELF_RE.search(str(category or "")) or not (is_a_machine(product_type) or _A_GAMES_TYPE_RE.match(str(product_type or ""))):
        return False
    title = str(title or "")
    ends = [part for part in re.findall(r"[(\[]([^)\]]*)[)\]]", title)]
    ends += re.split(r"\s[-|\u2013\u2014]\s", re.sub(r"[(\[][^)\]]*[)\]]", " ", title))[1:][-1:]
    return any(_names_a_machine_alone(end) for end in ends) and not _GOES_WITH_IT_RE.search(_said(title))


def _names_a_machine_alone(text: str) -> bool:
    """"PlayStation 4", "Nintendo Switch", "Xbox download": a machine, and no word of anything else beside it."""
    said = _said(text)
    rest = _AN_OLD_MACHINE_RE.sub(" ", said)
    for _kind, words in _MACHINES:
        rest = words.sub(" ", rest)
    return rest != said and not set(rest.split()) - {
        "nintendo", "sony", "microsoft", "download", "code", "in", "box", "game", "games", "edition", "version", "uk", "eu", "|", "/", "&", "and",
    }


def _the_machine(product_type: str) -> str:
    """A type's machine alone: "PS5" of "PS5 > racing" (`awin_adapter._with_aisle` writes the shop's own shelf after it)."""
    return _said(str(product_type or "").split(">", 1)[0])


def is_a_machine(product_type: str) -> bool:
    """Is a shop's type a machine that games run on, said alone ("PS5", "XBOX DIGITAL")?"""
    return _the_machine(product_type) in _TYPES


def machines_of(text: str) -> tuple[str, ...]:
    """The kinds of the games of every machine a text names."""
    said = _said(text)
    return tuple(kind for kind, words in _MACHINES if words.search(said))


# --- A product ----------------------------------------------------------------------------------------------------------

# What goes with a machine or holds a game, on the shelf of games by mistake: read by the general rules, not as a game.
_NO_GAME_RE = re.compile(
    r"(?<!\w)(?:controllers?|gamepads?|headsets?|earbuds|charg(?:ing|ers?)|(?:travel|carry|carrying|switch|storage|hard|vault|protective) cases?|"
    r"(?:dlx2?\+?|led|vertical|charging|display) stands?|joy ?cons?|split pads?|(?:fight|fighting|arcade|flight) sticks?|racing wheels?|steering wheels?|"
    r"adapt[eo]rs?|memory cards?|micro ?sd|screen protectors?|faceplates?|thumb ?grips?|cameras?|consoles?(?! edition)|"
    r"horipad|fighting commander|amiibo)(?!\w)"
)
# Money for a machine's shop, often another country's: no game, and nothing a card can say well.
_MONEY_RE = re.compile(
    r"(?<!\w)(?:memberships?|subscriptions?|gift cards?|guthaben|cadeaukaart|carte cadeau|carta regalo|cart[a\u00e3]o|top ?ups?|usd|eur)(?!\w)|[\u20ac$] ?\d|\d ?\u20ac"
)
_NO_CONSOLE_RE = re.compile(r"(?<!\w)(?:stands?|cases?|covers?|skins?|chargers?|charging|cables?|docks?|games? only|controllers? only)(?!\w)")
# The console of each machine.
_CONSOLES = {
    "ps5_game": "ps5_console", "ps4_game": "ps4_console", "xbox_series_game": "xbox_console", "xbox_one_game": "xbox_console",
    "xbox_game": "xbox_console", "switch_game": "switch_console", "switch_2_game": "switch_2_console",
}
# What is added to a game one has already.
_ADDED_TO_A_GAME_RE = re.compile(
    r"(?<!\w)(?:(?:season|expansion|fighters?z?|booster course|car|battle|character|extra|year \d|premium|content|vault) pass(?:es)?|pass \d|dlc|add ?ons?|"
    r"expansion(?: packs?)?|upgrade(?: packs?)?(?! edition)|(?:game|content|stuff|kit|crystals?|currency|points?|coins?|tokens?|item|skin|starter|booster) packs?|"
    r"(?:virtual|in game) currency|cash cards?|gold bars?|[\d,.]+ ?(?:\w+ ){0,2}(?:points?|coins?|tokens?|crystals?|credits?|gems?|diamonds?|moola|iron|"
    r"bucks|v ?bucks|orbs?|shards?)|[\d,.]{3,} platinum(?! (?:edition|hits)))(?!\w)|"
    r"(?<!\w)(?:points?|coins?|tokens?|credits?) [\d,.]+(?!\w)"
)
# A bonus after a "+" is what comes with the game, and an edition may hold its pass: "+ Season Pass", "Deluxe Edition".
_COMES_WITH_RE = re.compile(r"\s(?:\+|with|incl\.?|includes|including)\s.*$")


def game_kinds(product_type: str, category: str, title: str) -> tuple[str, ...] | None:
    """The kinds of a product on Google's shelf of games: the games of the machines its title names, else its type's, each
    with the kinds above it; () for what is only added to a game; None for anything else, which the general rules read.

    A title that names no machine, of a type that is none either, says nothing here: the general rules decide as before."""
    said = _COMES_WITH_RE.sub("", _said(title))
    if _CONSOLES_SHELF_RE.search(str(category or "")):
        if not re.search(r"(?<!\w)consoles?(?!\w)", said) or _NO_CONSOLE_RE.search(said):
            return None
        return tuple(dict.fromkeys(["game_console", *(_CONSOLES[kind] for kind in machines_of(title) if kind in _CONSOLES)]))
    if _BESIDE_A_CONSOLE_RE.search(str(category or "")):
        # "Metroid Switch Case - Switch", "Animal Crossing Pouch - Switch": what a machine is carried in.
        if _HELD_IN_THE_HAND_RE.search(said) and not _GOES_WITH_IT_RE.search(said):
            return ("game_controller",)
        return ("console_case",) if _A_CASE_FOR_IT_RE.search(said) and machines_of(title) and "protector" not in said else None
    if not _GAMES_SHELF_RE.search(str(category or "")) and not on_the_toys_shelf(product_type, category, title):
        return None
    if _MONEY_RE.search(said):
        return ()
    if _NO_GAME_RE.search(said):
        return None
    machines = machines_of(title) or machines_of(_the_machine(product_type))
    if not machines and not _AN_OLD_MACHINE_RE.search(_said(title)) and not is_a_machine(product_type):
        return None
    if _ADDED_TO_A_GAME_RE.search(said) or re.search(r"(?<!\w)upgrade packs?(?!\w)", _said(title)):
        return ()
    kinds = ["video_game"]
    for machine in machines:
        kinds += [machine, *_BROADER.get(machine, ())]
    return tuple(dict.fromkeys(kinds))


def with_its_machine(title: str, product_type: str, category: str) -> str:
    """A game's title with the machine its shop's type names, where the title says none, and with its being a download, where
    it does not say it; "" when it needs neither. All of it the shop's own word."""
    machine = _TYPES.get(_the_machine(product_type))
    if machine is None or not game_kinds(product_type, category, title):
        return ""
    title, said = str(title).strip().rstrip("-\u2013|,: "), _said(title)
    if machine.endswith("download"):
        if re.search(r"(?<!\w)(?:downloads?|digital(?! deluxe)|code)(?!\w)", said):
            return ""
        return f"{title} ({'download' if machines_of(title) else machine})"
    if machines_of(title) or _AN_OLD_MACHINE_RE.search(said):
        return ""
    return f"{title} ({machine})"


_BOTH_NAMES = (
    (re.compile(r"(?<!\w)play ?station ?([45])(?!\w)"), r"ps\1"),
    (re.compile(r"(?<!\w)ps ?([45])(?!\w)"), r"playstation \1"),
    (re.compile(r"(?<!\w)play ?station ?([23])(?!\w)"), r"ps\1"),
    (re.compile(r"(?<!\w)xbx(?!\w)"), "xbox series x"),
)


def with_both_names(text: str) -> str:
    """A title's words with a machine's other name beside the one it says ("PlayStation 5": "ps5"), for a search's words to
    be found in whichever the shop wrote."""
    said = str(text or "")
    if not re.search(r"(?<!\w)(?:ps ?[45]|play ?station|xbx)", said):
        return said
    more = [name for words, name in _BOTH_NAMES for match in [words.search(said)] if match for name in [match.expand(name)] if name not in said]
    return " ".join([said, *dict.fromkeys(more)])


# --- A search -----------------------------------------------------------------------------------------------------------

_SEARCHED = (
    # The vocabulary's name of its games; how a search says the machine. The first that is found decides.
    # One word, as the vocabulary writes it for a search: a number by itself is no part of a name there.
    ("switch2 game", re.compile(r"(?<!\w)(?:nintendo )?switch ?2(?!\w)")),
    ("switch game", re.compile(r"(?<!\w)(?:nintendo switch(?: (?:lite|oled))?|switch(?= (?:video ?)?games?(?!\w)))(?!\w)")),
    ("ps5 game", re.compile(r"(?<!\w)(?:sony )?(?:ps ?5|play ?station ?5)(?!\w)")),
    ("ps4 game", re.compile(r"(?<!\w)(?:sony )?(?:ps ?4|play ?station ?4)(?!\w)")),
    ("xbox series game", re.compile(r"(?<!\w)(?:xbox series(?: ?(?:x ?s|x|s))?|series (?:x ?s|x|s)|xbox x)(?!\w)")),
    ("xbox one game", re.compile(r"(?<!\w)xbox one(?: [xs])?(?!\w)")),
    ("xbox game", re.compile(r"(?<!\w)(?:microsoft )?xbox(?! 360)(?!\w)")),
    ("pc game", re.compile(r"(?<!\w)(?:pc|steam)(?= (?:video ?)?games?(?!\w)|(?: \w+){1,2} games$)")),
    ("switch game", re.compile(r"(?<!\w)nintendo(?= games?(?!\w))")),
    ("playstation video game", re.compile(r"(?<!\w)(?:sony )?play ?station(?= (?:video ?)?games?(?!\w))")),
    # Machines no longer sold, whose games are: six of a PS3's, five of a Wii's (the catalogue of 28 December 2026).
    ("ps3 video game", re.compile(r"(?<!\w)(?:sony )?(?:ps ?3|play ?station ?3)(?= (?:video ?)?games?(?!\w))")),
    ("ps2 video game", re.compile(r"(?<!\w)(?:sony )?(?:ps ?2|play ?station ?2)(?= (?:video ?)?games?(?!\w))")),
    ("vita video game", re.compile(r"(?<!\w)(?:sony )?(?:ps ?|play ?station ?)?vita(?= (?:video ?)?games?(?!\w))")),
    ("psp video game", re.compile(r"(?<!\w)(?:sony )?psp(?= (?:video ?)?games?(?!\w))")),
    ("xbox 360 video game", re.compile(r"(?<!\w)(?:microsoft )?xbox 360(?= (?:video ?)?games?(?!\w))")),
    ("3ds video game", re.compile(r"(?<!\w)(?:nintendo )?3 ?ds(?: xl)?(?= (?:video ?)?games?(?!\w))")),
    ("ds video game", re.compile(r"(?<!\w)(?:nintendo )?ds(?: lite| xl)?(?= (?:video ?)?games?(?!\w))")),
    ("wii u video game", re.compile(r"(?<!\w)(?:nintendo )?wii ?u(?= (?:video ?)?games?(?!\w))")),
    ("wii video game", re.compile(r"(?<!\w)(?:nintendo )?wii(?= (?:video ?)?games?(?!\w))")),
)
_GAMES_WORD_RE = re.compile(r"(?<!\w)(?:video ?)?games?(?!\w)")
# What is asked for beside a machine's name and is no game of it.
_FOR_A_MACHINE_RE = re.compile(
    r"(?<!\w)(?:controllers?|pads?|gamepads?|headsets?|headphones?|earphones?|earbuds?|mics?|microphones?|charg\w*|docks?|docking|stands?|"
    r"cases?|covers?|skins?|faceplates?|shells?|grips?|straps?|cables?|leads?|hdmi|adapt[eo]rs?|plugs?|power|cards?|memory|ssd|hard|drives?|"
    r"storage|batter(?:y|ies)|consoles?|bundles?|wheels?|steering|joy ?cons?|joysticks?|sticks?|cameras?|remotes?|screens?|protectors?|"
    r"tempered|glass|bags?|backpacks?|chairs?|desks?|beds?|tvs?|televisions?|monitors?|keyboards?|mouse|mice|speakers?|soundbars?|"
    r"memberships?|subscriptions?|pass(?:es)?|gift|points?|coins?|credits?|top ?ups?|vouchers?|codes?|parts?|repair\w*|fans?|cool\w*|"
    r"mounts?|wall|shelf|shelves|posters?|lights?|lamps?|bedding|duvets?|t ?shirts?|shirts?|hoodies?|mugs?|clocks?|cakes?|party|"
    r"decorations?|costumes?|toys?|figures?|amiibo|accessor(?:y|ies)|sleeves?|holders?|racks?|tables?|sofas?|rugs?|network|ethernet|"
    r"lan|poe|light switch|wifi|router|laptops?|pcs|tablets?|phones?|plus|live|online|store|account|portal|vr ?2?|handhelds?)(?!\w)"
)
# What a "switch" beside them is: no network's, no lamp's.
_PLAYED_ON_A_SWITCH_RE = re.compile(
    r"(?<!\w)(?:zelda|mario|luigis?|pok[e\u00e9]mon|kirby|splatoon|metroid|donkey kong|animal crossing|smash bros|minecraft|hogwarts|lego|sonic|fortnite|"
    r"fifa|(?:ea )?fc 2\d|just dance|stardew|overcooked|xenoblade|fire emblem|pikmin|bayonetta|mortal kombat|bluey|paw patrol|peppa|spyro|crash bandicoot|"
    r"disney|dragon ball|doom|skyrim|witcher|hades|hollow knight|cuphead|sims|nba|wwe|monopoly|unicorn academy|barbie|my little pony|yoshi|wario\w*)(?!\w)"
)
# Words that say which of the machine itself ("ps5 slim", "nintendo switch oled white").
_OF_THE_MACHINE = frozenset(
    "slim pro digital edition disc disk oled lite standard new white black red blue neon grey gray console the a sony nintendo microsoft uk 1tb 2tb 825gb "
    "512gb 64gb 32gb 256gb x s series one and used refurbished second hand cheap cheapest best new buy sale deal deals price prices".split()
)
# Games whose names hold a product's word, asked for with no machine beside them.
_NAMED_ALIKE_RE = re.compile(
    r"^(?:elden ring(?: (?:nightreign|shadow of the erdtree))?|ring fit(?: adventure)?|watch ?dogs(?: (?:legion|2))?|dragon ball (?:fighterz|sparking zero|xenoverse(?: 2)?|z kakarot)|"
    r"ratchet (?:and|&) clank|iron harvest|football manager(?: (?:20)?2\d)?|guitar hero|rock band|mirrors? edge|bendy and the ink machine|"
    r"lego (?:batman 3|marvel super ?heroes(?: 2)?|city undercover|2k drive|horizon adventures|star wars the skywalker saga|harry potter collection|worlds)|"
    r"tales of (?:arise|vesperia|graces|xillia|symphonia|berseria)|house flipper|cooking simulator|power ?wash simulator)$"
)
# As shoppers type them, and as the titles say them.
_ALSO_CALLED = (
    (re.compile(r"(?<!\w)(?:ea )?fifa (?:20)?(2[4-9])(?!\w)"), r"fc \1"),
    (re.compile(r"(?<!\w)gta ?(?:6|vi)(?!\w)"), "grand theft auto vi"),
    (re.compile(r"(?<!\w)gta ?(?:5|v)(?!\w)"), "grand theft auto v"),
    (re.compile(r"(?<!\w)cod(?= (?:black|modern|warfare|bo|mw|\d|ps|xbox))"), "call of duty"),
    (re.compile(r"(?<!\w)spiderman(?!\w)"), "spider-man"),
    (re.compile(r"(?<!\w)rdr ?2(?!\w)"), "red dead redemption 2"),
    (re.compile(r"(?<!\w)botw(?!\w)"), "breath of the wild"),
    (re.compile(r"(?<!\w)totk(?!\w)"), "tears of the kingdom"),
)


def search_for_a_game(query: str) -> str:
    """A normalised search that names a machine, written as the vocabulary names its games: "games for ps5", "playstation 5
    racing games", "elden ring ps5" ask for "ps5 games". What goes with a machine ("ps5 controller") is left as it is, and a
    machine alone with what says which of it ("ps5 slim") asks for the console."""
    asked, named = query, False
    for said, called in _ALSO_CALLED:
        query = said.sub(called, query)
        named = named or query != asked
    machine = next(((name, words) for name, words in _SEARCHED if words.search(query)), None)
    if machine is None and re.search(r"(?<!\w)switch(?!\w)", query) and _PLAYED_ON_A_SWITCH_RE.search(query):
        machine = ("switch game", re.compile(r"(?<!\w)switch(?!\w)"))
    if machine is None:
        name = " ".join(_GAMES_WORD_RE.sub(" ", query).split())
        if _NAMED_ALIKE_RE.match(name) or named and not name.startswith("spider-man"):
            return f"{name} video game"
        return asked
    name, words = machine
    said_so = words.sub(name.removesuffix(" game").removesuffix(" video"), query, count=1)
    if re.search(rf"(?<!\w){name}s?(?!\w)", said_so):
        # "Playstation 5 games under £20": the machine's name alone is written as the vocabulary's.
        return said_so
    asks_games = bool(_GAMES_WORD_RE.search(query))
    rest = " ".join(_GAMES_WORD_RE.sub(" ", words.sub(" ", query)).split())
    if re.search(r"(?<!\w)consoles?$", query) and all(word in _OF_THE_MACHINE or word == "consoles" for word in rest.split()):
        return " ".join(f"{re.sub('consoles?', ' ', rest)} {name.removesuffix(' game')} console".split())
    if name == "switch2 game" and re.match(r"^(?:carry |travel |carrying |protective |hard )?cases?$", rest):
        return "switch2 case"
    if _FOR_A_MACHINE_RE.search(rest) and not re.search(r"(?<!\w)games$", query):
        return asked
    if re.search(r"(?<!\w)(?:or|vs|with|and)(?!\w)", rest) and any(words.search(rest) for _name, words in _SEARCHED) or rest.startswith("with"):
        return asked
    if not asks_games and all(word in _OF_THE_MACHINE for word in rest.split()):
        said = name.removesuffix(" game")
        return f"{rest.replace('console', ' ')} {said} console".strip() if rest and said != "pc" else asked
    rest = re.sub(r"(?<!\w)(?:to play|for|on|the|my)(?= |$)", " ", rest)
    return " ".join(f"{rest} {name}s".split())


# What a machine's name alone may mean, by the first that has products.
# The machine itself first, and what goes with it when no shop has one: a choice with no product is passed over.
_LOOKED_FOR = {
    "ps5": ("ps5 console", "ps5 games", "ps5 controller", "ps5 headset"),
    "ps4": ("ps4 games", "ps4 controller", "ps4 headset"),
    "xbox": ("xbox console", "xbox games", "xbox controller", "xbox headset"),
    "xbox series": ("xbox series x console", "xbox series x games", "xbox controller", "xbox headset"),
    "xbox one": ("xbox one games", "xbox controller", "xbox headset"),
    "switch": ("nintendo switch console", "nintendo switch 2 console", "nintendo switch games", "nintendo switch controller", "nintendo switch case"),
    "switch 2": ("nintendo switch 2 console", "switch 2 games", "nintendo switch 2 controller"),
    "nintendo": ("nintendo switch 2 console", "nintendo switch games", "switch 2 games", "nintendo switch controller"),
    "playstation": ("ps5 console", "ps5 games", "ps4 games", "ps5 controller"),
}
_ALONE = {
    "ps5": "ps5", "ps 5": "ps5", "playstation 5": "ps5", "play station 5": "ps5", "sony ps5": "ps5", "sony playstation 5": "ps5",
    "ps4": "ps4", "ps 4": "ps4", "playstation 4": "ps4", "sony ps4": "ps4",
    "xbox": "xbox", "x box": "xbox", "microsoft xbox": "xbox", "xbox series x": "xbox series", "xbox series s": "xbox series",
    "xbox series": "xbox series", "xbox one": "xbox one", "xbox one s": "xbox one", "xbox one x": "xbox one",
    "nintendo switch": "switch", "nintendo switch oled": "switch", "nintendo switch lite": "switch", "switch oled": "switch", "switch lite": "switch",
    "nintendo switch 2": "switch 2", "switch 2": "switch 2", "nintendo": "nintendo",
    "playstation": "playstation", "play station": "playstation", "sony playstation": "playstation",
}


def machines_searches(query: str) -> tuple[str, ...]:
    """What a machine's name alone may mean, as searches; none for any other search."""
    return _LOOKED_FOR.get(_ALONE.get(_SPACES_RE.sub(" ", str(query or "").lower()).strip(), ""), ())
