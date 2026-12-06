# PicWise: the categories the site shows, a switch for each (rules)

Written 2026-11-23 (afternoon, Athens), on the owner's «Ναι ξεκινάς». **In force from its
deployment of 23/11 (section 10), on his «Ανέβασε ότι έχεις φτιάξει στο site ανέβασε όλες τις
υλοποιήσεις» (18:25 Athens): the list's switch (`"on"` at the top of `data/category_switches.json`)
is true.** Turned off again only on his word.

Each rule names whose it is:

- **Owner**: his words, with the day.
- **Proposed**: written here so that his decisions work; his to change (section 3.2 lists
  them, each a line of the list he can turn).

## Σύνοψη για τον ιδιοκτήτη

- **Τι κάνει.** Ένα αρχείο με μία γραμμή για κάθε κατηγορία και υποκατηγορία της Google
  (419 γραμμές), με ελληνικό όνομα και ✅ ή ❌. Ένα προϊόν φαίνεται μόνο όταν η κατηγορία που
  του έδωσε το AI είναι ανοιχτή, μαζί με όλες όσες είναι από πάνω της. Αν κλείσεις μια
  κατηγορία, κλείνουν και όλες οι υποκατηγορίες της.
- **Τι μένει** (όσα αποφάσισες στις 22 και 23/11): σπίτι & κήπος (συσκευές, κουζίνα,
  φωτισμός, κήπος, ασφάλεια σπιτιού), έπιπλα, εργαλεία, τεχνολογία με τα κομμάτια
  υπολογιστή και τις βάσεις τηλεόρασης, φωτογραφικές, ρούχα και παπούτσια, κοσμήματα και
  ρολόγια, τσάντες, γυαλιά ηλίου, ζώνες, καπέλα, κασκόλ και γάντια, παιχνίδια, αθλητικά,
  βιντεοπαιχνίδια, αρώματα, λάστιχα αυτοκινήτου.
- **Μεγάλες κατηγορίες που δεν είχαμε συζητήσει** (23/11): σε ρώτησα για όλες. Άνοιξαν τα
  αθλητικά και, από το αυτοκίνητο, μόνο τα λάστιχα. Έμειναν κλειστά τα βιβλία, μουσική &
  ταινίες, τρόφιμα & ποτά, τέχνες & χόμπι, γραφική ύλη, επαγγελματικός εξοπλισμός,
  προϊόντα ενηλίκων και θρησκευτικά. Από εδώ και πέρα, καμία μεγάλη κατηγορία δεν κλείνει
  χωρίς να σε ρωτήσω.
- **Τι φεύγει:** όλα τα υπόλοιπα, και μέσα στις κατηγορίες που μένουν τα αξεσουάρ, τα
  αναλώσιμα και τα ανταλλακτικά (καλώδια, φορτιστές, μπαταρίες, θήκες, προστατευτικά οθόνης,
  τηλεχειριστήρια, μελάνια, λουράκια ρολογιών, εσώρουχα και κάλτσες, είδη τζόγου κ.λπ.).
- **Ελάχιστη τιμή (24/11):** κάθε κατηγορία έχει δικό της κατώτατο ποσό (πεδίο `min`, σε λίρες, 95 γραμμές:
  π.χ. αρώματα £10, καναπέδες £100, παπούτσια £15, κινητά £50; οθόνες £40 και καναπέδες £100 από £60 και £150 στις 24/11 το απόγευμα, αφού φάνηκαν πραγματικά προϊόντα κάτω από αυτά). Προϊόν κάτω από αυτό δεν φαίνεται πουθενά.
  Μια υποκατηγορία χωρίς δικό της ποσό παίρνει της κατηγορίας από πάνω της. Υπάρχει και στις κλειστές, για
  όταν ανοίξουν. Η αρχική σου λέξη, 23/11, ήταν «Κανένα όριο σε αυτό το επίπεδο»· στις 24/11: «κανένα προϊόν
  μέσα στα αρώματα δεν μπορεί να έχει λιγότερο από 10 λίρες ... όλες τις κατηγορίες και υποκατηγορίες ... ένα
  ελάχιστο ποσό», και στην πρόταση «Τα εγκρίνω όπως είναι».
- **Πού μπαίνει:** στην προετοιμασία της νύχτας, πριν από όλα τα άλλα όρια. Το όριο των
  20.000 ανά κατάστημα και το 15% ανά κατηγορία μετράνε μόνο όσα μένουν, και το bot δεν
  χάνει χρόνο σε προϊόντα που φεύγουν.
- **Προϊόν χωρίς κατηγορία ακόμα:** δεν το αποφασίζει η λίστα. Το κρατούν οι έλεγχοι μέχρι
  να πάρει κατηγορία από το AI, όπως και σήμερα.
- **Όταν κάποιος ψάχνει κάτι που δεν καλύπτουμε:** κάτω από το «No products found» γράφει τι
  καλύπτει το PicWise.
