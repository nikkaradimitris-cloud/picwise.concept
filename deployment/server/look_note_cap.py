"""The night's public note, `/prepared.json`: how full each category is under the cap, in counts. Read-only, from outside (2 January 2027)."""
import json
import urllib.request

with urllib.request.urlopen(urllib.request.Request("https://picwise.subby.cloud/prepared.json", headers={"User-Agent": "picwise-look"}), timeout=60) as answer:
    note = json.load(answer)
print("N|" + ", ".join(note))


def told(name: str, value: object, depth: int = 0) -> None:
    if isinstance(value, dict) and depth < 2 and any(isinstance(held, (dict, list)) for held in value.values()):
        for part, held in value.items():
            told(f"{name}.{part}", held, depth + 1)
    else:
        print(f"C|{name}|" + json.dumps(value, ensure_ascii=False)[:900])


for name in ("balance", "google_pool"):
    told(name, note.get(name))
