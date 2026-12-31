"""The pictures of `look_shots.py` and `look_use.py`, out of a run's log (31/12/2026): they are in it as text, S|<n>|<piece>.
    gh api repos/<repository>/actions/jobs/<job id>/logs > run.log
    python3 deployment/server/shots_from_log.py run.log pictures/        one PNG a page, a long page in columns side by side"""
import base64
import collections
import io
import pathlib
import re
import sys

from PIL import Image

log, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
parts: dict[str, str] = collections.defaultdict(str)
for line in log.read_text(encoding="utf-8", errors="replace").splitlines():
    found = re.match(r"\ufeff?(?:20\S+Z )?S\|(\d+)\|(\S+)", line)
    if found:
        parts[found.group(1)] += found.group(2)
for number, text in sorted(parts.items(), key=lambda part: int(part[0])):
    picture = Image.open(io.BytesIO(base64.b64decode(text))).convert("RGB")
    width, height = picture.size
    tall = 1500 if width < 700 else 2500
    pieces = [picture.crop((0, top, width, min(top + tall, height))) for top in range(0, height, tall)]
    sheet = Image.new("RGB", ((width + 16) * len(pieces), min(tall, height)), "white")
    for place, piece in enumerate(pieces):
        sheet.paste(piece, (place * (width + 16), 0))
    sheet.save(out / f"{number}.png")
    print(out / f"{number}.png", picture.size)
