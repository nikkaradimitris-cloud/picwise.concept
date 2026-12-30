"""What the checks remember of a few shops: a read-only look at the ledger (30/12/2026).

    look_ledger_shops.py LEDGER.json.gz "Farah" "Yale Store" ...

For each: its products by state and reason, those cut on the last night and the nights before, those held, and how the price of its pages
agrees with its feed's ("proof same/asked"). Shops' names and counts only.
"""
from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

sys.path[:0] = [str(Path.cwd()), str(Path.cwd() / "src")]


def main() -> int:
    from picwise_checks.ledger import load

    ledger = load(Path(sys.argv[1]))
    print("nights:", len(ledger.nights), "products:", len(ledger.products), "shops:", len(ledger.shops))
    wanted = [name.casefold() for name in sys.argv[2:]]
    for name, shop in sorted(ledger.shops.items()):
        if wanted and not any(part in name.casefold() for part in wanted):
            continue
        own = [product for product in ledger.products.values() if product.shop == name]
        states = Counter(product.state for product in own)
        reasons = Counter(product.reason for product in own if product.state not in ("passed",))
        cut = Counter(product.cut_on for product in own if product.cut_on)
        held = sum(1 for product in own if product.held)
        proof = list(shop.proof or [])
        ratios = Counter(round(float(ratio), 2) for ratio in (shop.ratios or []) if isinstance(ratio, (int, float)))
        print(f"{name}: {len(own)} products; states {dict(states.most_common(6))}; reasons {dict(reasons.most_common(5))}; cut by night {dict(sorted(cut.items())[-4:])}; held {held}; "
              f"passes {shop.passes}; proof {sum(1 for one in proof if one)}/{len(proof)}; ratios {dict(ratios.most_common(4))}; out {shop.out or '-'}; owner hold {shop.owner_hold}; whole on {shop.complete_on}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception as error:  # noqa: BLE001 - a look never fails its run
        print(f"the look stopped: {type(error).__name__}: {error}")
        raise SystemExit(0)
