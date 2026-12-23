# Project notes

Read README.md first.

## Status
- Real figures to Q3 2026 are in `data/flows.json` and in the prototype. `README.md` has the commands and method.
- Not built yet: the real page, scheduled updates, "Add a firm" (the screen is labelled as a preview).
- Prototype (Design canvas): https://claude.ai/artifact/S7iUbcTEr8g6wXH4yBzABj
  Update this one, never create a second. Its files are those in `prototype/`; run `screens.py`, then publish them.

## Agreed with the owner
- 14 firms, 13 quarters (Q3 2023 to Q3 2026), giving 12 quarter-on-quarter changes.
- Easy to read on a phone. A web page, no App Store app.
- It is a long-lived, live page: new quarters and new firms must be easy to add.

## Proposed, not yet confirmed by the owner
- Screen A (money flow) as home, screen C (three years by sector) as a third tab.
- Home opens on stocks rather than sectors.
- Scheduled update after each deadline (mid-February, May, August, November).

## Data rules
- Measure flow by change in shares held times quarter-end price, not change in value. Adjust for stock splits.
- Bridgewater and Gotham (`"group": "systematic"`) are shown separately and left out of totals.
- Pershing Square changed filer in 2026: CIK 1336528 has holdings to Q1 2026, 2026053 after. 2026053 also filed for Q2 2025 to
  Q1 2026, but only for a separate block of 9,000,000 Howard Hughes shares, so both are counted. Show its stake in its own shares separately.
- Merge or replace amended filings (13F-HR/A) according to their stated amendment type. Berkshire, Pershing and Coatue have some.
- Keep options (put/call) apart from shares.
- Keep a first US listing out of the flows in the quarter it lists; show it as "newly listed".

## Privacy
- The owner's contact email goes only to the SEC, read from `SEC_CONTACT`, which the owner sets.
  Never write it in code, commits, data or the page.
