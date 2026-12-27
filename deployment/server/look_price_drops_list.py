# The list the price-drop notice would give, worked out on the server's own catalogue and notes: a read-only look
# (the general manager's order, step 6; docs/PICWISE_PRICE_DROP_NOTICE_SPEC.md). Piped to the server after
# src/picwise_surface/price_drops.py, whose rule it runs (the release in use does not hold it yet), with the site's
# code on its path: the prepared catalogue and its price notes read once, nothing written, nothing asked of anyone.
# Prints counts and sizes only: how many products the list would hold, its size as sent, the nights since each
# came down and by how much. The photos' gone list is not read here: the list it counts is the most.
import gzip as _gzip
from collections import Counter as _Counter
from pathlib import Path as _Path

_PREPARED = _Path("/srv/picwise/shared/prepared/catalogue.json.gz")


def _look() -> int:
    from picwise_providers.prepared_catalogue import read_prepared_catalogue_to_measure
    from picwise_providers.price_history import read_price_notes

    prepared = read_prepared_catalogue_to_measure(_PREPARED)
    if prepared is None:
        print("the prepared catalogue could not be read")
        return 0
    notes = read_price_notes(_PREPARED.parent / "price_notes.json.gz")
    if notes is None or notes.prepared_at != prepared.prepared_at:
        print("the night's price notes could not be read beside its catalogue")
        return 0
    shown = [product for product, used in zip(prepared.products, prepared.non_new) if not used]
    drops = work_out(shown, notes)
    body = list_body(drops, night=notes.night.isoformat(), prepared_at=prepared.prepared_at)
    print(f"the catalogue of {prepared.prepared_at:%Y-%m-%d %H:%M} UTC: {len(prepared.products):,} products, "
          f"{len(shown):,} new; its notes of {notes.night}: {len(notes):,}")
    print(f"the list: {len(drops):,} products; {len(body):,} bytes, {len(_gzip.compress(body)):,} gzipped")
    since = _Counter(min(value[1], 30) // 7 for value in drops.values())
    print("nights since they came down: " + ", ".join(
        f"{('0-6', '7-13', '14-20', '21-27', '28-30')[bucket]} {count:,}" for bucket, count in sorted(since.items())))
    falls = _Counter()
    for product in shown:
        product_id = str(product.provider_product_id or "").strip()
        if product_id not in drops:
            continue
        shop = str(extract_merchant_name(getattr(product, "raw", None)) or "").strip()
        note = notes.note(shop, product_id, currency="GBP")
        highest = max(run.pence for run in note.runs[:-1])
        part = (highest - drops[product_id][0]) / highest
        falls[next(label for limit, label in ((0.05, "under 5%"), (0.10, "5-10%"), (0.25, "10-25%"), (0.5, "25-50%"),
                                               (2.0, "50% or more")) if part < limit)] += 1
    print("how far under their highest price of the 30 nights: " + ", ".join(
        f"{label} {falls[label]:,}" for label in ("under 5%", "5-10%", "10-25%", "25-50%", "50% or more") if falls[label]))
    return 0


raise SystemExit(_look())
