"""When the site's domain ends, as its registry tells everyone (RDAP): a read-only look (31/12/2026). Always exits 0."""
import json
import sys
import urllib.request

for address in ("https://rdap.org/domain/subby.cloud", "https://rdap.nic.cloud/domain/subby.cloud"):
    try:
        with urllib.request.urlopen(urllib.request.Request(address, headers={"User-Agent": "PicWise look", "Accept": "application/rdap+json"}), timeout=30) as answer:
            held = json.load(answer)
        print("the domain subby.cloud:", {event["eventAction"]: event["eventDate"][:10] for event in held.get("events", [])}, "| status", held.get("status"),
              "| registrar", [name[3] for one in held.get("entities", []) if "registrar" in one.get("roles", []) for name in one.get("vcardArray", [0, []])[1] if name[0] == "fn"])
        break
    except Exception as error:  # noqa: BLE001
        print(address, type(error).__name__, error)
sys.exit(0)
