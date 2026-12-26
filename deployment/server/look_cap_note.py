"""What the ceiling of a category kept in the last preparation, from the night's public note: counts,
categories, kinds and shops' names only. Read-only."""
import json
import sys
from collections import Counter

note = json.load(open(sys.argv[1], encoding="utf-8"))
print("prepared:", note.get("prepared_at"), "products:", note.get("products"))


def find(value, name, path=""):
    if isinstance(value, dict):
        for key, inside in value.items():
            if key == name:
                yield f"{path}/{key}", inside
            yield from find(inside, name, f"{path}/{key}")


for path, cap in find(note, "cap"):
    if not isinstance(cap, dict):
        continue
    print("==", path, {key: cap.get(key) for key in ("share", "category_max", "size", "products", "kept", "over", "kept_from_before", "held_by_checks", "candidates")})
    for row in cap.get("categories") or []:
        print(f"  category {row['name']}: {row['products']:,} before, {row['kept']:,} kept")
    for name, rows in (cap.get("inside") or {}).items():
        print("  inside", name)
        for row in rows:
            print(f"    {row['name']}: {row['products']:,} before, {row['kept']:,} kept")
    for row in cap.get("shops") or []:
        print(f"  shop {row['name']}: {row['products']:,} before, {row['kept']:,} kept")
if len(sys.argv) > 2:
    import gzip

    catalogue = json.load(gzip.open(sys.argv[2], "rt", encoding="utf-8"))
    print("the catalogue's own keys:", sorted(catalogue)[:40])
