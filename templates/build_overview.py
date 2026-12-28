"""One picture of January's first two weeks of posts, for the owner's yes (the day's message, «Εικόνα»)."""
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

ITEMS = [  # day, network, file, what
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
W, H, GAP, COLS = 300, 450, 24, 7
LABEL = 96
rows = -(-len(ITEMS) // COLS)
HEAD = 130
sheet = Image.new("RGB", (COLS * W + (COLS + 1) * GAP, HEAD + rows * (H + LABEL) + (rows + 1) * GAP), "#f8f5ef")
d = ImageDraw.Draw(sheet)
d.text((GAP, 28), "PicWise: posts 4 ως 16 Ιανουαρίου", font=font(FB, 44), fill="#0f2442")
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
