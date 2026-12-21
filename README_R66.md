# Seraphine R66 — 十人历史表现横向比较

R66 adds relative ranking for the ten participants in an imported match.

## New columns in post-match review
- Historical average KDA rank.
- Historical win-rate rank.
- Historical CS-per-minute rank.
- Ranks compare only participants with an available metric; missing values are excluded rather than treated as zero.
- Ties share the same competition rank (for example 1, 1, 3).
- Scope remains exact PUUID, same major.minor patch and same queue; the anchor match itself is excluded.
- These are within-lobby historical comparisons, not a global ladder ranking and not causal predictions.

## Validation
- R66 adds a regression test for comparative ranking.
- All prior offline, LCU, draft, strategy and GUI regression suites.
- Python compileall, Windows x64 single-file EXE build and frozen GUI smoke test.
