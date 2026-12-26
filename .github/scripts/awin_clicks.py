"""Whether Awin counted a robot's visits to the shops' buttons as clicks: a look (26/12/2026).

    python3 .github/scripts/awin_clicks.py

On 26/12 Meta's crawler followed 1,858 of the site's shops' buttons in two hours, past `robots.txt`. Asks
Awin's Publisher API for the clicks of each of the last days, all shops together, and prints each day's as a
range only ("10 to 99"): the figures are the account's and the log is public. Never the token, the account's
number, a shop's figure or a link. Read-only, never a click.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "deployment" / "server"))

import print_programmes as awin  # noqa: E402

REPORT = ("https://api.awin.com/publishers/{publisher}/reports/advertiser?startDate={day}&endDate={day}"
          "&region=GB&timezone=UTC")
RANGES = ((0, "none"), (9, "1 to 9"), (99, "10 to 99"), (499, "100 to 499"), (999, "500 to 999"), (2999, "1,000 to 2,999"),
          (9999, "3,000 to 9,999"))


def ranged(count: int) -> str:
    return next((words for most, words in RANGES if count <= most), "10,000 or more")


def main() -> int:
    token = str(os.environ.get("AWIN_API_TOKEN") or "").strip()
    publisher = str(os.environ.get("AWIN_PUBLISHER_ID") or "").strip()
    if not token:
        print("no Awin token: nothing read")
        return 1
    publisher = publisher or awin.find_publisher(token, awin._get)
    today = datetime.now(timezone.utc).date()
    print(f"asked at {datetime.now(timezone.utc):%H:%M} UTC")
    for back in range(6, -1, -1):
        day = (today - timedelta(days=back)).isoformat()
        time.sleep(awin.PAUSE)
        status, body = awin._get(REPORT.format(publisher=publisher, day=day),
                                 {"Authorization": f"Bearer {token}", "Accept": "application/json"})
        try:
            rows = json.loads(body.decode("utf-8") or "null") if status == 200 else None
        except ValueError:
            rows = None
        if not isinstance(rows, list):
            print(f"{day}: not read ({status})")
            continue
        clicks = [int(row.get("clicks") or 0) for row in rows if isinstance(row, dict)]
        print(f"{day}: clicks counted by Awin, all shops together: {ranged(sum(clicks))}; shops with any: {ranged(sum(1 for each in clicks if each))}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
