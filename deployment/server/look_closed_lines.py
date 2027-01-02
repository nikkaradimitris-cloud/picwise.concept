"""What the closed lines of the categories' list hold, as the night counted them: a read-only look (2/1/2027).

    look_closed_lines.py PREPARED.json MEMORY_OF_LINES(optional)

Lines, kinds and shops' names with their counts only.
"""
import json
import sys

note = json.load(open(sys.argv[1], encoding="utf-8"))
held = note.get("categories") or {}
print("keys:", sorted(held))
lines = held.get("lines") or []
print("a line:", json.dumps(lines[0], ensure_ascii=False)[:300] if lines else None)
count = lambda row: int(row.get("closed") or row.get("products") or row.get("count") or 0)
for row in sorted((row for row in lines if not row.get("on", True)), key=count, reverse=True)[:45]:
    print("C|", json.dumps({key: value for key, value in row.items() if key != "name"}, ensure_ascii=False))
kinds = held.get("kinds") or {}
print("kinds:", json.dumps({key: value for key, value in kinds.items() if key not in ("by_kind", "by_shop")}, ensure_ascii=False)[:600])
print("K|", "; ".join(f"{row['kind']} {row['closed']}" for row in (kinds.get("by_kind") or [])))
print("S|", "; ".join(f"{row['shop']} {row['closed']}" for row in (kinds.get("by_shop") or [])))
