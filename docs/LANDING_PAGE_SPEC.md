# Landing Page Specification

## Purpose

Landing pages must terminate search intent quickly by presenting decision-ready outputs.

## Above-the-Fold Requirements

Must include, immediately visible:
- query confirmation text
- 4 primary choice cards
- 1 visually emphasized recommended card
- the counter ("4 of 45")
- clear CTA on each card

Must not include:
- heavy hero that pushes choices below fold
- empty search-like first state
- an infinite scroll that loads on its own ("More" is a button the buyer presses)

## Search Box

Added on 2026-10-16 by the owner.

- As the buyer types, the likely word is completed in faint letters; a tap fills it in.
- Word suggestions appear below from the first letter and narrow with each letter
  ("l" -> laptop, lamp).
- A microphone: the buyer speaks and the words are written.
- Below the box: trends; a tap puts the word in the box and shows the products.
- Trends state only what is known (ANTI_FAKE): seasonal picks labelled as such at first,
  then the most frequent searches on PicWise. "What people buy" only once real
  purchase data exists.
- While a search runs, a loading screen shows, and the results may follow within about
  4 s; never a deliberate delay. Changed on 2026-11-12 by the owner («δεν μου αρέσει να λέει ψάχνω από τόσα προϊόντα φτιάξε απλά ένα όμορφο φόρτωμα»): it names
  no number and narrates no step, only the PicWise mark in a turning ring. Until then it
  said "searching N shops and M products".
- PicWise will also install on phones as an app, and later go to the Play Store. Links
  to shops open in the phone's browser, so the shop's cookie is set where the buyer
  buys.

### Built in step 4 (2026-10-17)

Wording, chosen by the owner on 2026-10-17:
- The box reads "What are you looking for?" (placeholder and label). The owner chose
  it over "Search any product, cheapest first" because it promises nothing a shop
  reviewing PicWise for its affiliate programme could object to.
- "What is PicWise?" reads: "PicWise finds the product you want in the shops it is
  connected to, shows what the shops list as in stock, cheapest first, and marks one mid-priced
  Recommended."

Everything below needs JavaScript and adds to the page; without it the box is a plain
form and the search works as before.

- **Loading screen** (owner, 2026-11-12: «δεν μου αρέσει να λέει ψάχνω από τόσα προϊόντα φτιάξε απλά ένα όμορφο φόρτωμα»). On a search (the box, a
  suggestion, the microphone) or on "More", a calm veil comes over the page with the
  PicWise mark in a turning ring, fading in after a moment so that an answer that comes
  at once shows no flash; for a visitor who asks for less motion the ring only glows.
  No words and no number on the screen; a screen reader is told "Searching for
  "laptop"…". It goes as soon as the results page arrives; nothing waits for it. Until
  2026-11-12 it read "Searching 39,815 products from 2 shops for "laptop"…", and on the
  site named the feed's products before the cap (about 735,000) while the search held
  about 251,000.
- **Suggestions.** From the first letter, up to 8 suggestions under the box, and the
  first one completed in faint letters inside it: Tab or the right arrow, or a tap on
  the faint letters, fills it in; a tap on a suggestion searches it. They are the
  names of the kinds PicWise knows, in English and Greek, and a brand with a kind
  ("samsung smartphone"), each offered only when the search returns products from
  the connected shops, the larger first. Accents and case do not matter. The list is
  fetched once (`/suggest.json`, kept by the browser for an hour), so a keystroke
  costs no request to the server.
- **Microphone.** A button in the box, shown only where the browser can turn speech
  into text (Chrome, Edge, Safari; not Firefox). The words appear in the box as they
  are spoken, and the search starts when the buyer stops (owner, 2026-10-17), through
  the same understanding as typed words. The browser's own speech service does the
  listening: in Chrome the audio goes to Google. The privacy page says so.

## The Home Page (2026-11-12)

Made shorter by the owner on 2026-11-12: the site «μοιάζει πιο πολύ με εφημερίδα και
όχι με search αγορών πρέπει να γράψουμε λιγότερα»; to the design proposed «Έχεις δίκιο
για αυτά»; the heading kept as it was («3»), because a heading of price comparison
«θα κλείσουν πολλές πόρτες» and PicWise «στηρίζεται στην αξιοπιστία της πληροφορίας».

- The heading "Find the product you want in UK shops", then the box.
- Under the box, three facts and nothing more: "250,000+ products from 80 UK shops"
  (the products and shops a search holds after the cap, their first two figures and a
  "+", never more than there are; left out while the server does not know them), "In
  stock only, updated every night", "Never ranked by commission". What PicWise does,
  in the owner's words of 2026-10-17, stays in "What is PicWise?" and in the page's
  description.
