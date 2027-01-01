"""Two outputs of look_new_kinds.py set beside each other: only the searches answered differently (1 January 2027)."""
import re
import sys

told = []
for path in sys.argv[1:3]:
    rows = {}
    for line in open(path, encoding="utf-8"):
        if line.startswith("T|"):
            print(line.strip())
        if line.startswith("W|"):
            name, count, _time, first = line.rstrip("\n").split("|", 4)[1:]
            rows[name] = (count, first)
    told.append(rows)
before, after = told
same = [name for name in before if before[name] == after.get(name)]
print(f"{len(same)} of {len(before)} searches answered the same")
for name in before:
    if name in same:
        continue
    print(f"== {name}\n   was {before[name][0]}: {before[name][1]}\n   now {after.get(name, ('-', '-'))[0]}: {after.get(name, ('-', '-'))[1]}")
print("the same: " + "; ".join(f"{name} {before[name][0]}" for name in same))
