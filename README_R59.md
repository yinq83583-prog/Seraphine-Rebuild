# Seraphine R59 — 开局摘要与迷你实时悬浮窗

R59 builds on R58 and adds two UI integrations.

## 开局分析摘要
- Strategy panel accepts explicit imported lane_pairs/team data or ally_roster/enemy_roster.
- A successful analysis is sent to the desktop's opening summary area.
- The summary shows supplied lane verdicts, team-tag coverage, and phase peak; details remain in the strategy tab.
- Strategy input remains user-imported. The app does not claim automatic champion-select detection.

## Mini live overlay
- The live scoreboard includes a mini always-on-top window toggle.
- Selecting a live player displays their current Riot Live Client Data API name, champion, lane, K/D/A, creep score and ward score.
- The overlay is strictly limited to live scoreboard fields. It does not invent historical lane advantage, player ID, item builds or matchup recommendations.
- Stopping the live connection clears live data and the overlay details.

## R59 bug fix
- Fixed the R58 strategy panel's lane_pairs branch, which incorrectly referenced ally_roster and could fail when importing the documented lane_pairs/team JSON format.

## Validation
- R51/R52/R53/R55/R56/R57/R58 regression suites.
- Python compileall over desktop modules.
- Single-file Windows x64 EXE build and seven-tab frozen GUI smoke test.
- Build success does not imply connection to an actual game client; local Live Client Data API requires a supported running game.
