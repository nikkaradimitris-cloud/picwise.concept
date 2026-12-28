# CTA and Redirect Specification

## Purpose

CTA actions must move users directly to the merchant/provider with minimal friction and complete tracking coverage.

## CTA Rules

- Every choice card must have exactly one primary CTA.
- CTA text must match product type and intent clarity.
- CTA must represent a real next step (not vague exploration).

## CTA Text Guidelines

E-commerce examples:
- "View in Store"
- "Go to Store"
- "View Details and Buy"

Software/SaaS examples:
- "View Plan"
- "View Pricing"
- "View Details"

Financial/Utility/Contract examples:
- "View Offer"
- "Compare Terms"
- "Estimate Cost"
- "Continue to Provider"
- "Request Offer"

Exact localization/copy set: TODO

## Redirect Rules

- CTA click must trigger direct redirect to provider/merchant URL.
- No unnecessary intermediate pages.
- No redirect loops.
- Redirect should happen within performance target (`< 300ms` from click where technically feasible).

## Tracking Requirements

At minimum, system must track:
- `cta_click`
- `recommended_click` or `non_recommended_click`
- `redirect_attempt`
- `redirect_success` / `redirect_failure`

## Safety Rules

- Do not mask destination intent.
- Do not present fake pricing, fake urgency, or fake confidence near CTA.
- Recommended CTA styling must not imply guaranteed outcomes.

## Undefined Details

- Redirect fallback policy for provider downtime: TODO
- Retry behavior and timeout values: TODO
- Attribution parameter (the general manager's order, step 3, its second half, 2026-12-28): a
  button pressed on the page one of PicWise's own links led to (`?s=pin`, `?s=ig`) passes that
  link's word on to Awin as the click's reference (`clickref=pin`), so that a commission says which
  channel brought it; only a page of PicWise's own and only a word of its channels count, read from
  the page the browser names as the one it leaves; nothing of the visitor, no cookie, nothing kept;
  the destination stays Awin's own address. Behind its switch, off until the owner's «ανέβασε»
  (`data/channel_word_switch.json`; `picwise_app.channel_word`).
- URL signing: TODO
