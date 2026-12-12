# Free ranking sources (DRAFT for review)

Tennis Explorer closes on 16 December 2026. These drafts replace the two
things THE RACE took from it, at no cost:

| Need | Free source | How |
|---|---|---|
| ATP Race points (the scoring core) | atptour.com Race to Turin page | saved by hand each Monday, parsed by `atp_race_saved.py` |
| ATP ranking (rank, points) | BALLDONTLIE free tier | `balldontlie_rankings.py`, free key, 5 calls a minute |

The weekly process now points here: see
[ranking sources](../../skills/update-the-race/references/rankings-sources.md)
and [the weekly workflow](../../docs/weekly-workflow.md). No Sheet or runner
code has changed; the runner keeps its legacy te_* field names.
`make_te_shape.py` writes the same `{"atp": ..., "race": ...}` shape as
`inputs/te_YYYYMMDD.json`, so the switch later can be a file name.

## Why the Race page is saved by hand

ATP's terms (section 7) forbid "systematic retrieval" of its data without
written permission, so nothing downloads from atptour.com automatically.
Personal viewing and saving a page from a browser is fine.

## Weekly steps

1. Open https://www.atptour.com/en/rankings/singles-race-to-turin, pick the
   range "Top 100", then save the page (Save Page As > Webpage, HTML only).
   Repeat for 101-200 and 201-300, or as deep as the roster needs.
2. Parse the saved pages, outside the public repo:
   ```
   python3 tools/free_sources/atp_race_saved.py ~/race-runs/2026-12-28/atp_race_*.html \
     --publication-date 2026-12-28 --expected roster_names.txt \
     --out ~/race-runs/2026-12-28/race.json --require-all
   ```
3. Fetch the ranking (needs a free key in `BALLDONTLIE_API_KEY`):
   ```
   python3 tools/free_sources/balldontlie_rankings.py --date 2026-12-28 \
     --raw-dir ~/race-runs/2026-12-28/balldontlie --expected roster_names.txt \
     --out ~/race-runs/2026-12-28/atp.json
   ```
4. Combine into the familiar shape (refuses if either step reported a problem):
   ```
   python3 tools/free_sources/make_te_shape.py --race ~/race-runs/2026-12-28/race.json \
     --atp ~/race-runs/2026-12-28/atp.json --out ~/race-runs/2026-12-28/rankings_20261228.json
   ```

`--expected` takes a text file of "Last First" names, a JSON list, or an old
TE-shaped JSON. A name that differs between sources goes in an alias CSV
(`te_key,source_name`, where `source_name` can be an ATP slug).

## What carries over from the Tennis Explorer contract

- Every saved page or raw response keeps its sha256 in the output.
- A player who is not found is listed under `missing`, never given zero.
- Duplicate players, a missing first range page, points that rise as rank
  falls, or mixed ranking dates stop the run.

## Not yet verified

- The ATP HTML selectors were written from the public layout, because
  atptour.com could not be opened from the session that wrote them. Run
  step 2 on one real saved page and compare a few players by eye first.
- No real BALLDONTLIE call has been made. Run step 3 once with `--pages 1`.
- The saved ATP page may show live points mid-week; save it on Monday after
  the official update, as the Tennis Explorer snapshot rule expects.

Tests use synthetic fixtures only: `cd tools/free_sources && python3 -m unittest -q`.
