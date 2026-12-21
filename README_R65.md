# Seraphine R65 — 历史表现画像与应对建议

R65 extends the offline Match-V5 review with conservative, sample-gated player performance summaries.

## Player detail
- Per-player strengths and weaknesses are derived from the player's own exact-PUUID history, filtered to the anchor match's same major.minor patch and queue.
- A minimum of five valid same-player matches is required before any positive/negative profile is emitted.
- Descriptive thresholds: KDA >= 4.0, win rate >= 55%, CS/min >= 7.0 are surfaced as positive indicators; KDA < 2.0, win rate < 45%, CS/min < 5.0 as improvement areas.
- Response guidance is conservative practice advice, not a champion counter claim or a promise of match outcome.
- With fewer than five matches, strengths/weaknesses remain empty and the UI explicitly says the sample is insufficient.
- Historical item IDs remain labeled as historical observations, not current-patch recommended builds.

## Data constraints
- No Riot API key, player account credential, or automatic remote history lookup is included.
- Import Match-V5 JSON exports locally. Player matching uses exact PUUID, never display-name similarity.
- Existing same-patch and same-queue filters remain enforced.

## Validation
- Existing R51/R52/R53/R55/R56/R57/R58/R59/R60/R61/R62/R63/R64 suites.
- R65 adds tests for sample minimum and evidence-based profile thresholds.
- Python compileall, Windows x64 single-file EXE build and frozen GUI smoke test.
