# PicWise — the daily work

## The general manager's order (owner, 2026-12-25)

His words, 25/12 13:48 and 13:50 Athens, in his PicWise Project: «Αναθεώρηση ρόλου σου αναθέτω
την πλήρη διαχείριση της πλατφόρμας θα λειτουργείς ως general manager το picwise ... θα
επιμελησε όλες τις ανάγκες τεχνικές ως senior developer», «Ο στόχος μιας τέτοιας πλατφόρμας
είναι η διάδοση οι πωλήσεις η οικονομική ανάπτυξη», «Θα λειτουργείς ως διευθυντής marketing και
πωλήσεων θα δημιουργήσει διαφημίσεις banners σωστές εικόνες κείμενα και θα τα διαδίδεις μέσα από
τα social media», «θα με ενημερώνεις μόνο όταν χρειάζεται όχι καθημερινά», «θα ακολουθήσει το
πρωτόκολλο της google».

**What it changes.** The technical choices, their order and the posts' drafts are the session's
to decide; he is told only when he is needed (the scheduled task's prompt, WHEN HE IS TOLD).

**His standing words, 25/12, 14:15 and 14:24 Athens.** Asked four numbered questions, he answered
«Ναι σε όλα»: the ready mends up; the first three posts; «Να ανεβάζω χωρίς να σε ρωτάω όσες
διορθώσεις περνούν όλους τους ελέγχους; ... Κείμενα, εμφάνιση και Google θα τα εγκρίνεις πάντα
εσύ»; the Google sign-in of 13/12 was his own (closed). Then, on the shops: «ξεκίνα να προωθεί στα καταστήματα που πληρώνουνε μετά αφού φέρουμε λίγο traffic θα
ξανακάνουμε αιτήματα και θα βάλουμε κι άλλους μέσα δεν θα ξαναπώ ότι πρέπει να γίνει ναι»: the
promotion of the shops that pay, the next round of applications once visitors come, and the approved
shops on the site are not asked again.

**His word, 27/12, about 15:00 Athens** (in the daily task's session, asking whether the report's price figures, ▼2,683 ▲914 and about 37,000 changes in a week, should go on the site for Google): «Εσύ αποφασίζεις αφού εσύ είσαι ο μάνατζερ ... ισχύει το είσαι manager μέχρι να το ανακαλέσω»: the role stands until he takes it back. Decided: no raw site-wide counts on a page (nobody searches them, they change every night, and some falls are only a shop's raised price brought back, which shown as falls would mislead); the same data, per department and per kind, with the real falls told apart from prices that only came back, is what the page `/uk-price-check` (the session of his Project, up with `claude/price-check` on 28/12, in the sitemap) and the categories' pages ("what came down in 30 nights") already give. Per kind further only once Google is seen reading them.

**The server's renewal of 24/01/2027** (asked by him on 27/12 whether we had said we would pay OVHcloud one last time to keep the price data: no such word is in the records; on 25/12 he first chose to leave OVHcloud, then the same day to stay and renew it). Paid to 24/01/2027, the panel on "Automatic, every month"; it failed twice (25/11, 25/12: suspended at expiry, back whole once paid). The price history (from 12/11), the checks' ledger and the AI's paid answers live only at OVHcloud, on the server and in its daily backup. **On 21/01 the daily session reads the account's email for the coming charge and, if nothing shows it will go through, tells him (money: only he can pay); on 24/01 and 25/01 it reads that the renewal came.** Proposed to him on 27/12: a nightly copy of the price history outside OVHcloud, in a private repository of his GitHub, made only on his yes (a new repository and a new secret: his); its size measured first. **Measured 28/12** (look 52193888211, `claude/look-data-sizes`): the price history `catalogue_memory.sqlite` 268 MB, 58 MB gzipped; the checks' folder 137 MB; the photos' checks 175 MB, 9 MB gzipped: each file under GitHub's 100 MB once compressed, so a release asset replaced each night in a private repository (not a commit a night, which would grow the repository by every copy) holds it; the server's token to it is the secret his yes gives.

**The domain subby.cloud ends 06/11/2027** (its registry, read 31/12 by `deployment/server/look_domain.py` on `claude/look-live`: registered 06/11/2025, renewed 26/10/2026,
registrar Registrar.eu; no email of the registrar comes to this account): read again on 1/10/2027.

**His word on questions, 26/12, 14:16 Athens:** «μου όμως της ερωτήσεις με τη μορφή λίστας για να μπορώ να
τις έχω μαζεμένες και να τις απαντάω μία-μία». Whatever waits for him is put as one numbered list, all the open
ones together, each a line or two with what is proposed; a question keeps its number until he answers it. The list
as it stands is «FOR HIS NEXT MESSAGE» below (until 28/12 in the handoff, «THE OPEN QUESTIONS TO HIM»): every session puts that list, never one of its own,
and takes a question off it, with his words, the moment he answers.
**Since 31/12, 12:59, ONE AT A TIME** (his words in «Manager», when three were put to him together: «Όλα τα θέματα μαζί δεν
με βοηθάς έτσι κάνε μου μία ερώτηση»): «Manager» puts one question, alone, and the next only after his answer. The list is
kept for the sessions, never shown to him.

**ONE MESSAGE A DAY, AND WORK WITHOUT HIM: his words, 28/12, 19:48 and 20:00 Athens**, in his PicWise Project:
«εργασίες είναι πολλές η κάθε μία τρέχει σε διαφορετική ώρα μου έρχονται διάφορα φορές αναφορές που είναι
μακροσκελής και έπρεπε να τις διαβάζω πολύ ώρα θα ήθελα κάτι πιο τακτοποιημένο πιο συγκεντρωτικό ... έτσι ώστε
να μπορώ να εστιάζω σε ένα μήνυμα»; then, shown how it would look: «Όταν πέσει το site δεν θα με ρωτήσεις να το
ανεβάσεις θα λύσεις το πρόβλημα αμέσως.. ... με δύο λόγια θέλω να δουλεύεις για μένα και σε κάποια σημεία χωρίς
εμένα». From 29/12:

- **He gets one short message a day, just before 12:00 Athens**, for PicWise and Taxi Hub together, in ONE conversation,
  «Manager», of his Project «General manager» (from 1/1/2027; his words, 31/12, 12:17: «Δεν μπορώ να διαχειριστώ και να
  ελέγξω είναι όλα αυτά εδώ δεν μπορούν να μπουν όλα μαζεμένα σε μία εργασία»; 12:38, to the plan: «Ναι σωστά έτσι»). He
  answers there, by number; it does what he said and writes his words in the handoff.
- **One scheduled task does all the rest: «Παρασκήνιο: PicWise, Taxi Hub, Φύλακας»** (`trig_01K23tJ72F12WJsyppL24qAE`,
  01:00; until 31/12 «PicWise: δουλειά ημέρας (παρασκήνιο)»): the day's work to 14:00; Taxi Hub's daily check and the
  whole message, written by 11:40 in the Project's doc `claude/Manager-simerino-minima.md` (how, in
  `claude/Manager-minima-imeras.md`), which «Manager» sends at 11:45; and the watch at 16:00, 19:00, 21:00 and 23:00: the
  site live, from GitHub, Taxi Hub's server asked whether it finds a fault, and at 16:00 that the message went. **It
  never waits for his approval** (30/12, 23:34: «δεν είμαι πάνω απ το κινητό μ όλη μέρα για να του δώσω έγκριση»: two
  watches had stood still, 13 and 18 minutes, most likely on WebFetch with an address made up on the spot): no web
  address of its own making, no browser. **Nor the new address of a page that has moved** (1/1/2027: WebFetch answered "redirect", the
  new address asked for his approval and the session stood still five minutes): only an address a search has returned; a page
  that sends on is searched for again or left.
- **Stopped, never on beside it:** the message's old task (`trig_01ARjRGWY6fckEdz44pdPv6W`, since 31/12, 12:52) and, from 1/1
  after the first message, the two watchdogs (`trig_01Hxc2aTdaT8ppu9irdyw4iH`, `trig_01A38ixkS68iqMQjr5sg5jzf`), which keep the
  evening of 31/12. **Done on 1/1, 12:20:** the day's first
  message went at 11:46, the two watchdogs are off (this task's own watch has its wake-ups for 16:00, 19:00, 21:00, 23:00), and the seven older
  tasks, stopped by 30/12, are deleted (his word, 31/12, 00:21: «Αν βγει το αποτέλεσμα που θέλουμε τότε σβήστες εσύ»). One scheduled task runs.
- **PicWise's part is `docs/MESSAGE_TODAY.md`**, written anew by the day's work by 10:55 (11:20 until 31/12), its form in
  the file itself; its receipt in `docs/DAILY_REPORT_SENT.md` as before. The day's work sends him nothing itself: no
  report, no notification. Its hours: the night and the server 08:00, the posts 09:30, the emails and this file 10:30 to
  10:55, Taxi Hub and the message to 11:40, the day's work around them to 14:00. Where this document says "the report",
  from 29/12 it is this file, and the rest goes in the records.
- **Every other session puts what it has for him on the list «FOR HIS NEXT MESSAGE» below**, never in a message of
  its own; the day's work carries at most two lines of it a day, the most useful first.
- **A notification outside the message only for what only he can do and cannot wait:** a payment that failed, a
  service about to be cut off, a Google sign-in he may not have made, the site still down after 30 minutes of mending.

**FOR HIS NEXT MESSAGE** (a line stays until he answers or it is overtaken; seven days without an answer, the general
manager decides, unless it is money, an account or a legal text):

1. Answered, and on the site since 30/12 (02:10 and 02:45 Athens): the Recommended without a barcode, his word of 29/12,
   «Να επιτρέψεις τα προϊόντα χωρίς barcode» (rule 7 of the contract). Not asked again.
2. The search "phone": asked 27/12, no answer in seven days, so the general manager decided (1/1): "phone" alone asks which, the smartphones first, then the
   basic, the cordless and the office ones. It goes up in the night of 3/1. Not asked again.
3. A nightly copy of the price history outside OVHcloud, in a private repository of his GitHub: a new repository and a
   new secret, his to allow (proposed 27/12, measured 28/12, below; asked again from 3/1).
4. Awin's token (made by him on 18/11, 90 days) ends about 16/02/2027; without it the offers and the joined shops' list
   stop. From 60 days before, once a week (the scheduled task's prompt, C.3): **in the message of 29/12** («λήγει σε 49
   μέρες· να σου στείλω τα βήματα;»). His word, 29/12 14:50: «Για το 2 θύμισέ μου το ξανά πέντε μέρες πριν»: no
   weekly line (it replaces C.3's); **asked once more in the message of 11/02/2027** (16/02 less five days), with the steps.
   His word, about 18:40 the same day: «Από μένα έχεις έγκριση να διαχειριστες στο κλειδί για το awin»: the key is the
   general manager's. Only a person signed in to his Awin account can make a new one, so two steps stay his: make it
   (Awin, «API Credentials») and paste it into GitHub's secret `AWIN_API_TOKEN`, never in a chat or a file. Then the
   general manager carries it to the server (the next push to the site's branch: `server-deploy.yml` writes it into
   the server's environment) and checks that the offers and the joined shops' list read with it.
5. January's posts, about two weeks a yes («The posts in batches» below). **4 to 16/1: answered, «Ναι να βγούν», 31/12, 00:32 Athens** (seven reels and
   twelve pins, the picture `2027-01-overview/2027-01-04-to-16-overview.jpg` on `claude/social-posts-files`): 16 in Metricool since 00:38, the three that
   say the night's figures left to the day's work of 5/1 («The posts in batches», batch 2). Not asked again. 18 to 30/1, `2027-01-overview/2027-01-18-to-30-overview.jpg`: for February, asked about 28/1 (at most 20 a month, «The posts in batches»).
6. A free listing at AlternativeTo (an account on mysubby.cloud@gmail.com: his), proposed in the campaign's doc for 3/1.
7. The price-drop notice he asked for on 9/12, on the visitor's own device (step 6 below): built and tried since 28/12
   behind its switch, off, in the site's code. Its words, its look and one sentence of the privacy page are his: «Η ειδοποίηση
   πτώσης τιμής που ζήτησες στις 9/12 είναι έτοιμη· να ανάψει, με μία πρόταση στη σελίδα απορρήτου;», on a day with a line
   free, from 31/12; its picture is what `tools/try_price_drops_notice.py` draws, the sentence is in
   `docs/PICWISE_PRICE_DROP_NOTICE_SPEC.md`, 4. **Ready since 31/12 on `claude/price-drops-on`** (the switch on, the sentence in the privacy and the cookie page
   with the day beside them, the tests; it prepares nothing); its picture for him: `2026-12-31-notice/price_drops_notice.png` on `claude/social-posts-files`. In the
   message of 5/1 (the order of the questions: below). On his «ναι»: the site's branch merged into it (the night's and the light release of 3/1 are in it since 2/1, `466b3570`, tests 53288683293, both jobs green; if the opened categories went up instead, they are merged in), the day of the two pages put right, the tests green, up as a light release.
8. Answered on 30/12, 10:27, before it was asked: January's figures as an email to British editorial offices on 4/1, 12:00, once
   each (**fifteen since 2/1**, every one of them an office whose own page says it takes press releases; the texts, one for each trade (text Ζ, of 760 words, for the one
   that asks for a whole article), and the reply if one answers: the Project's doc `claude/PicWise-gramma-ianouarios.md`). His word: «Στείλε τα e-mail που θέλεις όπου πιστεύεις ότι χρειάζεται».
   On 4/1 the day's work: from 08:30 `claude/look-january-sales` again (its "Run" line; its `FILE` line kept as `data/january_sales_2027.json`, its
   `FIGURES LETTER` and `E|` lines in the texts), the article's picture (`templates/build_press_chart.py` on `claude/social-posts-files`), each office's page
   read once more, all sent at 12:00. **The same word stands for PicWise's other emails:** the general manager sends what he holds needed, to addresses that say
   they take such emails, one each, never twice, true figures only, the text in the Project first, nothing that binds him or costs money. **How an email goes from here** (tried 2/1): no `https://`, no `www.` and no
   other site's address in its text (Gmail's connector turns each into Google's own, which opens a warning page), ours as `picwise.subby.cloud/...`; a draft first, read back and compared, then sent by its number (the Project's doc `claude/PicWise-grammata-4-1-ergaleia.md`, 8).
9. **Whether the shops' "was" prices were ever charged: answered «Ναι», 31/12, 15:59, in «Manager», to the question in its true words** («Να το βάλω στο site και να φύγει στις
   εφημερίδες στις 4/1;», without names of shops; he had asked «Γιατί να ενοχληθούν θα το μάθουνε», and was told: hardly, no name is given, not even to a journalist who asks; a shop that always
   writes "was" prices may see itself in the page; the worst is one ending its partnership). **On the site since 16:03** (`cbf367af`, a light release, run 52977687560; health 52978248892 within every
   limit; the page drawn at 390 and 1,280 px, 52978292452). **What is true, and all that is ever said:** 37 shops gave 6,529 products a higher price beside the one to pay; 348 of them, one in
   nineteen, had cost it on any night they were seen (266 at one shop); 5,567 had not cost more on any of those nights; at 18 of the 27 shops with ten or more of them not one had. First seen from
   12/11, all by 26/11. No name of a shop, no table or word by department (in most one shop holds most of the products, so it would point at it), no typical saving until it is counted again.
   **Still to do:** on 4/1 text Ε (the Project's doc `claude/PicWise-gramma-ianouarios.md`) to the offices 1, 2, 3 and 10 in place of their first text, its figures and
   `data/was_prices_2027.json` counted again by `claude/look-was-prices` (its "Run" line) between 00:30 and 05:00 Athens of that day, for the night's answers are kept only until 05:07.
10. **Pinterest: the site declared as ours** (his account, «Settings, Claimed accounts»; the proof is on the home page since 28/12, so it is a press or
   two). Our pins of November and December were seen 0 to 4 times each (Metricool, 31/12) and none was pressed; the pins of a claimed site carry the
   account's name and are counted for it. Before the first pins of January (4/1) if a line is free, **and with it, since 31/12, Bing's own tool** (Bing Webmaster Tools: signed in
   with the same Google account, «Import from Google Search Console» brings the site and its lists, a few presses, free): Bing had read 53 of our 900 pages in the five days since it was
   told of them, its index also answers DuckDuckGo, Yahoo and ChatGPT's search, and a new site is seen there sooner than on Google: «Να σου στείλω τα βήματα για να δηλώσεις το site
   σε Pinterest και Bing; Είναι δωρεάν, λίγα πατήματα στον λογαριασμό σου.». **The steps stand written, in Greek, one at a time, in the Project's doc `claude/PicWise-vimata-Pinterest-Bing.md`
   (1/1), with a third of a minute's work for Google:** asked page by page on 1/1 (Windsor.ai, `inspect_url`), four of five of our likeliest pages are "unknown to Google" ("LED ceiling lights",
   "stud earrings", "double beds", "Xbox games"); it took the sitemap once, 26/12, 13:27, the second it was submitted, with 473 addresses, and has not come for the 911 of today. Submitting it again is his press in Search Console.
