# Seraphine R64 — 锁定选人识别

R64 makes champion-select analysis distinguish a confirmed pick from a hover/pick intent.

## Changes
- `championId` is now the only field treated as a selected champion for strategy calculations.
- `championPickIntent` is retained separately as a preview intent and shown as `意向：英雄名` in the roster status.
- An intent-only champion is not inserted into the confirmed roster and cannot trigger matchup analysis as if it were locked.
- Confirmed champion IDs remain mapped through the locally cached official Chinese champion catalog.
- `pickLocked` is exposed as an explicit roster field based on LCU lock state / confirmed champion ID.

## Why
During champion select, a hovered or intended champion is not necessarily the final pick. Treating it as selected can produce misleading lane and matchup advice. R64 avoids that false positive.

## Data integrity
- The local LCU adapter remains opt-in, read-only and loopback-only.
- No Riot API key or third-party credentials are collected.
- Enemy player identities and historical statistics are not inferred from hidden/obfuscated champion-select fields.
- Historical matchup claims still require verified Match-V5 history joined by exact PUUID and matching patch/queue.

## Validation
- Existing R51/R52/R53/R55/R56/R57/R58/R59/R60/R61/R62/R63 regression tests.
- R64 tests confirm hover intent is not treated as a confirmed pick and confirmed picks remain recognized.
- Python compileall, one-file Windows x64 EXE build and frozen GUI smoke test.
