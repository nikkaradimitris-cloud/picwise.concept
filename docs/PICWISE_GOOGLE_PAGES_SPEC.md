# Pages for Google: specification

Written on 2026-10-23 at the owner's word: «Ναι, γράψ' το ως προδιαγραφή μόνο εάν είναι
ο βέλτιστος τρόπος ... μόνο εάν αυτό είναι πλήρως συμβατό με τις προδιαγραφές της
google». **The pages of the categories and their sub-categories are built and open to Google, in
batches, on his word of 2026-12-25, 15:50 Athens** («Δεν με ενδιαφέρει να μάθω τώρα βγάλε live
σελίδες των κατηγοριών τα καταστήματα αλλάζουν κατά καιρούς η σελίδες είναι η υποδομή στο google
φτιάξε με τα κριτήρια της google το καλύτερο δυνατό αποτέλεσμα που πρέπει να έχουμε για να
κερδίσουμε το σεο στα χαμηλά λέξεις κλειδιά δες πόσες υποκατηγορίες έχει φτιάξε τα [pages] και
τμηματικά ανεβαζέτα»): section 0. The pages of single products (sections 4 to 6) are not built.

Google's own rules were read again on 2026-12-26, before the pages were built, through the pages
themselves and web-search summaries of those that did not open. Before another part is built its
rules are read again: Google changes them.

## Σύνοψη για τον ιδιοκτήτη

- Οι σελίδες των κατηγοριών και των υποκατηγοριών είναι χτισμένες και ανοίγουν στη Google σε
  δόσεις (ενότητα 0). Η διεύθυνση κάθε σελίδας δεν αλλάζει ποτέ: τα καταστήματα αλλάζουν, οι
  σελίδες μένουν.
- Η Google απαγορεύει ξεχωριστή σελίδα για κάθε διατύπωση μιας αναζήτησης. Γι' αυτό κάθε
  σελίδα αντιστοιχεί σε ένα **διαφορετικό σύνολο προϊόντων** (κατηγορία, είδος, είδος με ένα
  χαρακτηριστικό). Τις μικρές λέξεις-κλειδιά τις αντιστοιχίζει η ίδια η Google σε αυτές.
- Μια σελίδα ανοίγει όταν έχει αρκετά προϊόντα από δύο καταστήματα ή περισσότερα, και τα
  πρώτα της προϊόντα τα έχουμε δει ένα ένα. Αν κάποια νύχτα μείνει με λιγότερα από 4, λέει
  στη Google να μην την καταχωρίσει, μέχρι να ξαναγεμίσει.
- Ό,τι γράφει μια σελίδα (πόσα προϊόντα, από πόσα καταστήματα, τιμές, τι έπεσε) το μετράει ο
  κώδικας κάθε νύχτα από τα δικά μας δεδομένα. Κανένα κείμενο AI, κανένα «best».
- Κάθε δόση διαβάζεται στο Search Console πριν μεγαλώσει πολύ η επόμενη.
- Καμία εγγύηση κατάταξης: η Google κρίνει την αξία κάθε σελίδας και όλου του site.

## 0. What is built (2026-12-26)

**The tree** is `data/category_pages.json`: a department ("Furniture"), its kinds ("Sofas"), a
kind's parts ("3 seater sofas", "Grey 3 seater sofas"). Each line: the address (`slug`), the name, the
search the page answers (`query`), the page above it (`under`), the heading that page lists it under
(`by`), its batch. The file's own `_about` says what each word means.

- **Addresses:** `/uk/<slug>/`, flat, in small letters, with the closing slash; every other form of it is
  a 301. A slug is never changed and never given to another page. The path from the home page is in the
  page (Home › Lighting › Wall lights › Brass wall lights) and in its `BreadcrumbList`, not in the
  address.
