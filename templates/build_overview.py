"""One picture of two weeks of January's posts, for the owner's yes (the day's message, «Εικόνα»).

    python3 build_overview.py IN_DIR OUT.jpg 1   # 4 to 16 January; 2: 18 to 30 January

IN_DIR holds the reels' covers and the pins of this branch, named <folder>_<file>."""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

IN = Path(sys.argv[1]); OUT = Path(sys.argv[2])
F = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
FB = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
def font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)

FIRST = [  # day, network, file, what
    ("Δευ 4/1", "Instagram + Pinterest", "2027-01-reels_tyre-reel-cover.jpg", "Πώς διαβάζεται ένα λάστιχο"),
    ("Τρι 5/1", "Pinterest", "2027-01-pins_rattan-over-the-table.jpg", "Φωτιστικό ρατάν"),
    ("Τετ 6/1", "Instagram + Pinterest", "2027-01-reels_friday-reel-cover.jpg", "Ήταν φθηνότερη η Black Friday;"),
    ("Πεμ 7/1", "Pinterest", "2027-01-pins_velvet-armchair.jpg", "Βελούδινη πολυθρόνα"),
    ("Παρ 8/1", "Instagram + Pinterest", "2027-01-reels_bed-reel-cover.jpg", "Μεγέθη κρεβατιών"),
    ("Σαβ 9/1", "Instagram", "2027-01-reels_price-check-reel-cover.jpg", "Έλεγχος τιμών (βίντεο)"),
    ("Σαβ 9/1", "Pinterest", "2027-01-pins_chandelier-over-the-table.jpg", "Πολυέλαιος και τραπέζι"),
    ("Δευ 11/1", "Instagram + Pinterest", "2027-01-reels_monitor-reel-cover.jpg", "Μεγέθη οθονών"),
    ("Τρι 12/1", "Pinterest", "2027-01-pins_bench-at-the-end-of-the-bed.jpg", "Παγκάκι κρεβατοκάμαρας"),
    ("Τετ 13/1", "Instagram + Pinterest", "2027-01-reels_bulb-reel-cover.jpg", "Κάλυκες λαμπών"),
    ("Πεμ 14/1", "Pinterest", "2027-01-pins_bar-stool-height.jpg", "Ύψος σκαμπό"),
    ("Παρ 15/1", "Instagram + Pinterest", "2027-01-reels_desk-reel-cover.jpg", "Το γραφείο σε 4 ελέγχους"),
    ("Σαβ 16/1", "Pinterest", "2027-01-pins_boucle-chair.jpg", "Καρέκλα μπουκλέ"),
]
SECOND = [  # day, network, file, what
    ("Δευ 18/1", "Instagram + Pinterest", "2027-01-reels_tv-reel-cover.jpg", "Πλάτος τηλεόρασης"),
    ("Τρι 19/1", "Pinterest", "2027-01-pins_pendant-over-an-island.jpg", "Φωτιστικό πάνω από νησίδα"),
    ("Τετ 20/1", "Instagram + Pinterest", "2027-01-reels_pendant-reel-cover.jpg", "Σε τι ύψος κρεμάς φωτιστικό"),
    ("Πεμ 21/1", "Pinterest", "2027-01-pins_floor-lamp.jpg", "Λάμπες: watt και lumen"),
    ("Παρ 22/1", "Instagram + Pinterest", "2027-01-reels_ring-reel-cover.jpg", "Μεγέθη δαχτυλιδιών"),
    ("Σαβ 23/1", "Pinterest", "2027-01-pins_crystal-chandelier.jpg", "Κρυστάλλινος πολυέλαιος"),
    ("Δευ 25/1", "Instagram + Pinterest", "2027-01-reels_stool-reel-cover.jpg", "Τι ύψος σκαμπό χρειάζεσαι"),
    ("Τρι 26/1", "Pinterest", "2027-01-pins_rocking-chair.jpg", "Κουνιστή πολυθρόνα"),
    ("Τετ 27/1", "Instagram + Pinterest", "2027-01-reels_neck-reel-cover.jpg", "Μήκη κολιέ"),
    ("Πεμ 28/1", "Pinterest", "2027-01-pins_office-chair.jpg", "Ο πρώτος έλεγχος του γραφείου"),
    ("Σαβ 30/1", "Pinterest", "2027-01-pins_crystal-over-an-island.jpg", "Πολυέλαιος LED πάνω από νησίδα"),
]
HALF = sys.argv[3] if len(sys.argv) > 3 else "1"
ITEMS = FIRST if HALF == "1" else SECOND
TITLE = "PicWise: posts 4 ως 16 Ιανουαρίου" if HALF == "1" else "PicWise: posts 18 ως 30 Ιανουαρίου"
W, H, GAP, COLS = 300, 450, 24, 7
LABEL = 96
rows = -(-len(ITEMS) // COLS)
HEAD = 130
sheet = Image.new("RGB", (COLS * W + (COLS + 1) * GAP, HEAD + rows * (H + LABEL) + (rows + 1) * GAP), "#f8f5ef")
d = ImageDraw.Draw(sheet)
d.text((GAP, 28), TITLE, font=font(FB, 44), fill="#0f2442")
d.text((GAP, 84), "Instagram: βίντεο 14 ως 17 δευτερολέπτων (εδώ το εξώφυλλο) · Pinterest: εικόνα · καμία τιμή, κανένα κατάστημα", font=font(F, 24), fill="#3d4f66")
for i, (day, net, name, what) in enumerate(ITEMS):
    col, row = i % COLS, i // COLS
    x = GAP + col * (W + GAP)
    y = HEAD + GAP + row * (H + LABEL + GAP)
    im = Image.open(IN / name).convert("RGB")
    if im.height / im.width > 1.6:  # a reel's cover, 9:16: its picture is the top two thirds
        im = im.crop((0, 0, im.width, int(im.width * 1.5)))
    im = im.resize((W, H), Image.LANCZOS)
    sheet.paste(im, (x, y))
    d.rectangle((x, y, x + W - 1, y + H - 1), outline="#d9d3c7", width=2)
    d.text((x, y + H + 10), day, font=font(FB, 26), fill="#0f2442")
    d.text((x, y + H + 42), net, font=font(F, 19), fill="#1f5fd6")
    d.text((x, y + H + 66), what, font=font(F, 19), fill="#3d4f66")
sheet.save(OUT, quality=88)
print(OUT, sheet.size)
