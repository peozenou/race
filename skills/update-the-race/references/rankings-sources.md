# Ranking sources and frozen snapshots (from the 2027 season)

Tennis Explorer closed on 16 December 2026. Its frozen snapshots remain the evidence for weeks up to then; see the [legacy note](tennis-explorer.md). New runs take rankings from two free sources:

| Need | Source | Access |
|---|---|---|
| ATP Race rank and points (scoring core) | https://www.atptour.com/en/rankings/singles-race-to-turin | Patrick saves the range pages by hand each Monday. ATP's terms forbid systematic retrieval, so no agent, script, browser automation or Sheet import fetches this page. |
| ATP singles rank and points | BALLDONTLIE free tier, GET /atp/v1/rankings | Script with Patrick's free key from the private environment (BALLDONTLIE_API_KEY), 5 calls a minute. The paid Race endpoint is not used. |

## Monday steps

1. After ATP's Monday update, Patrick saves the Race pages for Top 100 and each further range the roster needs (Save Page As, HTML only) into the private run's `sources/atp-race/`. Until they are there the run records waiting_source and resumes the same run; no second Start.
2. `tools/free_sources/atp_race_saved.py` parses them with the publication Monday and the run's expected roster names. It keeps each file's sha256, refuses duplicates, a missing first range and points that rise as rank falls, and lists missing players instead of scoring zero.
3. `tools/free_sources/balldontlie_rankings.py` fetches the ranking for the same Monday into the private run, saving raw responses with hashes. `--from-raw` re-parses them offline for the audit.
4. `tools/free_sources/make_te_shape.py` combines both into the `{"atp": ..., "race": ...}` input the data build already reads, plus an evidence sidecar with both dates and file hashes.

## Snapshot rules (unchanged in spirit)

Record both actual publication dates, separate from extraction and competition dates. Independently parse every saved field and all 60 selected joins (30 Race, 30 ATP); cover the real roster tail by saving or fetching deeper ranges, not a fixed top 100 or 500. Missing or error is never a published zero. Create one YYYYMMDDwNN frozen weekly snapshot from the parsed values; a copied team block is not current until summary reconciliation. An older publication needs a disclosed candidate exception.

ATP may show live points during a tournament week. Use only the Monday publication; a page saved midweek is not that Monday's snapshot. The saved page itself is the primary evidence, kept privately with its hash; it is never published.

The runner keeps its legacy field names (te_joins, te-source, te-joins, dated_TE_release_verified). For new runs they mean the ATP Race and BALLDONTLIE ranking evidence above. Renaming them is a separate schema decision.

## Before the first live use

The Race page parser was written without access to atptour.com. Check it on one real saved page, comparing several players by eye, before the first 2027 run. Make one real BALLDONTLIE call with `--pages 1` and inspect the raw file.