- **What a page holds:** the site's own search for its `query`, so that a page and a search never
  disagree: the same four cards with the Recommended in its place; then, all counted by code each
  night from that answer: how many, of how many shops, from what price to what; the middle price and
  how many fall in each range of prices; each shop's number and lowest price; what came down in price in
  30 nights; every product, cheapest first, 24 a page, reached by plain links; its parts and the pages
  beside it; how the page is put together. A department without products of its own holds its kinds.
- **What tells one product from the next, since 2026-12-27** (`title_facts`, `category_facts.makers_of`,
  `tyre_marks`): under each title two or three facts its shop's own title says ("14-inch screen · 16GB
  memory · 512GB SSD"), nothing worked out or looked up; what the kind costs by the fact it is chosen by
  (memory, screen, capacity, bed size) and by maker, how many, the lowest to the penny, the middle price,
  each linked to its page when it has one; on tyres, what the loads and speeds its own tyres carry mean, by
  the trade's table. A table comes only when most titles say the fact (60%) and its groups are large enough
  for a middle price (4). No makers for furniture, whose shops write a range's name there, nor a shop's own
  label. A list of parts the tables already link to is left out.
- **Shops of one company** (`shop_names.company_of`, each with where it was read: Tyres UK, which is
  Tyres.net, and Tirendo, both Delticom's; Starlight Beds, The Sleep People, The Foam People and Extreme
  Comfort, one maker of mattresses) are named as one's under the table of shops; the first line says how
  many companies the shops are ("6 UK shops of 3 companies"), or counts none when they are all one's; the
  title counts no shops then. A new shop that shares its owner with one of ours is written there.
- **A bed's size** (`bed_sizes`): the page of mattresses and the page of beds say each British size in feet
  and in centimetres, linked to its own page, and the European ones apart; a size's own page begins with
  what the size is ("A king size mattress is 150 × 200 cm (5ft × 6ft 6in).").
- **What a shopper has to know first** (`page_guides`, 15 pages since 27/12, 41 since the release of 30/12, 56 since
  the second one of that night, 61 since the third, 63 since 09:33 of that day): a few lines and one table, on the page
  of the thing alone: ring sizes in millimetres, necklace lengths, what size of watch suits a wrist, what parfum and
  eau de toilette mean, how high a pendant light hangs, what chandelier suits a table, which lights may go where in a
  bathroom, lumens for watts, the height of a bar stool, the size of a dining table, will the sofa go through the
  door, how wide a TV is, a desk in four checks, monitor sizes in centimetres, what Windows 11 asks of a laptop.
  Written by hand in our own words from two sources or more, named under the table with the day they were read, or
  worked out and said so (the tests work them out again). No product, no price, no shop pays for a line. Where the
  sources differ it gives the range they cover. The same drawings go out as posts in January, each leading to its page.
- **What Google reads:** a title and a description of the page's own figures; its one address; the path's
  `BreadcrumbList` and no data of a product (section 3); page 2 and on `noindex, follow`; links to the shops
  `sponsored nofollow`, through `/out/`, which `robots.txt` keeps crawlers off; a robot that comes all the
  same and names itself is given no shop's address (403, `seo.says_it_is_a_robot`, since 26/12: Meta's
  `meta-externalagent` had asked 3,371 of them in three hours).