- Then the month's most searched products, once a real source gives them
  (`picwise_surface.trends`): per row its rank, its name, rising, falling or new, its
  searches a month and "N products from £X", a tap opening the search; folded to the
  first four rows with "Show all 10" and "Show fewer" (owner: «Θα είναι καλύτερο να
  αναδιπλώνει»); every row without JavaScript.
- Calmer colours: one blue for what is tapped, neutral greys; "What is PicWise?" white
  like History and Favourites; the box's line grey, blue while typing; the footer's
  links as plain words.
- The font Inter, which the pages had named since May but never loaded, served by the
  site itself (`picwise_surface.fonts`: 48 KB, every weight, its licence beside it);
  the words show at once in the device's font and turn to Inter when it arrives.

## The Home Page as a Store (specified 2026-11-23, not built)

The owner, 2026-11-23: the home page «μοιάζει σαν 100% μηχανή πρέπει να γίνει πιο κατάστημα
πρόσεξε όχι e-shop»; of the fifth picture proposed, «Κράτα αυτό και ανέβασε το». Its rules
are `docs/PICWISE_HOME_STORE_SPEC.md`: a header with the departments, the promise in three
steps, banners, the shops' offers, the month's ten as tiles, the Recommended of a few kinds,
tiles of kinds, what PicWise promises, the shops' names, a fuller footer. Behind a switch
(`data/home_store_switch.json`), false until his «ανέβασε»: while it is false, "The Home
Page (2026-11-12)" above is the home page, whole. With it on, that section's heading leaves
the page and stays the page's title, its three facts move into the promise's card, and the
month's ten keep every rule of theirs. The search box and everything under "Search Box"
stay as they are on both.

## A Search With Nothing to Show (2026-11-13)

Owner, 2026-11-13, to the words proposed the day before: «Τι περιμένεις?». Whatever the
reason, the page says "No products found for “qwzxv blorp”." and, under it, "Try the name
or the kind of the product, for example washing machine or laptop.", both links to a
search. Nothing written for a developer: not "PicWise could not understand this search
safely.", "no safe provider is connected", "Detected category: ...", nor "PicWise safely
shows no product cards until intent confidence and provider availability are both
verified.". A page that offers its own searches ("Did you mean: ...?", "This search is too
broad. Try: ...") or asks which product is meant does not add the two general ones.

## The Month's Ten (2026-11-13)

Owner, 2026-11-13: «Τα 10 πιο διαδεδομένα προϊόντα»; «Δεν θέλουμε να δείξουμε τον αριθμό
των αναζητήσεων»; «Δεν μας ενδιαφέρει να τα έχουμε όλα». The panel under the box is
headed "Most popular in the UK" and the month; a row shows its rank, its name, rising,
falling or new, and how many of PicWise's products it has from what price, never a
number of searches (its ranking comes from Google's searches, named under the rows). A
product PicWise's shops do not sell keeps its row, "Not in our shops yet", and links
nowhere. Still not shown: no source is connected (`picwise_surface.trends`). Its two
roles, the owner's: on the home page, to show a visitor and a shop reviewing PicWise
that it is a search for buying; and the same Google file gives the keywords of the pages
given to Google (`docs/PICWISE_GOOGLE_PAGES_SPEC.md`, "Keywords").

## The Price's History on Each Card (2026-11-13)

Under each card's price, a chip: green ▼ when it fell, red ▲ when it rose, grey "Same
price for N nights"; a tap opens its last 30 nights. From 2026-11-15 on every card from
the first night: one price "Same price for N nights" from N = 1, a price that moved with
none kept 7 nights a grey "Price history N nights" with no arrow. The rules:
`docs/PICWISE_DECISION_CONTRACT.md`, "The price's history on the cards".

## The Photo, Opened Large (2026-11-15)

Every card's photo opens at a tap over the page, the page dimmed behind it: nearly a
phone's whole width, most of a wide screen (owner: «με ένα πάτημα η εικόνα να μεγαλώνει
πολύ ... και μέ ενα δεύτερο πάτημα να επιστρέψει τη θέση της»; then «Ο χρήστης μπορεί να
έχει τη δυνατότητα η εικόνα του προϊόντος να μεγαλώνει»), on every search. It closes with
a second tap, the ✕, a tap beside it, Esc, a swipe down or the phone's back button. A
magnifier in the photo's lower corner says it opens, with the number of photos when
there are more. The shop's further photos (Google's `additional_image_link`, at most
three: «όποιος στέλνει επιπλέον φωτογραφίες ... εμφανίζουμε έως 4») are moved between
with arrows, a swipe or the arrow keys, and load only when opened. The heart on the
photo stays the heart's; the cards do not move (`picwise_surface.photo_viewer`; pinned by
`tests/test_picwise_photo_viewer.py`).

