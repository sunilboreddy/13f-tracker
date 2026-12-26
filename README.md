# 13F tracker

A phone-friendly page showing where money moves in and out across 14 investment firms, from their quarterly SEC 13F filings.

## Files
- `firms.json`: the firms tracked. To add one, add an entry with its SEC number (CIK).
- `fetch.py`: downloads filings since Q3 2023 into `raw/` and lists them in `manifest.json`. Re-running fetches only new ones.
- `companies.py`: looks up each company's industry code and listing date at the SEC, into `data/companies.json`.
- `overrides.json`: hand-kept corrections: splits, CUSIP changes, spin-offs, sector fixes, display names.
- `build.py`: turns the filings into `data/flows.json` (the compact data file) and `data/checks.json` (every check).
- `screens.py`: copies the figures into the screens in `prototype/`.

## Running the download
Set `SEC_CONTACT` in the cloud environment's settings to a short name and a contact email. The SEC refuses filing downloads without one. Then run `python3 fetch.py`. It downloads the filings; the rest is:

```
python3 fetch.py && python3 companies.py && python3 build.py && python3 check.py && python3 page.py
```

After a new quarter, read the "possible missed splits" line that `build.py` prints, and add any real split to `overrides.json`.

## How the figures are made
- **Flow** is the change in shares held times the quarter-end price, taken from the filings themselves. If a firm sold out,
  another firm's price is used, and failing that the previous quarter's (listed in `checks.json`; about 1% of the flow).
- **Units.** Baupost and Duquesne report in thousands of dollars, the others in dollars. `build.py` works this out from the price per share.
- **Amendments.** A restatement replaces the original filing; "new holdings" are added to it.
- **Splits, new CUSIPs and spin-offs** are applied to the previous quarter first, so they do not look like trades.
  Splits come from the ratios companies report to the SEC; a few, mostly funds, are inferred from prices and share counts.
- **Newly listed companies** (SpaceX, Cerebras, SK Hynix and others) are kept apart in the quarter they list, because filings do
  not show whether the shares were bought then or already held privately.
- **Pershing Square.** Its two filers do not duplicate each other: from Q2 2025 to Q1 2026 the newer one lists only a separate block
  of 9,000,000 Howard Hughes shares and refers to the older one for the rest. Both are counted. Its stakes in Pershing Square Inc.
  and Pershing Square USA are kept apart.
- **Kept apart:** options, convertible notes, warrants, and the two systematic firms.
- **Sectors** are not in 13F filings. They come from each company's SEC industry code, grouped into eight, with the misfits
  (for example Visa, Uber, Alphabet, GE Aerospace) set by hand in `overrides.json`.

## Limits
- Shares lost in a takeover count as sold. 13F filings leave out short positions, most foreign shares, bonds and cash.
- Stock-for-stock mergers and spin-offs are only adjusted where listed in `overrides.json`.

## Updating the live page
Run the commands above, commit, then publish `app/data.json` to the live page linked in `CLAUDE.md` (and `app/index.html` only if it changed).
The page works out its quarters and firm counts from the data file, so new quarters and firms need no change to the page.

## Adding a firm
Requests made on the page are stored in its database, collection `requests`, as `{name, status, at}`.
For each one with status `waiting`: find the firm's CIK on SEC EDGAR, add it to `firms.json` (`core` for stock pickers, `systematic` for
model-driven funds), and update the page. Then set status `added`. If the firm is unclear or files no 13F, set status `problem` and a short `note`,
which the page shows. A firm with less than three years of filings starts from its second filing.
