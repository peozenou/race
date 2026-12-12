---
name: race-update-te
description: "Acquire dated Race (hand-saved ATP pages) and ATP (BALLDONTLIE free tier) rankings and a frozen weekly snapshot for phase 1; diagnose LIVE separately from immutable approved release authority."
---

# Race v2 rankings

Read the [shared contract](../update-the-race/references/run-contract.md). Rankings now come from the sources in [ranking sources](../update-the-race/references/rankings-sources.md): Race from ATP pages that Patrick saves by hand each Monday, ATP ranking from BALLDONTLIE's free tier. GPT parses the saved Race pages and fetches the ranking with tools/free_sources, keeping raw hashes, page identities and complete tail coverage for all active selections. Never fetch atptour.com automatically. Verify all selected Race/ATP joins uniquely; missing is never zero. Reuse the run's resolved identity mapping and actual publication dates.

Under the approved Start/profile, retain an exact diff/backup and create the dated value-only weekly snapshot once. Independently compare all saved raw fields, types and selected joins. Preserve older snapshots and native metadata; copied summary blocks remain provisional until phase-2 reconciliation. If the target publication is not available, or Patrick has not yet saved the Monday Race pages, record waiting_source and resume the same run without another Start.

LIVE is a diagnostic working surface. A routine failed import may receive the profile's one bounded clear/restore attempt, with identical final formula and independently verified source values; stop on failure or changed values. After a release is sealed, a LIVE-only outage does not invalidate its frozen approved inputs or published files. A genuine frozen-data correction creates a new reviewed revision.

Read [ranking sources and frozen snapshots](../update-the-race/references/rankings-sources.md), the [legacy TE note](../update-the-race/references/tennis-explorer.md) for snapshots through December 2026, and [Sheet protection](../update-the-race/references/sheets-contract.md).