- **Ο γενικός διακόπτης** είναι ανοιχτός από το «ανέβασε» σου της 23/11 (18:25). Κάθε βράδυ
  μετριέται πόσα προϊόντα έχει κάθε γραμμή.
- **Αν ξανακλείσει μετά το «ανέβασε»:** τα προϊόντα γυρίζουν σταδιακά, όσο τα ξαναελέγχει το
  bot, όχι την ίδια μέρα.
- **Μέχρι το διαχειριστικό:** κάθε αλλαγή στη λίστα περνάει με ένα «ανέβασε», όπως οι άλλοι
  διακόπτες.
- **Οι κλειστές κατηγορίες κλείνουν εντελώς (4/12: «Ωραία να κλείσουν εντελώς αυτές»· φτιάχτηκε
  5/12, δεν έχει ανέβει):** ένα είδος που όλες οι κατηγορίες του είναι κλειστές (σάουνες, τόνερ,
  χαλιά, φορτιστές, εκτυπωτές ετικετών...) δεν φαίνεται πουθενά, όποια κατηγορία κι αν του έδωσε το
  AI, και η αναζήτησή του δεν δείχνει άλλα προϊόντα στη θέση του. Στον κατάλογο της 4/12 φεύγουν
  557 (από 108.342), τα 394 εκτυπωτές ετικετών (ενότητα 11).

## 1. What it is for

**Owner, 2026-11-22** (a conversation, "just talking, building nothing"): «Τι θα έλεγες άμα
κάναμε λίγο πιο συγκεκριμένες τις κατηγορίες για παράδειγμα αυτές που είναι που
προβληματικές τώρα ... να της αφαιρούσαμε τελείως». Which stay: «Σπίτι κήπος ...τεχνολογία ..ένδυση υπόδηση..
κρατάμε και τα δαχτυλίδια ρολόγια αξεσουάρ», then «Βάλε και παιχνίδια». The rule of the
subcategories: «Όλο το παιχνίδι είναι στις υπό κατηγορίες από κει μπορούμε να βγάλουμε
αρκετές οι οποίες έχουνε με κρίση [μικρής] αξίας προϊόντα ή προϊόντα τα οποία δεν μπορούν να
ταυτοποιηθούν εύκολα». Out: «Δεν θέλω τα βρεφικά»; «Και τα είδη pet shop έξω.. όπως και τα
είδη καλλωπισμού.. όλες αυτές οι αταξινόμοι της αηδίες έξω από το site»; «Καλώδια αντάπτορες
φορτιστές προστατευτικά οθόνες θήκες κινητών τηλεχειριστήρια μπαταρίες ραντάρ ... αηδίες
έξω». Agreed, line by line as proposed: furniture, tools and cameras in, luggage and baby out;
of home & garden appliances, kitchen, lighting, garden and home security in, cleaning and
consumables, decor, appliance parts, plants and seeds, smoking out; of electronics the
computer's parts (graphics cards, processors, SSDs, memory, keyboards, mice) in; of fashion
underwear and socks, baby clothes, costumes and shoe accessories out, watch straps, piercing,
key rings, hair accessories and small things out; of toys accessories, small toys and the
gambling Google files with games out; of furniture its accessories and baby furniture out; of
tools only the tools themselves («Ναι συμφωνώ»). Perfume kept from beauty: «Ωραία κρατάμε τα
αρώματα» (Claude had disagreed: perfume is the fourth of the UK's ten most searched, on the
home page's panel, and of high value with brands and barcodes).

**Owner, 2026-11-23**, asked of what had not been talked over: bedding, pools and hot tubs,
fireplaces and stoves, smoke and CO alarms out («Φεύγουν όλα αυτά»); video games, television
mounts, hats, scarves and gloves in, ink and toner out; no lowest price at this step
(«Κανένα όριο σε αυτό το επίπεδο»); and how: «Να δημιουργήσεις έναν διακόπτη για κάθε μία
κατηγορία και υποκατηγορία αυτής έτσι ώστε όταν φτιάξουμε το διαχειριστικό να μπορεί ένας
άνθρωπος με το χέρι να ανοίγει να κλείνει μία κατηγορία σκέψου έναν πρακτικό τρόπο χωρίς
πολλά μπερδέματα ή κώδικες». The way proposed (one file, a line a category, a Greek name, ✅
or ❌, one rule, every top line of Google's on it, each line's count each night, one switch
for the whole) and his «Ναι ξεκινάς».

**Owner, 2026-11-23, 18:16**, told after the look that car tyres left with the closed vehicles:
«Ποτέ δεν αποφασίσαμε ότι κλείνουμε τα λάστιχα και ποτέ δεν σου είπα εγώ κάτι τέτοιο». So it
was: the list kept only what he had named, and Claude had written "car" among "all the rest
leave" without asking of it apart. Asked then of every top category closed without being talked
over (18:20): of the vehicles «Μόνο τα λάστιχα»; sports opened («Αθλητικά»); media, food, arts and
hobbies, office supplies and business and industrial left closed («Καμία από αυτές»); mature and
religious, told and not asked, left closed. **From then: no top category is closed without his
word** (the rule the dashboard to come keeps too).

What it is not: the wrong products of a kind (tablets that are pills, watches that are straps
as a kind's search) are the kind's rules' (`PROJECT_RULES.md` 2, "The main kind only";
`docs/PICWISE_KIND_ITSELF_RULES.md`); asked on 22/11 whether a mechanism already did that, the
owner was told yes, and a lowest price per subcategory was kept for products of little value,
not for wrong ones. The owner, 22/11, on PicWise itself: it is not a price comparison site.

## 2. The list and its one rule

- **The file** (`data/category_switches.json`): `on`, the whole rule's switch (**Owner**,
  23/11: one switch over it all, false until his «ανέβασε»); `lines`, one line a category or
  subcategory of Google's taxonomy: `google` (the line, as Google writes it; the program reads
  it), `name` (in Greek, for the owner and the dashboard to come), `on` (true open, false
  closed), and on some lines `site` (the words a visitor is told). One line of the file a line
  of the list. **Proposed.**
