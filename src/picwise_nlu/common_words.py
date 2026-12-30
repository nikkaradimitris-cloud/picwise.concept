"""English words that are spelt right and are no product, one or two letters from a product's name (27 December 2026).

A search corrects a word it does not know into the nearest name of the lexicon. Of the 40,000 most used English words some 950 were
read so: "leopard" as a bodysuit, "tiger" as a tiller, "hamper" as a hammer, "bunny" as a pushchair, "collagen" as perfume. A word
of this list is read as it is, and where it names nothing the search looks for it in the titles.

Makers' names stand among them (Dior, Doro, Dr Martens, Red Wing, Spode): one letter from a door, a spade or wine. Since 30 December so do
Berghaus (glassware), Helly Hansen (heels), Haier (a hammer), Belling (bedding), Silverline (a silver ring), Kettler (a kettle), Homebase (a
safe), Baccarat Rouge (a bar cart), Vans' Old Skool (a stool), and the words "taupe" (tape), "bagless" (a bracelet) and "tulle" (tiles).
So do all the words of two titles or more that were still read as another thing (look 181, 10,780 words typed alone): Fellowes (flowers),
Spinnaker (a speaker), Ninja Gaiden (a garden), "smock" (socks), "sds" (ssds), "boxed" (boxers), and the lines of lamps.

Since 28 December the colours, the woods and the plain describing words that stood before a thing and turned it into another are here
too: "navy bag" was a nappy bag, "teal towels" tea towels, "pine cabinet" a filing cabinet, "copper bag" a cooler bag, "slim shorts" swim
shorts, "sturdy table" a study's desk. Each stands in the titles of the shops, counted (look 125). Not "short", which is shorts to some, nor
what is typed for the thing itself: "strong lights", "metre saw", "chief knife", "alley wheels", "alan key", "silicon gun".

Left out are the words people type for a product: "hover" (hoover), "earnings" (earrings), "beside table" (bedside table),
"lawn mover", "slow coker", "sweeter" (sweater), "trouser". When kinds are added to the lexicon, `tools/common_words_read_as_kinds.py` finds the new ones.
"""
from __future__ import annotations