- **Which pages there are:** 3,624 candidates, every kind of the site and its parts by type, material, colour,
  size, shape, maker and season, each asked of the server's own catalogue
  (`claude/look-google-pages`, read-only). A page is written in the tree with 8 products or more (10 at
  the third level, 12 at the fourth), of 2 shops or more, no word of its search unmatched, no shop with more
  than 95% of them (80% under 20 products), no twin (85% or more of its products another page's), and its
  first products read by eye. **A kind one company alone sells** (tools: Tooled Up and My Tool Shed; golf: Discount Golf Store; games:
  ShopTo.Net), since batch 4, has a page with 20 products or more when the page says what the shop's own does not: what the kind costs by
  the fact it is chosen by (voltage, disc, drive, loft, console: `title_facts`), by maker, what moved in 30 nights, or a guide; it says
  whose the products are. A page stays with Google while it has 4 (`KEEP_PRODUCTS`); under that it answers,
  says `noindex` and leaves the sitemap and the site's links until they are back.
- **The batches:** `open` in the file is the last batch open. A page of a later batch is nowhere: neither
  served, linked nor in the sitemap. Batch 1, 462 pages, since 26/12. Batch 2, 90, since 27/12: what the
  search's mend of 27/12 made possible (watches and jewellery by kind, metal, stone and maker, perfumes by
  size and maker, storage beds by size). Batch 3, 226, since 30/12 (02:10 Athens): clothes and shoes, the garden,
  home appliances, toys and games, more lights, jewellery by stone and shape, scents by whom they are for. Batch 4, 123, since 30/12
  (03:54 Athens): tools, a department of its own; golf equipment, a page without products that holds the kinds of golf (putting mats and
  training aids of batch 3 with them); video games by console; safes. Batch 5, 90, written and closed: clothes by whom they are for and by
  colour, more lights and jewellery, the perfume houses, each of two companies. Batch 6, 253 of computers and their parts, waits: nearly
  all their products are Back to the Office's, and the few of a second shop were GamingKit's, left out on 27/12 because its prices leave
  the VAT out; they open when a second shop of computers comes in whose prices are the ones a buyer pays. Batch 7, 442, waits: the 422
  sizes and seasons of tyres, whose two shops are one company's, nine computer pages, eight kinds of mattress that are all The Sleep
  People's, and three of batch 3 that the last look before it opened found short; they open when a second company's products come in, or
  once Google has read the first ones well. Of the first batch
  102 pages are one company's alone or nearly (46 of tyres, 19 of mattresses, 37 of computers and lights):
  they stay, an address is for ever, and say whose the products are.
- **A page of one shop** says its name in the first line ("269 laptops listed in stock by one UK shop, Back
  to the Office, from ..."); its title counts no shops.
- **What the site declares** (`seo.DECLARE_TO_GOOGLE`, on since his word of 25/12): `/sitemap.xml` with the
  open pages, each with the last night its products or prices changed (`lastmod`, from the memory of prices: `CategoryFacts.
  changed`, since the second release of 30/12), its line in `robots.txt`, the home page's `Organization` and `WebSite` data. Since
  the release of 30/12, 09:33 (`9e1d86f`), each batch opened after the first two has a list of its own too (`/sitemap-3.xml`,
  `/sitemap-4.xml`: `category_pages.batches_told`), on its own line in `robots.txt`: a new batch is a new list for Google to
  read, and Search Console counts each apart. On his word of
  26/12, 14:12 («Άνοιξε το εσύ με το chrome») the site was verified in his Search Console with a file at its
  root (`seo.GOOGLE_PROOF_PATH`, which stays) and the sitemap given there: 473 pages found, no error. What
  else goes into Google's own tools still waits for his word.
- **Bing**, and by it DuckDuckGo and Yahoo, is told of the open pages by IndexNow when a batch opens, never
  every night: the key's file at the site's root (`seo.INDEXNOW_PATH`, open by design), `.github/scripts/
  indexnow.py`, a push of `claude/indexnow` with the workflow's "Run" line. Free, no account (27/12).
- **The rest of the site** leads to the pages: a tile, a chip or a menu's line that led to a kind's search
  leads to its page once it is open (`category_pages.page_href_of`).

**To open the next batch:** the look on the day's catalogue again (its workflow's "Run" line and a push of
`claude/look-google-pages`), the batch's first products read, `open` raised by one (or the batch's pages
written, then `open`), the tests, one commit, the work branch's head to the site's. The catalogue is not
prepared again for it. **To take a page back:** its line goes and the address answers 404; to move one, a
301 is written for it (none exists yet).

**The modules:** `picwise_surface.category_pages` (the tree), `category_facts` (the night's figures),
`category_view` (the page), `picwise_app.routes` (`/uk/...`, the sitemap); `tests/test_picwise_category_pages.py`.
The search's own mends the pages needed (a narrower name answered by its own products, tyres by size and
season, the new furniture kinds): PROGRESS.md, 26/12.

