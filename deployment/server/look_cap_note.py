"""What the ceiling of a category kept in the last preparation, from the night's public note: counts,
categories, kinds and shops' names only. Read-only."""
import json
import sys
from collections import Counter

note = json.load(open(sys.argv[1], encoding="utf-8"))
print("prepared:", note.get("prepared_at"), "products:", note.get("products"))


def caps(value, path=""):
    if isinstance(value, dict):
        if "category_max" in value and "categories" in value:
            yield path, value
        for key, inside in value.items():
            yield from caps(inside, f"{path}/{key}")


print("the note's keys:", sorted(note))
for path, cap in caps(note):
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