- **The rule** (**Proposed**, his «Ναι ξεκινάς»): a product is shown only when the line the AI
  gave it (`ai_shelves`; the checks' rules 5.5) is under a top line of the list and no line
  of the list above it, its own included, is closed. A closed category closes everything
  under it; a level the list does not name takes its parent's word; a top line not on the
  list is closed (every top line of Google's is on it). Spaces and case do not count.
- **What the list does not decide**: a product the AI has given no line yet, a line "no line
  fits", a refusal, or a slip (`ai_shelves.SLIP_LINES`): the checks hold a new one at their
  gate until it has its line, and cut one with none (their rules 5.5). With no answers of the
  AI at all, or a list that cannot be read (a line twice, an `on` neither true nor false),
  nothing is decided and the night's note says why. The list never stops a night: should it
  fail, every product stays and the note gives the error's kind (`settle_or_keep`). **Proposed.**
- **Which line counts**: the AI's, for every product of either link (the same rule for both
  feeds, owner, 20/11), not the shop's own: the AI's line is the one the checks and the kinds'
  lists read.
- **Every subcategory listed where some are**: where the owner kept part of a category, every
  subcategory of it is a line of its own, so that the dashboard to come shows each one; one
  exception, a single line under the 80 tools (`Hardware > Tools > Lighters & Matches`).

## 3. What is closed

### 3.1 The owner's decisions

Read from the list itself; its test (`tests/test_picwise_category_scope.py`,
`test_the_owners_decisions_line_by_line`) pins them with the switch read as on.

- Open top lines: Home & Garden, Furniture, Hardware (its Tools only), Electronics, Cameras &
  Optics, Apparel & Accessories, Toys & Games, Sporting Goods (23/11), Software (Video Game
  Software only), Health & Beauty (Perfume & Cologne only), Vehicles & Parts (Motor Vehicle
  Tires only, 23/11).
- Closed top lines, by his words: Baby & Toddler («Δεν θέλω τα βρεφικά»), Animals & Pet
  Supplies («τα είδη pet shop έξω»), Luggage & Bags (22/11, read as out with the baby items and
  not contested since); asked on 23/11 18:20 and left closed: Media, Food, Beverages & Tobacco,
  Arts & Entertainment, Office Supplies, Business & Industrial; told then and left closed:
  Mature, Religious & Ceremonial.
- Inside the open ones, closed as he decided: the accessories, consumables and parts named in
  section 1, and the lines of 23/11.

### 3.2 Proposed, each a line he can turn

Lines his words did not name, set to follow them:

- In: camera lenses (of the cameras' accessories, the rest out); motherboards (Google files
  them under circuit boards, whose other lines are out); television mounts with every video
  accessory; uniforms and sleepwear among clothes; toy blasters, bath toys and ball pits among
  toys; dice and card games among games; every line of audio but its accessories; the
  communication lines but their accessories.
- Out: light bulbs (named with the consumables on 22/11) and lighting accessories; kitchen
  appliance accessories and food storage accessories; tool accessories; lighters and matches
  under tools; laptop, tablet and e-reader parts, input device accessories, USB hubs and
  server racks under computer components; development boards (Arduino and the like); GPS,
  marine electronics, radar, toll devices and arcade machines; computer software and digital
  goods; the photography studio and darkroom; weapon scopes; tripods; earmuffs, neck gaiters,
  balaclavas, neckties, cufflinks and the other small clothing accessories.

## 4. Where it stands in the night

- In the preparation (`state.prepare_feed_catalogue`), on every product a card can show,
  before anything counts products: the answers to "is it the kind itself", how many of a
  shop's products pass, the cap of a category, the bot's candidates and the AI's next
  questions see only what the list lets through. So a shop's 20,000 and a category's 15%
  are counted over the products that may be shown. **Proposed.**
- The cut products the feed still lists, which the bot asks again on their schedule (the
  checks' rules 8.1), are not those of a closed category (`category_scope.passing`): the
  bot's time goes to what may be shown. **Proposed.**
- Frozen with the code (`prepared_catalogue._FROZEN_FILES`): a change to the list prepares the
  catalogue again at the next deployment, as every switch does.
- With the switch off nothing leaves, and the night still counts (section 6).
- With it turned off after being on, what it closed comes back through the checks' gate, as
  candidates the bot asks, not at once (as for the shops' rule, the checks' rules 20.7.5).

## 5. What the site says

Under "No products found", after the two searches to try (owner, 13/11), with the switch on:
"PicWise covers home & garden, furniture, tools, electronics, cameras, fashion, jewellery &
watches, toys & games, sports & outdoors, video games, perfume and car tyres." Made of the `site` words of the open lines,
a line's left out where a line above it already says it, in the list's order
(`category_scope.site_words`). **Proposed** (the owner, 22/11, agreed to an honest line in
place of an empty page; the words are his to change). With the switch off, nothing changes.

## 6. The night's note and the health run

- The public note of the preparation (`prepared.json`, `categories`): whether applied; of the
  products a card can show, how many open, closed (or, the switch off, that it would close),
  with no line from the AI; each line of the list with how many products a card can show are
  under it and whether it is open; the shops it closes most of. The dashboard to come reads
  its counts here.
- The preparation's log: one line, `prepare_catalogue: the categories' list: ...`.
- The health run (`deployment/server/print_health.py`): one line, `categories: ...`.

## 7. The look before the «ανέβασε»

`.github/workflows/server-look-category-switches.yml`, run by pushing the work branch's head to
`claude/category-switches-look`; read-only, no shop asked, no AI. The catalogue prepared on
GitHub's runner from copies of what the server prepared from, the list's switch off (as the
site runs) and on, each with the two nights after (every candidate taken as asked and passed);
`deployment/server/look_shop_rule.py compare` sets them side by side (products per shop,
category and kind, the kinds that fall under 4, 24 and 100, every kind's own search and the 40
searches' first cards, the time and the memory); `deployment/server/look_category_switches.py`
prints each line of the list with its count and, of what the site shows today, what the list
would close, by line and by shop. What it found: section 9, once it has run.

## 8. What is built (2026-11-23)

- `data/category_switches.json`: the list, 419 lines (385 until 23/11 18:20), its switch false.
- `src/picwise_providers/category_scope.py`: the list read (again when it changes), the rule,
  the night (`settle`, `settle_or_keep`), the bot's cut products (`passing`), the site's words (`site_words`).
- `src/picwise_providers/state.py`: the list applied in the preparation.
- `tools/prepare_catalogue.py`: the cut products for the bot, the note's `categories`, the log's
  line.
- `src/picwise_providers/prepared_catalogue.py`: the list among the frozen files.
- `src/picwise_surface/reference.py`: the words under "No products found".
- `deployment/server/print_health.py`: the health run's line.
- `deployment/server/look_category_switches.py` and the look's workflow.
- `tests/test_picwise_category_scope.py`.

**Not built**: a lowest price per subcategory (the owner, 23/11: none at this step); the
dashboard, which will turn these same lines (until then a change is a commit and an
«ανέβασε»); the 15% and the 12,000 a category, which stay as they are until the look's
numbers say whether they should move.

## 9. What the look found

**The first look was of the list before the owner's answers of 23/11 18:20 (sports and tyres
closed then); the look of the list as it is now follows it (9.2).**

### 9.1 The list as built at `08c9dcc`

Run 45199357636 (`claude/category-switches-look` at `32f2478`, the list as built at `08c9dcc`),
23/11 from 14:55 UTC; read-only, no shop asked, no AI; the catalogue prepared on GitHub's runner
from the server's copies of 23/11, the list's switch off (as the site runs) and on.

- **Of what the site shows today**: of the 199,770 products, the list would close 86,745 and
  keep 113,010 (15 have no line from the AI). Of the 1,608,044 products a card can show,
  320,669 closed, 483,993 open, 803,382 with no line from the AI (not decided by the list: the
  checks hold them, 5.5).
- **The site, night by night**: the first night with the list on 113,026 products of 104 shops
  (199,770 of 132 with it off); the night after, every candidate taken as asked and passed,
  147,245 (215,873 off); two nights after 148,201 of 105 shops (219,962 of 134 off): about a
  third fewer than without it, once the bot has filled the places the list frees.
- **Closed most of what the site shows**: media 7,479, decor 6,345, ink and toner 4,566,
  vehicles (mostly tyres) 4,540, household supplies 4,165, food 3,894, arts and hobbies 3,145,
  office supplies 3,125, pet supplies 3,066, sports 2,857, mobile phone accessories 2,520, power
  2,017; each line's count is printed in the run's log ("each line of the list").
- **Shops**: 29 have no product two nights after (Tyres UK, Tirendo UK, and small shops of
  beauty, food and health); closed most: PCHUB.UK 9,391 (keeps 10,577), Plusshop UK 8,735,
  GamingKit 8,279, Bazta UK 8,036, InStock UK 6,583, MoreThisWay 5,341, Lets Buy Books 4,318
  (keeps 38).
- **The cap of a category**: 12,000 the most before and after; the 15% cut nothing more (what
  Claude had feared on 22/11 did not happen).
- **The kinds**: with no product 0 and 78, under 4 products 19 and 103, under 100 116 and 162,
  all of closed categories (tyres, cables, ink, bedding, backpacks, shampoo...); gaining:
  printer 172 to 1,058, headphones 1,914 to 2,737, camera 1,015 to 1,664, monitors, earrings,
  routers, televisions.
- **The 40 searches**: those of open categories the same or more (earrings 773 to 1,071,
  monitor +93, watches +55, smartphone +23); those of closed ones empty (car tyres, phone
  charger, shampoo, dog bed, backpack, suitcase).
- **Perfume**: 152 to 154; its first cards are body sprays at £0.95 to £2.49 (Plusshop UK,
  Bazta UK), the owner's own example of 22/11 (a deodorant among the colognes). A lowest price
  for perfume (£15, proposed on 22/11) would take them away; none at this step, his word.
- **Saunas** (979 to 16, under pools and spas) and **car tyres** (8,193 to 0): products of high
  value that leave by lines he closed; each opens again with its line.
- **The preparation**: 12.7 minutes and 13.87 GB with the list on (13.8 and 14.19 off).

### 9.2 The list with sports and tyres open

Not looked at, on the owner's word (23/11, 18:23): «Σταμάτα τη μέτρηση για οικονομία χρόνου δεν
με ενδιαφέρει». Its run (45215601358) was cancelled and nothing of it read. The numbers of 9.1
are of the list with sports and tyres closed: with them open the site keeps more of both.

## 10. The «ανέβασε» (23/11)

The owner, 23/11 18:25 Athens, after he had stopped the second look: «Ανέβασε ότι έχεις φτιάξει
στο site ανέβασε όλες τις υλοποιήσεις». The list's switch true (with `set` and `by`), the test
that pinned it off now pinning his word; deployed with what else waited on the work branch for his
«ανέβασε»: the mend of the places a full shop's own copies hold (the checks' rules 20.9). Two
deployments, for the server's memory (as on 22/11 and 23/11): first one that restarts the site
and prepares nothing, then the one that prepares. Task 6's switch stays false: its own look is not
built; he was told.

- **Tests before it**: every fast module on its own with the switch true, 356 modules, 3,422
  tests: 354 pass, 2 fail as known.
- **The restart** (`1d72786` on the site's branch, run 45216959687, 16:28 UTC): "not prepared
  again: the change does not concern the catalogue", the site restarted on the file in place.
- **The deployment** (`64ec701`, run 45219096369, release `20261123T164018Z-64ec701`): the bot
  stopped, the catalogue prepared in 30.6 minutes, peak 14.48 GB; the site restarted 17:13 UTC on
  it, 2.9 GB; 15 of 15 pages the same on the server and live, 12 of 12 searches the same cards.
- **The catalogue: 118,048 products of 109 shops** (199,771 of 132 that morning; the look of the
  list with sports and tyres closed had said 113,026 for the first night). The places the list
  frees fill as the bot checks its candidates, night by night.

## 11. The closed categories close completely (2026-12-04, built 2026-12-05, not deployed)

**Owner, 2026-12-04 17:08 Athens**, shown the closed categories (the 10 closed whole; beauty open for
perfume only, the car for tyres only, software for video games only; the consumables and accessories:
cables, chargers, ink and toner, phone cases, underwear and socks, linen, decor, plumbing, electrical;
231 lines): «Ωραία να κλείσουν εντελώς αυτές». No product of a closed line shows, whatever line the
category AI gave it.

### 11.1 Why products of closed categories were shown

The look of 4/12 (`deployment/server/look_kind_itself.py`, run 47288848739): 101 kinds every line the AI
chose for which the list closes, 557 products of 23 of them on the site (label printers 394, docking
stations 45, taps 33, saunas 18, toner 12, rugs 8...). The list reads one thing, the line the category
AI gave a product. Two ways let them through:

- **a far-off line, open**: saunas under "Sporting Goods > Exercise & Fitness > Exercise Bands", toner
  under "Electronics > Video", rugs under "Furniture > ... > End Tables", power banks under "MP3 Players",
  socks under "Horse Blankets & Sheets", a motorcycle helmet under "Climbing Harnesses";
- **a line kept open for one narrower line**: "Health & Beauty > Personal Care" is open because perfume
  under it is; a massager or a face cream filed at it is open with it.

Each kept its kind because the kinds' lists keep such a line as the kind's own where their check found
the kind's products there (`data/kind_lines/google_lines_by_kind.json`, `exact`: sauna holds "Exercise
Bands", toner "Video"). Some lines are right for the product while its kind is closed: label printers
under "Electronics > Print, Copy, Scan & Fax > Printers" (their kind's own line, "Label Makers", is in
Office Supplies, closed whole), M.2 drive docks under "Hard Drive Docks", garden taps under "Garden Hose
Fittings & Valves", a convex safety mirror under "Safety & Security Mirrors".

### 11.2 The mend, by cause (**Proposed**, to the owner's word)

- **The list's `kinds`** (beside `on`, in `data/category_switches.json`; true, his word, with
  `kinds_why`): a kind is **closed whole** when every line the AI chose for it (its own and its
  narrower kinds', not the lines its check added alone) is closed (`category_scope.closed_kind`); 101
  kinds on the list as it is.
- **In the night's preparation**, after each product's kinds are read and before the cap counts
  products (`state.prepare_feed_catalogue`, `category_scope.settle_kinds`): a product whose narrowest
  kinds are all closed kinds leaves, whatever line the AI gave it (a backpack is a bag: its narrowest
  kind decides; a product read as a closed kind and an open one beside it stays). The catalogue is cut,
  not judged again (the preparation stands near its 30 minutes). Nothing is decided without the AI's
  answers or the kinds' lists; a failure keeps every product and is noted.
- **The cut products the bot asks again** are not of them (`category_scope.passing`).
- **The search** (`search_selection._select_products_for_concept`): a closed kind's own products are the
  preparation's to leave out; no other product is put in its place: none of its broader kind ("backpack"
  answered with 106 handbags when the guard of 74b7172 emptied it) and none found by its words. The page
  says "No products found" and what PicWise covers (section 5).
- **The night's note** (`prepared.json`, `categories.kinds`): the kinds closed, the products of them
  closed, by kind and by shop; the preparation's log line, the health run's line "categories, the kinds
  closed whole".
- **Not closed**: a doubtful product (the kinds' lists took its kinds) whose own words read only as a
  closed kind: the two readings disagree; it is found by no search for its kind (11.3 counts them).
- **The way back**: `"kinds": false`, one commit and a deployment, only on his word; what it closed comes
  back through the checks' gate.

Built: `src/picwise_providers/category_scope.py`, `state.py`, `search_selection.py`,
`tools/prepare_catalogue.py`, `deployment/server/print_health.py`; the look
`deployment/server/look_closed_kinds.py` with `.github/workflows/server-look-closed-kinds.yml` (branch
`claude/look-closed-kinds-2026-12-05`); `tests/test_picwise_closed_kinds.py`.

### 11.3 What the look found (2026-12-05)

Run 47449495396 (`claude/look-closed-kinds-2026-12-05`), the server's catalogue prepared 4/12 04:46 UTC,
read-only, nothing asked of any AI, 124 s.

- **Products of a kind the list closes whole, on the site: 557** of 108,342, in 23 of the 101 kinds:
  label printers 394, docking stations 45, taps 33, saunas 18, toner 12, rugs 8, socks 6, mirrors 6, power
  banks 6, phone chargers 4, bedding 3, water pumps 3, wireless chargers 3, fire pits 2, backpacks 2,
  massagers 2, bed linen 2, towels 2, screen protectors 2, face cream, nail polish, hair dryer and
  motorcycle helmet 1 each. By shop: PCHUB.UK 213, GamingKit 200, Back to the Office 53, InStock UK 43,
  Steam & Oak 18, Tooled Up 15. None is read as a closed kind and an open one beside it.
- **The category AI's lines behind them**: 527 under an open line, 30 under a line kept open for a
  narrower one ("Printed Circuit Boards" 10, "Electronics > Audio" 7, "Hardware > Tools" 6, "Electronics
  > Print, Copy, Scan & Fax" 5, "Health & Beauty > Personal Care" 2); every one a line the kinds' lists
  keep as the kind's own (`exact`). **Most are lines that fit the product, not far-off ones:** 387 label
  printers under "Printers, Copiers & Fax Machines", 42 M.2 drive docks under "Hard Drive Docks", 27
  garden taps under "Garden Hose Fittings & Valves", 6 safety mirrors, 3 garden water pumps under
  "Watering & Irrigation", 2 racket bags, 2 yoga towels, about 10 garden saunas under "Outdoor
  Structures" and "Sheds": they leave because their kind is one he closed (label makers are in Office
  Supplies, closed whole; docks are computer accessories; taps plumbing). **Far off, about 60:** toner
  under "Printed Circuit Boards" and "Video", rugs under "End Tables", power banks under "MP3 Players",
  chargers under "Electronics > Audio", screen protectors under "Microphones", socks under "Horse
  Blankets", saunas under "Exercise Bands" and "Food Mixers", a motorcycle helmet under "Climbing
  Harnesses", nail polish under "Inner Tents", a hair dryer under "Floor & Carpet Dryers".
- **Doubtful products whose own words read only as a closed kind: 176** (socks 34, cables 25, curtains
  17, docking stations 15, phone chargers 10...). They stay: many are not the closed kind (an LED light
  curtain, gazebo curtains, a puzzle game named "Escape from the Aquarium", a toy pillow, a dressing
  table with its mirror, a hammer tool set), the two readings disagreeing; no search for their kind finds
  them.
- **Look 2b, a second way through, not mended** (run 47450315476, the same catalogue): 1,877 products
  are filed by the category AI at a line the list keeps open for narrower lines alone, the line itself
  saying nothing of which one ("Electronics > Communications > Telephony" 265, "Computer Components" 253,
  "Apparel & Accessories > Jewelry" 239, "Clothing" 142, "Electronics > Electronics Accessories" 113,
  "Toys & Games > Toys" 91, "Hardware > Tools" 91, "Hardware", "Electronics", "Cameras & Optics"...).
  1,286 of them have no kind (663) or a doubtful one (623): VoIP adapters, spare plastics, dust caps,
  LED light bulbs under "Electronics", a chocolate bar and a cookbook under "Hardware", a perfume under
  "Cameras & Optics", next to LED downlights and floodlights under "Home & Garden > Lighting"; the rest
  have an open kind (desk phones 124, tyres 83, toys 65, bracelets 39, earrings 36...). Neither line nor
  kind says whether such a product is of a closed line; a rule for them (shown only with an open kind,
  say) is the owner's to decide, and is put to him.
- **The catalogue with the mend**: 108,342 -> 107,785 products, 101 shops -> 101; 23 kinds left with no
  product, all closed ones; the open kinds that lose products: "bag" 2 (the racket bags), "helmet" 1
  (the motorcycle helmet).
- **The 40 searches**: "phone charger" 5 -> 0, "backpack" 1 -> 0, the rest the same; right of those
  judged 94.2% -> 94.3% (wrong 23 -> 22). **Every kind's first name** (312): 87.1% -> 87.7%; 30 change, 28
  left with no product, all closed kinds, among them "label printer" 232 -> 0, "docking station" 33 -> 0,
  "tap" 17 -> 0, "sauna" 16 -> 0, and "laptop bag" 106 -> 0, "car charger" 5 -> 0, "pillow", "duvet" and
  "bedspread" 4 -> 0 each, which answered with another kind's products in their place (the bags, the
  phone chargers, the bedding).
- **Again on the catalogue of 5/12 04:45 UTC** (run 47486916611): 552 leave (label printers 388, docking
  stations 46, taps 34, saunas 18, toner 12, rugs 8...), 108,052 -> 107,500 products, 101 shops; the 40
  searches 93.6% -> 93.8% (wrong 24 -> 23); every kind 86.9% -> 87.5%; the same 23 kinds left with none;
  183 doubtful products of closed kinds' words, 1,914 filed at a line kept open for narrower lines alone.
- **The preparation's time**: `settle_kinds` on 1.3 million products about 1.4 s (measured offline);
  the catalogue is cut, not judged again.
- **Tests**: `tests/test_picwise_closed_kinds.py` 20; the fast suite 379 modules, every one passes but
  the two known (one more failed in the session's own clock only: `test_picwise_shop_catalogue`'s sold-out
  test read the date in the machine's time zone, Athens there, and the code in UTC; it failed the same on
  the work branch before this change, between 00:00 and 02:00 Athens; mended the same night, the test
  reading the date in UTC as the code does).

## 12. The second reading of the broad lines (2026-12-07, built, NOT deployed, its switch false)

The owner, 2026-12-07 00:40 Athens, asked of the products with no kind on a broad line (the report of
6/12, question 2) whether the AI found them no category; told: it gave one, too broad ("Electronics",
"Hardware"), as the scan's question asks it ("as deep as the product's words allow; a shallower line
when the words do not say more"; Claude Haiku 5.5, effort low, 150 characters of the description), some
plainly wrong (a chocolate bar under "Hardware"). He recalled the cheap model first and a stronger one
after, automatically; that is the question "is it the kind itself" (task 6), switched off on his word of
4/12; the categories had Haiku alone, once. Proposed the same for the categories; his answer: «Ναι να το
φτιάξεις».

### 12.1 The rule (the owner's)

- **A broad line**: one the list keeps open while it closes a line under it ("Electronics" open, its
  cables closed; `Switches.general`, every level above a closed line, 35 on the list of 6/12): a product
  filed there is of none of the narrower lines, so the list cannot tell whether it is of a closed one
  (the look of 5/12, 2b: 1,877 products on the catalogue of 4/12, 1,914 on 5/12).
- **The second reading**: such a product is asked again by Claude Sonnet 5.5 (`picwise_ai.shelves`,
  `SECOND_MODEL`, effort low): the same question and tree, 400 characters of its description (160 the
  first), a note to go as deep as its words allow (`SECOND_NOTE`). Its answer is kept with the first line
  it was asked about (`second-answers.jsonl.gz`, beside the first answers); a key is asked again only when
  its first line changes, or it was refused fewer than twice.
- **What it does**: the list judges the product by the second line where it gave one about that first
  line (`category_scope.judged_levels`, in `settle` and `closes`): a closed line, or a price under the
  line's lowest, leaves; an open line, a broad line again or "no line fits" leaves it as it is. Nothing
  else reads the second line (the kinds, the cap's aisles and a shop's main category keep the first).
- **Automatic, each night**: the preparation names the shown products and the cap's next ones on a
  broad line the second reading has not answered (`checks_applied.second_items`, the job
  `second.jsonl.gz`, written every night, empty with nothing to ask); `picwise-shelves` asks them after the
  first reading, with those it has just put on a broad line, so a new product has both readings the same
  morning (`shelves_service.second_reading`), its own brake $2 a night (the first's stays $10).
- **Its switch**: the list's `second` (`data/category_switches.json`), false until the owner's
  «ανέβασε»; with it false nothing is named, asked or read. Frozen with the list: turning it prepares the
  catalogue again.

### 12.2 Seen in the night's note and the health run

The note's `categories.second` (on, answers kept, products judged by the second line, closed by it, by
line) and `night.json`'s `second` (named, asked, answered, no line fits, refused, left, cost, stopped); the
health run's lines "checks, the AI's categories, the second reading (...)" and "categories, the second
reading: N products judged by it, N of them closed (...)"; a stop at its brake passes a limit.

### 12.3 Before the «ανέβασε»

The products the site shows now are asked once from GitHub's runner (`deployment/server/second_shelves.py`,
`.github/workflows/ai-shelves-second.yml` on a push of `claude/shelves-second`): `DRY_RUN` `'yes'` counts
them and works out the cost; `'no'` asks them within its budget and puts the answers on the server in
their own file, which no code the site runs reads; it prints what they would do on the list (left out by
line, shop and kind, the cheapest of each; still broad; "no line fits"). The owner sees those numbers;
then the «ανέβασε»: the list's `second` true with his word in it, the work branch's head to the site's
branch (prepares again).

- **Tests**: `tests/test_picwise_shelves_second.py` (19: the broad line; the list's judgement on and off,
  the bot's cut products too; the answers' file; the naming; the morning's asking, a key asked again only
  about a new first line, the switch off, its brake; the request; the look's count and cost; the
  preparation on and off; the health run's lines).

### 12.4 What the asking found (2026-12-07, the catalogue of 6/12 after the four changes)

Run 47714150754 (`DRY_RUN` `'yes'`): of 72,200 products, **1,331 on a broad line** (892 questions):
Telephony 179, Jewelry 178, Computer Components 156, Clothing 133, Electronics Accessories 95, Lighting
81, Toys 67, Tools 59, Hardware 55...; doubtful 477, no kind 434, the rest of an open kind (desk phones
76, tyres 65, toys 46...); GamingKit 267, PCHUB.UK 198, MonsterPiercing 80, Finediam 78, MoreThisWay 77;
worked out about $1.16. Run 47714261077 (`DRY_RUN` `'no'` for that run only): 30 calls of Claude Sonnet
5.5, 892 answered (51 "no line fits"), none refused, **$1.15**, 1.3 minutes; the answers on the server
(`/srv/picwise/assist/shelves/second-answers.jsonl.gz`, read by no code the site runs yet). **What they
would do: 385 leave** (a closed line, or under its line's lowest price), 859 go to an open line, 35 stay
on a broad line, 52 "no line fits" (all of these stay as they are). Leaving, by line: body jewellery 76
(piercings, MonsterPiercing), computer case parts under their line's lowest price 31 (CoreParts, about
£18), socks 24, books and DVDs ("Media") 24, LED bulbs 19, novelties and party games ("Arts &
Entertainment") 14, laptop parts 14, printer parts and ink 13, photo frames and clocks ("Decor") 12,
cables 12, electrical caps and jacks 12, cufflinks 11, makeup 10, telephone accessories 9, computer
accessories 9...; by shop: GamingKit 94, MonsterPiercing 76, PCHUB.UK 67, Bare Kind Bamboo Socks 22,
MoreThisWay 21, Lets Buy Books 16, Simply LED 15; by kind: no kind 224, doubtful 150, toy 8, graphics
card 2, webcam 1 (those 11 not read one by one). The most common moves: jewellery to bracelets 77,
telephony to corded phones 70 and to mobile phones 60, clothing to shirts and tops 62, "Hardware" to
body jewellery 45.
