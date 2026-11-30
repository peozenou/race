# 2026-11-23-w40-r3 — Paul→Prizmic at CHAN, Mercato tab

**Status: live and verified, 30 November 2026 12:05 UTC.** Supersedes [w40-r2](../2026-11-23-w40-r2/). Production commit `e9837f5`, data version `8e85947099b9`, Pages run 46415146602.

## Decision

Patrick, 30 November 2026: Prizmic replaced Paul at CHAN after Roland-Garros 2026. The published totals had counted Paul all season. Patrick chose to recompute the totals with the transfer effective 8 June 2026 (week 16, the same date as Engel→Blockx).

## What changed

- **Race.** Paul's credited JOUEURS value is frozen at 1,505, his Tennis Explorer Race on 2026-06-08. Prizmic is credited his TE Race minus his 2026-06-08 baseline of 468, week by week (663 on 23 November, so +195). Paul's weekly JOUEURS values matched TE on every date from week 15 to 40, which fixes the TE date used for each week.
- **Duels, by match date** (as for Engel/Blockx and Sinner/Lehecka). Paul's post-transfer rows and other players' rows against him lose their team label; rows against Prizmic from 8 June get CHAN. Removed: Paul over Humbert (Queen's), Zverev (Cincinnati), Bublik (US Open), Rublev (Vienna), CHAN −20; Tien and Shelton over Paul, PAT −10; Cobolli and Fritz over Paul, DOC −10. Added: Zverev over Prizmic (Davis Cup, 19 September), DOC +5. Each change enters the week after its event ends, which matches the weeks those duels originally entered HEBDO.
- **Prizmic.** 61 matches added from his Tennis Abstract log (2026, before the 23 November cutoff), ids M1784 onward. Summary record built the same way as the others: wins/losses and surfaces without walkovers, DR as the mean of match DRs, TE ranks of 23 November (ATP 89, 679 pts; Race 89, 663 pts), TA Elo from the 23 November report (he played no match after 16 November). His pre-transfer wins carry no team label, as for Lehecka.
- **Dashboard.** The CHAN post shows as one line « Paul/Prizmic » (1,700 credited). New **Mercato** tab: rules, the six picks, drops and recruits by team, 2027 rosters and released players left unpicked. The 2026 data note records the correction.

| Team | r2 total | r3 total | Change |
|---|---:|---:|---:|
| CHEF | 19,334 | 19,334 | 0 |
| DOC | 18,156 | 18,151 | −5 |
| CHAN | 19,010 | 17,765 | −1,245 |
| PAT | 14,623 | 14,613 | −10 |
| JULES | 11,912 | 11,912 | 0 |

DOC moves to 2nd and CHAN to 3rd. The draft (28–29 November) used the r2 order; the Mercato tab says so and notes that the picks would not change.

## Checks

- CHAN JOUEURS sum equals HEBDO Race every week; each team's player duel points equal HEBDO duels at week 40; match ids unique (1,844 rows); 30 lineup lines.
- Live: all six served files match the hashes in [completion.json](completion.json); served data version matches the build; header, standings, players table, transfers note and Mercato tab checked in a browser at desktop and 390 px width, with no page errors.

## Not changed

- The Google Sheet THE RACE 2026 still has the r2 totals.
- `history/` (the finished 2026 edition is added there before the 2027 season).

The script that produced this revision is [make_r3.py](make_r3.py); its source inputs are in this folder and the raw captures' hashes in [completion.json](completion.json).
