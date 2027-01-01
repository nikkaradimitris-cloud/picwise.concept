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
from collections.abc import Sequence
from dataclasses import dataclass

READ_ON = "26 December 2026"
_READ_LATER = "27 December 2026"
_READ_LAST = "28 December 2026"
_READ_30 = "30 December 2026"
_READ_2027 = "1 January 2027"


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
    # The pages under it that it says nothing to: a man's sizes, under women's T-shirts.
    not_for: tuple[str, ...] = ()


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
    "heaters": Guide(
        heading="How many watts it takes to warm a room",
        says="Multiply the length of the floor by its width, in metres. The makers and shops of heaters give about "
        "100 watts for each square metre under an ordinary ceiling, less in a new home and more in an old one.",
        head=("Floor", "New home", "Average", "Old or draughty"),
        rows=(
            ("8 m\u00b2", "640 W", "800 W", "1,040 W"), ("12 m\u00b2", "960 W", "1,200 W", "1,560 W"),
            ("16 m\u00b2", "1,280 W", "1,600 W", "2,080 W"), ("20 m\u00b2", "1,600 W", "2,000 W", "2,600 W"),
        ),
        then="Worked out at 80, 100 and 130 watts. Plug a heater straight into the wall, never into an extension "
        "lead, keep it a metre from curtains, beds and clothes, and turn it off when you sleep.",
        read_at="Electric Radiator Shop, Homebuilding & Renovating and Ideal Home; the safety advice is Electrical "
        "Safety First\u2019s",
        figures=True,
        read_on=_READ_LAST,
    ),
    "electric-radiators": Guide(
        heading="Which rooms need more heat",
        says="Not every room is kept as warm. These are the watts a shop of electric radiators gives for each "
        "square metre of floor under a 2.4 m ceiling, and what they come to.",
        head=("Room", "Each m\u00b2", "A room of 12 m\u00b2"),
        rows=(
            ("Bathroom", "110 W", "1,320 W"), ("Living room", "100 W", "1,200 W"), ("Bedroom", "80 W", "960 W"),
            ("Kitchen", "60 W", "720 W"),
        ),
        then="Large windows and thin walls add to it. If a room falls between two sizes the larger one is the "
        "safer: its thermostat turns it down.",
        read_at="Appliances Direct and Electric Radiator Shop",
        figures=True,
        read_on=_READ_LAST,
    ),
    "divers-watches": Guide(
        heading="What 30 m, 100 m and 200 m on a watch mean",
        says="The metres are the pressure of a short test in a laboratory, not how deep you may go. This is what "
        "the jewellers and the makers say each is good for.",
        head=("On the watch", "Good for"),
        rows=(
            ("30 m or 3 ATM", "Rain and washing hands, not swimming"), ("50 m or 5 ATM", "Swimming, but no diving in"),
            ("100 m or 10 ATM", "Swimming and snorkelling"), ("200 m or 20 ATM", "Scuba diving"),
        ),
        then="A true diver\u2019s watch meets the standard ISO 6425, for which every single one is tested. Seals "
        "wear with age, so an old watch may keep out less than its number says.",
        read_at="Goldsmiths, F.Hinds, Timex, Gear Patrol and Wikipedia",
        read_on=_READ_LAST,
    ),
    "work-lights": Guide(
        heading="How many lumens a work light needs",
        says="Lumens say how much light comes out. Too little throws hard shadows where you work; too much, close "
        "up, dazzles.",
        head=("Work", "Lumens"),
        rows=(
            ("Looking closely: under a sink, a fuse box", "300\u2013600"), ("A room, a garage, a car", "1,000 or more"),
            ("Outdoors, a building site", "1,000\u20133,000"),
        ),
        then="IP44 keeps splashes out and is usually enough indoors. For dust and rain look for IP54 at the least, "
        "better IP65.",
        read_at="Ledlenser, Tooled-Up and Rapid",
        figures=True,
        read_on=_READ_LAST,
    ),
    "torches": Guide(
        heading="What IP44, IP54 and IP67 on a torch mean",
        says="The first number is about dust, the second about water: the higher, the more it keeps out. Most LED "
        "hand torches give 200 to 500 lumens, one for a key ring about 75.",
        head=("Mark", "Dust", "Water"),
        rows=(
            ("IP44", "Keeps out larger bits only", "Splashes"), ("IP54", "Mostly kept out", "Splashes"),
            ("IP65", "Kept out", "A jet of water"), ("IP67", "Kept out", "A short time under water"),
            ("IP68", "Kept out", "Longer, as its maker says"),
        ),
        then="An X in place of a number, as in IPX8, means that part was not tested.",
        read_at="Ledlenser and Tooled-Up",
        read_on=_READ_LAST,
    ),
    "soft-toys": Guide(
        heading="Before you give a small child a soft toy",
        says="What the safety charities and gov.uk tell buyers to look at. Under three, everything goes in the "
        "mouth.",
        head=("Look at", "Because"),
        rows=(
            ("The UKCA or CE mark", "With it the maker says the toy meets the rules"),
            ("The age on the label", "Under three, small parts can choke"),
            ("Eyes, nose and seams: tug them gently", "What comes off can be swallowed"),
            ("Fur and hair", "What sheds can choke too"), ("Ribbons and cords", "Loose or long ones are a danger"),
        ),
        then="The Lion Mark is on the toys of the members of the British Toy and Hobby Association, who promise to "
        "meet the safety rules.",
        read_at="RoSPA, the Child Accident Prevention Trust, Trading Standards and gov.uk",
        read_on=_READ_LAST,
    ),
    "jigsaw-puzzles": Guide(
        heading="How much table a jigsaw needs",
        says="These are Ravensburger\u2019s sizes when finished. Other makers\u2019 are close, but a puzzle of 500 "
        "large pieces can be as big as one of 1,000: the box gives its own.",
        head=("Pieces", "Finished, about"),
        rows=(
            ("500", "49 \u00d7 36 cm"), ("1,000", "70 \u00d7 50 cm"), ("1,500", "80 \u00d7 60 cm"),
            ("2,000", "98 \u00d7 75 cm"),
        ),
        then="Leave as much room again for the loose pieces. For a child, go by the age on the box.",
        read_at="Ravensburger and CEWE",
        figures=True,
        read_on=_READ_LAST,
    ),
    "swing-and-slide-sets": Guide(
        heading="Where to put a swing or a slide",
        says="What the makers and sellers of garden play sets in the UK ask for.",
        head=("What", "How it should be"),
        rows=(
            ("Clear space all round", "2 m, with no fence, wall or washing line"),
            ("Under it", "Grass, play bark or rubber; never concrete or paving"), ("The ground", "Level"),
            ("Its feet", "Anchored as its instructions say"),
        ),
        then="Only the anchors go in concrete, below the level of the ground, never the play area. Look on the "
        "label for the age and the most it carries.",
        read_at="TP Toys, Dunster House, Rebo and Active Garden",
        read_on=_READ_LAST,
    ),
    "bedside-tables": Guide(
        heading="How high a bedside table should be",
        says="Measure from the floor to the top of the mattress. A table level with it, or up to 5 cm higher, is the one you reach "
        "lying down.",
        head=("Top of the mattress", "The table"),
        rows=(
            ("50 cm", "50\u201355 cm"), ("55 cm", "55\u201360 cm"), ("60 cm", "60\u201365 cm"), ("65 cm", "65\u201370 cm"),
            ("70 cm", "70\u201375 cm"),
        ),
        then="Worked out from that rule. Most bedside tables are 55 to 70 cm high; a deep mattress can ask for 75 to 80 cm.",
        read_at="Ideal Home and Feather & Black",
        figures=True,
        read_on=_READ_30,
    ),
    "coffee-tables": Guide(
        heading="What size of coffee table suits your sofa",
        says="Measure the sofa first: how long it is, and how high its seat stands from the floor.",
        head=("Of the table", "How it should be"),
        rows=(
            ("Its height", "Level with the sofa\u2019s seat, or up to 5 cm lower"),
            ("Its length", "Half to two thirds of the sofa\u2019s"),
            ("From the sofa", "30 to 45 cm, so that you reach your cup"),
            ("Round the rest of it", "60 to 75 cm, to walk past"),
        ),
        then="Most coffee tables are 40 to 46 cm high. Of a corner sofa take the longer side.",
        read_at="Oak Furnitureland and OKA",
        read_on=_READ_30,
    ),
    "wardrobes": Guide(
        heading="How deep a wardrobe has to be for hangers",
        says="An adult\u2019s hanger is 42 to 45 cm wide. With clothes on, it needs 50 to 55 cm inside, so most wardrobes are about "
        "60 cm from front to back.",
        head=("Depth outside", "What hangs in it"),
        rows=(
            ("45 to 50 cm", "A tight fit: coats may not hang straight"),
            ("About 60 cm", "Everything, behind doors that open out"),
            ("62 to 65 cm", "Everything, behind sliding doors: their tracks take 5 to 8 cm"),
        ),
        then="Doors that open out need 50 to 60 cm of clear floor in front of them.",
        read_at="Furniture.co.uk and Houzz",
        read_on=_READ_30,
    ),
    "desks": Guide(
        heading="How high a desk should be for your height",
        says="With your elbows bent at a right angle, the top of the desk comes just under them. The sellers of desks do not quite "
        "agree on the centimetres, so here is what they cover.",
        head=("You are", "Sitting", "Standing"),
        rows=(
            ("168 cm (5ft 6in)", "64\u201367 cm", "94\u2013103 cm"), ("173 cm (5ft 8in)", "65\u201369 cm", "99\u2013105 cm"),
            ("178 cm (5ft 10in)", "67\u201371 cm", "104\u2013109 cm"), ("183 cm (6ft)", "69\u201373 cm", "109\u2013112 cm"),
            ("188 cm (6ft 2in)", "71\u201375 cm", "113\u2013114 cm"), ("193 cm (6ft 4in)", "72\u201377 cm", "119 cm"),
        ),
        then="Most fixed desks are 71 to 76 cm high. If yours is too high for you, raise the chair and put your feet on a footrest.",
        read_at="CMD, FlexiSpot and Fellowes",
        figures=True,
        read_on=_READ_30,
    ),
    "bunk-beds": Guide(
        heading="Before a child sleeps in the top bunk",
        says="What the shops of beds in the UK tell parents.",
        head=("What", "How it should be"),
        rows=(
            ("Age, in the top bunk", "Six or over"),
            ("In the top bunk", "One child at a time"),
            ("Its mattress", "No thicker than 15 cm, so that the rails stay high enough"),
            ("Its rails", "On both sides, 16 cm or more above the mattress"),
            ("From the mattress to the ceiling", "60 cm at the least; 84 to 91 cm to sit up in"),
        ),
        then="The standard for bunk beds is BS EN 747: look for it on the shop\u2019s page, and for the weight each bunk carries.",
        read_at="Dreams and Bensons for Beds",
        read_on=_READ_30,
    ),
    "wall-lights": Guide(
        heading="How high to put a wall light",
        says="The top of the light goes at eye level or just above, so that the bulb does not dazzle.",
        head=("Where", "How high"),
        rows=(
            ("Living room and hall", "150 to 170 cm from the floor"),
            ("One from the next", "2.5 to 3 m apart"),
            ("At the bed", "About as high as your shoulders when you sit up"),
            ("Each side of a bathroom mirror", "At eye level"),
        ),
        then="Under a high ceiling put it two thirds of the way up the wall. Near a basin or a bath it needs an IP number for its zone.",
        read_at="Pooky and Jim Lawrence",
        read_on=_READ_30,
    ),
    "kitchen-lights": Guide(
        heading="2,700K or 4,000K: what the K on a bulb means",
        says="It is the colour of the light, not how strong it is. The lower the number the yellower the light, the higher the whiter "
        "and then the bluer.",
        head=("On the box", "Looks", "Used in"),
        rows=(
            ("2,700K", "Warm white, yellowish", "Living rooms and bedrooms"),
            ("3,000K", "Warm white", "Kitchens and shower rooms"),
            ("4,000K", "Cool white", "Worktops, desks, bathrooms"),
            ("5,000\u20136,500K", "Daylight", "Mirrors, garages, close work"),
        ),
        then="A kitchen can have both, on two switches: a cool light over the worktop and a warm one for the evening.",
        read_at="Homebuilding & Renovating and Ideal Home",
        read_on=_READ_30,
    ),
    "outdoor-lights": Guide(
        heading="Which IP number an outdoor light needs",
        says="Its second digit says how well the light keeps out water: the more the rain reaches it, the higher it has to be. The "
        "shops of lights do not all ask the same, so here is what they cover.",
        head=("Where it goes", "Look for"),
        rows=(
            ("Under a porch or a roof", "IP23 or IP44"),
            ("On an open wall", "IP44, or IP65 where the rain drives at it"),
            ("Standing by a path", "IP65"),
            ("Set in the ground or a drive", "IP65 at the least, better IP67"),
            ("By a pond, and in it", "IP67 by it, IP68 under the water"),
        ),
        then="Have a registered electrician fit a light that is wired to the mains.",
        read_at="Lights.co.uk and Simple Lighting",
        read_on=_READ_30,
    ),
    "picture-lights": Guide(
        heading="How wide a picture light should be",
        says="Go by the picture without its frame. Half as wide is the usual rule; a third can do for a small one, and a large one "
        "asks for up to two thirds.",
        head=("The picture", "The light"),
        rows=(
            ("40 cm wide", "13\u201320 cm"), ("60 cm", "20\u201330 cm"), ("80 cm", "40 cm"), ("100 cm", "50\u201367 cm"),
            ("120 cm", "60\u201380 cm"),
        ),
        then="Worked out from that rule. It goes over the middle of the picture, 15 to 17 cm above the frame.",
        read_at="Jim Lawrence and Lyco",
        figures=True,
        read_on=_READ_30,
    ),
    "plant-pots": Guide(
        heading="Plant pot sizes: litres in centimetres",
        says="Nurseries name a pot by the litres it holds, shops by the centimetres across it. These are the round pots plants are "
        "sold in.",
        head=("Litres", "Across the top", "High"),
        rows=(
            ("1", "13 cm", "11 cm"), ("2", "17 cm", "13 cm"), ("3", "19 cm", "15 cm"), ("5", "22.5 cm", "18 cm"),
            ("7", "25 cm", "20 cm"), ("10", "28 cm", "22.5 cm"), ("15", "33 cm", "30 cm"), ("20", "35.5 cm", "32.5 cm"),
            ("30", "41 cm", "36 cm"), ("40", "50 cm", "45 cm"),
        ),
        then="Makers differ by a little. For a square or a long planter multiply its inside length, width and height in centimetres and "
        "divide by 1,000: those are its litres.",
        read_at="Jacksons Nurseries and Johnsons Nurseries",
        figures=True,
        read_on=_READ_30,
    ),
    "run-flat-tyres": Guide(
        heading="How far a run flat tyre goes after a puncture",
        says="Its stiff sides carry the car when the air is gone, so that you reach a garage without changing a wheel by the road.",
        head=("What", "The rule"),
        rows=(
            ("How far", "50 miles at the most"),
            ("How fast", "50 mph at the most"),
            ("The car", "Needs a working pressure warning (TPMS): you may not feel the puncture"),
            ("With ordinary tyres", "Not mixed: they steer and brake differently"),
            ("After the puncture", "Most are replaced, not repaired"),
        ),
        then="Its maker may allow less. On its side look for Run-Flat, RFT, SSR or ROF.",
        read_at="the RAC and Blackcircles",
        read_on=_READ_30,
    ),
    "tvs": Guide(
        heading="How far to sit from a TV",
        says="The finer the picture, the nearer you can sit. For a 4K TV Currys gives 1 to 1.5 times the size of the screen; for an HD "
        "one Which? gives the distance of each size.",
        head=("Screen", "4K", "HD"),
        rows=(
            ("43 inch", "1.1\u20131.6 m", "2.5 m"), ("50 inch", "1.3\u20131.9 m", "2.7\u20133 m"),
            ("55 inch", "1.4\u20132.1 m", "3.4\u20133.7 m"), ("65 inch", "1.7\u20132.5 m", "4 m"),
            ("75 inch", "1.9\u20132.9 m", "4.6 m"),
        ),
        then="The distances for 4K are worked out from that rule. Measure from where your head will be, not from the front of the sofa.",
        read_at="Currys and Which?",
        figures=True,
        read_on=_READ_30,
    ),
    "100ml-perfumes": Guide(
        heading="How long a bottle of perfume lasts",
        says="One spray is about a tenth of a millilitre or a little less: 10 to 15 sprays from each millilitre.",
        head=("Bottle", "Sprays", "At 4 a day"),
        rows=(
            ("30 ml", "300\u2013450", "2\u00bd\u20134 months"), ("50 ml", "500\u2013750", "4\u20136 months"),
            ("100 ml", "1,000\u20131,500", "8\u201312 months"),
        ),
        then="Worked out from that. Once opened, a scent usually keeps for one to three years.",
        read_at="Marc-Antoine Barrois and Scento",
        figures=True,
        read_on=_READ_30,
    ),
    "belts": Guide(
        heading="What size of belt you need",
        says="Take the waist of your trousers in inches and add two: that is the size of the belt. Between two sizes take the larger.",
        head=("Trousers", "Belt", "By letter"),
        rows=(
            ("W30", "32 in, 81 cm", "S"), ("W32", "34 in, 86 cm", "S or M"), ("W34", "36 in, 91 cm", "M or L"),
            ("W36", "38 in, 97 cm", "L or XL"), ("W38", "40 in, 102 cm", "XL"), ("W40", "42 in, 107 cm", "XL"),
        ),
        then="Men\u2019s sizes. The letters are those of two sellers, who do not quite agree: go by the inches.",
        read_at="Dents and ASOS",
        figures=True,
        read_on=_READ_30,
    ),
    "network-switches": Guide(
        heading="PoE, PoE+ and PoE++: how much power each gives",
        says="A switch with PoE feeds what is plugged into it through the same cable as the data, so that a camera or a phone needs no "
        "socket near it.",
        head=("Name", "From each port", "Enough for"),
        rows=(
            ("PoE (802.3af)", "15.4 W", "Desk phones, simple cameras"),
            ("PoE+ (802.3at)", "30 W", "Wi-Fi access points, cameras that turn"),
            ("PoE++ (802.3bt)", "60 or 90 W", "Wi-Fi 7 access points, large screens, tills"),
        ),
        then="Some of it is lost in the cable. A switch of a higher kind feeds the lower ones too. Its page also says how much it gives "
        "in all: add up what your devices take.",
        read_at="Omada by TP-Link and NETGEAR",
        read_on=_READ_30,
    ),
    "drills": Guide(
        heading="Which drill goes through what",
        says="For most small jobs at home a drill driver is enough. A combi drill adds a hammer action for brick, which you turn off for "
        "tiles and thick metal. For concrete, or many holes in hard brick, take an SDS drill: it strikes harder and can chisel too.",
        head=("Drill", "Wood, thin metal, plasterboard", "Brick", "Concrete"),
        rows=(
            ("Drill driver", "Yes", "No", "No"),
            ("Combi drill", "Yes", "Yes", "Falls short"),
            ("SDS drill", "Not what it is for", "Yes", "Yes"),
        ),
        then="Of a cordless one, see on the shop\u2019s page whether its battery and charger come with it.",
        read_at="Screwfix and Toolstation",
        read_on=_READ_30,
    ),
    "socket-sets": Guide(
        heading="Which drive of socket set you need",
        says="The drive is the square that joins the ratchet to the socket. It is given in inches even on a metric set. The larger it "
        "is, the harder you can pull; the smaller, the tighter the space it goes into.",
        head=("Drive", "In mm", "What it is for"),
        rows=(
            ("1/4 inch", "6.4", "Small nuts and bolts, tight spaces"),
            ("3/8 inch", "9.5", "The one in between, the most useful at home"),
            ("1/2 inch", "12.7", "Wheel nuts and other tight ones, sockets of 8 to 32 mm"),
            ("3/4 inch", "19.1", "Large nuts that need more force, sockets of 19 to 50 mm"),
        ),
        then="A socket with six points holds a tight nut firmly; one with twelve goes on more easily and rounds it sooner. An impact "
        "wrench needs impact sockets.",
        read_at="RS and Parkers",
        read_on=_READ_30,
    ),
    "golf-club-sets": Guide(
        heading="Which golf club is for which shot",
        says="The number of degrees is the club\u2019s loft, how far its face leans back: the more of it, the higher the ball flies and the sooner it lands.",
        head=("Club", "Loft", "What it is for"),
        rows=(
            ("Driver", "8\u00b0 to 12\u00b0", "The first shot of a long hole, off a tee"),
            ("Fairway woods", "14\u00b0 to 23\u00b0", "Long shots from the grass"),
            ("Hybrid", "That of the iron it replaces", "In place of a 3 or 4 iron, and easier to hit"),
            ("Irons, 5 to 9", "27\u00b0 to 43\u00b0", "About 170 yards with the 5, 130 with the 9"),
            ("Wedges", "46\u00b0 to 60\u00b0", "The last 100 yards, and out of bunkers"),
            ("Putter", "Hardly any", "Along the green, into the hole"),
        ),
        then="The rules allow 14 clubs in the bag. To begin, one of each kind is enough.",
        read_at="Sports Direct and Golf Care",
        read_on=_READ_2027,
        not_for=(
            "golf-balls", "golf-bags", "golf-trolleys", "golf-gloves", "golf-jackets", "golf-polo-shirts", "golf-headcovers", "golf-grips", "golf-travel-covers",
            "golf-putting-mats", "golf-training-aids",
        ),
    ),
    "armchairs": Guide(
        heading="How much room an armchair needs",
        says="Mark its width and its depth on the floor with tape, then walk around the mark: that is the room it will take.",
        head=("What", "How much"),
        rows=(
            ("Most armchairs, wide and deep", "80 to 90 cm"),
            ("A wide one, for one and a half", "114 to 125 cm wide, about 90 cm deep"),
            ("Room to walk around it", "70 to 75 cm"),
        ),
        then="Sit in it if you can. Its height is right for you when your feet reach the floor and your back and legs make an L.",
        read_at="Swyft and HSL",
        read_on=_READ_2027,
    ),
    "golf-drivers": Guide(
        heading="What shaft flex suits your swing",
        says="The faster you swing, the stiffer the shaft. One too stiff for you sends the ball too low and costs you yards. A golf "
        "shop\u2019s launch monitor reads your speed in a few swings.",
        head=("Speed of your driver", "Flex", "On the shaft"),
        rows=(
            ("Under 72 mph", "Ladies", "L"),
            ("72 to 83 mph", "Senior", "A"),
            ("84 to 96 mph", "Regular", "R"),
            ("97 to 104 mph", "Stiff", "S"),
            ("105 mph and over", "Extra stiff", "X"),
        ),
        then="A guide, not a rule: makers\u2019 flexes differ, so between two try both.",
        read_at="MyGolfSpy and GOLF Magazine",
        read_on=_READ_30,
    ),
    "golf-wedges": Guide(
        heading="What loft each wedge has",
        says="See first what your pitching wedge is: modern sets make it as strong as 43\u00b0. The next wedge fills the jump from "
        "there to the sand wedge, so that no distance is left without a club.",
        head=("Wedge", "Loft", "What it is for"),
        rows=(
            ("Pitching", "43\u00b0 to 47\u00b0", "Full shots at the green, long chips"),
            ("Gap", "48\u00b0 to 52\u00b0", "Between the pitching and the sand wedge"),
            ("Sand", "54\u00b0 to 58\u00b0", "Bunkers, pitches, chips"),
            ("Lob", "58\u00b0 to 64\u00b0", "High, short shots to a near flag"),
        ),
        then="With a traditional set of irons, 50\u00b0 and 56\u00b0 beside the pitching wedge leave even gaps.",
        read_at="MyGolfSpy and GOLF Magazine",
        read_on=_READ_30,
    ),
    "putters": Guide(
        heading="What length of putter to choose",
        says="Most putters are 33, 34 or 35 inches long, and 34 is the one most golfers use. Your height is only where to start: the right "
        "length lets your arms hang and brings your eyes close to straight above the ball.",
        head=("Length", "Whom it suits"),
        rows=(
            ("33 inch", "Shorter than average"),
            ("34 inch", "Average height, up to about 5ft 10in"),
            ("35 inch", "Taller than that"),
        ),
        then="To check, stand as if to putt and drop a ball from the bridge of your nose. Where it lands nearer to you than the middle of the "
        "putter\u2019s face, a shorter one may help; farther away, a longer one.",
        read_at="Golf Monthly and Clarkes Golf",
        read_on=_READ_30,
    ),
    "safes": Guide(
        heading="What a safe\u2019s cash rating means",
        says="The grade a safe was tested to says how much cash an insurer may cover in it, and usually ten times as much in jewellery and "
        "other valuables. One that does not meet your insurer\u2019s terms may leave you without cover.",
        head=("Grade", "Cash", "Valuables"),
        rows=(
            ("S1", "\u00a32,000", "\u00a320,000"),
            ("S2", "\u00a34,000", "\u00a340,000"),
            ("Grade 0", "\u00a36,000", "\u00a360,000"),
            ("Grade 1", "\u00a310,000", "\u00a3100,000"),
            ("Grade 2", "\u00a317,500", "\u00a3175,000"),
            ("Grade 3", "\u00a335,000", "\u00a3350,000"),
        ),
        then="Ask your insurer before you buy: the figures are a guide and no promise to pay, and a small safe often has to be fixed to the "
        "floor or the wall. S1 and S2 are of the standard EN 14450, the grades from 0 up of EN 1143-1.",
        read_at="Howden Insurance and Lock & Key",
        figures=True,
        read_on=_READ_30,
    ),
    "ladders": Guide(
        heading="What EN 131 on a ladder means",
        says="It is the standard new ladders are made to, in two kinds. Look for the word on the label before you buy one for work.",
        head=("What", "Professional", "Non-professional"),
        rows=(
            ("Where", "At work, and at home", "At home, now and then: never at work"),
            ("Most it holds", "150 kg", "150 kg"),
            ("Loaded in its test", "50,000 times", "10,000 times"),
        ),
        then="The 150 kg is you, your clothes, your tools and what you carry. A ladder of 3 m or more that leans has a wider foot. Classes 1 "
        "and 3 are the old ones, no longer sold.",
        read_at="the Ladder Association and Zarges",
        read_on=_READ_30,
    ),
    "tyres": Guide(
        heading="How to read a tyre\u2019s size",
        says="It is on the side of the tyres you have now, after the maker\u2019s name, and in your car\u2019s handbook. Take 205/55 R16 91V:",
        head=("On the tyre", "What it says"),
        rows=(
            ("205", "How wide the tyre is, in millimetres"),
            ("55", "How high its side is: 55% of the width"),
            ("R", "Radial, the commonest way a tyre is built"),
            ("16", "The wheel it goes on, in inches"),
            ("91", "The most it can carry: 615 kg"),
            ("V", "The fastest it is made for: 149 mph"),
        ),
        then="The first four have to match. Of the last two take no less than the handbook gives: tyres of one size differ there, and each "
        "size\u2019s own page says what its tyres carry.",
        read_at="Auto Express and Kwik Fit",
        read_on=_READ_2027,
    ),
    "beds": Guide(
        heading="How wide a room a bed needs",
        says="Leave about 60 cm at each side you get out of, to walk and to make the bed, and 50 to 55 cm at its foot.",
        head=("Bed", "Its mattress", "Wall to wall"),
        rows=(
            ("Single (3ft)", "90 cm", "210 cm"),
            ("Small double (4ft)", "120 cm", "240 cm"),
            ("Double (4ft6)", "135 cm", "255 cm"),
            ("King size (5ft)", "150 cm", "270 cm"),
            ("Super king (6ft)", "180 cm", "300 cm"),
        ),
        then="Worked out as the mattress and 60 cm at both sides; the frame adds a few centimetres. With one side against the wall take 60 cm "
        "off. Drawers under a bed need room to pull out.",
        read_at="Bensons for Beds and Houzz",
        figures=True,
        read_on=_READ_2027,
    ),
    "dining-chairs": Guide(
        heading="What height of dining chair goes with your table",
        says="Measure from the floor to the underside of the table\u2019s top and take away 25 to 30 cm. That is how high the seat should be, "
        "with room left for your legs.",
        head=("What", "How much"),
        rows=(
            ("A dining table", "74 to 76 cm high"),
            ("A dining chair\u2019s seat", "43 to 48 cm high"),
            ("From the seat to the underside of the top", "25 to 30 cm"),
            ("Along the table, for each person", "About 60 cm"),
        ),
        then="A chair with arms goes under only if they are lower than the top\u2019s underside, with a few centimetres to spare.",
        read_at="Argos and Lakeland Furniture",
        read_on=_READ_2027,
    ),
    "mattresses": Guide(
        heading="How firm a mattress suits your weight",
        says="Go by your weight first, then by how you sleep: a little softer if you lie on your side, so that your shoulder and hip sink in, "
        "firmer on your back or your front.",
        head=("Your weight", "Firmness", "Out of 10"),
        rows=(
            ("Under 57 kg (9 st)", "Medium soft to medium firm", "3\u20136"),
            ("57 to 101 kg (9 to 16 st)", "Medium firm", "5\u20137"),
            ("Over 101 kg (16 st)", "Firm", "7\u20139"),
        ),
        then="An indication, not a rule. Most mattresses are due to be replaced after 7 to 10 years.",
        read_at="Bensons for Beds and John Lewis",
        read_on=_READ_2027,
    ),
    "side-tables": Guide(
        heading="How high a side table should be",
        says="It should meet what stands beside it, so that you put a cup down without reaching up or bending over. Measure from the floor.",
        head=("Where it stands", "Its height"),
        rows=(
            ("Beside a sofa or an armchair", "Level with the arm, or within 5 cm of it"),
            ("The same, for a lamp", "Up to 5 cm over the arm"),
            ("Beside a bed", "About level with the top of the mattress"),
        ),
        then="For most sofas that is 50 to 60 cm, but arms can be as high as 80: measure yours. If none is close enough, take the lower one.",
        read_at="Ideal Home and OKA",
        read_on=_READ_2027,
    ),
    "ceiling-lights": Guide(
        heading="What size of ceiling light suits a room",
        says="Under a ceiling of 2.3 m or less take one that sits flat against it. At 2.4 m it may drop a little; from 2.6 m there is room for a "
        "pendant.",
        head=("The room", "The light, across"),
        rows=(
            ("Up to 3 m by 3 m", "30 to 45 cm"),
            ("3 to 5 m wide", "45 to 60 cm"),
            ("Larger, or open plan", "Over 60 cm, or several"),
        ),
        then="A rule of thumb. Another gives a larger light: the room\u2019s length and width in feet, added up and read as inches, so 56 cm for 10 ft "
        "by 12 ft. Too small is the commoner mistake.",
        read_at="Universal Lighting and Homes & Gardens",
        read_on=_READ_2027,
        not_for=("ceiling-spotlights", "outdoor-ceiling-lights"),
    ),
    "hoop-earrings": Guide(
        heading="What size of hoop is small, and what is large",
        says="Hoops are sold by how wide they are across, in millimetres. Small and large do not mean the same at every jeweller.",
        head=("Across", "Called", "Where it hangs"),
        rows=(
            ("8 to 14 mm", "Huggie", "Close round the lobe"),
            ("15 to 20 mm", "Small", "Just under the lobe"),
            ("20 to 35 mm", "Medium", "Clear of the ear"),
            ("Over 35 mm", "Large", "Well below the ear"),
        ),
        then="Two jewellers\u2019 sizes put together; they differ by a few millimetres. For a second hole in the lobe take a huggie.",
        read_at="Monica Vinader and Blue Nile",
        read_on=_READ_2027,
    ),
    "garden-furniture": Guide(
        heading="Which garden furniture can stay out all winter",
        says="Hardwood can. Everything else lasts longer in a shed, or under a cover that lets the damp out.",
        head=("Made of", "In winter", "Through the year"),
        rows=(
            ("Hardwood, such as teak", "Can stay out, its feet off wet ground", "Wash once a year. It turns silver grey"),
            ("Softwood, such as pine", "Under shelter", "Preservative stain or paint, once a year"),
            ("Iron and steel", "Under shelter: rusts where its coat is broken", "Treat any rust; repaint every 2 to 3 years"),
            ("Aluminium", "Covered. No rust, but a wind can carry it off", "Wash with soapy water"),
            ("Plastic", "In a shed: left out, it turns brittle", "Wash with soap and water"),
            ("Rattan and its likes", "Under shelter or a cover", "Hose down, scrub with warm soapy water"),
        ),
        then="Tilt what stays out, so that the rain runs off it.",
        read_at="the RHS and Which?",
        read_on=_READ_2027,
    ),
    "shoes": Guide(
        heading="UK shoe sizes in European ones and in centimetres",
        says="Stand on a sheet of paper with your heel against a wall, mark the end of your longest toe and measure from the paper\u2019s edge. "
        "Measure both feet and go by the longer.",
        head=("UK", "Men\u2019s EU", "Women\u2019s EU", "Your foot"),
        rows=(
            ("4", "\u2013", "36\u201337", "22.5 cm"),
            ("5", "38\u201339", "37\u201338", "23.1\u201323.5 cm"),
            ("6", "39\u201340", "38\u201339", "24.1 cm"),
            ("7", "40\u201341", "39\u201340", "24.8\u201325.1 cm"),
            ("8", "41\u201342", "40\u201341", "25.7\u201325.9 cm"),
            ("9", "42\u201343", "41\u201342", "26.7 cm"),
            ("10", "43\u201344", "42\u201343", "27.3\u201327.6 cm"),
            ("11", "44\u201345", "43\u201344", "28.3\u201328.8 cm"),
        ),
        then="Two shops\u2019 charts put together. Trainers run to higher European numbers than these: their makers\u2019 own charts are on the page of "
        "trainers.",
        read_at="Foot Locker and Primark",
        figures=True,
        read_on=_READ_2027,
    ),
    "t-shirts": Guide(
        heading="What chest a man\u2019s S, M, L and XL are made for",
        says="The same letter is not the same size in two shops. Measure round your chest and go by the centimetres.",
        head=("Size", "At ASOS", "At Primark"),
        rows=(
            ("S", "91\u201396 cm", "91\u201396 cm"),
            ("M", "96\u2013101 cm", "96.5\u2013101.5 cm"),
            ("L", "101\u2013106 cm", "104\u2013109 cm"),
            ("XL", "106\u2013111 cm", "112\u2013117 cm"),
            ("XXL", "111\u2013116 cm", "119.5\u2013124.5 cm"),
        ),
        then="The shop\u2019s own page has the chart of the shirt you are looking at.",
        read_at="the two shops\u2019 own charts",
        figures=True,
        read_on=_READ_2027,
        not_for=("womens-t-shirts", "womens-polo-shirts", "womens-track-tops"),
    ),
    "hoodies": Guide(
        heading="What the gsm of a hoodie tells you",
        says="It is how much a square metre of its cloth weighs, in grams. As a rule, the heavier the cloth, the warmer the hoodie.",
        head=("Cloth", "gsm", "What for"),
        rows=(
            ("Light", "Up to 280", "Sport and mild days"),
            ("Middle", "280\u2013350", "Most hoodies and sweatshirts, and under a jacket"),
            ("Heavy", "350 and over", "Cold weather"),
        ),
        then="Makers draw the lines a little differently: one calls 320 heavy. The thickest are 400 to 500 and over.",
        read_at="Printful and Gymshark",
        read_on=_READ_2027,
    ),
    "trousers": Guide(
        heading="Men\u2019s trouser sizes in inches and in centimetres",
        says="Trousers are sold by the waist in inches, or by a letter. Measure round your waist where you wear them.",
        head=("Size", "Waist", "In cm"),
        rows=(
            ("XS", "28\u201330 in", "71\u201376 cm"),
            ("S", "30\u201332 in", "76\u201381 cm"),
            ("M", "33\u201335 in", "84\u201389 cm"),
            ("L", "36\u201339 in", "91\u201399 cm"),
            ("XL", "40\u201342 in", "102\u2013107 cm"),
        ),
        then="The leg is measured on its inside: short is 30 in (76 cm), regular 32 in (81 cm), long 34 in (86 cm). Shops differ a little: see the "
        "chart on the shop\u2019s page.",
        read_at="Primark and ASOS",
        figures=True,
        read_on=_READ_2027,
        not_for=("womens-trousers", "womens-joggers", "womens-shorts"),
    ),
    "floor-lamps": Guide(
        heading="How tall a floor lamp should be",
        says="Sit down where the lamp will stand: the bottom of the shade should be level with your eyes, or above them.",
        head=("What", "How much"),
        rows=(
            ("Most floor lamps, without the shade", "About 160 cm"),
            ("Small ones, without the shade", "About 100 cm"),
            ("What the shade adds", "About 40 cm"),
            ("A shade in proportion", "A quarter of the height up to the bulb"),
        ),
        then="Under a low ceiling a very tall lamp looks out of proportion. For a living room take a bulb of 2,700K to 3,000K, a warm white.",
        read_at="Pooky and Jim Lawrence",
        read_on=_READ_2027,
    ),
    "spanners": Guide(
        heading="Which spanner fits which bolt",
        says="The M number of a bolt is how thick its thread is, in millimetres. A spanner is sold by the width of the head it grips, and that is more.",
        head=("Bolt", "Spanner"),
        rows=(
            ("M4", "7 mm"), ("M5", "8 mm"), ("M6", "10 mm"), ("M8", "13 mm"), ("M10", "16 or 17 mm"), ("M12", "18 or 19 mm"), ("M16", "24 mm"), ("M20", "30 mm"),
        ),
        then="Of two sizes, the smaller fits bolts made to the newer standard (ISO), the larger those of the older one (DIN). Both are still sold.",
        read_at="Rapid Electronics and Heamar",
        figures=True,
        read_on=_READ_2027,
        not_for=("adjustable-spanners",),
    ),
    "angle-grinders": Guide(
        heading="115, 125 or 230 mm: which angle grinder to buy",
        says="The size is that of its disc. A larger one cuts deeper, and is heavier, slower and less precise.",
        head=("Disc", "Cuts to", "What for"),
        rows=(
            ("115 mm", "30 mm", "Trimming, sharpening, small areas"),
            ("125 mm", "38 mm", "Regular small jobs, cutting and sanding metal"),
            ("230 mm", "70 mm", "Brick, masonry, dense metal"),
        ),
        then="Hold it with both hands, leave its guard on and wear goggles, and a dust mask for brick or stone. Take a disc made for what you cut, of the "
        "grinder\u2019s own size, and marked with a speed (RPM) no lower than the grinder\u2019s: the wrong one can shatter.",
        read_at="Screwfix, Toolstation and Bosch",
        read_on=_READ_2027,
    ),
    "screwdrivers": Guide(
        heading="Which screwdriver fits which screw",
        says="Look into the head of the screw. Phillips and Pozidriv are both a cross and not the same: each slips in the other\u2019s screws.",
        head=("In the screw\u2019s head", "Screwdriver"),
        rows=(
            ("One straight slot", "Slotted, or flat"),
            ("A cross", "Phillips"),
            ("A cross with fine lines between its arms", "Pozidriv (PZ)"),
            ("A star of six points", "Torx, by its number: T20"),
            ("A hole of six sides", "Hex"),
        ),
        then="For work near electricity take one marked VDE: it is tested for up to 1,000 volts. Turn the power off all the same.",
        read_at="Screwfix and Toolstation",
        read_on=_READ_2027,
    ),
    "video-games": Guide(
        heading="What the PEGI number on a game means",
        says="It is the youngest age a game is meant for. A UK shop may not sell one marked 12, 16 or 18 to a child who is younger.",
        head=("Number", "What may be in it"),
        rows=(
            ("3", "For everyone: comical violence at most"),
            ("7", "Sounds or scenes that may frighten, mild and unrealistic violence"),
            ("12", "Fantasy violence that looks real, mild swearing"),
            ("16", "Blood, strong language, drugs, crime"),
            ("18", "Killing and injury shown as horror, sexual violence"),
        ),
        then="Since June 2026 a new game can be given its number for what it sells too: 16 at least where you pay for a prize without knowing what "
        "it is (a loot box).",
        read_at="Parent Zone, GOV.UK and the law firm RPC",
        read_on=_READ_2027,
    ),
}