## A Photo on Its Way (2026-11-15)

Every card is in its place from the first moment. While its photo loads, a light grey
frame with a turning sign stands where the photo comes, and the photo shows in it when
it has loaded (owner: «Φτιάξε το γκρι πλαίσιο στη φωτογραφία ... με μία ένδειξη ότι
φορτώνει»). A card whose photo fails leaves the page, as before. Until then a card was
hidden until its photo came and, after 1.2 s, taken out of the page: measured with photos
slowed to 2 s, Google's layout shift was 0.87 on a phone and 0.19 on a computer (0.1 or
less is "good"); now 0 on both.

## The Shop's Own Price (2026-11-19)

A card's price is the shop's own, its sale price where the shop's feed gives one; PicWise
works out no price (owner, 2026-11-19: «Θα ήθελα να αποφύγουμε τους υπολογισμούς τιμής»,
then «Στην έκπτωση τραβά στην τιμή της έκπτωσης»). A shop's offer is shown under the
price in the shop's own words, with its end, its code and its terms, never as a price
after it. The rules: `docs/PICWISE_DECISION_CONTRACT.md`, "The shop's own price". From
2026-11-15 to 2026-11-19 a card whose offer surely applied showed the price after it, "£24.00 at
the shop, £19.20 with this offer".

## The Shop's Name (2026-11-13)

The card's shop line and its button name the shop as a buyer knows it, not as its
affiliate programme is called: "View at Geepas", not "View at Geepas Partner Program"
(`picwise_surface.shop_names`: only a programme's words come off, nothing is added).
Where Awin's name is not the shop's at all, the card says what the shop's own site calls
itself (`_OWN_NAMES`, since 2026-12-27; every shop's site asked on 26/12, run 51991570507):
4,997 products read "View at Shopping Ads: Google & Bing" and the button opened
Bennimarceau; Harfi is Sophelia & Co, Tyres UK is Tyres.net, Spacelift Creators Dalby UK.
A new shop's name is held against its site's when it comes in (`claude/look-shop-prices`,
`shop_price_look.py --names`).

## The Price Bar (2026-11-12)

Above the cards of a price-first answer of more than one page, under its heading and
counter: a bar from the answer's lowest price to its highest, the products at each price
drawn above it, and a knob that starts the answer from a higher price (owner: «κουνώντας
μία μπίλια θα μπορεί αμέσως να φιλτράρει»). "Any price" at its left end, "From £150" as
it moves; let go, the page is drawn again from that price. From 2026-11-15 a second knob
on the right ends the answer at a price ("Up to £80", "£30 – £80"; owner: «από έως»).
The rules it follows:
`docs/PICWISE_DECISION_CONTRACT.md`, "The price bar".

## Card Structure Requirements

Each choice card must show:
- role badge
- decision label (decision-focused, not raw spec dump)
- subtitle (cost + key benefit + reassurance)
- 2-3 key reasons
- risk/limitation note, where the product has one of its own: the feed says it is not
  new, or the shop gives no description of it. Changed on 2026-11-12 by the owner («Όχι
  not verified by ... είναι σαν να τον διώχνεις ... βγάλ' το εντελώς»): "Price and stock
  as the shop lists them, not verified by PicWise." is on no card; the page says once,
  above the cards and again under them, that prices and stock are as the shops list
  them, and each card's stock line says whose word its stock is ("Listed as available
  by the shop"). The choice object keeps its `risk_or_limitation` whole.
- CTA

Recommended card must additionally show:
- "Recommended" marker
- stronger visual emphasis
- concise recommendation reason

## More Options Behavior

Changed on 2026-10-16 by the owner: "price first" (`docs/picwise_price_first_plan_2026-10-15.md`).

- "More" is below the first 4 choices, on every search.
- Each press opens the next 4 in the answer's order, as often as the buyer asks, until the
  list ends: cheapest first, each product at the shop's own price, its sale price where
  the shop gives one (owner, 2026-11-19; 2026-11-19: «Η προσφορές βγαίνουν πρώτα μόνο αν
  είναι φθηνότερες»; from 2026-11-15 to 2026-11-19 at its price after an offer that surely
  applied; from 2026-11-01 to 2026-11-15 the products on offer came first).
- A counter shows how many are shown: "4 of 45", "8 of 45".
- Nothing opened by "More" is recommended.
- It is a button the buyer presses, not an infinite scroll that loads on its own.

## Accessibility and Clarity

- Decision text must remain scannable and concise.
- UI must reduce decision time, not increase browsing effort.
- Accessibility standards baseline: TODO

## Non-Compliance Conditions

Any of the following is non-compliant:
- missing 4+1 structure
- missing recommended rationale
- missing CTA or redirect mapping
- fake data or fake urgency
- commission-first recommendation behavior
