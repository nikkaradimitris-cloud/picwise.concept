"""The night's public note, `/prepared.json`: how full each category is under the cap, in counts. Read-only, from outside (2 January 2027)."""
import json
import urllib.request

with urllib.request.urlopen(urllib.request.Request("https://picwise.subby.cloud/prepared.json", headers={"User-Agent": "picwise-look"}), timeout=60) as answer:
    note = json.load(answer)
print("N|" + ", ".join(note))
cap = note.get("cap") or {}
print("N|cap: " + ", ".join(f"{name} {value if not isinstance(value, (dict, list)) else type(value).__name__ + ' ' + str(len(value))}" for name, value in cap.items()))
for name, value in cap.items():
    if isinstance(value, dict):
        print(f"C|{name}|" + json.dumps(value, ensure_ascii=False)[:1800])
    elif isinstance(value, list):
        for row in value[:30]:
            print(f"C|{name}|" + json.dumps(row, ensure_ascii=False)[:300])
