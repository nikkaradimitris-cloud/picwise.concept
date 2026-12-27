"""What a shopper has to know before choosing one, on the page of the thing itself: a ring's size in millimetres, how high a
light hangs over a table, which lights may go where in a bathroom.

The pages of the categories say what the shops list tonight. A shopper for a bar stool also asks "how high?", and no list of
stools answers it. Each guide here is a few lines and one table, on one page only, written by hand from the sources named under
it, which were read on the day given; what is worked out (how wide a 55 inch screen is, how wide a chandelier is for a table)
says so (owner, 2026-12-26: «φτιάξε ό,τι θεωρείς μετά από δική σου έρευνα ότι στέκει και είναι σωστό»). `bed_sizes` and
`tyre_marks` are the same thing for mattresses, beds and tyres.

A rule of thumb is called one. Where the sources differ the guide gives the range they cover, never one of them as the answer.
To add one: read two sources or more, write what they agree on in our own words, name them, and look at it on a phone.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

READ_ON = "26 December 2026"
_READ_LATER = "27 December 2026"
_READ_LAST = "28 December 2026"


@dataclass(frozen=True)
class Guide:
    heading: str
    says: str
    head: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    # A line under the table, and who says so.
    then: str
    read_at: str
    # A table of words reads from the left; one of figures from the right.
    figures: bool = False
    read_on: str = READ_ON


GUIDES: dict[str, Guide] = {
    "pendant-lights": Guide(
        heading="How high to hang a pendant light",
        says="There is no fixed rule. The makers and shops of lights give from 55 to 90 cm between a table and the bottom of the "
        "light over it. Start in the middle, sit down, and move the light until you see the person opposite.",
        head=("Where", "How high"),
        rows=(
            ("Over a dining table", "60 to 80 cm above the top"),
            ("Over a kitchen island", "75 to 90 cm above the worktop"),
            ("Several in a row", "60 to 90 cm apart, middle to middle"),
            ("A table of 160 to 200 cm", "Two or three lights"),
        ),
        then="Leave the cable long until you have tried it: it is easily cut and never lengthened.",
        read_at="Louis Poulsen, Philips Hue, Industville and Lights.co.uk",
    ),
    "chandeliers": Guide(
        heading="What size of chandelier suits a table",
        says="As a rule of thumb a chandelier is half to two thirds as wide as the table under it. Its lowest point hangs 60 to "
        "80 cm above the top.",
        head=("Table\u2019s width", "Chandelier\u2019s width"),
        rows=(
            ("80 cm", "40\u201353 cm"),
            ("90 cm", "45\u201360 cm"),
            ("100 cm", "50\u201367 cm"),
            ("120 cm, round", "60\u201380 cm"),
            ("150 cm, round", "75\u2013100 cm"),
        ),
        then="Worked out from that rule. Of a long table take the short side.",
        read_at="Mullan Lighting, Philips Hue and Industville",
        figures=True,
    ),
    "bathroom-lights": Guide(
        heading="Which lights can go where in a bathroom",
        says="The UK\u2019s wiring rules divide a bathroom into zones by how near the water is. Each asks for a light with a high "
        "enough IP number: its second digit says how well water is kept out.",
        head=("Zone", "Where it is", "The light needs"),
        rows=(
            ("0", "Inside the bath or shower", "IPX7, 12 volts"),
            ("1", "Above them, to 2.25 m from the floor", "IPX4 or higher"),
            ("2", "60 cm around zone 1", "IPX4 or higher"),
            ("Outside", "The rest of the room", "No set number"),
        ),
        then="IP44, IP54 and IP65 all meet IPX4. Have a registered electrician choose and fit a light near water.",
        read_at="Screwfix\u2019s guide to the 18th Edition of the wiring rules, Mr Resistor and Real Homes",
    ),
    "table-lamps": Guide(
        heading="How bright a bulb to buy: lumens, not watts",
        says="Watts say how much power a bulb uses, lumens how bright it is. To match an old bulb, look for its lumens on the box "
        "of the new one.",
        head=("Old bulb", "LED bulb"),
        rows=(
            ("15 W", "140 lumens"),
            ("35 W", "250 lumens"),
            ("40 W", "470 lumens"),
            ("60 W", "800 lumens"),
            ("75 W", "1,050 lumens"),
            ("100 W", "1,520 lumens"),
        ),
        then="About the same light, for far fewer watts. The lamp\u2019s own label says the most watts it may take, and its cap.",
        read_at="the Energy Saving Trust",
        figures=True,
    ),
    "bar-stools": Guide(
        heading="What height of bar stool you need",
        says="Measure from the floor to the underside of the worktop and take away 25 to 30 cm. That is the height of the seat, "
        "with room left for your legs.",
        head=("Worktop", "Seat"),
        rows=(
            ("Kitchen worktop or island, about 90 cm", "60\u201365 cm"),
            ("Breakfast bar, 100 to 110 cm", "70\u201380 cm"),
        ),
        then="Allow about 60 cm of worktop for each person.",
        read_at="DFS, Lakeland Furniture and Wayfair",
        figures=True,
    ),
    "dining-tables": Guide(
        heading="What size of dining table you need",
        says="Allow about 60 cm of the edge for each person, more for chairs with arms, and 90 cm from the table to the wall so "
        "that a chair pulls out.",
        head=("People", "Long table", "Round table"),
        rows=(
            ("4", "120\u2013160 cm", "100\u2013120 cm"),
            ("6", "160\u2013200 cm", "130\u2013150 cm"),
            ("8", "200\u2013240 cm", "160\u2013180 cm"),
            ("10", "260\u2013300 cm", "180\u2013200 cm"),
        ),
        then="The length of a long table, the width across a round one.",
        read_at="La Redoute, Dunelm, Furniture Village and Escapology Home",
        figures=True,
    ),
    "sofas": Guide(
        heading="Will the sofa go through your door?",
        says="Measure the opening of every door on the way in, with the door open, and hold it against the sofa\u2019s own "
        "measurements on its shop\u2019s page.",
        head=("Of the sofa", "Less than"),
        rows=(
            ("Its height or its depth, the smaller", "The width of the opening"),
            ("Its width, if there is no room behind the door to go straight in", "The height of the opening: it goes in on its end"),
        ),
        then="Measure the hall, the turns of the stairs and the lift too. Ask the shop whether the legs, the arms or the back come off.",
        read_at="Barker and Stonehouse and DFS",
    ),
    "tv-stands": Guide(
        heading="How wide a TV is, in centimetres",
        says="A TV\u2019s inches run from corner to corner. A stand should be wider than the TV, so it is the width that counts.",
        head=("Screen", "Width of the picture"),
        rows=(
            ("32 inch", "71 cm"), ("40 inch", "89 cm"), ("43 inch", "95 cm"), ("50 inch", "111 cm"),
            ("55 inch", "122 cm"), ("65 inch", "144 cm"), ("75 inch", "166 cm"),
        ),
        then="Worked out for a 16:9 screen, without its frame. The TV\u2019s own page says its whole width and how far apart its feet are.",
        read_at="",
        figures=True,
    ),
    "office-chairs": Guide(
        heading="Four checks once you are sitting",
        says="What the Health and Safety Executive advises for working at a screen. A chair that goes up and down helps with all four.",
        head=("Check", "How it should be"),
        rows=(
            ("Top of the screen", "Level with your eyes"),
            ("Distance to the screen", "About an arm\u2019s length"),
            ("Keyboard", "Just below your elbows"),
            ("Feet", "Both flat on the floor, or on a footrest"),
        ),
        then="Change position and take short breaks: no chair replaces them.",
        read_at="hse.gov.uk, \u201cGood posture when using display screen equipment\u201d",
    ),
    "monitors": Guide(
        heading="Monitor sizes in centimetres",
        says="The inches run from corner to corner, so two monitors can have the same number and different shapes. A 34 inch "
        "ultrawide is no taller than a 27 inch, and 20 cm wider.",
        head=("Screen", "Width \u00d7 height"),
        rows=(
            ("24 inch", "53 \u00d7 30 cm"), ("27 inch", "60 \u00d7 34 cm"), ("32 inch", "71 \u00d7 40 cm"),
            ("34 inch ultrawide", "80 \u00d7 33 cm"), ("49 inch super ultrawide", "120 \u00d7 34 cm"),
        ),
        then="Worked out from the shape of the picture, without the frame and the stand.",
        read_at="",
        figures=True,
    ),
    "laptops": Guide(
        heading="How much memory and storage Windows asks for",
        says="What Microsoft asks of a laptop, at the least. Its apps, your files and the updates need room beyond that.",
        head=("For", "Memory", "Storage"),
        rows=(("Windows 11", "4GB", "64GB"), ("A Copilot+ PC", "16GB", "256GB")),
        then="In many thin laptops the memory cannot be changed later: the shop\u2019s page or the maker\u2019s says whether it can.",
        read_at="microsoft.com, the specifications of Windows 11",
        figures=True,
    ),
    "rings": Guide(
        heading="UK ring sizes in millimetres",
        says="Wrap a strip of paper round the finger, mark where it meets and measure the strip. Or measure straight across the "
        "inside of a ring that fits.",
        head=("UK size", "Round the finger", "Across the ring"),
        rows=(
            ("J", "48.7 mm", "15.5 mm"), ("K", "50.0 mm", "15.9 mm"), ("L", "51.2 mm", "16.3 mm"), ("M", "52.5 mm", "16.7 mm"),
            ("N", "53.8 mm", "17.1 mm"), ("O", "55.1 mm", "17.5 mm"), ("P", "56.3 mm", "17.9 mm"), ("Q", "57.6 mm", "18.3 mm"),
            ("R", "58.9 mm", "18.7 mm"), ("S", "60.2 mm", "19.2 mm"), ("T", "61.4 mm", "19.5 mm"), ("U", "62.7 mm", "20.0 mm"),
            ("V", "64.0 mm", "20.4 mm"),
        ),
        then="Fingers change through the day and with the weather: measure twice. Between two letters there is a half size.",
        read_at="Beaverbrooks and Goldsmiths",
        figures=True,
    ),
    "necklaces": Guide(
        heading="Necklace lengths, and where each sits",
        says="The length is the whole chain, laid open. Where it sits on you depends on your neck and on the pendant\u2019s weight.",
        head=("Inches", "Cm", "Where it sits"),
        rows=(
            ("14", "35", "Close round the neck, a choker"),
            ("16", "41", "At the base of the throat"),
            ("18", "46", "On the collarbone, the most usual length"),
            ("20", "51", "Just below the collarbone, the usual one for men"),
            ("22", "56", "Between the collarbone and the bust"),
            ("24", "61", "At the top of the bust"),
            ("30", "76", "In the middle of the chest"),
        ),
        then="Lay a string of the same length on you before you choose.",
        read_at="H.Samuel, Brilliant Earth and Chapelle",
    ),
    "watches": Guide(
        heading="What size of watch suits your wrist",
        says="A watch\u2019s size is the width of its case. Measure round your wrist where you wear it.",
        head=("Round the wrist", "Case"),
        rows=(
            ("15 to 16.5 cm", "34\u201338 mm"), ("16.5 to 18 cm", "36\u201340 mm"), ("18 to 19 cm", "36\u201342 mm"),
            ("19 to 20.5 cm", "40\u201344 mm"), ("Over 20.5 cm", "40 mm or more"),
        ),
        then="A rule of thumb, and taste decides: most men\u2019s watches are 38 to 46 mm, most women\u2019s 26 to 36 mm.",
        read_at="Watches of Switzerland, Bob\u2019s Watches and Mr Porter",
        figures=True,
    ),
    "perfume": Guide(
        heading="Parfum, eau de parfum, eau de toilette: what the names mean",
        says="They say how much scent is in the bottle, the strongest first. The figures are the trade\u2019s custom, not a law, "
        "so two bottles of one name can differ.",
        head=("Name", "Scent in it", "Usually lasts"),
        rows=(
            ("Parfum", "15\u201330%", "The longest"),
            ("Eau de parfum", "15\u201320%", "4 to 8 hours"),
            ("Eau de toilette", "5\u201315%", "3 to 4 hours"),
            ("Eau de cologne", "2\u20135%", "About 2 hours"),
        ),
        then="It lasts by the skin and by the scent too: try it on you for a day before a large bottle.",
        read_at="The Perfume Shop, FragranceX and Woman & Home",
    ),
    "bracelets": Guide(
        heading="What length of bracelet you need",
        says="Measure tightly round your wrist, just above the bone, and add 2 cm.",
        head=("Wrist", "Bracelet"),
        rows=(("15 cm", "17 cm"), ("16 cm", "18 cm"), ("17 cm", "19 cm"), ("18 cm", "20 cm"), ("19 cm", "21 cm"), ("20 cm", "23 cm")),
        then="19 cm is the length most people take, Pandora says. A bangle that goes over the hand has sizes of its own.",
        read_at="Pandora and H&T",
        figures=True,
        read_on=_READ_LATER,
    ),
    "winter-tyres": Guide(
        heading="Do you need winter tyres in the UK?",
        says="No law in the UK asks for them. What decides is the cold and the snow where you drive: below about 7 "
        "\u00b0C the rubber of a summer tyre stiffens and holds the road less well.",
        head=("Tyre", "Made for", "In the UK"),
        rows=(
            ("Summer", "Above 7 \u00b0C, dry or wet", "On most cars all year"),
            ("All-season", "All year, where winters are mild", "One set, a middle way between the other two"),
            ("Winter", "Under 7 \u00b0C, snow and ice", "Usually October to March"),
        ),
        then="The mark of a tyre tested on snow is a mountain of three peaks with a snowflake in it; M+S alone is "
        "not the same. Germany and others ask for it in wintry weather, of visitors too.",
        read_at="the RAC, the AA, Autocar and The Motor Ombudsman",
        read_on=_READ_LAST,
    ),
    "chests-of-drawers": Guide(
        heading="Why a chest of drawers has to be fixed to the wall",
        says="With its drawers open the weight moves to the front, and even a light child who climbs them can bring "
        "a big one down. It takes a strap or a bracket to stop it.",
        head=("Do", "Because"),
        rows=(
            ("Fix it to the wall", "Then it cannot tip, whoever pulls at it"),
            ("Open one drawer at a time", "Several open together pull it forward"),
            ("Put nothing heavy on top", "It falls the more easily"),
            ("Leave no toy up there", "A child climbs the drawers to reach it"),
        ),
        then="The screws and plugs have to suit your wall; a DIY shop can tell you which. Bookcases, wardrobes and "
        "TVs need the same.",
        read_at="IKEA, Lancashire County Council and Ireland\u2019s consumer protection commission",
        read_on=_READ_LAST,
    ),
    "boxing-gloves": Guide(
        heading="What weight of boxing gloves you need",
        says="Gloves go by ounces: the more ounces, the more padding. Go by what you weigh and by what you will do "
        "in them. The makers do not all agree, so here is what they cover.",
        head=("You weigh", "Bag and pads", "Sparring"),
        rows=(
            ("Under 60 kg", "10 oz", "14 oz"), ("60\u201368 kg", "10\u201312 oz", "14\u201316 oz"),
            ("68\u201380 kg", "12\u201314 oz", "16 oz"), ("Over 80 kg", "14\u201316 oz", "16\u201318 oz"),
        ),
        then="Most UK gyms ask for 16 oz to spar, for your partner\u2019s sake: ask yours first. Children start at "
        "6 to 8 oz.",
        read_at="Everlast, Made4Fighters and Fight Equipment UK",
        figures=True,
        read_on=_READ_LAST,
    ),
    "kettlebells": Guide(
        heading="What weight of kettlebell to start with",
        says="What the makers and the trainers give to start from. Learn the movement with a light one before you "
        "buy a heavy one.",
        head=("You are", "Women", "Men"),
        rows=(
            ("New to weights", "8\u201312 kg", "12\u201316 kg"), ("Used to weights", "12\u201316 kg", "16\u201324 kg"),
            ("Advanced", "16\u201324 kg", "24\u201332 kg"),
        ),
        then="Swings take a heavier one than lifts over the head, so many people end up with two.",
        read_at="Wolverson Fitness, Fit&Well, Titan Fitness and Kettlebell Kings",
        figures=True,
        read_on=_READ_LAST,
    ),
    "ram": Guide(
        heading="Which memory fits your computer",
        says="Two things have to match: the generation, DDR4 or DDR5, and the shape. The notch of one generation is "
        "in another place, so it does not go into the other\u2019s slot.",
        head=("Your computer", "Look for"),
        rows=(
            ("A desktop PC", "DIMM, also written UDIMM"), ("A laptop, or a very small PC", "SODIMM, the shorter one"),
            ("It has DDR4 now", "DDR4 only"), ("It has DDR5 now", "DDR5 only"),
        ),
        then="The maker\u2019s page for your model says which it takes, how much at the most and in how many slots.",
        read_at="Crucial, Coolblue and Acemagic",
        read_on=_READ_LAST,
    ),
    "memory-cards": Guide(
        heading="What C10, U3 and V30 on a memory card mean",
        says="Each mark is the slowest the card may write, in megabytes a second. The large number on the front is "
        "its fastest, and says less about filming.",
        head=("Mark", "Writes at least", "Enough for"),
        rows=(
            ("C10, U1 or V10", "10 MB/s", "Photos and Full HD video"), ("U3 or V30", "30 MB/s", "Most 4K video, drones"),
            ("V60", "60 MB/s", "4K in more detail, 6K"), ("V90", "90 MB/s", "8K"),
        ),
        then="A1 and A2 are for apps on an Android phone or tablet. The camera\u2019s own manual says which mark it "
        "asks for.",
        read_at="the SD Association, SanDisk and Kingston",
        figures=True,
        read_on=_READ_LAST,
    ),
}


def joined(text: str) -> str:
    """A number kept on one line with its unit: "90 cm" is not cut after the 90."""
    return re.sub(r"(?<=\d) (?=(?:cm|mm|m|kg|in|inch|oz|ATM|MB|W|watts|volts|lumens|hours)\b)", "\u00a0", text)


def guide_of(slug: str) -> Guide | None:
    """The guide of a page, by its address; None for the pages that have none."""
    return GUIDES.get(slug)
