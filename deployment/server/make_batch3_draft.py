"""The third batch's pages, from the look's answers (b3.log) and my own reading of them (26/12/2026)."""
import json, re, sys
from collections import Counter
sys.path.insert(0, "/home/claude/scratch")
TREE = "/home/claude/batch2/data/category_pages.json"
tree = json.load(open(TREE)); P = {p["slug"]: p for p in tree["pages"]}; Q = {p.get("query") for p in tree["pages"]}
src = open("/home/claude/scratch/make_tree.py").read()
ns = {}
def grab(name):
    m = re.search(rf"^{name} = (.*?)(?=^\S|\Z)", src, re.S | re.M); exec(f"{name} = {m.group(1)}", {"re": re}, ns); return ns[name]
COLOURS, MATERIALS, SHAPES, ROOMS, SIZES = (grab(x) for x in ("COLOURS", "MATERIALS", "SHAPES", "ROOMS", "SIZES"))
# the same thing under another name, a word of style that says nothing, or products that are not the thing: read by eye
OUT = set("""Kitchen island lights|Rechargeable lamps|Reading lamps|LED lights|Dimmable lights|Hanging lights|Modern lights|Glass lights|Brass lights|Crystal lights|Chrome lights|Black lights|White lights|Gold lights|Wooden lights
|Servers|Workstations|Cookware sets|Heaters|Vacuum cleaners|Fans|Ceiling fans|Halogen heaters|Barbells|Basketball hoops|Plant pots|Planters|Parasols|Garden sheds|Gazebos|Garden sofas|Ladders
|Metal ceiling lights|Handwoven pendant lights|Modern pendant lights|Minimalist pendant lights|Dining room pendant lights|Linear chandeliers|Modern floor lamps|Metal floor lamps|Modern ceiling lights
|Compact sofas|Modern sofas|Modern 3 seater sofas|High back chairs|Folding chairs|Home office chairs|Kitchen tables|3ft beds|4ft6 beds|5ft beds|Dark grey beds|Grey super king beds|Green beds
|Foam mattresses|2ft6 mattresses|3ft mattresses|4ft mattresses|4ft6 mattresses|5ft mattresses|6ft mattresses|European size mattresses|Medium mattresses|Deep mattresses|Contract mattresses
|Home office desks|Beige chests of drawers|Linen benches|USB-C mice|Stereo headsets|Photo printers|PC controllers|Xbox controllers|Origin Storage RAM|Kingston SSDs|Team Group USB sticks|Gigabyte power supplies
|Dive watches|Gold rings|Eternity rings|Emerald rings|Chain necklaces|Pendant necklaces|Rope bracelets|Chain bracelets|Gold bracelets|Cross necklaces|Modern armchairs|Recliner armchairs|Upholstered dining chairs
|30ml perfumes|60ml perfumes|75ml perfumes|80ml perfumes|150ml perfumes|200ml perfumes|50ml eau de parfum|100ml eau de parfum|50ml eau de toilette|100ml eau de toilette|Unisex perfumes
|PoE access points|Xeon processors|A3 scanners|6 seater garden furniture sets|Intel NUC PCs|Bathroom ceiling lights|1TB memory cards|512GB micro SD cards""".replace("\n", "").split("|"))
OUT_RE = re.compile(r"^(?:Single|Small double|Double|King size|Super king|Small single) foam mattresses$")
PARENT = {"Lighting": "lighting", "Perfumes": "perfume", "Servers": "computers-and-tech", "Computers & tech": "computers-and-tech", "Mice": "computer-mice", "Mens watches": "mens-watches", "Ladies watches": "ladies-watches",
          "Headphones": "headphones", "Power supplies": "pc-power-supplies", "Access points": "wifi-access-points", "SSDs": "ssds", "Perfume": "perfume", "Bathroom lights": "bathroom-lights", "Hard drives": "hard-drives-and-ssds"}
BRANDS = {"Tommy Hilfiger", "Michael Kors", "Diesel", "Emporio Armani", "Gucci", "Versace", "Philipp Plein", "Lattafa", "Afnan", "Maison Alhambra", "Tom Ford", "Paco Rabanne", "Marc Jacobs", "Mugler", "Cisco", "Synology", "QNAP", "ThinkPad", "ProBook", "Intel", "AMD"}
def slug(name): return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("&", "and").replace("'", "")).strip("-")
def parent_slug(name):
    s = PARENT.get(name) or slug(name)
    return s if s in P else ""
def depth(s):
    n = 1
    while P[s].get("under"): s, n = P[s]["under"], n + 1
    return n
def nice(name):
    name = re.sub(r"^Mens ", "Men's ", name); return re.sub(r"^Ladies ", "Ladies' ", name)
def heading(name, parent):
    first = name.lower().split()[0]
    if any(name.startswith(b) for b in BRANDS): return "processor" if name.split()[0] in {"Intel", "AMD"} else "brand"
    if re.search(r"firm|soft", name, re.I) and "mattress" in name.lower(): return "firmness"
    words = [w for w in name.lower().split() if w not in parent.lower().split()]
    first = words[0] if words else first
    if re.match(r"^\d+(?:gb|tb|ml|cm)?$|^\d+$", first): return "size"
    if first in ("rose",) and "gold" in name.lower(): return "colour"
    if first in COLOURS: return "colour"
    if first in MATERIALS or first in ("sapphire", "ruby", "emerald", "boucle", "chenille", "ceramic", "stone"): return "material"
    if first in SHAPES: return "shape"
    if first in ROOMS: return "room"
    return "type"
pages, dropped = [], Counter()
for line in open("/home/claude/scratch/b3.log", encoding="utf-8", errors="replace"):
    if not line.startswith("B|"): continue
    _b, name, query, parent, many, *_rest = line.rstrip("\n").split("|")
    if not line.rstrip().endswith("|MEETS"): dropped["does not meet the rule"] += 1; continue
    if name in OUT or OUT_RE.match(name): dropped["left out by reading"] += 1; continue
    if query in Q: dropped["has a page"] += 1; continue
    under = parent_slug(parent)
    if not under: dropped[f"no page above: {parent}"] += 1; continue
    level = depth(under) + 1
    if int(many) < {2: 8, 3: 10}.get(level, 12): dropped[f"too few at level {level}"] += 1; continue
    row = {"slug": slug(name), "name": nice(name), "query": query, "under": under, "by": heading(name, parent), "batch": 3}
    if row["slug"] in P: row["slug"] = slug(name + " " + parent)
    if row["by"] == "brand": row["proper"] = True
    pages.append((int(many), row))
json.dump([r for _m, r in pages], open("/home/claude/scratch/batch3_pages.json", "w"), ensure_ascii=False, indent=1)
print(len(pages), dict(dropped)); by = {}
for many, r in pages: by.setdefault(r["under"], []).append(f"{r['name']} ({many}, {r['by']})")
for k, v in by.items(): print(f"{k}: " + "; ".join(v))