SPELT_RIGHT = frozenset(
    """
    navy teal copper gray pine slim ruby teen teens pale teak terra sage sturdy rotating charming five ford baggy flowerbomb spicebomb male tone poppy bloom
    dusk diver mono worn buff coal cola stunning cole hardy harry thea coop hutch kennel her miss
    aired airports amplified antiviral aquarius armoured asses babel bachmann backdoor backseat bangla bangs barbed
    barber barbers barclays barra barrington baseless bassett battered battering battersea bears beats beattie beech
    begging being bella belle bello benched bending bends benning bering berks bernie besides bettering betting
    bidding biggs biker bikers biking billings binds biomarkers bitterness bladder bland blaze blazed blazes bleed
    bleeding bleeds blend blended blends bling blink blinks bloch bloggers blond bloodbath blunder blunders blurring
    boiled boils boneless boobs booed bookings booklets boomers booms boost boosts booth booths booties booty bottas
    boulders bounties bouts bowel bowels bowers bowie bowler bowlers bowles brady brand brandi brando brands brandt
    brash brats breech breed breeders breeding breeds brees brock brothels brunette buddies budding buddy buffy
    bullies bulls bully bullying bunch bunches bunnies bunny buttery butts byers cabernet cafes caliber cameraman
    cameroon campuses cannes captives cardinal cardinals carefree careless caress carol carrera carroll carthage
    cartier casey cassie caste castes catheter cathy cause causes caves cease ceases certain chalmers chambers
    champaign changeable chara charged charitable charter charters chase chases chasm chats chico ching chinook
    choir choirs churches cinder cipher citywide clair clams classes cleanest cleanse cleansed click clicks cloak
    cloister closeness clots clover clump clumps coach coaches coals coast coasts coates cocker cocks coders coffers
    collagen collapses collects colleges collider colonies colorless comers comes comforted comma commands comme
    commenter commenters comments commuted commutes companies compaq compared compares competed compiles complies
    compose composer composers composure comprises comptroller compute computed comrades conch condition conditional
    conditioned conditions congolese connolly consults contains controlled controversy cookbooks cooked cookery
    coombs coors corrigan corset cough countess coven covert covet cries criss crouch crouched crunches cuddling
    cultivars cultivate cultivated curtail curtin cutler dapper dares darth datasets daybreak daydream deems
    delights diarrhea diced diggs dior dipper disappears disperse divas dobbs dolph donne doorman doorways doris
    dormant dorms doro downright dr draper dreamers drove droves drummers dryness ducks duets duress dwellers ealing
    easing eating emulator escorted facet facets fangs farewell fawcett feces fenced fertilized fetching filtering
    finns fireball flames florian flowered flowery fodder folded follower followers foothills footsteps forest
    forests forrest fortress fortresses foundational founders fragrant frans frazer fringe fringes frontier
    frontiers gameplay gardener gardeners gauss generate generated generates generation generations giles gilles
    gillette gills ginny glover goodwood goulding grail grainger grander grandeur greenleaf griggs grille grimm
    grins groove grooves grove groves guitarist haddock hairdresser hairdressers hairless hairline halfback halts
    hamper handbook handicap handmade handsome hannibal hardball hardline hardwick hatched hatcher hatchery hates
    header headers headless headlight headlights headline headlines headshot headstone healer healers heals heather
    hella hello hells helms helmut helps hesse hester highlight highlighted highlights highness hills hitchens hobbs
    hodge hodges holler holly homemade homepage homie homies homme hooker hookers hooper hooters hosts hotter hottie
    howdy howie hoyer hulls hummer hyatt impactful innes insolent interpol involves irony jacked jagger jeanne joker
    jokers journalism journalist journeys jumped kettering keywords kindly kindness laborers laden lager lagged
    lagging lagos laker lakers lambs laminated lander landslide landslides langer larger later latte lattes lauder
    leanings leonard leonardo leopard leopards letting lifeless llama llamas loader loaders loathe lodgings logos
    loneliness lumps luncheon malek males manager managers mariners marked market marketers markets marques marquess
    marquette marquez marquis matters medicinal messaged messages microbes mille miller millers millimeter
    millimeters mince minced miner miners minor minors mistresses modes monitored monsters moose morse moser
    motorola mountainside moussa mousse mowed mufti nailed nanny napier naples natty navies omens owens paddock
    paine painter painters pairings palatable palate palpable pansy panthers panting panty paolo parallel parallels
    parenting parke parkes parma parse passover patter patti pawns payments peace peasants pease peeps peers pence
    penchant pending penis pennant penning penny personas peter peters petty phoned phony piers pigments pilot
    pilots pinching pines pioneers pitfalls pitts placer planar plastered plata plated plato platt platte plots
    plumbers plunder plunged plunkett poets pokes polio polis polished polly polymers ponce ponder ponies ponte
    poole poorest popes porridge porter porters poses posner posted postures potable potters potts potus pours
    powerfully pratt prays premiers pride prides prime primed primes princess processed processes procession
    processions professor professors projected proms prone propagate propagated prosecutor prosecutors prospect
    protests publisher publishers puddle puddles punisher punter punters purge purges pursue pursues pushy puzzled
    quill quits radiated radiates radiation radius ranchers ratio ratios razer realtors reaper reassess redefine
    referring refrigerated research researched researcher researchers researches retainer retainers reuters riffs
    ringo riveted roars robbed robben robbie robby robles rooster roosters roper roseanne roster rosters route
    routed routes sadder saeed safest sages sakes salle sanderson sandler sanger saunders saves scammer scammers
    scandal scandals scanned scares scariest scarlett scary scorer scorers scratchy scrolled scrum seaboard seater
    selves sender serve served serves setter setters settle settlement settlements settlers settles sever severing
    shaffer sharpened sharpness shatter shatters shaved shaven shearing shedding sheen shelling shelly shelved
    shielding shilling shimmering shipper shippers ships shire shiro shiver shivering shivers shone shook shoot
    shooter shooters shore shorty shotguns shouts shoved showered shreds shudder shuts simmering sings sinus siren
    skilled skimming skipper skips skittles slade slander slaps sleek sleepover sleet slimming slipped slippery
    slits sludge smelling smelting sneaked snickers snipe sniper snipers snort soars sodium sodom sofia softly
    softness soldiers spanned spare spares spate spelling spider spiders spock spode spooner spotter sprayed
    squatters stapleton starlight stave steed steelers steve still stills stink stinks stirring stockport stockton
    stoke stood stoop store stowe straighten straightened strangling stricter striker strikers stringer stripped
    stroll strolled stronger stutter sucks summertime summit summits supplemental supplemented sutter swaps swarming
    swearing swelling swingers swinging swirling synthesis synthesise synthesised synthesize synthesized tacky taker
    takers talbot taller tallies tally tanker tankers tapas taped tapped teamsters teaspoons teeny telephoned teller
    tellers tells tends tenet tenets tenth tenths terre terry tessa texts three threes threw thrillers throes thrown
    ticker tides tiger tigers tight tiled tilly tired title titles toasted tommy toned tones tonne tonnes topsy
    torah torched torre torres toughest tracey tracy trained trainee trainees traitors trams tranny trans traveling
    travelling treatises trent trickier tricky trier trimmed trinkets triplets tripped troops tucker tully twilight
    tyler tyrell undersea underway underwent unitary valle ventures videotape villains ville wales walled waller
    wally walmart washed watchdog watched watcher watchers watchman watchmen weekly weeks welded weller welles whine
    whines whiskers whitening whiteside wider wilder willy winchester wing wings winks winner winners winnie wiped
    wiser witch witches witness wives woolly workbook worksheet wretch wretched wynne
    derbyshire dressage locke locked melee miles moles muddle mullen muller muses myles oxfordshire rainbow rainbows
    homebase berghaus helly hansen haier belling silverline kettler gardena worx gola crocs baccarat taupe bagless skool miffy tulle nappa jigger
    multicolor multicolour strider paintable fulton tyrus gardenia change pleasure pleasures mousetrap
    cased marquise casafan bodylovin icone multibox gallet hoofer keychron dione bover spinnaker lambretta scrunchems tirrel soren hillbrush starlock
    freelight fellowes vigor roseline paradiso treeline crompton tuneable tunable sunbreak dewlight headlands planex trimless whiteline flowerful broca
    boxed bellis lengo hatto stacooler smock ballo powerplant sandblasted metalfigs spintires homefront britop divian spiner radia charmer piana pianosa
    chopper constable supersoft sds gaiden marching bridgeton
    """.split()
)