11. **An address of PicWise's own: answered «Όχι», 31/12, 15:47, in «Manager». Closed for good: never asked, proposed or prepared again.** His words, dictated: «Όχι σε ιπποτομέα θα
   βρίσκεται στο subic club και άμα τους αρέσει», that is, the site stays a sub-domain, on subby.cloud, whether the shops like it or not; the same as on 30/10 and 11/11. So the site is
   `picwise.subby.cloud` (`PROJECT_RULES.md`, 8), in the letters of 4/1 too. `claude/own-address` never goes on the site for this purpose; the refusals of the shops are met by other means.
12. **His own story, to Greek business sites** (written 31/12; his name and two sentences of his own, so his): a man from Piraeus with a site for British shoppers is news there as no 101-shop price count is
   in London, and a link from a known site counts with Google in any language. The text ΣΤ stands ready in `claude/PicWise-gramma-ianouarios.md`; the outlets are not chosen (only those whose own page says
   they take press releases, one email each: the session of 1/1 or after reads them). «Να στείλω σε ελληνικά site για επιχειρήσεις την ιστορία σου, πώς έστησες από τον Πειραιά ένα site για την Αγγλία; Θα γράφει το
   όνομά σου και δύο δικές σου προτάσεις.»
13. **The count of the "was" prices as one picture, for him to post on Reddit** (written 1/1; an account of his own, so his): a community there reads nothing but such pictures
   (r/dataisbeautiful), it is free, and it is the one place found where a site nobody knows can be seen by many on its first day. No shop is named, the figures are item 9's. The title, the first
   comment with its Greek beside it, the day and hour (5 to 7/1, after the letters of 4/1) and what can go wrong: the Project's doc `claude/PicWise-anartisi-dedomenon.md`; the picture:
   `2027-01-reddit/was-prices-31-dec.png` on `claude/social-posts-files`. «Να σου στείλω έτοιμη μια ανάρτηση για το Reddit, με το διάγραμμα για τις παλιές τιμές των καταστημάτων; Την ανεβάζεις εσύ, με δικό
   σου λογαριασμό, δωρεάν.»
