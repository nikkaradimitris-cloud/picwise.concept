"""The `FILE` line of a run of `look_january_sales.py` written as the page's file, `data/january_sales_2027.json`, in its own layout: no figure copied by hand.

    write_january_file.py LOG data/january_sales_2027.json "GitHub Actions run 53253003935, 2 January 2027"
"""
import json
import sys
from pathlib import Path

log, path, run = sys.argv[1], Path(sys.argv[2]), sys.argv[3]
lines = [line for line in Path(log).read_text(encoding="utf-8", errors="replace").splitlines() if " FILE {" in f" {line}"]
told = json.loads(f" {lines[-1]}".split(" FILE ", 1)[1])
before = json.loads(path.read_text(encoding="utf-8"))
made = {"about": before["about"], "run": run, **told}
if list(made) != list(before):
    raise SystemExit(f"the file's figures are other ones than the page reads: {sorted(set(made) ^ set(before))}")


def written(value: object, depth: int = 0) -> str:
    """An object's fields and a table's rows a line each; a row is one line."""
    pad = " " * (depth + 1)
    if isinstance(value, dict):
        return "{\n" + ",\n".join(f"{pad}{json.dumps(name)}: {written(held, depth + 1)}" for name, held in value.items()) + "\n" + " " * depth + "}"
    if isinstance(value, list) and value and isinstance(value[0], list):
        return "[\n" + ",\n".join(f"{pad}{json.dumps(row, ensure_ascii=False)}" for row in value) + "\n" + " " * depth + "]"
    return json.dumps(value, ensure_ascii=False)


path.write_text(written(made) + "\n", encoding="utf-8")
print(f"{path.name}: {made['now']}, {made['products']} products of {made['shops']} shops, {made['cheaper']} cheaper, {made['dearer']} dearer")
