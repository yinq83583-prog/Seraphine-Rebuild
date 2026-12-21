# Seraphine R67 — 玩家近期状态趋势

R67 adds a conservative recent-form comparison to offline post-match review.

## Trend method
- Uses exact PUUID matches from the same major.minor patch and queue; the anchor match is excluded.
- Requires at least 10 dated eligible matches for a trend.
- Sorts matches by gameCreation and compares the most recent five against the preceding five.
- Reports average KDA, win rate and CS/min for both windows and their differences.
- Missing metrics remain null and are not coerced to zero.
- Trend is descriptive only and is not presented as causal proof or a match result prediction.

## UI
- Player detail includes a compact recent-form section.
- Insufficient data explicitly reports the 10-game requirement.
- Existing ten-player relative ranks and individual sample-gated profile remain.

## Validation
- Adds tests for trend direction and minimum sample threshold.
- Existing regression suites, Python compileall, Windows x64 single-file EXE and frozen GUI smoke test.