def joined(text: str) -> str:
    """A number kept on one line with its unit: "90 cm" is not cut after the 90."""
    return re.sub(r"(?<=\d) (?=(?:cm|mm|m|kg|in|inch|oz|ATM|MB|W|watts|volts|lumens|hours)\b)", "\u00a0", text)


def guide_of(slug: str) -> Guide | None:
    """The guide of a page, by its address; None for the pages that have none."""
    return GUIDES.get(slug)


# Kinds whose question another kind's guide answers: a sweatshirt is of a hoodie's cloth.
_ANSWERED_AT = {
    # Furniture: what goes through a door, what can tip, what a seat or a table measures.
    "sofa-beds": "sofas", "chairs": "armchairs", "wooden-chairs": "dining-chairs", "metal-chairs": "dining-chairs", "stools": "bar-stools", "bar-tables": "bar-stools",
    "bookcases": "chests-of-drawers", "shelving": "chests-of-drawers", "storage-cabinets": "chests-of-drawers", "display-cabinets": "chests-of-drawers",
    "end-tables": "side-tables", "nesting-tables": "side-tables", "round-tables": "dining-tables", "oak-tables": "dining-tables", "walnut-tables": "dining-tables",
    "marble-tables": "dining-tables", "glass-tables": "dining-tables", "black-tables": "dining-tables", "white-tables": "dining-tables",
    # Lights: how bright, how warm, how high, how far from the rain.
    "desk-lamps": "table-lamps", "reading-lamps": "table-lamps", "rechargeable-lamps": "table-lamps", "uplighters": "floor-lamps", "bedroom-lights": "ceiling-lights",
    "living-room-lights": "ceiling-lights", "dining-room-lights": "pendant-lights", "spotlights": "kitchen-lights", "ceiling-spotlights": "kitchen-lights",
    "brass-lights": "kitchen-lights", "chrome-lights": "kitchen-lights", "crystal-lights": "kitchen-lights", "glass-lights": "kitchen-lights", "rattan-lights": "kitchen-lights",
    "vintage-lights": "kitchen-lights", "bulkhead-lights": "outdoor-lights", "solar-lights": "outdoor-lights", "outdoor-ceiling-lights": "outdoor-lights",
    # What is worn.
    "sweatshirts": "hoodies", "polo-shirts": "t-shirts", "quarter-zips": "t-shirts", "track-tops": "t-shirts", "mens-jackets": "t-shirts", "joggers": "trousers",
    "shorts": "trousers", "womens-t-shirts": "dresses", "womens-jackets": "dresses", "skirts": "dresses",
    "blouses": "dresses", "crop-tops": "dresses", "vest-tops": "dresses", "womens-trousers": "jeans", "huggie-earrings": "hoop-earrings", "gold-earrings": "gold-rings",
    # Sports, tools, computers.
    "weight-plates": "barbells", "golf": "golf-club-sets", "golf-shoes": "shoes", "golf-trousers": "trousers", "golf-shorts": "trousers", "golf-hats": "hats", "golf-beanies": "hats",
    "ratchets": "socket-sets", "torque-wrenches": "socket-sets", "impact-wrenches": "socket-sets", "impact-drivers": "drills", "desktop-pcs": "laptops", "motherboards": "ram",
    "ip-phones": "network-switches", "wifi-access-points": "network-switches",
}


def guide_led_to(path: Sequence[str]) -> str | None:
    """The page whose guide a page without its own leads to, by the addresses of the pages from its department down to itself: the nearest above
    it that has one, or that is answered at another kind's; None where that guide says nothing to it."""
    for slug in reversed(path):
        there = slug if slug in GUIDES and slug != path[-1] else _ANSWERED_AT.get(slug)
        if there is not None and there != path[-1]:
            return None if set(GUIDES[there].not_for) & set(path) else there
    return None
