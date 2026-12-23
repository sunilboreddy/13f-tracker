# 13F tracker

A phone-friendly page showing where money moves in and out across 14 investment firms, from their quarterly SEC 13F filings.

## Files
- `firms.json`: the firms tracked. To add one, add an entry with its SEC number (CIK).
- `fetch.py`: downloads filings since Q3 2023 into `raw/` and lists them in `manifest.json`. Re-running fetches only new ones.
- `prototype/`: design screens. Their figures are made up.

## Running the download
Set `SEC_CONTACT` in the cloud environment's settings to a short name and a contact email. The SEC refuses filing downloads without one. Then run `python3 fetch.py`.
