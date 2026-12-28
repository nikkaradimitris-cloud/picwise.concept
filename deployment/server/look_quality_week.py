"""The wrong cards of the quality meter's last seven days, by the search they stood in: what to mend next.
Read-only: the verdicts the meter keeps (`/srv/picwise/assist/meter/verdicts.jsonl.gz`), nothing asked of any AI.
Titles, shops' names and prices only: no address, no id."""
import collections
import gzip
import json
from datetime import datetime, timedelta, timezone

PATH = "/srv/picwise/assist/meter/verdicts.jsonl.gz"
rows = []
with gzip.open(PATH, "rt", encoding="utf-8") as handle:
    for line in handle:
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
today = datetime.now(timezone.utc).date()
oldest = (today - timedelta(days=6)).isoformat()
last = {}
for row in rows:
    last[row["q"]] = max(last.get(row["q"], ""), row.get("seen", ""))
now = [row for row in rows if row.get("seen", "") >= oldest and row["seen"] == last[row["q"]]]
kept = collections.Counter(row.get("v") for row in now).most_common(1)[0][0]
now = [row for row in now if row.get("v") == kept]
by = collections.defaultdict(list)
for row in now:
    by[row["q"]].append(row)
total = collections.Counter(row["is"] for row in now)
print(f"QW all: {len(by)} searches, {total['yes']} right, {total['no']} wrong, {total['unsure']} cannot be told")
order = sorted(by, key=lambda q: (-sum(r["is"] == "no" for r in by[q]), q))
for q in order:
    wrong = [r for r in by[q] if r["is"] == "no"]
    if not wrong:
        continue
    right = sum(r["is"] == "yes" for r in by[q])
    print(f"QW| {q} | {last[q][5:]} | right {right} wrong {len(wrong)}")
    for r in wrong:
        print(f"QW|    {str(r.get('title') or '')[:110]} ({r.get('shop')}, {r.get('price')}): {str(r.get('why') or '')[:90]}")
