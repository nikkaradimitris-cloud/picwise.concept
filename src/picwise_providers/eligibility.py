from __future__ import annotations

from .contracts import PROVIDER_ELIGIBILITY_STATUSES, ProviderEligibilityResult, ProviderProduct
from .normalization import derive_stable_provider_product_id, extract_merchant_name, is_valid_http_url

# Shops the owner left out, by the name their rows carry, read as `shop_key` reads it.
# So Divine sells adult products and the site has no rule for them (owner, 2026-10-26:
# «Θα κάνεις το 2 και το 3», the third being "So Divine out"); the Google spec wants
# none on Google's pages. PCHUB.UK's own feed priced most of its products at £3 from
# 2026-12-08 (233 of the 238 the site showed on 10/12: processors, graphics cards,
# motherboards), and its brake held the checks' cuts two nights running (owner,
# 2026-12-10, about 14:25 Athens, to the day's report: «Αφαίρεσε το κατάστημα είναι
# προβληματικό»). Back only on his word.
LEFT_OUT_SHOPS = frozenset({"so divine", "pchub.uk"})


def shop_key(raw: object) -> str:
    """A row's shop as the left-out list names it: its merchant name, spaces and case
    aside."""
    return " ".join(str(extract_merchant_name(raw) or "").split()).casefold()


def _category_mapping_state(category_text: str) -> tuple[str, tuple[str, ...]]:
    normalized = " ".join(str(category_text or "").split()).strip()
    if not normalized:
        return "pending", ("missing_category_text",)
    return "available", ("category_text_present",)


def evaluate_provider_product_eligibility(product: ProviderProduct) -> ProviderEligibilityResult:
    reason_codes: list[str] = []
    derived_id = derive_stable_provider_product_id(
        product_url=product.product_url,
        title=product.title,
        raw=product.raw,
    )

    if not str(product.provider_key or "").strip():
        reason_codes.append("missing_provider_key")
    if not str(product.title or "").strip():
        reason_codes.append("missing_title")
    if not str(product.product_url or "").strip():
        reason_codes.append("missing_product_url")
    elif not is_valid_http_url(product.product_url):
        reason_codes.append("invalid_product_url")
    if not str(product.provider_product_id or derived_id).strip():
        reason_codes.append("missing_provider_product_id")
    if shop_key(product.raw) in LEFT_OUT_SHOPS:
        reason_codes.append("shop_left_out")

    category_state, category_reasons = _category_mapping_state(product.category_text)
    reason_codes.extend(category_reasons)

    if not str(product.image_url or "").strip():
        reason_codes.append("missing_image_url")
    if not str(product.price_text or "").strip():
        reason_codes.append("missing_price_text")
    if not str(product.availability_text or "").strip():
        reason_codes.append("missing_availability_text")

    blocking_codes = {
        "missing_provider_key",
        "missing_title",
        "missing_product_url",
        "invalid_product_url",
        "missing_provider_product_id",
        "shop_left_out",
    }
    if any(code in blocking_codes for code in reason_codes):
        status = "blocked"
    elif category_state == "pending" or any(
        code in reason_codes
        for code in ("missing_image_url", "missing_price_text", "missing_availability_text")
    ):
        status = "needs_review"
    else:
        status = "eligible"

    if status not in PROVIDER_ELIGIBILITY_STATUSES:
        status = "blocked"
        reason_codes.append("invalid_eligibility_resolution")

    return ProviderEligibilityResult(
        product=product,
        status=status,
        reason_codes=tuple(sorted(set(reason_codes))),
        derived_provider_product_id=derived_id,
    )