14. **A link to PicWise on his own domain's first page** (written 1/1): `subby.cloud` answers with a page of its own, "Subby Cloud", whose HTML holds no link at all (`look_parent.py` on
   `claude/look-live`), so nothing tells Google that the domain it may know leads to PicWise. One line there, "PicWise: compare prices in UK shops", costs nothing and waits for nobody else; the
   page is of his other work, in another repository, so the words and the place are his. «Να βάλω στην πρώτη σελίδα του subby.cloud έναν σύνδεσμο προς το PicWise; Βοηθά τη Google να το βρει.» On his
   «ναι»: that repository attached to the session, one plain link in the page's own HTML (not drawn by its script), its own rules read first.

15. **The categories he closed on 22 and 23/11 that people look for most** (counted 2/1; **asked on 2/1, before the others, because a «ναι» that day shows them by the morning of 4/1, when the letters go out**). Of
   forty everyday things asked of the live site 23 find nothing, most of them because their category is closed: "rug", "mirror", "curtains", "blinds", "cushions", "duvet", "bed sheets", "towels". They were closed on
   22/11 with all the decor and the linen, as the general manager of that day had proposed line by line, for products of small value or hard to tell apart; a rug's middle price is £120, a mirror's £221, a duvet's £112.
   «Να ανοίξω ξανά χαλιά, καθρέφτες, κουρτίνες, μαξιλάρια, παπλώματα και πετσέτες; Όποιος τα ψάχνει τώρα δεν βρίσκει τίποτα.» Only these lines of his list open, each by its own name; every other line of the decor and the
   linen is written closed (artwork, wallpaper, vases, clocks, candles, Christmas, tablecloths).
   **Ready on `claude/open-decor`** (on top of the night's release of 3/1). Looked at four times on a whole night prepared with the lines open (53252059733, 53255808733, 53258523543, 53263084555; 180 searches), each time what was
   wrong mended: "rug" 645 cards, "mirror" 179, "curtains" 71, "blinds" 67, "cushion" 129, "duvet cover" 189, "bed sheets" 90, "duvet" 10, "towels" some 40; some 5,200 products, most of them one shop's, Homespace Direct (today 485
   on the site, nearly all lamps), which would then be at its most, 5,000; 700 of the cushions Gardenista's, which pays us and shows 21 today. Read by an independent reader (592 titles, 477 searches: fifteen findings, every one a test now). Nothing else on the site moves: 2 of the 90,960 products of 2/1 and 16 of 16,432 searches are
   read otherwise, all of them of these kinds (look 238 and the small look after it). **After a «ναι»:** the branch goes up in the night as the release that prepares (its head and its tests: the handoff); the shops' checks ask the
   new products on their own sites during the day after, and they show from the next morning.

16. **Google asked for eleven of our pages, as on 27/12** (written 2/1, 12:40, as "the list given again"; put right at 12:43: the site's own log says that the list is not what brings it). Minute by minute (`look_google_order.py`,
   53114033816; `look_readers.py`, 53284621274): it took `/sitemap.xml` on 26/12, 13:27 UTC, the second it was submitted, and read no page of ours for the 27 hours after. On 27/12 eleven pages were asked for in Search Console
   (through his Chrome, on his word of 26/12, «Άνοιξε το εσύ με το chrome»; done by 16:35 UTC): it read all eleven by 00:27, and then what they lead to, 198 different pages in a day. The eleven of 28/12 it read within four hours, and a dozen
   more. Since 31/12, 12:47 UTC, two. So the press that works is that one: 22 pages asked for, 22 read. **Which now:** ten pages lead to 408 of the 588 it has not read (`look_net.py` on `claude/look-live`, 53285810509), and it holds them as they
   stood on 27 and 28/12, before batches 3 and 4 opened: furniture, jewellery and watches, pendant lights, tools, golf, fashion, lighting, computers, perfume, tyres; and first of all `/uk-price-check`, where the letters of 4/1 lead, which it
   has as on 28/12, 20:27, without January's count or the "was" prices. «Να ζητήσουμε από τη Google να διαβάσει άλλες σελίδες μας, όπως στις 27/12; Τότε διάβασε σχεδόν 200 σε μία μέρα· από την Πρωτοχρονιά σταμάτησε. Με ανοιχτό το Chrome στον
   υπολογιστή σου το κάνω εγώ, αλλιώς είναι τέσσερα λεπτά από το κινητό σου.» On his «ναι»: step 3 alone of the Project's doc `claude/PicWise-vimata-Pinterest-Bing.md` (the eleven addresses in order; three of them from his phone), before
   4/1, 12:00 if it can be; the day after, the log is read again in the same way, and the next eleven chosen by what it brought.

**The order of the questions, ONE a day since 31/12, 12:59** («Όλα τα θέματα μαζί δεν με βοηθάς έτσι κάνε μου μία ερώτηση»): 1/1 item 10 (no answer yet: not before 8/1 again); 2/1 item 15 (above); 3/1 item 16 (the letters
go out the day after, and whoever writes of us sends Google here); 4/1 item 13 (the sales are the talk of these days only, and an account made that day is some days old when the picture goes up, 7/1); 5/1 item 7;
6/1 item 14; 8/1 what is left of item 10; then 12, 6, 3. When he answers one the same day, «Manager» puts the next.

**IF THE SITE IS DOWN** (his word above). Whoever sees it, the day's work, the watch, «Manager» or any
session, mends it at once, before anything else, without asking; he reads of it in the next message, one line.

0. It is down when `https://picwise.subby.cloud/health` fails twice, a minute apart. Every look is a LIVE one (owner,
   2026-12-30, «Ναι θέλω»), from GitHub: the health run or `look-live.yml` (about a minute, no web call). Not WebFetch: the
   plain address may come back as a stored copy, hours old, that still says "ok", and an address made up on the spot may
   wait for his approval with nobody there to give it (31/12). A tool that refuses is not a site that fell.
(Of `gh` only `gh api` works in a session here; R is `repos/nikkaradimitris-cloud/picwise.concept/actions`.)
1. A release under way (`gh api 'R/workflows/server-deploy.yml/runs?per_page=3'`)? One that does not answer puts the
   release before back by itself: wait for its end.
