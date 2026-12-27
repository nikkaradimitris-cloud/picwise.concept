# The price-drop notice: what it keeps of a visitor

Step 6 of the general manager's order (`docs/PICWISE_DAILY_WORK.md`). His word, 9/12/2026:
«θέλω να φτιαχτεί ο μηχανισμός για την ενημέρωση της πτώσης τιμής»; the plan of 25/12: "Ειδοποίηση
πτώσης τιμής. Φέρνει ξανά τον ίδιο επισκέπτη", by 31/3/2027; the Project's overview: a notice when the
price of a favourite falls. The order asks first what it keeps of a visitor, read against the privacy
page. Written 28/12/2026 by the daily task. **Specified, not built; nothing on the site changes by it.**

## 1. What the site keeps today (read 28/12 on the site's code, `6d33633`)

- **Favourites** (the owner, 31/10: «συμφωνώ στο 6», no login): the heart on a card keeps in the
  visitor's own browser (local storage, `picwise.favourites.v1`, at most 50) the product's id, its
  title, price and shop as the card showed them, its photo's address, the search and the time
  (`picwise_surface.browser_lists`). The script makes no request.
- **What the privacy page promises of them** (`picwise_surface.legal`, "Favourites and search
  history"): «Nothing in these lists is sent to PicWise, which never sees them»; the cookie page:
  «It is never sent to PicWise». No accounts, no sign-in, no cookie, no analytics; an email address
  only of whoever writes to PicWise, to answer.
- **Prices**: each product's price each night since 12/11 (`catalogue_memory`), and each night the
  price notes (`price_history`, `price_notes.json.gz`): ▼ or ▲ against the last price the shop kept
  7 nights or more, so that a price raised and brought back never reads as a fall (no fake savings,
  `PROJECT_RULES.md` §4). On 27/12: 2,685 down, 912 up of 83,958.

## 2. The three ways, by what reaches PicWise

| | What reaches PicWise | Brings the visitor back | Privacy page | Account, secret, money |
|---|---|---|---|---|
| **A. On the device** | None of the favourites: the browser asks for one public list, the same for everyone, of the night's lower prices, and compares its own favourites with it | No: it tells the visitor when they come back | One sentence more (the list is asked; the favourites stay) | None |
| **B. Browser notification** (Web Push) | A push address of the visitor's browser (at Google, Apple or Mozilla) and the products watched | Yes; on an iPhone only from the home screen | Rewritten: personal data kept, consent, how to delete | A key pair kept as a secret |
| **C. Email** | The visitor's email address and the products watched | Yes | Rewritten: personal data kept, consent with a confirmed address, an unsubscribe in every email, deletion | A sending service (an account and the domain's records); free tiers of a few thousand a month |

## 3. Decided by the role (the technical choices, his word of 25/12)

1. **A first.** It keeps the privacy page's promise in substance and costs nothing; B and C keep
   personal data, which is his to decide (a legal text and an account).
2. **The list, A's only request**: `/price-drops.json`, public, numbers and ids only: each product a
   card can show tonight whose price note is ▼, its id, its price now at the shop's own price as the
   card shows it, and the night it fell; written beside the price notes by the night's preparation,
   a few hundred kilobytes at most; asked by the browser only while it holds favourites, at most once
   a day (its cache).
3. **The comparison, in the browser**: a favourite in the list whose price now is lower than the price
   it was saved at says so in the Favourites panel, with both prices and the night ("£X now; £Y when
   you saved it on 12/1"), and the heart's count says how many. A favourite gone from the catalogue
   says nothing new. Never "hurry", never a price PicWise worked out.
4. **The measure**: how many times the list is asked a day (the access log, numbers only, read by
   `count_searches.py`): the visitors with favourites who came back. Nothing more is knowable, by
   design.
5. **B or C only once A shows use** (the plan's way of working: a new trial a week, kept when it
   doubles the presses): then put to him with its numbers, the privacy text written for him to read.

## 4. What waits for him

- A's words and look (a picture first: «Ό,τι διαβάζει ο επισκέπτης αλλάζει μόνο με τη δική του
  λέξη»), and the sentence of the privacy page and the cookie page: «If you keep favourites, your
  browser asks PicWise once a day for the list of tonight's lower prices, the same list for everyone,
  and compares them on your device; which products you keep is never sent.»
- B or C: the privacy text, the account, the secret.

## 5. Never

- A favourite's id, or anything that tells which products a visitor keeps, sent to PicWise before
  the privacy page says so in his words.
- A cookie, a sign-in, an email address kept without its owner's confirmed consent.
- A fall that is no fall: the list carries only the price notes' ▼ (the 7 nights' rule).