## 1. The rule that shapes everything: a page per distinct thing, never per wording

Google's guide to generative AI features in Search (15 May 2026) says that creating
separate content for every variation of how people might search, primarily to
manipulate rankings, violates its scaled content abuse policy, and does not work: "a
high quantity of pages doesn't make a website higher quality or more relevant to
users". Its systems match a query to a page without the exact wording, so a site need
not capture every long-tail variation. The spam policies add two more limits:

- **doorway abuse**: "substantially similar pages that are closer to search results
  than a clearly defined, browseable hierarchy";
- **scaled content abuse**: "scraping feeds, search results, or other content to
  generate many pages ... where little value is provided to users".

So PicWise has one page for each distinct thing a buyer can look for:

- **a product**: one page, whichever shops sell it. Identity by GTIN, else brand and MPN
  (`_product_identity_key`). Its variants (`item_group_id`) share that one page.
- **a kind of product** (`power bank`) and the **categories** above it (`Electronics`).
- **a kind with a property that gives it its own set of products** (`power bank
  20000mAh`, `3 seater sofa`): the facet page, called "the keyword page" below.

The long tail comes from the number of products and of real facets, never from pages
per wording. A keyword maps to the page whose products answer it, and its variations
("cheap 20000mah power bank", "power bank 20000 mah") map to that same page. A facet
page exists only when its set of products differs from its parent's. A property that
leaves the set as it is makes no page.

**Conflict raised with the owner (PROJECT_RULES 1.4):** `concept.picwise.txt` section
17 and `docs/SEO_WAVES_SPEC.md` speak of thousands of landings, each targeting one
long-tail query. Under Google's rule, each landing is one distinct set of products,
never one wording. The wording of those files changes only on the owner's yes.

## 2. The index: which pages exist and which ones Google sees

| Page | Address (UK; each market has its own prefix) | For Google |
|---|---|---|
| Home | `/` | indexed |
| Category, kind, facet (section 0) | `/uk/lighting/`, `/uk/wall-lights/`, `/uk/brass-wall-lights/` | indexed once past the gate and its batch open |
| Page 2 and on of a page's list | `/uk/wall-lights/?page=2` | `noindex, follow`, its own address |
| Product | `/uk/p/<name>-<id>/` | indexed once past the gate |
| Product unavailable (up to 30 days) | the same address | indexed, marked unavailable |
| Product gone (after 30 days) | the same address | 410 |
| The site's own search | `/search?q=...`, `/results`, `/picwise-reference`, `/?q=...` | `noindex`; `Disallow` too, once Google has dropped them |
| The demo (a preview) | `/demo` | `noindex` |
| The redirect to the shop, and routes that act when called | `/out/...`, `/subby-proof`, `/cron/...` | `Disallow` in `robots.txt` |
| JSON routes | `/health`, `/suggest.json`, `/private-beta-readiness` | `X-Robots-Tag: noindex` |
| Sorted or filtered variants | none exist on these pages | — |
| A search cut by a price band or a "More" | `/search?q=...&min=`, `&max=`, `&shown=` | `Disallow` in `robots.txt` (28 December 2026: Google had begun to read them in place of new pages, `nofollow` or not) |
| An open page with no products tonight | the same address | answers with what it knows, `noindex`, out of the sitemap, until they are back |
| An address of no page | — | 404 |

The order for `/search` matters. A page blocked by `robots.txt` is never fetched, so
Google never sees its `noindex` and can still index the bare address. So `noindex`
comes first, and `Disallow` only after Google has dropped those pages.

**The gate**, for every page type (and `PROJECT_RULES.md`, section 13, owner, 2026-10-29:
built whole, given to Google part by part, the parts the owner chooses). For the categories' pages
its numbers are those of section 0; as written before they were built:

- real data only;
- products of the kind on a list page, with no minimum: even one, shown on a layout of
  its own, never as one small card in the middle (owner, 2026-10-31; before, at least 4,
  `docs/pickwise_roadmap_step6_quality_index_gate.md`);
