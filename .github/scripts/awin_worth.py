"""What a click to a shop that pays is worth, by Awin's own figures: for the plan's estimate
(owner, 2026-12-25, 15:43 Athens: whether it counts the pages, and the shops that do not pay
replaced by those that do; the estimate until now rested on guesses of a commission and a basket).

    python3 .github/scripts/awin_worth.py

Asks Awin's Publisher API, a call every `PAUSE` seconds, for the details of each programme the
account is joined to: its earnings per click, its share of clicks that buy, its share of sales
approved, its commission's range, how long it takes to pay. Prints only what groups of shops give
together (the middle one, the average, the least and the most), never a shop's own figures: they
are the account's, and the log is public like the repository. Never the token, the account's
number or a link. Read-only, never a click.
"""
from __future__ import annotations

import json
import os
import statistics
import sys
import time
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "deployment" / "server"))

import print_programmes as awin  # noqa: E402

DETAILS = "https://api.awin.com/publishers/{publisher}/programmedetails?advertiserId={advertiser}&relationship=joined"
# On the site on 25/12 with products, by the programmes look (run 51786347257): their names there.
ON_THE_SITE = {"back to the office", "tyres uk", "living and home", "ready steady bed", "game over", "gardenista"}
# Coming in by themselves from the night of 26/12 (the trial, run 51788338106).
COMING = {"my tool shed", "lights.co.uk", "discount golf store", "shopto.net", "original penguin", "farah", "yale store",
          "the happy puzzle company"}


def _numbers(values: Iterable[Any]) -> list[float]:
    found = []
    for value in values:
        try:
            found.append(float(value))
        except (TypeError, ValueError):
            continue
    return found


def told(name: str, values: list[float], unit: str = "") -> str:
    if len(values) < 3:
        return f"{name}: {len(values)} give it (too few to tell together)"
    return (f"{name}: {len(values)} give it; the middle one {statistics.median(values):.2f}{unit}, average "
            f"{statistics.mean(values):.2f}{unit}, from {min(values):.2f} to {max(values):.2f}{unit}")


def main() -> int:
    token = str(os.environ.get("AWIN_API_TOKEN") or "").strip()
    publisher = str(os.environ.get("AWIN_PUBLISHER_ID") or "").strip()
    if not token:
        print("no Awin token: nothing read")
        return 1
    publisher = publisher or awin.find_publisher(token, awin._get)
    mask = awin.Masked([token, publisher])
    listed = awin.programmes(publisher, token, awin._get, time.sleep, lambda line: None)
    joined = {ident: " ".join(str(programme.get("name") or "").split()) for ident, programme in listed.items()
              if programme.get("relationship") == "joined"}
    rows: list[dict[str, Any]] = []
    refused = 0
    for ident, name in joined.items():
        time.sleep(awin.PAUSE)
        status, body = awin._get(DETAILS.format(publisher=publisher, advertiser=ident),
                                 {"Authorization": f"Bearer {token}", "Accept": "application/json"})
        try:
            answer = json.loads(body.decode("utf-8") or "null") if status == 200 else None
        except ValueError:
            answer = None
        if not isinstance(answer, dict):
            refused += 1
            continue
        kpi = answer.get("kpi") if isinstance(answer.get("kpi"), dict) else {}
        shares = [entry for entry in answer.get("commissionRange") or [] if isinstance(entry, dict)
                  and str(entry.get("type") or "").lower().startswith("percent")]
        rows.append({"name": name.casefold(), "epc": kpi.get("epc"), "buys": kpi.get("conversionRate"),
                     "approved": kpi.get("approvalPercentage"), "days": kpi.get("validationDays"),
                     "least": min(_numbers(entry.get("min") for entry in shares), default=None),
                     "most": max(_numbers(entry.get("max") for entry in shares), default=None),
                     "currency": str((answer.get("programmeInfo") or {}).get("currencyCode") or "")})
    print(mask(f"joined programmes: {len(joined)}; details read of {len(rows)}, refused {refused}"))
    groups = (("all joined", rows),
              ("on the site today, with products", [row for row in rows if row["name"] in ON_THE_SITE]),
              ("coming in from 26/12", [row for row in rows if row["name"] in COMING]),
              ("these two together", [row for row in rows if row["name"] in ON_THE_SITE | COMING]))
    for title, members in groups:
        print(f"\n{title}: {len(members)} programmes; currencies "
              + ", ".join(sorted({row["currency"] or "?" for row in members})))
        print("  " + told("earnings per click", _numbers(row["epc"] for row in members)))
        above = [value for value in _numbers(row["epc"] for row in members) if value > 0]
        print("  " + told("earnings per click, those above nothing", above))
        print("  " + told("clicks that buy", _numbers(row["buys"] for row in members), "%"))
        print("  " + told("sales approved", _numbers(row["approved"] for row in members), "%"))
        print("  " + told("commission, its least", _numbers(row["least"] for row in members), "%"))
        print("  " + told("commission, its most", _numbers(row["most"] for row in members), "%"))
        print("  " + told("days to validate a sale", _numbers(row["days"] for row in members)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
