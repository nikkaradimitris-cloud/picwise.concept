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
    "trainers": Guide(
        heading="What a UK size is in European sizes, by maker",
        says="The same UK size is not the same shoe everywhere. Measure your foot from the heel to the longest toe, at the end of "
        "the day, and read along its row.",
        head=("UK", "Your foot", "adidas", "Nike", "ASICS"),
        rows=(
            ("5", "23.3 cm", "38", "38", "39"), ("6", "24.1\u201324.5 cm", "39\u2153", "39 or 40", "40"),
            ("7", "25\u201325.4 cm", "40\u2154", "41", "41.5"), ("8", "25.9\u201326.2 cm", "42", "42.5", "42.5"),
            ("9", "26.7\u201327.1 cm", "43\u2153", "44", "44"), ("10", "27.6\u201327.9 cm", "44\u2154", "45", "45"),
            ("11", "28.4\u201328.8 cm", "46", "46", "46.5"), ("12", "29.3\u201329.6 cm", "47\u2153", "47.5", "48"),
        ),
        then="Men\u2019s and unisex sizes; the foot is adidas\u2019s and Nike\u2019s. Between two sizes, Nike says to take the larger.",
        read_at="the three makers\u2019 own charts",
        figures=True,
        read_on=_READ_LATER,
    ),
    "dresses": Guide(
        heading="UK dress sizes in European and American ones",
        says="Measure round the fullest part of the bust and round the natural waist. The centimetres are what Marks & Spencer and "
        "Next give. Another maker\u2019s 12 can be a size away.",
        head=("UK", "EU", "US", "Bust", "Waist"),
        rows=(
            ("8", "36", "4", "82\u201384 cm", "65\u201368 cm"), ("10", "38", "6", "87 cm", "70\u201371 cm"),
            ("12", "40", "8", "90\u201392 cm", "74\u201375 cm"), ("14", "42", "10", "94\u201397 cm", "79\u201381 cm"),
            ("16", "44", "12", "99\u2013103 cm", "84\u201386 cm"), ("18", "46", "14", "104\u2013108 cm", "92 cm"),
        ),
        then="Look at the maker\u2019s own chart on the shop\u2019s page before you buy.",
        read_at="Marks & Spencer, Next, John Lewis and Primark",
        figures=True,
        read_on=_READ_LATER,
    ),
    "jeans": Guide(
        heading="W26 to W34 in UK women\u2019s sizes",
        says="Jeans go by two numbers in inches: W for the waist and L for the inside leg, so L32 is about 81 cm. These are "
        "Levi\u2019s sizes for women; other makers can be one away.",
        head=("Jeans", "UK size", "Waist", "Hips"),
        rows=(
            ("W26", "8", "69 cm", "91.5 cm"), ("W27", "8\u201310", "72 cm", "94 cm"), ("W28", "10", "74 cm", "96.5 cm"),
            ("W29", "10\u201312", "77 cm", "99 cm"), ("W30", "12", "79 cm", "101 cm"), ("W31", "12\u201314", "83 cm", "105 cm"),
            ("W32", "14", "87 cm", "109 cm"), ("W33", "14\u201316", "90 cm", "113 cm"), ("W34", "16", "96 cm", "118 cm"),
        ),
        then="A pair you already like, laid flat, tells you its leg: measure from the crotch down the inside.",
        read_at="Levi\u2019s chart at La Redoute, and ASOS",
        figures=True,
        read_on=_READ_LATER,
    ),
    "hats": Guide(
        heading="Hat sizes in centimetres",
        says="Put a tape round your head where the hat will sit, about 2.5 cm above your eyebrows and ears.",
        head=("Round the head", "Size", "UK hat size"),
        rows=(
            ("54\u201356 cm", "S", "6\u215d to 6\u215e"), ("57\u201358 cm", "M", "7 to 7\u215b"),
            ("59\u201360 cm", "L", "7\u00bc to 7\u215c"), ("61\u201362 cm", "XL", "7\u00bd to 7\u215d"),
        ),
        then="A cap of one size with a strap is made for about 55 to 61 cm.",
        read_at="Barbour, Lock & Co. and the University of Bristol",
        figures=True,
        read_on=_READ_LATER,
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
    "gold-rings": Guide(
        heading="What 9ct, 14ct and 18ct mean",
        says="Pure gold is soft, so other metals are mixed into it. The carats say how much of the ring is gold, and the hallmark "
        "says it again in thousandths.",
        head=("Carats", "Stamped", "Gold in it"),
        rows=(("9ct", "375", "37.5%"), ("14ct", "585", "58.5%"), ("18ct", "750", "75%"), ("22ct", "916", "91.6%")),
        then="In the UK gold of 1 gram or more must have a hallmark to be sold as gold; platinum of half a gram, silver of 7.78 grams.",
        read_at="gov.uk and the Birmingham Assay Office",
        figures=True,
        read_on=_READ_LATER,
    ),
    "downlights": Guide(
        heading="How far apart to put downlights",
        says="The usual start is half the height of the ceiling between one light and the next, and half of that from the wall. "
        "Lights with a wide beam can be up to 2 m apart.",
        head=("Ceiling", "Between two", "From the wall"),
        rows=(("2.4 m", "1.2 m", "60 cm"), ("2.6 m", "1.3 m", "65 cm"), ("3 m", "1.5 m", "75 cm")),
        then="Worked out by that rule. Mark the places on the ceiling with tape and look at them before anyone cuts a hole.",
        read_at="Ideal Home, Lyco, ERCO and Homebuilding & Renovating",
        figures=True,
        read_on=_READ_LATER,
    ),
    "ceiling-fans": Guide(
        heading="What size of ceiling fan suits a room",
        says="As a rule of thumb the fan goes with the floor of the room: its length times its width, in metres. The shops of fans "
        "do not all say the same, so here is what they cover.",
        head=("Room", "Across the blades"),
        rows=(("Up to 12 m\u00b2", "76\u2013122 cm"), ("12 to 23 m\u00b2", "107\u2013137 cm"), ("Over 23 m\u00b2", "127 cm or more, or two fans")),
        then="Hang it more than 2.1 m above the floor. Anticlockwise makes a breeze in summer; clockwise moves the warm air under the "
        "ceiling in winter.",
        read_at="ValueLights, Lights.ie and Westinghouse",
        figures=True,
        read_on=_READ_LATER,
    ),
    "parasols": Guide(
        heading="How heavy a parasol\u2019s base should be",
        says="The sellers of parasols do not agree, so here is what they cover. Take the heavier end where the garden is open to the "
        "wind, and close the parasol when it blows.",
        head=("Parasol", "Base"),
        rows=(
            ("2 m", "9\u201330 kg"), ("2.5 m", "15\u201330 kg"), ("3 m", "20\u201350 kg"), ("3 m, hanging from the side", "80\u2013100 kg"),
        ),
        then="Through the middle of a table a lighter one will do: 15 to 25 kg.",
        read_at="Ruma, DIY Garden, vidaXL, Lakeland Furniture, Notcutts and Dunelm",
        figures=True,
        read_on=_READ_LATER,
    ),
    "garden-sheds": Guide(
        heading="When a shed needs planning permission",
        says="In England most sheds need none, if they keep within these limits. Wales, Scotland and Northern Ireland have rules of "
        "their own.",
        head=("What", "The limit"),
        rows=(
            ("Where it stands", "Not in front of the house"),
            ("Height, within 2 m of a boundary", "2.5 m"),
            ("Height, anywhere else", "4 m with a roof of two slopes, 3 m with any other, and 2.5 m at the eaves"),
            ("Storeys", "One"),
            ("Ground covered", "Half the land round the house, with every other building on it"),
        ),
        then="A listed building needs permission always, and a national park or a conservation area has more rules. Ask your council.",
        read_at="the Planning Portal",
        read_on=_READ_LATER,
    ),
    "trampolines": Guide(
        heading="Before a trampoline goes in the garden",
        says="What RoSPA, the safety charity, and nidirect, Northern Ireland\u2019s official site, ask of one.",
        head=("What", "How it should be"),
        rows=(
            ("Age", "Six and over"),
            ("On it at once", "One. Six in ten injuries happen with more"),
            ("Clear space all round", "2.5 m, with no tree, fence or washing line"),
            ("Springs, hooks and frame", "Covered by pads"),
            ("Net", "All the way round"),
        ),
        then="An adult watches every time.",
        read_at="RoSPA and nidirect",
        read_on=_READ_LATER,
    ),
    "barbells": Guide(
        heading="Which weights fit which bar",
        says="It is the ends of the bar that count, where the weights go on: a plate for one size does not fit the other.",
        head=("Bar", "Ends", "Weighs", "Length"),
        rows=(
            ("Olympic, men\u2019s", "50 mm", "20 kg", "2.2 m"), ("Olympic, women\u2019s", "50 mm", "15 kg", "2.01 m"),
            ("Standard", "25 mm", "5\u201320 kg", "1.2\u20131.8 m"),
        ),
        then="There are shorter bars with Olympic ends too. The bar\u2019s own weight counts in what you lift.",
        read_at="Mirafit, Strength Shop and REP Fitness",
        figures=True,
        read_on=_READ_LATER,
    ),
}


def joined(text: str) -> str:
    """A number kept on one line with its unit: "90 cm" is not cut after the 90."""
    return re.sub(r"(?<=\d) (?=(?:cm|mm|m|kg|in|inch|W|watts|volts|lumens|hours)\b)", "\u00a0", text)


def guide_of(slug: str) -> Guide | None:
    """The guide of a page, by its address; None for the pages that have none."""
    return GUIDES.get(slug)