2. Read what the server says: `gh api -X POST R/workflows/server-health.yml/dispatches -f ref=ccr-1361f1a7-dcpo60`, and its log.
3. The server answers and the site does not: run the last green deployment again (`gh api -X POST R/runs/<its id>/rerun`; where
   that is refused, a commit on the site's branch that changes one line of a comment under `deployment/server/`): it
   restarts the site on the same code, prepares nothing, takes minutes.
4. It fell after a release and a restart does not bring it back: the site's commit before that release goes back on
   `ccr-1361f1a7-dcpo60`, as a new commit on top that holds its files (`git commit-tree '<that commit>^{tree}' -p <the live
   commit> -m "Back to <that commit>: <why>"`, and a plain push of what it prints: nothing refuses it, as a forced push may
   be refused), its run followed to the end. **Since the light release of 2/1 this
   takes minutes** where it took an hour: the catalogue the release before reads is kept beside the new one
   (`/srv/picwise/shared/prepared/kept`), goes back in with it, and is prepared again while the site answers. It holds for 28
   hours from when that catalogue was prepared (a release of 00:05 can be taken back so until about 11:00), and only
   to a commit that has this in its `deploy.sh` (the workflow sends the script of the commit pushed). Past that, as before: an hour, the site on the newer release meanwhile.
5. The server does not answer at all (the health run cannot connect): the account's email and OVHcloud's status page.
   A payment or a suspension, as on 25/12: only he can pay, so a notification at once, one line, what to press. A
   failure of theirs: look every 15 minutes; when it lasts past six hours, the domain goes to the backup on Vercel, if
   the backup answers (its records are kept at Vercel), and comes back the moment the server does.
6. Up again: every page read from outside (the health run), the cause and the mend in PROGRESS.md and the handoff, and
   one line in `docs/MESSAGE_TODAY.md` («το site έπεσε 10:12 με 10:20, το σήκωσα»).

**A mend goes on the site without asking when every one of these holds:**

- it corrects what a rule already says (a wrong kind, a wrong card, a page or a check that fails), or
  carries something behind its switch, off; it changes no rule or contract, no word a visitor reads,
  no look, nothing of Google, no legal text, no secret, not how products are ordered or recommended;
- every test module passed on GitHub on that very commit (but the two known), and its numbers were
  read on the server's catalogue before and after, none worse;
- it does not go up between 02:30 and 07:30 UTC (the night's recording and preparation), and one
  that prepares the catalogue goes up at most once a day;
- its run is followed to the end, the health look is within every limit, and what a visitor sees is
  read from outside; anything worse, the release before goes back the same hour and he is told;
- it is written in PROGRESS.md and the handoff the same day.

**An independent reading** (since 31/12), before any release that changes what the site answers or draws, and before any figure about others is put to him, on
the site or in a letter (on 31/12 the day's question had said "79 of 6,089" of the shops' old prices where the count shows 348 of 6,529): one agent that has not seen the work written
reads the difference between the live commit and the release, with the files named and what to look for (an exception, a wrong product, a cost that grows, text
not escaped, a date), told to try it in a copy of its own, to write and send nothing, and to give at most eight findings with the input that shows each. About
13 minutes. The first one found six in a release that 448 modules and a look of 15,977 searches had passed, one of them a search that asked itself again
without end. What it finds is mended, tested and looked at again before the release goes up; the odd inputs it tried go into a test.

**To see it as a visitor does** (since 31/12; it showed that day eight things no test and no text had): the last line of the workflow on
`claude/look-live` with `look_shots.py 390:/uk/furniture/ 1280:/ ...` (pages drawn whole by a real browser, a phone's 360 and 320 px too) or
`look_use.py walk` and `look_use.py fingers` (searched, pressed, dragged, no shop's button); its "Run" line changed and pushed; the pictures out of the
log with `shots_from_log.py`. After each release that changes what is seen, and once a week of pages not looked at lately.
**The pages read by eye, what no count shows** (1/1, all on `claude/look-why`, a minute or two each, its last step changed and pushed): `look_recommended.py all`
(the Recommended of each open page), `look_cheapest.py all` (the three cheapest of each plain page), `look_page_made_of.py` (which kinds a page's products are
besides its own), `look_strays.py` (what stands with a kind and does not say its name), `look_maker_words.py` (searches a word of which stands in a maker's
longer name alone: "taylor swift perfume" and Taylor of London), `look_new_kinds.py` beside `told_apart.py` with a file of searches
(`words_3_january.txt`, 437 of them: what a branch answers differently, before its big look of 25 minutes). A half hour of reading found what 16,000 searches
had not: once a month, and after any release that moves a hundred products. **An agent's call holds this session until the agent ends, 10 to 25 minutes:** never
within half an hour of a part or of the hourly look.
**A look's branch carries no `tests.yml`** (taken off `look-why`, `look-live`, `look-visitors` and `look-prices-between` on 1/1): each push of a script there started the big tests on
old code, an hour of them, and a failure wrote to his email. A new look's branch, made from the site's, takes the file off first.
A branch named `look/...` starts no tests at all: a copy of work not yet tested is pushed there (`git push -f origin HEAD:refs/heads/look/<name>`) and named in the
look's `ref:`, so that it is looked at while the whole suite runs here; the branch itself goes up when the suite is green. Two such stand now, `look/kinds-3-jan`
and `look/makers-3-jan`, named by the two looks' files: to be deleted when those are given others.

**His word for Google, 25/12, 15:50 Athens:** «Δεν με ενδιαφέρει να μάθω τώρα βγάλε live σελίδες των
κατηγοριών τα καταστήματα αλλάζουν κατά καιρούς η σελίδες είναι η υποδομή στο google φτιάξε με τα
κριτήρια της google το καλύτερο δυνατό αποτέλεσμα που πρέπει να έχουμε για να κερδίσουμε το σεο στα
χαμηλά λέξεις κλειδιά δες πόσες υποκατηγορίες έχει φτιάξε τα παίζεις και τμηματικά ανεβαζέτα»: the
pages of the categories and their sub-categories, their words and look among them, go live open to
Google, batch by batch, without asking again (`docs/PICWISE_GOOGLE_PAGES_SPEC.md`, section 0; step 5).

**What still waits for his word:** the site's other words and look, the rules and the mission, money,
anything of Google beyond those pages (Search Console, Merchant Center, a product's own page), a legal
text, a secret or an account, `main` (the list "What it always asks first" below). Building one of these
behind its switch, with its numbers, does not wait: the switch does.

**The plan** (he asked for it on 25/12, 14:25: «ένα έγγραφο το οποίο να ξέρεις από πού ξεκινάς και
πού θέλεις να φτάσεις ... να βάλεις τις διαδικασίες κάτω και γύρω από αυτές τις διαδικασίες να
αυτοσχεδιάζεις»): https://claude.ai/artifact/AvgTMTVxQPCMs7y23cDy4E, in Greek, for him; the order
below is its working list, and a change of one is a change of both. Its stops, visits a week and what
is true by then: 31/1/2027 50, up to 17 shops that pay; 31/3 200, the first commission, the next
applications; 30/6 1,000; 31/12 5,000 (what each is worth: in the document, estimated until step 3
counts our own). When the way changes: by 28/2 the posts bring under 50 visits a week -> one post a
week, the time to Google's pages; visitors come but fewer than 1 in 10 press a shop's button -> the
page first, no promotion; over half of the new applications refused -> none until the visits double;
end of June under 300 a week -> he is told plainly whether it is worth going on so. On the 1st of each
month the document's states and numbers are brought up to date (Claude Docs).

**Where the business stands, read on 25/12:** visitors' searches 5 in the 7 days to 24/12
(health 51779248091). Of the shops on the site 6 pay a commission: Back to the Office, Tyres UK,
Living and Home, Ready Steady Bed, Game Over, Gardenista; 11,476 of the 73,804 products counted,
15.5% (programmes 51684232988); no application is pending at any other shop of the catalogue.
Awin approved 13 of the 151 applications of 9/12, 11 with a feed, none on the site yet; 54
rejected. Instagram 1 follower, Pinterest 0; the four posts of November were seen twice in all,
and every one advertised shops the account is not joined to (Geepas, InStock UK).

**The release of the night of 25 to 26/12** (the printers' kinds and the joined shops, under his
standing words): the work branch's code at `4c2049e`, once both test jobs of that commit are green
(run 51793901529), up between 00:05 and 02:30 Athens: it prepares the catalogue (about 45 minutes), and
the day's one preparation of 25/12 is spent. The session of his Project that built it wakes at 00:05 for
it; if at 01:00 the site's branch is not there and nothing says why, the day's session does it, before
04:00 Athens (02:00 UTC), or leaves it for after 09:30. The night's recording (03:07 UTC) then names the
first three shops, and the preparation of 04:17 asks for them. Going back: `c4a4d08`. **Up at 00:06
Athens on 26/12** (the session of his Project; run 51855000627, success; prepared 22:52 UTC: 79,938
products of 101 shops; 15 of 15 pages and 12 of 12 searches the same; health 51860685300 within every
limit, 91 pages answered).

**The order, the first not done first:**

(Read with this since 31/12: hardly anybody comes yet, some 40 pages a day with our own looks among them and nine showings on Google in a week. So of what
follows, what brings people, the pages Google has still to read, the letters to the press and his accounts, comes before what makes better what they find.)

1. **A shop that pays comes in by itself** (question (4) of 25/12, answered by the role). Built and
   tried on 25/12 (`4d21121` to `4c2049e`; `picwise_providers.joined_shops`), its switch on
   (`data/joined_shops_switch.json`, with the numbers): the checks' recording names each night, from
   Awin's programmes and feed list, the feeds of the joined programmes neither link carries (one
   English feed for the UK each, imported within 7 days, 3 new shops a night, the largest first), and
   the preparation asks for them in the second link itself; Awin refusing it twice, the link is asked
   as he gave it. No new link is asked of him for an approval any more. The trial (run 51788338106):
   8 shops come in, 7 with products, at most 19,207 of them, so about 31% of the catalogue would pay
   in place of 15.6%. Their products show only once the checks passed them on their own sites, so they
   come over the days after. Left out for now: The Happy Puzzle Company, whose 1,813 rows carry no
   category words (run 51792522224; the AI could name them from their titles; measured 28/12, trial 52192692452: its rows carry a title, prices and links alone, most titles a name in capitals, so a line would be a guess and a search would not find them: not proposed until its feed carries a category or a description); Direnza, McIntosh UK and
   Tech Trade, feeds not imported for a week and more; Geekbuying and GL Technologies, joined of old,
   whose feeds are for the United States and date from May. To read each morning: the health's line "checks, the joined shops in
   neither link", the shops new in the night, the AI's cost, what the checks say of each new shop, and
   of it whether its pages' prices are its feed's: the night's record gives "proof same/asked" and the
   commonest ratio. Few the same after three nights: the look of the checks' rules 7.5 the same week (a
   push of `claude/look-shop-prices`), or its cards say a price its pages do not (found so on 26/12: 6,852
   products of seven shops, some for weeks). A shop whose page and feed agree and whose basket adds the VAT
   (GamingKit) no reader sees: of a new shop one product's basket is read by hand, once. And its name:
   Awin's is held against the one its own site gives itself (`--names`; `shop_names._OWN_NAMES`).
2. **The shop window tells the truth.** The home page and the departments show a kind only when its
   search answers with it: on the site since 25/12 13:15 UTC (`c4a4d08`): the drum vacuum shown as the
   honest pick of robot vacuums left, and with the lexicon of 23/12 the signage display shown as the
   TV. The thermal ticket printer shown as the printer leaves with the printers' kinds of 25/12
   (`9f34736`, `93d9f76`, `e000296`: till, plastic card and large format printers kinds of their own,
   a title that prints by direct thermal or thermal transfer a label printer; 46 of 80,044 products
   change, all printers, "printer" 223 -> 177, its Recommended a Canon i-SENSYS; run 51791729512).
   Then question (8), a narrower kind with no product shows none in its search too, its broader kind
   the first of the two searches to try; **not for the winter and summer tyres**: the shops' rows
   carry no season (run 50452565930), so "none" would be false, and Tyres UK pays (since the pages'
   release of 26/12 "winter tyres" is answered by the makers' names of their lines, and the two are no
   kinds any more). **Built 26/12
   behind its switch, off** (`6672066`, `975227a`; `picwise_providers.narrower_none`,
   `data/narrower_none_switch.json`, read only when a search answers, so turning it prepares
   nothing again): on the catalogue of 25/12 22:52 UTC (look 51863702912) 7 of the 45 narrower
   kinds change, "play tent" 1,296 (miniatures as toys), "safety shoes" 867, "work trousers" 375,
   "hiking boots" 80, "work gloves" 51, "robot vacuum" 9, "electric scooter" 1 -> none, 2,679 cards
   of another kind gone; the tyres' seasons kept (5,945); the meter's other 47 searches the same.
   Its «ανέβασε» is his: it changes what those searches show. Until a page is right a post does not
   lead to it (read before the post goes out).
3. **How many came, and from where, never who** (his word of 24/11, «πόσοι ... όχι ποιος»). **Its
   first half read-only since 26/12** (`count_searches.py --visits`, the health run: the visits by
   where they came from, from the site's own access log, numbers only; the 7 days to 24/12: none from
   Instagram, Pinterest or our links, no shop's button pressed). Its second half, below, when the
   posts bring visits: the
   visits and the presses of a shop's button counted by the word our own links carry (a post's
   `?s=ig`, `?s=pin`), numbers only, no cookie, nothing kept of a person; the same word passed on
   in Awin's own click reference, so that a commission says which channel brought it. First read
   what the privacy page and the home page's "Zero Cookies & Tracking" say: a change of their
   words is his. **Its second half built 28/12, nothing of the privacy page changed** (it names the
   referrer among the technical logs, and Awin's processing once one follows a link; the word is a
   channel's): the presses counted under the word of the page they were pressed on, read-only
   (`count_searches.page_word`, `fd4fe3d`); the word passed on as Awin's click reference by the button
   pressed on that page (`picwise_app.channel_word`, `clickref=pin`), behind
   `data/channel_word_switch.json`, off, on `claude/channel-word`; it prepares nothing. Its
   «ανέβασε» is put to him only once the count shows visits from our links.
   **Read on 31/12 (`claude/look-visitors`, by the browsers' names alone):** of the 3,396 "pages asked by browsers" of 30/12, 3,262 and all 47 presses were
   two tools that call themselves Chrome (one read 3,124 pages in an hour, the other pressed the 47 buttons); what is left is some 40 pages a day, our own looks among
   them. Awin counted 1 to 9 clicks on 26/12 and none since. From the light release of 31/12 such a tool is given no shop's address
   (`seo.only_calls_itself_a_browser`: a browser's name without what that browser tells of how it was asked, and no page of ours before it) and the health run
   counts it apart. **So hardly anybody comes yet: what brings people comes before what they find.**
4. Questions (5), (6) and (7) of 25/12 (a shop's main category changes only by a clear margin; the
   strategy's decision 4; a product back within 7 nights of its cut waits for its category), each
   behind its switch with its numbers. **(5) and (7) on the site since 28/12 00:06 Athens** (the
   release of the session of his Project, `6d33633`: `main_margin` 0.05, `returning_needs_category`
   true). **(7) built 26/12** (`e15ddc4`, `returning_needs_category` in
   `data/checks_switch.json`, off). **(5) built 26/12** (`e3681af`, `main_margin` in
   `data/shop_cap_switch.json`, 0; the night's note names each capped shop's second category). **(6)
   built 26/12** (`cc0490c`, `shared_first` in `data/shop_cap_switch.json`, off; trial 51874468780: the
   products two shops or more sell 2,774 -> 7,092, about 4,600 more places holding a second offer): put
   to him when the product pages for Google are built. (6), decision 4 of the strategy of 27/11: a shop over its most keeps
   first the products other shops sell too, with all their offers (today a product a cheaper shop
   keeps is last), for the product pages of step 5.
5. **The pages for Google, open in batches** (his word of 25/12, 15:50, above; the specification's section 0
   says how they are chosen, how a batch opens and how a page is taken back). **Batch 1, 26/12:** 462 pages:
   Furniture and Lighting whole, the main kinds of Tyres, Computers & tech, Jewellery & watches, Perfume,
   Sports. **Batch 2, 90 pages:** watches and jewellery by kind, metal, stone and maker, perfumes by size and
   maker, storage beds by size: opened on 27/12 after 09:30 by the session of his Project (`open` 2 in
   `data/category_pages.json`, nothing prepared; branch `claude/pages-batch-2-golf`), with every page saying
   more of its products. **Batch 3, 226 pages, open since 30/12 (02:10 Athens)**: clothes and shoes, the garden, home
   appliances, toys and games, more lights and jewellery, scents. **Batch 4, 123 pages, open since 30/12 (03:54 Athens, `13b1901`)**: tools (a department of its own), golf and video
   games, safes: the shops that pay (his word of 25/12, 14:24). Nearly all their products are one company's, so the rule is another
   there (the specification's section 0). **Batch 5, 114 pages, in the site's file since 31/12, closed: opens
   when Google has read more than half of batch 3** (its count of the /uk/ pages read, in the health run): two facts together, "grey outdoor wall lights", "round oak dining
   tables", "men's black shoes" (looks 209 and 210; the one page of ours Google has shown on its first page is such a one, "grey wall lights"). **Batch 6, 97 pages, closed: opens when Google has
   read most of batch 5**: clothes by whom they are for and by colour, more lights and jewellery, the perfume houses (asked again on 31/12, look 208). To open a batch: `open` and the
   day in `opened`, the tests, a light release after 09:30, then the hub and Bing told.
   **Batch 7 (6 until 31/12), 253, closed until a second shop of computers comes in whose prices are the ones a buyer pays**
   (GamingKit, left out on 27/12, was the second of nearly all of them). **Batch 8 (7 until 31/12), 446, closed until a second company's products
   come in or Google has read the first ones well:** the 422 sizes and seasons of tyres, whose two shops are one company's
   (Delticom), nine computer pages nearly all of one shop, eight kinds of mattress all of one maker's (its four shops here:
   `shop_names.company_of`), three of batch 3 found short before it opened.
   Once a week the pages that wait are asked again on the night's catalogue
   (`look_page_tables.py` on `claude/look-google-pages`): those that now have 8 products of 2 companies, none
   over 95% of them, go to an open batch. **Then:** the kitchen
   (its pans, mugs and small machines are Geepas's alone, not joined: a page when a second company sells them or 20 products are there),
   and the kinds of the next shops that pay. Each morning: the look from
   outside (`check_site_pages.py`) reads 60 of the pages in the sitemap; one that says `noindex` or does not
   answer is a limit. **Search Console can be read since 31/12, read only** (he connected Windsor.ai on 30/12, a trial, its last 30 days):
   `get_data` of `searchconsole` with `include_fresh_data`, `inspect_url`, `list_sitemaps`; nothing is given or asked there without his word. By it, on
   31/12, every page Google had read was in its index (8 of 8), and what is missing is Google's coming: 263 of our 900 pages read by 30/12, so **batch 5
   does not open on 1/1**; its rule stands. (31/12, 09:37: since the hub was told of the feed Google had read 39 pages that day, all of them new, as many as in the whole of 30/12, and has what it read in its
   index within hours: look at the count each morning.) **Since 2/1:** it came in bursts, each after something new to it
   (27/12: eleven pages asked for in Search Console, 198 read in the day after; 30 and 31/12: batches 3 and 4 opened and the feed told, some 90), and it stopped on 31/12, 12:47 UTC, with 588 unread: the count does not
   grow by waiting. So: first the eleven of item 16, on his «ναι», and the day after the count; if they bring it, the next eleven are asked the same way, each page the one that leads to most of the unread. **On 9/1, if
   nothing has brought it** (no «ναι», or fewer than 30 new pages read since 1/1), batch 5 opens all the same, as a trial of whether new addresses do: 114 pages of two facts, the kind Google has shown highest. **Told since 31/12:** the open pages are a feed too, `/new-pages.xml`, first the ones opened last, named in `robots.txt`, and
   its hub is told that it changed (WebSub, the way Google's own page on sitemaps gives; a push of `claude/websub` with its "Run" line): with each batch that opens
   and each morning after a good night. **Google reads some forty of our pages a day** (30/12: 39, 02:17 to 13:47 UTC; 31/12: 53, 00:27 to 12:47; 1/1: none by 08:45, though it took the feed at 05:34 and 07:38; of the 150 chosen ones 7 read so far: `look_google_order.py` with 8 days on `claude/look-visitors`), about half of them from this feed, in no order: so from the
   third light release of 31/12 the feed holds the price check, the home page and the 150 pages it has not read that a search is most likely to find (`data/feed_first.json`). **Written
   again when most of them are read** (look each Monday and Thursday): `claude/look-visitors` with `look_google_order.py` (7 days) and `claude/look-live` with `look_heads.py`, their logs
   kept, then `python3 tools/pages_to_tell.py ORDER_LOG HEADS_LOG --until <day>`, the tests, a light release, the hub told. A batch that opens writes its day in `opened` of `data/category_pages.json` beside `open`. **On trial from the light release of
   31/12:** half of the pages say in their title that they are cheapest first (`category_view.says_its_order`); read in Search Console by 28/1, with 200 showings
   a half or more (the specification's section 0).
6. **The price-drop notice** he asked for on 9/12 («θέλω να φτιαχτεί ο μηχανισμός για την ενημέρωση
   της πτώσης τιμής»): not built; what it keeps of a visitor is read against the privacy page first.
   **Specified 28/12** (`docs/PICWISE_PRICE_DROP_NOTICE_SPEC.md`): first a notice on the visitor's
   own device (the browser asks one public list of the night's lower prices and compares its own
   favourites; none of them is sent, as the privacy page promises); its words and look, and one
   sentence of the privacy page, are his. A notice that brings the visitor back (a browser's push, an
   email) keeps personal data: his, once the first shows use. **The first built 28/12 behind
   `data/price_drops_switch.json`, off, on `claude/price-drops`** (the list `/price-drops.json`, 5,585
   products and 43 KB on the catalogue of 27/12; the browser's script of its own; the panel's "▼ … now"):
   put to him with a picture and the privacy page's sentence on a day he is written to anyway.
7. **The next round of applications at Awin,** when step 1 is on the site and step 3 counts 200
   visits a week: his yes is given (25/12). Of the 67 answers to the first, 54 were no, and by his
   rule of 21/11 a shop that says no leaves the site: so not before.
8. **A second network, for the shops Awin's programmes refuse us at** (written 31/12, not looked into yet): Skimlinks and Sovrn pay for a link to any shop of
   theirs after one approval of the site, for a part of the commission. Read their terms (whether a site with Awin's own feeds may use them, what they ask of a
   site) when 200 visits a week come; the account, the disclosure's words and the money are his.

9. **Pinterest publishing by itself from a feed of ours** (written 31/12; read that day in its own help, "Auto-publish Pins from your RSS feed"): for a business account whose site is
   claimed it makes a pin of each new item of the site's RSS 2.0 feed (not Atom, so not `/new-pages.xml`) within 24 hours, the oldest first, up to 200 a day, as many feeds and boards as
   we like, free, and outside Metricool's 20 a month; the picture is the item's `<enclosure>`, the link must be to the claimed site. What it needs: his claim (item 10 of «FOR HIS NEXT
   MESSAGE»), a feed whose items come out a few a day, a picture for each page by the template of January's photo pins (`templates/build_pins.py`; photos of shops the account is joined
   to, no price), his «ναι» to the pictures and one more step in his account. **Not before January's twelve photo pins say whether anyone sees them** (4 to 16/1, read in Metricool on
   17/1): 50 views each or more, it is built; else the time goes to Google's pages.

10. **A count a month that only we can make, for the press** (written 1/1): the letters of January (30/12 to 4/1) go to fifteen offices, and a second letter to an office needs something
   new to say. The nights keep every price since 12/11, so each count is a question asked of them, ten days before the day it is about, and sent four working days before it:
   **February:** do perfume and jewellery cost more before Valentine's Day (14/2) than on 15/1? Counted on the nights of 9/2, sent on 10/2, 12:00. **March:** Mother's Day is 7/3: the same of
   jewellery and perfume, sent on 3/3 if they stand apart from February's (flowers: two products of one shop here, no count). **April:** in which month garden furniture cost least, January to
   April, sent on 28/4, before the bank holiday of 3/5.
   **Ready since 1/1: `look_prices_between.py` on `claude/look-prices-between`** (FROM, TO and KINDS in its workflow, then a push; half a minute): of each group of kinds the products seen on both
   nights, how many cost more or less and by how much, how many shops, and everything else beside them. Its trial, 15/11 to 18/12 (53105282844): before Christmas perfume's basket +0.2% (269
   products of 4 shops), jewellery's +0.4% (383 of 6), toys' 0 (81 of 5), everything else, tyres apart, -6.2% (14,796 of 51): prices that stood still, as January's did.
   Each: an independent reading of the figures before they are said to anyone, a section on `/uk-price-check` in the
   form January's has, the same offices once each, and never one that has answered no. Nothing in the figures, no letter: that prices stood still is said only where it surprises (January's did).

No paid advertising: his rule (never a campaign), and 84.5% of the products would earn nothing.

### The posts in batches

About two weeks of posts at a time, sent to him before the first goes out. The campaign, its look, its
words and the banners' template: the Project's doc `claude/PicWise-social-kampania.md`. A product shown
in a post is from a shop the account is joined to; the site's order and its Recommended never change
for it. At most five hashtags on Instagram, #ad among them (its limit since December 2025). The images
go to the branch `claude/social-posts-files` (never merged, never deployed), whence Metricool copies
them.

Before a post goes out its count, price and stock and the page it leads to are read again on the site:
one that changed does not go out as approved, it is drawn again and shown to him.

**At most 20 posts a calendar month** (read on 31/12 in Metricool's own help, "Main differences between Free and paid plans"; the account shows no sign of a paid
plan): the free plan publishes 20 a month, each network counted by itself, and leaves the rest unpublished without a word. January has 19 (16 scheduled, three
on 5/1), so **the batch of 18 to 30/1 does not go out in January**: it is asked about 28/1, for February, at most 20, chosen by what January's were seen by. Until
now that is nothing: the pins of November and December 0 to 4 times each, Instagram's none (Metricool, 31/12). If Instagram still shows none by 16/1, its
places go to another network (YouTube's Shorts are shown to people who do not follow a channel; the channel is an account: his) or to pins. A paid plan is money and is not
proposed while nobody sees the posts.

- **Batch 1, approved by him on 25/12 (14:15), in Metricool since 14:21** (blogId 8144151, 12:00 Greek
  time). 26/12 the price check, to the home page, and 28/12 the laptops, to `/search?q=laptop`:
  scheduled, Instagram and Pinterest. 30/12 the office chair, to `/search?q=office%20chair`: a DRAFT on
  both, because it says a price and a count ("24 office chairs in stock", £58.99 at Living and Home);
  it is made to publish only that morning, when the chair is still the Recommended, in stock, at that
  price, and the count is still 24. Look at 10:00 on each of the three days (updateScheduledPost,
  `draft`; everything else sent back as getScheduledPosts gives it). From 29/12 the day's work alone does it:
  the session of his Project that made them no longer wakes for it.
  **30/12, 09:33: the chair did not go out.** The count is still 24, but since 02:45 the Recommended is the middle product (his
  word of 29/12), a chair of £105 at a shop the account is not joined to: the two drafts stay drafts in Metricool, never
  published; a chair without a price is in January's batches (28/1).
  The laptops' pin leads to `/uk/laptops/?s=pin` since 26/12 (the same four choices; Metricool's id changed
  with it: read it afresh); the chair's goes to `/uk/office-chairs/?s=pin` at its morning's look.
- **Batch 2:** six posts for 4/1 to 15/1, Monday, Wednesday, Friday, drawn by 2/1, of the shops that pay
  then. Two are drawn (26/12), with no price and no day's count in them: how to read a tyre (4/1, to
  `/uk/tyres/`), the UK's bed sizes to scale (8/1, to `/uk/mattresses/`); January's price check for 6/1. Their
  words: the campaign's doc; what draws them: `templates/` of the images' branch. Every link of a post ends
  with `?s=pin` or `?s=ig`. Asked on 25/12 (14:35) whether the next batches may go out without waiting for his «ναι», a day
  after he is sent them; until he answers, they wait for it. **Since 27/12 every post of January is a reel on Instagram
  and a picture on Pinterest, with twelve pins on Pinterest's other days** (the campaign's doc); the pictures of each two
  weeks together, for his yes: `2027-01-overview/` on `claude/social-posts-files` (29/12; «FOR HIS NEXT MESSAGE», 5). The
  price check's reel of 9/1 is drawn again on 5/1 with that night's numbers (`templates/build_reel.py`); the picture
  shows the sample of 26/12.
  **Approved on 31/12 (00:32, «Ναι να βγούν»); 16 of the 19 in Metricool since 00:38, all at 12:00 Athens:** Instagram, reels, 4, 8, 11, 13
  and 15/1; Pinterest 4, 5, 7, 8, 9, 11, 12, 13, 14, 15 and 16/1 (the charts: `2027-01-04-batch-2/`, the photo pins: `2027-01-pins/`). None says
  a price or a count: on its day only the page it leads to is looked at. **The day's work of 5/1 draws and schedules the other three with that
  night's figures, on the same «ναι»:** 6/1 the January sales, reel and pin (`templates/build_january.py`; the figures in the text too), and 9/1 the
  price check's reel (`templates/build_reel.py`). To weigh before 15/1: the desk's pin leads to `/uk/office-chairs/`, whose first four were on
  31/12 all of a shop that does not pay us; the pin's link can still change (updateScheduledPost).

## Since 2026-11-07

The owner, 2026-11-07: «Εφόσον ξέρεις το στόχο και το mission με ποιο τρόπο μπορούν να σε
εξουσιοδοτήσω έτσι ώστε να τρέχεις εσύ το project μέχρι την υλοποίηση του ... εσύ να βλέπεις
να διορθώνεις να ανεβάζεις ... και να με ρωτάς μόνο για τα σημαντικά με μία αποστολή email
την οποία εγώ θα εξετάζω ... μία φορά την ημέρα να εγκρίνω είναι απορρίπτω και εσύ να
αναλαμβάνεις το έργο για όλη την υπόλοιπη ημέρα». Told the gains and the risks, the owner
chose the hour: «12.00 μεσημέρι ώρα ελλάδος». The daily limit for the AI in measures, $2
(proposed, not objected to; the owner may change it).

Every day at about 12:00 Greek time a scheduled task starts a new session of Claude Code
on this repository. That session follows this file. Its last message is sent to the owner
by email and to their phone. The owner answers in that session, once a day.

(From 29/12 its hours, its name and what reaches him: «ONE MESSAGE A DAY» above; what follows is how it was.)
**From 27/11 the day runs as one scheduled task, «PicWise — Ημερήσια αναφορά»** (owner,
26/11: «Μπορούν όλες οι εργασίες να μαζεύονται σε μία αναφορά?», «Όλα σε 1
νοικοκυρεμένα», «Ναι φτιάχτο»; his hours: «Στρογγυλή ώρα είναι 8 9 10»). It does the work
of the five tasks that each sent their own email (the daily work above, the night scan,
the email check, the social posts, the monthly check), paused, not deleted. Greek time:
the work from 01:00; the night and the server at 08:00, with the monthly check on the 1st;
the posts at 10:00 (Monday, Wednesday, Friday, Sunday); every email of the last 24 hours
at 14:00; one report by 15:00, its layout set by the task's prompt, which also sets the
day's hours and the notification (for the rest this file stands). After the report, a
receipt: one line in `docs/DAILY_REPORT_SENT.md`, the date and time only (the repository
is public), read at 16:00 by a second task, «PicWise — Φύλακας», which writes to the owner
only when the day's line is missing. Its runs of 27/11 to 1/12 left no receipt; on 1/12
the owner had the task made anew (the old one stopped on his word, not deleted); the note
written by its run of 2/12. **Seen on 2/12 in the scheduled tasks' list:** each of those
runs ended its first turn after about 3 minutes, having set its wake-ups (08:00, 10:00,
14:00, 14:50); every wake-up was delivered, yet no part followed (no health run started,
no receipt): as far as can be seen, a run started by the schedule does not come back
after its first turn ends.
So a run keeps its first turn open, waiting between the parts, until the receipt is
pushed; the wake-ups stay as a second chance only. The social posts are paused on his word of 29/11 («Δεν
ποστάρουμε ακόμα τίποτα», «Ναι να σταματήσεις προσωρινά»): none is prepared until he says
otherwise; on a post day the report's «Posts:» line says so.

## How a day goes

1. **Start.** Fetch `ccr-4f47068a-99ikwe` and work from it (fast-forward the session's
   own branch to it). Read, in this order: `PROJECT_RULES.md`, `docs/MISSION.md`, this
   file, the first section of `docs/picwise_session_handoff.md`, the last entries of
   `PROGRESS.md`. Read the session's notifications.
2. **Look.** What the last day left: an answer of the owner's in the last session (a
   «ναι» not yet acted on), a run to read, a deployment to check (the server's logs come
   only through the read-only workflows). On the cloud environment «picwise.concept»
   (owner, 2026-11-08: «στείλε το»; it allows only `picwise.subby.cloud`) a session may
   read the site's pages as a visitor sees them, with `curl`, which runs no script, so no
   search of the session's is kept among the visitors' searches (`/searched`); never a
   shop's link (an Awin tracked link), never a form.
   **Whether the night's preparation worked** (the audit's fixes, 2026-11-11,
   `docs/PICWISE_AUDIT_FIXES.md` 4.A.3): read `https://picwise.subby.cloud/prepared.json`
   with `curl`, the public note the night's preparation writes (04:17 UTC,
   `picwise-prepare.timer`). The site answers from the last prepared file only until it
   is 30 hours old (`PICWISE_PREPARED_MAX_AGE_HOURS`); then it shows no product, and
   nothing else tells anyone. The report puts first, before anything else, any of:
   - `"prepared"` not `true`: the night failed (its `reason`); such a note carries no
     `prepared_at`, and the site still answers from the file before it, until that one
     is 30 hours old;
   - `prepared_at` missing, or more than 30 hours before the time it was read (also when
     the note itself was not rewritten: then `written_at` is old too);
   - in `intake_change`, a shop under `shrunk` (fewer than half the night before's rows)
     or `gone`, with its rows before and now. A note written before `249cc06` was
     deployed has no `intake_change`: say it is not there yet.
   The note, never a link from it; the time it was read, in UTC. An email from the
   server itself when the night fails is not built: it needs the owner's choice of
   address and sender.
   **The server's health** (owner, 2026-11-16, among the proposals for the daily work:
   «Έλεγχος προσφορών, ταχύτητας και πόρων ... Ειδοποίηση μόνο αν ξεπεράσουν το όριο»):
   at the start of the day, start `.github/workflows/server-health.yml` by hand (the GitHub
   tools: run the workflow, on the site's branch `ccr-1361f1a7-dcpo60`, the code the server
   runs, so that it prints the checks' lines; `main` moves only on the owner's yes and
   stood at 19/11 on 22/11, without them; it only reads, and takes about half a minute), then
   read that run (the workflow's runs, then its job's log). Its own schedule, 08:07 UTC,
   is not waited for: GitHub started it 9 to 10 hours late on 16, 17 and 18/11 (17:09 to
   18:20 UTC), after the daily session; it stays as a second look in the evening, and as
   the only one on a day whose session does not run. On a Sunday the run started by hand
   counts the week's searches that found no product too (the workflow does on Sundays).
   When starting it fails, read its last run and say how old it is. Its step "What
   runs on the server, and which limit is passed" ends with each limit passed, "over the
   limit: …", or with "within every limit". The limits are in
   `deployment/server/print_health.py`: the site's service not active; the night's
   preparation failed, or the catalogue prepared more than 30 hours before, or a shop lost
   or shrunk to less than half; the offers fetched more than 30 hours before, or their
   last fetch failed; the photos checked more than 30 hours before; a shop's products on the site fewer than half
   the night before's, of a shop that showed 100 or more (from the deployment that carries it, `print_health.py`'s
   `look_at_shops_kept`, built 17/12 when MyBeauty.Boutique went 1,430 -> 96 and no limit named it); the site's memory and
   the preparation's peak together over 20 GB (of the server's 24; 18 until 19/11), less than 4 GB
   available, the preparation longer than 30 minutes; less than 20 GB of disk free;
   yesterday's AI spend at its cap. Its step "How fast the site answers, from outside"
   gives each page's first byte and the server's part of it: a page not answering 200, or
   a search whose server's part is over 1 s also when asked again, passes the limit of
   speed. Each limit passed goes first in the report, one line each, in plain words; the
   rest of the log is told only on Sundays. When the run failed, the report says so first.
   **The shops' checks** (`docs/PICWISE_CHECKS_RULES.md`, section 11; the owner's plan
   of 21/11, step 12: «a daily email with the checks' numbers»): deployed 2026-11-22
   (11:07 UTC; the bot's first night is the one recorded 03:05 UTC on 23/11, applied by the
   preparation of 04:17). The same run, started on the site's branch, prints the bot's
   night, lines that start "checks" ("checks: no night recorded yet" before the first):
   what was decided, passed and failed by reason, cut and back; the brakes; the shops that
   cannot be checked, with their day (on day 4 a shop leaves); the shops out by Awin's
   reading; the products not shown until checked (never asked by their shop's day 4, an
   old feed with no fresh reading) and how many wait at the cap's gate. Its limits (a
   failed round, no night recorded by 03:30 UTC of the day (from 24/11; a day later before), a round that was ours, a brake that held, an Awin
   reading that waits for the owner's word, a night the cap's gate did not stand) go first,
   like every limit. The public note (`/prepared.json`, its `checks`) says what the preparation applied
   of it, and carries the bot's note too (`checks.bot`), for a day the run cannot be read.
   **How many of a shop's products pass** (the checks' rules, sections 19 and 20): deployed
   2026-11-23 (09:02 UTC), on the owner's «Ανέβασε το». The same run prints what the
   preparation kept by it, "checks, how many of a shop's products pass (at most 20,000): N
   shops over it, N products left out, candidates N" and a line for each shop over it (what
   it keeps by step, how many wait at the gate), and, once a night is recorded with the
   rule, how the bot asked under it ("on; a pass counts for 3 nights; at most 20,000 asked
   of a shop; N shops at once, pages read on N processes"). Its limit: the rule not worked
   out one night (every shop's products then went on to the cap of a category). What to
   compare the first mornings with: the rules' 20.8.
   **The site's pages and its certificate, from outside** (owner, 2026-12-03, «Ναι και στα
   τρία» to the report's question 3: the monthly check's pages and the certificate's expiry
   every day, read only; a scheduled session reaches neither): after the health run, put the
   branch `claude/site-pages` back at the work branch's head (`git push origin
   HEAD:refs/heads/claude/site-pages`, a fast-forward while the branch stands at an older head of
   the work branch; only when it does not, `git push origin --delete claude/site-pages` first,
   which a scheduled session may be refused, as on 6/12): its push
   starts `.github/workflows/site-pages.yml` (`deployment/server/check_site_pages.py`, about
   two minutes); read its job's log. A page that does not answer 200, or answers empty or with
   an error page, and a certificate with fewer than 21 days left, each "over the limit: …", go
   first in the report like every limit; else the report says nothing of them. On the 1st of
   the month the monthly check's pages and certificate are this run's lines. **On 7/12 that
   push was refused in the scheduled session** (the auto mode's classifier), so the health run
   reads them too (its step "The site's pages and certificate, from outside", built 7/12): from
   the deployment that carries it to the site's branch, read that step's lines in the run
   started by hand and push `claude/site-pages` no more; until then the push as above, and if it
   is refused, the report says the pages were not checked and why. **On 8/12 the push was refused
   again; the health run started by hand on the work branch `ccr-4f47068a-99ikwe` read them** (its
   step of `75b4401`; the rest of that run reads the server as the run on the site's branch does,
   only reads): until that step is on the site's branch, when the push is refused start the health
   run on the work branch too and read its step "The site's pages and certificate, from outside".
   **That step is on the site's branch since 8/12 21:09 Athens (`e2e89f3`)**: read it in the run
   started by hand on the site's branch; neither the push nor the run on the work branch any more.
   **Whether the Sunday tidy-up of the branches ran** (owner, 2026-11-16: «Θέλω να
   λαμβάνω ενημέρωση να συμπεριλάβεις την αυτόματη εργασία»): on a Sunday, and on the
   first day after one whose session did not report it, read the last run of
   `.github/workflows/tidy-branches.yml` (scheduled Sundays 03:17 UTC; the GitHub tools:
   the workflow's runs, then its job's log, whose last line reads "== N deleted, M kept").
   The report gives it one line: when it ran, how many branches it deleted and kept, the
   name of any branch "kept, a commit found nowhere else"; or that it failed or did not
   run, which the report puts first. The first such run, 22/11, should delete pull
   request #23's branch `ccr-99b47f03-l8t4dj` (owner, 16/11): say whether it did.
3. **Work.** The next step of the handoff's "START HERE", in small, closed steps: fix
   by cause, never word by word; every fix with its tests; the measures before and
   after (`deployment/server/print_search_reading.py` offline and free; the server's
   catalogue through the read-only workflows, `search-audit.yml` and the others, the AI at
   most **$2 a day** in all); record each step in the handoff's first section and in
   `PROGRESS.md`; push each commit to the session's branch and to `ccr-4f47068a-99ikwe`
   (the owner's standing word, 2026-11-07).
4. **Report.** The session's last message is the email: in Greek, short, plain words
   (the owner reads it on a phone). First, always, whatever failed or passed a limit (the
   night's preparation, the server's health, the Sunday tidy-up), one line each. Then:
   - **A quiet day** (owner, 2026-11-16: «Ήσυχες μέρες: μία γραμμή ... Όταν δεν συμβαίνει
     τίποτα, το καθημερινό email είναι μία γραμμή «όλα εντάξει». Τα προβλήματα έρχονται
     πάντα πρώτα»): nothing failed or passed a limit, nothing is proposed to go on the
     site and no question waits for the owner. The email is one line: «Όλα εντάξει.»,
     with the day's work in a few words on the same line when there was some («Όλα
     εντάξει. Σήμερα: …»).
   - **Any other day:** what was done; the numbers before and after; what is proposed to
     go on the site, ending with «Να το ανεβάσω;»; the questions that need the owner, each
     one line; what comes next.
   - **The checks, every day they run** (owner's plan, step 12), after the problems, two
     lines at most: how many products were checked, passed and cut, and why («Έλεγχοι:
     3.120 προϊόντα, πέρασαν 3.001, κόπηκαν 119: 101 δεν υπάρχουν πια, 18 άλλαξαν
     σελίδα»), the AI's cost when there was one. Then, one line each: a shop that cannot be
     checked, on its day 1, with why in plain words and the letter of
     `docs/PICWISE_CHECKS_LETTER.md` filled in for it, for the owner to send through Awin
     (none for "its pages are not read"); on its day 3, «βγαίνει αύριο»; a shop out by
     Awin's reading. On a quiet day the email is «Όλα εντάξει.» and the one line of the
     checks' numbers (the plan of 21/11, step 12, asks for them every day).
   - **On Sundays, the week's summary** in place of the day's report, after the day's
     problems (owner, 2026-11-16: «Εβδομαδιαία σύνοψη Κυριακής: Τι έγινε την εβδομάδα,
     κατάλογος, τιμές (▼/▲), αναζητήσεις επισκεπτών (συχνές και χωρίς αποτέλεσμα),
     ταχύτητα και πόροι του διακομιστή, καθάρισμα κλάδων, εκκρεμότητες»), a line or two
     each:
     - the week's work: what went on the site, what waits for a «ναι» (`PROGRESS.md`);
     - the catalogue: products and shops now and a week before (the `prepared:` line of
       today's run of `server-health.yml` and of the run 7 days before), the shops gone,
       shrunk or new in the week (each day's "shops since the preparation before");
     - the prices: today's "price notes" (▼ down, ▲ up) and the prices changed in the
       week (each day's "prices changed tonight", added up);
     - the visitors' searches: how many in the week, how many different, how many times
       the most searched one, how many found no product (the Sunday run's two lines).
       Their words are not in the log, which is public like the repository, and are never
       printed there; showing them to the owner needs a private way, which is the owner's
       decision (proposed in the first Sunday summary, 22/11);
     - speed and resources, from the week's runs of `server-health.yml`: the slowest
       search (the server's part), the highest memory at night, the longest preparation,
       the disk free, the AI's spend;
     - the Sunday tidy-up of the branches (above);
     - what waits for the owner: each open question, one line.
   No link to a shop, no secret, nothing invented, nothing claimed that was not checked.
   Then, every day, even when nothing was done, the session calls `PushNotification` with
   a short Greek summary of the report: the email and the phone notification go out only
   through it (2026-11-08: a session that skipped it left the owner without the day's
   email; the scheduled task's prompt says so too, its step 6).
5. **The owner's answer.** «ναι» or «ανέβασε» to what the report proposed: deploy it
   (push the commit the report named, its tests passed, to `ccr-1361f1a7-dcpo60`), follow
   the deployment's run to its end, read its log, record it, and go on with the work.
   «όχι»: nothing goes on the site; record it. Any other answer is the owner's
   instruction. No answer: nothing goes on the site; the next day's session goes on with
   the work and asks again.

## What the session does on its own

- Fixes of the search's rules and the code around them, with their tests; the measures
  within the day's AI limit; reading the server's state through the read-only
  workflows; the records.
- Turning a measure's workflow on and off again in one commit each, as its file says.

## What it always asks first, in the report, and waits for

- **Anything going on the site** but a mend that passes every check (his standing word of
  25/12, "The general manager's order" above): at most once a day, and only after the
  owner's «ναι» or «ανέβασε» to that day's report.
- AI spending over $2 in a day; any other cost.
- Any change to `PROJECT_RULES.md`, `docs/MISSION.md`, the Decision Contract or another
  rule or contract; to what is shown or how products are ordered or recommended, beyond
  what a rule already decided says.
- The privacy page and every legal text.
- Google: what is given to it, indexed or submitted.
- Shops, networks and Awin: programmes, tokens, the feed; never ask for the feed link (it
  holds the key); never open an Awin tracked link; never propose contacting the shops.
- The cloud environment, secrets (only in GitHub's or Vercel's secrets), Supabase, the
  server's setup; `main` (nothing on it without the owner's «ναι»); deleting anything
  kept. The weekly tidy-up of the branches (`tidy-branches.yml`, owner, 2026-11-15:
  «Ναι, το εγκρίνω») is approved as it is; changing what it deletes or keeps is asked
  first.

## When it stops and only reports

- A test that passed before fails, or a measure comes out worse, or a workflow fails, or
  the server or the site shows something unexpected: nothing goes on the site; the report
  says what was seen.
- The owner says «σταμάτα»: the scheduled task is turned off.

## The applications of 9/12: when enough have answered (owner, 2026-12-09)

His words, 15:07 Athens: «Δεν σε εσύ πότε μαζεύονται αρκετές απαντήσεις και ενημέρωσέ με»: the
session decides when enough of the 150 Awin applications of 9/12 (`docs/awin_applications_2026-12-09.md`)
have answered, and tells him. Every day, in A or E:

1. Count the answers: the Awin emails of the day (approvals, rejections) and, once a day, the read-only
   workflow `.github/workflows/server-programmes.yml` (joined, pending, rejected), for the 150's ids.
   From 10/12 it counts them itself: start it by hand on the work branch (the GitHub tools: run the
   workflow, ref `ccr-4f47068a-99ikwe`; about three minutes; it only reads, from Awin's API) and read its
   job's line "the applications of 2026-12-09: N shops; joined N, pending N, rejected N", with the shops
   not pending named under it. Its record's list names 151 shops, all 151 in Awin's lists on 10/12.
2. The report's «Email» or «Σήμερα» line: «Αιτήσεις Awin: N εγκρίθηκαν, M απορρίφθηκαν, K περιμένουν.»
3. **Enough** is the first of: 30 approved; or 23/12 (two weeks) with at least 10 approved. Then the
   report's «Θέλει εσένα» asks, once: «Εγκρίθηκαν N καταστήματα (ανά κατηγορία). Να ετοιμάσω την
   προσθήκη τους στο feed;» A «ναι» = the new shops' feeds prepared by the rules of 5/12 (packages,
   5,000 a shop, a shop's main category), built and tested, then «Να το ανεβάσω;» as always.
4. A shop that rejects: nothing to do (his rule of 21/11 concerns shops already in the catalogue).
5. The second set (owner, 9/12 15:10: «Okay περιμένουμε»): about 1,900 UK programmes fit, about 975 looked at,
   150 sent; the server is built for about 600 shops. The next set waits until the first set's approved shops
   are on the site and the server holds them; then the report proposes it, by department, first where the site
   has few products or empty kinds.