- the kind's bar: products read as the right kind and checked (kind, price, stock); no
  minimum of shops (owner, 2026-10-31: «Καταργείται το όριο των τριών καταστημάτων ανά
  είδος»); further numbers are the owner's to set (TODO);
- a part of the site the owner has chosen to open;
- a set of products of its own;
- no adult products (the feed's `adult` column);
- for a product page, the conditions of its section below.

A page that fails the gate is still shown to visitors, carries `noindex` and stays out
of the sitemaps.

**Sitemaps** (one file today, `/sitemap.xml`; more when the addresses pass 50,000):

- one per page type and market, each with at most 50,000 addresses or 50 MB, all listed
  in a sitemap index;
- only canonical, indexable addresses;
- `lastmod` only when the page's content changed (price, availability, products), and
  left out where that is not known.

**How a page gets its products:** the nightly catalogue (section 7) holds every live
product by kind and property. A page reads its products from it by the search's own
rules (only the kind asked for, in stock, cheapest first), so a page and a search
never disagree.

The `/best/<slug>` pages, their gate and their sitemap (`src/picwise_buying_pages`,
stage 37) are the earlier start of this work. They publish nothing today, and their
gates are reused where they fit.

## 3. The keyword (facet) page, and the kind and category pages

**Above the fold** (`docs/LANDING_PAGE_SPEC.md`, unchanged):

- the heading is the thing searched ("20000mAh power banks");
- a line of facts ("45 in stock in 6 shops, from £12.99, prices of 23 Oct");
- the 4 (the Recommended and the 3 cheapest), each with image, name, price, shop,
  delivery cost and button;
- "4 of 45" and More.

**Below the fold:**

- **comparison**: the four's key properties side by side, from the feed's columns
  (only what the feed states, as PicWise reads it);
- **price summary**: cheapest, dearest, median, number of shops;
- **how PicWise chooses**: cheapest first, the Recommended is the middle price, no shop
  pays for its place; and PicWise earns from sales through its links;
- **links**: the path (Home > Electronics > Power banks > 20000mAh), related facets and
  the kind's page;
- **the full list**: numbered pages, each with its own address and linked in sequence,
  so every product page can be reached by plain links.

Every text on the page is written by PicWise from the data (counts, prices,
properties). A shop's description is never copied onto it.

**Structured data:** `BreadcrumbList` only. No `Product` markup on a list page: Google
gives product rich results only to a page about one product, and a category or list
page is not one. List carousels (`ItemList`) exist only as a beta in the EEA, through
the Comparison Shopping Services programme; they are for the euro markets, later.

## 4. The product page of a product two shops or more sell

- **Offers**: every shop's offer side by side, cheapest first, each with price,
  delivery cost, availability, shop and its own button.
- **Content**: the product's facts from the feed's columns, its images (the shops'
  links), the path, and similar products of its kind.
- **Structured data**: a `Product` with name, image, brand and GTIN/MPN, and an
  `AggregateOffer` (`lowPrice`, `highPrice`, `offerCount`, `priceCurrency`). This is
  Google's own example of a shopping aggregator page. Everything in the markup is shown
  on the page.
- **No rating or review markup**: PicWise has none and invents none.

## 5. The product page of a product one shop sells, with AI-curated text

Owner's decision (23/10): every product has a page, and a product only one shop sells
gets its own layout and a richer text curated by an AI system.

Google allows generated text that helps people. It forbids it when many pages are
generated without adding value, or when a feed is reworded. It asks that generated text
be checked for accuracy before publication, and that readers who would wonder how it
was made be told.

**The page's value** is what the shop's own page lacks:

- where its price stands among products of its kind ("among the 10% cheapest 20000mAh
  power banks in 6 shops");
- similar or cheaper products of the same kind from other shops. This is the comparison
  Google names, made with similar products because no other shop sells this one;
- its facts as a table, from the feed's columns;
- what to check before buying it, from its kind and its facts.

**The AI text:**

- is written only from the product's own data and the figures PicWise computed;
- never rewords the shop's description and never states a fact the data lacks;
- never claims a test, a review or a rating;
- is signed by PicWise, never by an invented person;
- is checked by code before publication: every number, unit, brand and model name in it
  is compared with the data, and a text that fails is not published.

The page says how its text is made ("written with AI from the shop's data, and checked
against it").

**Structured data:** a `Product` with one `Offer` (price, currency, availability, the
shop as seller).

**Layout:** images first; then name, price, shop, delivery cost, availability and the
button; then the facts table, the text, similar products and the path.

**Gate:** the page goes to Google only when its text has passed the check, it has
enough facts (the number is set on a sample) and at least 3 similar products are in
stock.

## 6. A product that is gone or out of stock

Owner's decision (23/10): it is kept for 30 days.

**During the 30 days:**

- its page stays at its address, says it is temporarily unavailable and shows similar
  products that are in stock. Google advises keeping a temporarily out-of-stock
  product's page, marked as such, rather than removing it;
- it is never in a search's answer or a page's four;
- its structured data says so: while the shop's feed still lists it as out of stock,
  its `Offer` carries `OutOfStock`; once the feed no longer lists it, the page carries
  no offer.

**After 30 days:**

- the page answers 410 and leaves the sitemaps;
- its data and its text are deleted;
- there is no redirect to another page: Google may read a redirect to something that
  is not the same product as a soft 404.

## 7. The catalogue on the server: live products only

Owner's requirement (23/10). Each night, shop by shop:

- the feed is read row by row, and the file itself is not kept;
- a new product is added, a changed one (price, availability, data) is updated, and an
  unchanged one is left as it is;
- a product absent from the feed or out of stock is marked gone (section 6), and one
  gone for 30 days is deleted with its text and its page;
- a shop whose feed fails, or comes much smaller than the day before (the share is to
  be set; half is the proposal), loses nothing that night and raises an alert.

**What is kept:** every column of a shown product (owner's rule of 23/10: nothing that
may serve these pages is left out). Images are never stored, only their links. Logs
and backups are kept for a set number of days.

**Room:** it follows the live products, at about 6-10 KB per product with its text and
indexes (estimated from the owner's file). That is about 4-6 GB for 600,000 products.
A morning report gives the live, added and deleted products and the room used against
the plan's limit, with an alert at 70%.

**AI text:** written once per product, and again only when its data changes.

## 8. Technical requirements on every page

- **Speed**, by Core Web Vitals at the 75th percentile, on phones and on computers:
  LCP ≤ 2.5 s, INP ≤ 200 ms, CLS ≤ 0.1. Image sizes are declared so nothing moves. The
  shops' images load from the shops' servers and decide the LCP, so they are measured
  first.
- **HTML from the server**: the content, the links and the structured data are all in
  the first HTML, and links are plain `<a href>`.
- **Links to shops** carry `rel="sponsored"`. They already do (`nofollow sponsored
  noopener`).
- **Markets**: one address per market (`/uk/`, `/us/`, later the euro countries), each
  with its own shops and prices. `hreflang` en-GB and en-US point to each other and to
  an `x-default`, both ways. A euro market's pages are written for that market (its
  shops, its prices, its language). Google lists automated translation that adds little
  value among its examples of scaled content abuse.
- **No interference with the back button**: a spam policy since June 2026. Nothing on
  the site interferes with it today.
- **Trust pages**: an About page, how PicWise chooses, that PicWise earns from sales
  (also required by the advertising rules of the UK and the US), contact, privacy.
- **Adult products** never appear on these pages.

## Keywords, the owner's plan of 2026-11-13

(On 25/12 he widened it: pages for the whole site, gradually, still at the low keywords, the shops coming
and going under them; so the first batch is not ten pages of £80 and more but section 0's. The rest
stands.)

«Μας ενδιαφέρει η άντληση πληροφορίας για να κάνουμε σωστό ... κατανομή keywords στις
σελίδες μας.. εστιάζουμε σε λέξεις κλειδιά χαμηλής επισκεψιμότητας μικρού ανταγωνισμού η
κάθε σελίδα θα έχει πολλές το seo θα χτιστεί γύρω από αυτό για αρχή θα βγάλουμε 10
σελίδες από κατηγορίες που έχουν αξίες από 80€ και πάνω»; and «δεν θα πάμε να χτυπήσουμε
υψηλού ανταγωνισμού λέξεις κλειδιά». Agreed with the owner the same day:

- A page answers a cluster of keywords of the same intent, those whose products are its
  products (section 1): one main keyword and its variants; a keyword asking for other
  products belongs to another page; no keyword is aimed at by two pages.
- Few searches and little competition first. Google Ads Keyword Planner's "competition"
  is the advertisers', not the free results': a hint, not proof. Who holds Google's first
  page for a keyword says how hard it is (all large shops: hard; forums and small sites: a
  chance). Without spending on ads, Keyword Planner gives ranges ("100–1K"), enough to
  find the keywords of few searches.
- The first batch: about 10 pages, from kinds whose products cost £80 or more (the site's
  prices are in pounds), chosen where PicWise's catalogue compares several shops: on
  13/11, 254,800 products from 78 shops, 58% of them from one shop, 421 products sold
  by two shops or more; furniture strongest ("sofa" 713 products, "bed frame" 978,
  "office chair" 341), while monitors, memory, saunas and rings come from one shop each.
  Choosing which pages go to Google by their prices is the owner's choice of parts
  (`PROJECT_RULES.md` §13); commission still never orders a page's products.
- What a page has that no shop has is what Google values: several shops compared, the
  price range, in stock only, and the price's history written into the page from the
  catalogue's memory ("14 of 45 corner sofas are cheaper than a month ago").
- The order of the work, proposed and waiting for the owner's yes: kinds with three shops
  or more and enough products of £80 or more drawn from the catalogue; the owner's free
  Google Ads account (no ads) and its Keyword Planner file for them; keywords grouped per
  page; Google's first page checked for the best groups; a map (page → main keyword →
  variants) for the owner's yes; the products of those kinds checked; Search Console set
  up before the batch goes out, and read after it.
- Before the first batch, two decisions of the owner's: the domain the site keeps
  (moving it after Google has ranked its pages costs months); and that a new site
  usually needs three to six months before Google sends it visitors.

## 9. Release in batches

Pages reach Google in batches (`PROJECT_RULES.md`, section 13; his word of 25/12: «τμηματικά
ανεβαζέτα»):

1. Furniture and Lighting whole; the main kinds of Tyres (season, type, rim, maker), Computers & tech,
   Jewellery & watches, Perfume, Sports;
2. the sizes of tyres and what is under the kinds of computers;
3. tools, garden, lighting again and golf, as the shops that pay come in (My Tool Shed, Lights.co.uk and
   Discount Golf Store first): the candidates asked anew on the day's catalogue;
4. kitchen, appliances, toys, and fashion, jewellery, watches and perfume under their kinds.

The next batch opens a day or two after the one before is seen healthy on the site. Then Search Console is
read: pages indexed or refused, impressions, clicks. Google weighs the site as a whole: a high share of
weak pages lowers the good ones too, and recovery takes months. So a batch's pages Google does not keep
are fixed or withdrawn, and the batches stop while they are.

## 10. What no specification can promise

Google publishes rules, not a checklist that guarantees a place in its results. It
judges each page's value and the whole site's, and it changes its rules. This
specification follows every rule found. Whether a page ranks shows only in Search
Console, which is why section 9 exists.

## 11. Open, the owner's

- The wording of the founding documents on long-tail landings (section 1).
- The steps to build, in order:
  1. the site's own search out of Google, the smallest step and the one that protects
     the site today. **Built on the branch on 23/10** (owner: «Ναι, βάλε το noindex στο
     /search και προστάτεψε το site από την google όσο το χτίζουμε»): the rows of
     section 2 for the search, the demo, `robots.txt` and the JSON routes
     (`tests/test_picwise_google_protection.py`). **On `main` and live since 23/10
     18:15 UTC** (merge `47cd76b`, owner: «Ναι, να μπει στο main και κάνε τον
     έλεγχο»), seen by the live check at 18:16.
     **Added on 2026-11-11, live since 2026-11-12 04:07 UTC** (run `43150726554`,
     `70baa78`, owner: «Ανεβασε»; the audit of 10/11; owner:
     «Ζητώ διόρθωση και βελτίωση ... τις προδιαγραφές google»): what each of the seven
     pages Google may already index says of itself, adding no page to Google: its one
     address on the primary domain (`rel="canonical"`, whatever host answered, the
     backup's too), `/sitemap.xml` with those seven addresses and its line in
     `robots.txt`, the site's icon, `Organization` and `WebSite` data on the home page
     (no rating, no review, no search box), a search's own title and heading, `en-GB`
     (`picwise_surface.seo`, `tests/test_picwise_google_basics.py`). The home page's
     data and the icon were checked against this file's rules only, not against
     Google's pages (they cannot be opened from a session): to be read at the source,
     and tried in Search Console's own tools, before the first batch.
     **The sitemap, its line in `robots.txt` and the home page's data taken off again
     on the owner's word of 12/11** («Δεν θέλω να δηλωθεί τίποτα στην google ακόμα»;
     `PROJECT_RULES.md` section 13; `seo.DECLARE_TO_GOOGLE`, off): written and tested,
     served only once the owner turns them on. The canonical addresses, the icon, the
     titles and the language stay: they declare nothing;
     **On since 2026-12-26** with the categories' pages, on his word of 25/12 (section 0).
  2. the catalogue on the server: done (November);
  3. the pages: the categories' built (section 0); a single product's (sections 4 to 6) not.
- The AI system and its cost, measured on a sample: only for section 5's pages, not wanted now.

## Sources (Google)

- [Spam policies](https://developers.google.com/search/docs/essentials/spam-policies)
- [Optimizing for generative AI features in Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide)
- [Generative AI content on your website](https://developers.google.com/search/docs/fundamentals/using-gen-ai-content)
- [Creating helpful content](https://developers.google.com/search/docs/fundamentals/creating-helpful-content)
- [Ranking systems guide](https://developers.google.com/search/docs/appearance/ranking-systems-guide)
- [Product snippet structured data](https://developers.google.com/search/docs/appearance/structured-data/product-snippet)
- [Merchant listing structured data](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing)
- [Carousels (beta)](https://developers.google.com/search/docs/appearance/structured-data/carousels-beta)
- [Ecommerce site structure](https://developers.google.com/search/docs/specialty/ecommerce/help-google-understand-your-ecommerce-site-structure)
- [Pagination](https://developers.google.com/search/docs/specialty/ecommerce/pagination-and-incremental-page-loading)
- [URL structure](https://developers.google.com/search/docs/crawling-indexing/url-structure)
- [Faceted navigation](https://developers.google.com/crawling/docs/faceted-navigation)
- [Block indexing with noindex](https://developers.google.com/search/docs/crawling-indexing/block-indexing)
- [Sitemaps](https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap)
- [HTTP status codes and soft 404](https://developers.google.com/search/docs/advanced/crawling/soft-404-errors)
- [Pausing an online business (out-of-stock pages)](https://developers.google.com/search/docs/crawling-indexing/pause-online-business)
- [Qualify outbound links](https://developers.google.com/search/docs/crawling-indexing/qualify-outbound-links)
- [Localized versions (hreflang)](https://developers.google.com/search/docs/specialty/international/localized-versions)
- [Core Web Vitals](https://developers.google.com/search/docs/appearance/core-web-vitals)
- [Back button hijacking](https://developers.google.com/search/blog/2026/04/back-button-hijacking)
