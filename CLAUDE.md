# Project notes

Read README.md first.

## Status
- Live page: https://claude.ai/artifact/2YLUHk6gdyzYZhBgbf5ffr (private to the owner). Update this one, never create a second.
- Real figures to Q3 2026. `README.md` has the commands, the method, and how to update the page and add firms.
- "Add a firm" saves requests; the scheduled update processes them.
- The owner wants GitHub to run the whole machinery, with Claude as the agent who makes changes on request: adding a firm, and sorting out filings that `check.py` stops.
- `.github/workflows/update.yml` does the updates. It has not run on GitHub yet and needs the `SEC_CONTACT` Actions secret, which the owner adds.
- A Claude scheduled task ("13F money flow quarterly update") also exists but cannot reach the repository. Turn it off once the GitHub job works.
- Next home for the page: GitHub Pages, as an installable web app (`app/`). `.github/workflows/pages.yml` publishes it, but skips while the repository is private.
  Making it public and turning Pages on are the owner's steps. "Add a firm" is hidden there; the owner asks Claude instead.
- SwiftUI app: the owner may consider it later, reading the same `app/data.json`.
- The prototype (https://claude.ai/artifact/S7iUbcTEr8g6wXH4yBzABj) is finished with; it does not need updating.

## Agreed with the owner
- 14 firms, 13 quarters (Q3 2023 to Q3 2026), giving 12 quarter-on-quarter changes.
- Easy to read on a phone. A web page, no App Store app.
- It is a long-lived, live page: new quarters and new firms must be easy to add.

- Layout: money flow as home, opening on stocks with a switch to sectors; firms second; three years by sector third.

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
