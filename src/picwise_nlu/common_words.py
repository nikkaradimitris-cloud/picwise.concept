"""English words that are spelt right and are no product, one or two letters from a product's name (27 December 2026).

A search corrects a word it does not know into the nearest name of the lexicon. Of the 40,000 most used English words 846 were
read so: "leopard" as a bodysuit, "tiger" as a tiller, "hamper" as a hammer, "bunny" as a pushchair, "collagen" as perfume. A word
of this list is read as it is, and where it names nothing the search looks for it in the titles.

Left out are the words people type for a product: "hover" (hoover), "earnings" (earrings), "beside table" (bedside table),
"lawn mover", "slow coker", "sweeter" (sweater), "trouser". When kinds are added to the lexicon, `tools/common_words_read_as_kinds.py` finds the new ones.
"""
from __future__ import annotations

SPELT_RIGHT = frozenset(
    """
    airports amplified antiviral aquarius armoured babel bachmann backseat bangs barbed barber barbers barclays barra
    battered battering battersea beats beattie beech begging being bella belle bello benched bending bends benning bering
    bernie besides bettering betting bidding biggs biker bikers biking billings binds biomarkers bitterness bladder bland
    blaze blazed blazes bleed bleeding bleeds blend blended blends bling blink blinks bloch bloggers blond blunder
    blunders blurring boiled boobs booed bookings booklets boomers booms boost boosts booth booths booty bottas boulders
    bouts bowers bowler bowlers brash brats breech breed breeders breeding breeds brees brock brothels brunette buddies
    budding buddy buffy bullies bully bullying bunch bunches bunnies bunny buttery butts cabernet cafes caliber cameroon
    campuses cannes captives cardinal cardinals carefree careless caress carol carrera carroll cartier casey cassie caste
    castes catheter cause causes caves cease ceases certain chalmers chambers changeable chara charged charitable charter
    charters chase chases chasm chats chico ching chinook choir choirs churches citywide clair clams classes cleanest
    cleanse cleansed cloister closeness clots clover clump clumps coach coaches coals coast coasts coates cocker coders
    coffers collagen collapses collects colleges collider colonies colorless comers comes comforted comma commands comme
    commenter commenters comments commuted commutes companies compaq compared compares competed compiles complies compose
    composer composers composure comprises comptroller compute computed comrades conch condition conditional conditioned
    conditions congolese connolly consults contains controlled controversy cookbooks cooked cookery coombs coors corrigan
    corset cough countess coven covert covet cries criss crouch crouched crunches cuddling cultivars cultivate cultivated
    curtail curtin cutler dapper dares daybreak daydream deems delights diced diggs dipper disappears disperse divas
    dobbs dolph donne downright draper dreamers drove droves drummers dryness ducks duets duress dwellers ealing easing
    eating emulator escorted facet facets fangs farewell fawcett feces fertilized filtering finns fireball flowered
    fodder folded followers foothills footsteps forest forests forrest fortress fortresses foundational founders fragrant
    frans frazer fringe fringes gameplay gardener gardeners gauss giles gilles gillette gills glover goodwood goulding
    grail grainger grander grandeur griggs grille grimm grins groove grooves grove groves haddock hairdresser
    hairdressers halfback halts hamper handbook handicap handsome hannibal hardball hardline hardwick hates header
    headers headless headlight headlights headline headlines headshot headstone healer healers heather helmut hesse
    hester highlight highlighted highlights hobbs hodge hodges holler holly homemade homepage homie homies homme hooker
    hookers hooper hooters hosts hotter hottie howdy howie hoyer hummer hyatt impactful innes insolent interpol involves
    irony jacked jagger jeanne joker jokers jumped keywords kindly kindness laborers laden lager lagging lagos laker
    lakers lambs lander landslide landslides later latte lattes lauder leanings leonard leonardo leopard leopards letting
    llama llamas loader loaders loathe lodgings logos loneliness lumps luncheon malek males manager managers mariners
    marked market marketers markets marques marquess marquette marquez marquis matters medicinal messaged messages
    microbes mille miller millers millimeter millimeters mince miner miners minor minors mistresses modes monitored
    monsters moose morse moser motorola mountainside moussa mousse mowed mufti nailed nanny napier naples natty navies
    omens owens paddock paine painter painters palatable palpable pansy panthers panty paolo parallel parallels parse
    passover patter patti pawns payments peasants pease peeps peers penchant penis pennant penny personas peter peters
    phoned phony piers pilot pilots pines pioneers pitfalls pitts placer planar plastered plated platte plots plumbers
    plunder plunged plunkett poets pokes polio polis polished polly polymers ponce ponder ponies ponte poole poorest
    popes porridge poses potable potters potts potus pours pratt prays premiers pride prides prime primed primes princess
    processed processes procession processions professor professors projected proms prone propagate propagated prosecutor
    prosecutors protests publisher publishers puddle puddles punisher punter punters purge purges pursue pursues puzzled
    quill quits radiated radiates radiation ranchers razer realtors reaper reassess refrigerated research researched
    researcher researchers researches retainer retainers reuters riffs ringo riveted robbed robben robbie robby robles
    rooster roosters roper roster rosters route routed routes sadder saeed safest sages sakes salle sanderson sandler
    sanger saunders saves scammer scammers scandal scandals scanned scares scariest scarlett scary scorer scorers
    scrolled scrum seaboard seater selves sender serve served serves setter setters settle settlement settlements
    settlers settles sever severing shaffer sharpened sharpness shatter shatters shaved shaven shearing shedding sheen
    shelling shelly shelved shielding shilling shipper shippers ships shire shiro shiver shivering shivers shone shook
    shoot shooter shooters shore shorty shotguns shouts showered shreds shuts simmering siren skilled skipper skips
    skittles slander slaps sleepover slipped slippery slits smelling smelting sneaked snickers snipe sniper snipers snort
    soars sodium sodom sofia soldiers spanned spelling spider spiders spock spooner spotter sprayed squatters stapleton
    starlight stave steed steelers steve still stills stockport stockton stoke stood stoop store stowe straighten
    straightened strangling stricter striker strikers stringer stripped stroll strolled stronger sucks summertime summit
    summits supplemental supplemented swaps swelling swingers tacky talbot taller tallies tally tapas teamsters teeny
    telephoned teller tellers tells tends tenet tenets tenth tenths terre terry tessa texts three threes thrillers tides
    tiger tigers tight tiled tilly tired toasted tommy toned tones tonne tonnes topsy torah torched torre torres toughest
    tracey tracy trained trainee trainees traitors traveling travelling trent trickier tricky trier trimmed tripped
    troops tully tyler tyrell undersea underway underwent unitary ventures videotape villains ville wales walled waller
    wally washed watched watcher watchers watchmen weekly weeks welded weller welles wider wilder willy winner winners
    wiped wiser witch witches woolly workbook worksheet wretch wretched
    """.split()
)
