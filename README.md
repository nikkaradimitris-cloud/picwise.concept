# The images of PicWise's social posts

One folder a batch, one file a post and network, exactly as the owner approved them. Metricool
reads them from here when a post is scheduled. Nothing of the site is in this branch, and it is
never merged or deployed. The campaign, its texts and its template: the Project's doc
`claude/PicWise-social-kampania.md`; which posts are approved: `docs/PICWISE_DAILY_WORK.md`,
"The posts in batches", on the work branch.

`templates/` holds what draws them (Python and Chrome): `build.py` the first batch's three, `build_jan.py`
January's two, which carry no price and no day's count: how to read a tyre, the UK's bed sizes. A drawing
comes to a batch's folder only once the owner has seen it.
- `2027-01-black-friday`: was Black Friday cheaper? 4 in 100 products cost less, 3 more, the rest the same (22,471 products of 78 shops; the
  page of the price check tells the same count). Until 30 December the post of 6 January; kept, not planned; `templates/build_bf.py`.
- `2027-01-january-sales`: are the January sales cheaper than Black Friday? 5 in 100 products cost less, 2 more, the rest the same (25,296 products of
  82 shops on 29 December, the figures of the page `/uk-price-check`). In place of Black Friday's question on 6 January, a sample until 5 January, when it
  is drawn again with the night's figures: `templates/build_january.py` with the site's `data/january_sales_2027.json`. Its video: `2027-01-reels/january-reel-*`.
- `2027-01-reels`: every post of January as a video of 14 to 17 seconds, 1080 x 1920, with our own sound; no price, no shop, no product of
  anyone (`templates/reels.py`, `reels2.py`, `reels3.py`; `python3 reels2.py friday tv`). Instagram shows the videos to people who do not
  follow the account, its pictures almost only to followers (0 to 1 people saw each of ours). Pinterest keeps the pictures. Not yet shown to the owner.
- `2027-01-overview`: one picture of each two weeks of January's posts (the reels' covers, the pins): 4 to 16 January,
  18 to 30 January; the one the day's message shows him with its question («Εικόνα»), as the daily work's prompt asks.
  `templates/build_overview.py` draws them from the covers and pins on this branch (`python3 build_overview.py IN_DIR OUT.jpg 1`, or 2).
- `2027-01-04-batch-2`: the five charts of 4 to 15 January for Pinterest (tyre, bed sizes, monitors, bulb caps, desk; `templates/build_jan.py`, `build_jan2.py`),
  approved with the rest of 4 to 16 January by the owner on 31 December, 00:32: the reels are in `2027-01-reels`, the photo pins in `2027-01-pins`.
- `2027-01-reddit`: the count of the shops' "was" prices as one picture, twice the size, for a post he may make from an account of his own (the Project's doc
  `claude/PicWise-anartisi-dedomenon.md`; not yet shown to him): `templates/build_was_chart.py`, drawn again with the figures of the day it is posted.
