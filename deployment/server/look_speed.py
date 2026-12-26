"""Google's Lighthouse on pages of the live site, as a phone sees them: scores, what is slow and what fails.

Prints no address of a shop, no product's id: titles of the audits, figures, and the places in the page by their class.
"""
import json
import os
import statistics
import subprocess
import sys
from collections import Counter
from urllib.parse import urlsplit

SITE = os.environ.get("PICWISE_LOOK_SITE", "https://picwise.subby.cloud")
METRICS = ("first-contentful-paint", "largest-contentful-paint", "total-blocking-time", "cumulative-layout-shift", "speed-index",
           "server-response-time", "total-byte-weight", "dom-size", "dom-size-insight")


def run(path: str, number: int) -> dict:
    out = f"/tmp/lh{number}.json"
    subprocess.run(
        ["npx", "--yes", "lighthouse@12", SITE + path, "--quiet", "--chrome-flags=--headless=new --no-sandbox", "--output=json",
         f"--output-path={out}", "--only-categories=performance,accessibility,best-practices,seo", *os.environ.get("PICWISE_LOOK_LIGHTHOUSE", "").split()],
        check=False, capture_output=True, timeout=240)
    with open(out, encoding="utf-8") as file:
        return json.load(file)


def main() -> None:
    number = 0
    for path in sys.argv[1:]:
        reports = []
        for _ in range(2):
            number += 1
            try:
                reports.append(run(path, number))
            except Exception as error:  # noqa: BLE001
                print(path, "did not run:", type(error).__name__)
        if not reports:
            continue
        print(f"\n===== {path}")
        report = reports[-1]
        for name in ("performance", "accessibility", "best-practices", "seo"):
            scores = [round(100 * (one["categories"][name]["score"] or 0)) for one in reports]
            print(f"  {name:16s} {scores}")
        for name in METRICS:
            values = [one["audits"][name].get("numericValue") for one in reports if name in one["audits"]]
            values = [value for value in values if value is not None]
            if values:
                print(f"  {name:28s} {statistics.mean(values):10.2f}  {report['audits'][name].get('displayValue', '')}")
        for name, audit in report["audits"].items():
            score = audit.get("score")
            if name in METRICS or score is None or score >= 0.9 or audit.get("scoreDisplayMode") in ("informative", "notApplicable", "manual"):
                continue
            details = audit.get("details") or {}
            items = details.get("items") or []
            print(f"  - {name} ({score}): {audit['title']} {audit.get('displayValue', '')} [{len(items)}]")
            places = Counter()
            for item in items:
                if not isinstance(item, dict):
                    continue
                node = item.get("node") if isinstance(item.get("node"), dict) else {}
                if node.get("selector"):
                    places[f"{node['selector'][-110:]} :: {(node.get('nodeLabel') or '')[:60]}"] += 1
                elif isinstance(item.get("url"), str):
                    places[f"{urlsplit(item['url']).netloc} {item.get('wastedMs') or ''} {item.get('wastedBytes') or item.get('totalBytes') or ''}"[:120]] += 1
                elif item.get("label") or item.get("groupLabel"):
                    places[str(item.get("label") or item.get("groupLabel"))[:100]] += 1
            for place, times in places.most_common(6):
                print(f"        {times} x {place}")
        lcp = (report["audits"].get("lcp-breakdown-insight") or report["audits"].get("largest-contentful-paint-element") or {}).get("details") or {}
        for item in lcp.get("items") or []:
            for row in (item.get("items") if isinstance(item, dict) else None) or [item]:
                if not isinstance(row, dict):
                    continue
                node = row.get("node") or (row if row.get("type") == "node" else {})
                if node.get("selector"):
                    print("  largest element:", node["selector"][-110:], "::", (node.get("nodeLabel") or "")[:80])
                elif row.get("label") or row.get("phase"):
                    print("    ", row.get("label") or row.get("phase"), row.get("duration") or row.get("timing"))


if __name__ == "__main__":
    main()
