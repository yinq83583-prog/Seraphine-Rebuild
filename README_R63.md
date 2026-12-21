# Seraphine R63 — 选人变化自动分析

R63 extends the read-only local League Client integration.

## Automatic draft refresh
- When connected to the local League Client, Seraphine compares the selected champion IDs and assigned positions for both teams.
- When either roster changes, the strategy panel rebuilds the lane-matched draft structure automatically.
- The updated result is sent to the opening summary callback and mini live overlay.
- Repeated identical roster snapshots are deduplicated to avoid unnecessary redraws.
- Champion IDs are translated using the locally cached Riot Data Dragon zh_CN catalog when available.

## Evidence limits
- A champion/position snapshot is not match history. Without verified lane-specific samples, lane advantage remains 数据不足.
- No player identity, KDA history, win rate, counter score or build is invented from champion ID.
- Champion select integration remains read-only and local. No pick/ban/trade action is sent.
- The app requires the League Client to be running and the user to click 连接游戏选人.

## R62 validation correction
- The first R62 run exposed a literal-newline syntax error in the strategy panel close cleanup. This was corrected in commit 3df413b.
- The subsequent R62 build passed all regression tests and Python compilation, and proceeded to the EXE packaging step.

## R63 validation
- Prior R51/R52/R53/R55/R56/R57/R58/R59/R60/R61/R62 regression suites.
- R63 LCU draft integration tests.
- Python compileall, Windows x64 one-file EXE build and frozen seven-tab GUI smoke test.
