# Seraphine R58 — 阵容协同与发力曲线

R58 extends the strategy panel with evidence-only team capability summaries and phase curve coverage.

## 阵容协同
- Uses only explicit teamfightTags/teamfight_tags from the imported roster.
- Recognizes tags for engage, peel, poke, frontline, pick, sustain, split push, and scaling.
- Reports coverage (players with at least one recognized tag), confirmed capability holders, strengths and missing-capability risks.
- Does not infer champion abilities from champion names. Missing tags are reported as unknown, not as absent abilities in the actual game.

## 发力曲线
- Aggregates explicit per-player powerTiming values for 前期/中期/后期.
- Displays how many players contribute data to each phase, preventing partial coverage from looking like a complete team curve.
- No curve peak is asserted when no phase data is supplied.

## R57 roster integration
- Five explicit lane positions are paired from imported ally_roster/enemy_roster data.
- Duplicate, missing and unknown lanes remain visible.
- Lane advantage remains sample-gated.

## Build
Windows x64 CI runs the R51/R52/R53/R55/R56/R57/R58 regression suites, builds one-file Seraphine_R58.exe, launches the frozen GUI smoke test, and uploads the exact R58 executable.
